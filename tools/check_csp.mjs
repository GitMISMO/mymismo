// Page safety list check (CN-243, To Rock Solid item mymismo-csp).
// Fails if any MyMISMO page is missing its Content-Security-Policy, if the policy lets code come from anywhere it
// shouldn't, or if index.html talks to (or frames) an outside address the policy doesn't list.
// Run: node tools/check_csp.mjs   (no browser needed; GitHub Actions runs it on every change, .github/workflows/checks.yml)
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const PAGES = ['index.html', 'support/index.html', 'privacy/index.html', 'survey/index.html', 'delete-account/index.html'];
let passed = 0, failed = 0;
function ok(cond, what) { if (cond) passed++; else { failed++; console.error('FAIL: ' + what); } }

function policyOf(html) {
  const metas = [...html.matchAll(/<meta\s+http-equiv="Content-Security-Policy"\s+content="([^"]*)"\s*>/gi)];
  return metas;
}
function parse(p) {
  const d = {};
  p.split(';').map(s => s.trim()).filter(Boolean).forEach(s => { const [k, ...v] = s.split(/\s+/); d[k.toLowerCase()] = v; });
  return d;
}
function allows(list, url) {
  if (!list) return false;
  const u = new URL(url);
  return list.some(src => src === u.protocol || src === u.origin || src === '*' ||
    (src.startsWith('https://*.') && u.protocol === 'https:' && u.hostname.endsWith(src.slice(9))));
}

const policies = {};
for (const f of PAGES) {
  const html = readFileSync(join(root, f), 'utf8');
  const metas = policyOf(html);
  ok(metas.length === 1, f + ': has exactly one Content-Security-Policy meta line (found ' + metas.length + ')');
  if (!metas.length) continue;
  const head = html.slice(0, html.search(/<\/head>/i));
  const at = head.indexOf(metas[0][0]);
  ok(at >= 0, f + ': the policy is inside <head>');
  const firstLoad = head.search(/<script|<link[^>]+rel="stylesheet"/i);
  ok(firstLoad < 0 || at < firstLoad, f + ': the policy comes before the first script or stylesheet');
  const d = parse(metas[0][1]);
  policies[f] = d;
  ok(d['default-src'] && d['default-src'].join(' ') === "'self'", f + ": default-src is 'self'");
  ok(!!d['script-src'], f + ': has script-src');
  const ss = d['script-src'] || [];
  ok(!ss.includes("'unsafe-eval'"), f + ": script-src has no 'unsafe-eval'");
  ok(!ss.some(s => s === '*' || s === 'https:' || s === 'http:' || s === 'data:' || s === 'blob:' || s.includes('*')), f + ': script-src names no wildcard, scheme or data:/blob:');
  ok(ss.every(s => s.startsWith("'")), f + ": script-src loads code only from this site ('self'), no outside hosts");
  ok((d['object-src'] || []).join(' ') === "'none'", f + ": object-src is 'none'");
  ok(!!d['base-uri'], f + ': has base-uri');
  ok(!!d['form-action'], f + ': has form-action');
  ok(!(d['connect-src'] || []).some(s => s === '*' || s === 'https:' || s === 'http:'), f + ': connect-src names each place it sends data, no wildcard');
  ok(!(d['frame-src'] || []).some(s => s === '*' || s === 'https:' || s === 'http:'), f + ': frame-src names each place, no wildcard');
}

// index.html: every outside address the app's script fetches or frames is on the list
const app = readFileSync(join(root, 'index.html'), 'utf8');
const d = policies['index.html'] || {};
const connect = d['connect-src'] || d['default-src'];
const frame = d['frame-src'] || d['default-src'];
const relay = (app.match(/var RELAY = '(https:\/\/[^']+)'/) || [])[1];
ok(!!relay, 'index.html: the save relay address (var RELAY) was found');
if (relay) ok(allows(connect, relay), 'index.html: connect-src allows the save relay ' + new URL(relay).origin);
const fetched = [...app.matchAll(/fetch\(\s*'(https:\/\/[^'/]+)/g)].map(m => m[1]);
ok(fetched.length > 0, 'index.html: found the outside addresses it fetches (weather)');
for (const u of new Set(fetched)) ok(allows(connect, u), 'index.html: connect-src allows ' + u);
const framed = [...app.matchAll(/['"](https:\/\/[a-z0-9.-]+)\/embed\//g)].map(m => m[1]);
ok(framed.length > 0, 'index.html: found the video and LinkedIn embeds');
for (const u of new Set(framed)) ok(allows(frame, u), 'index.html: frame-src allows ' + u);
ok(!/[^\w.]eval\(|new Function\(/.test(app), "index.html: no eval or new Function (the policy doesn't allow them)");
const outsideScripts = [...app.matchAll(/<script[^>]+src="(https?:)?\/\/[^"]+"/gi)];
ok(outsideScripts.length === 0, 'index.html: no <script src> from another site');

console.log('page safety list: ' + passed + ' checks passed' + (failed ? ', ' + failed + ' failed' : ''));
process.exit(failed ? 1 : 0);
