// CN-488 (mymismo-a11y): a real browser opens each page and scans it with axe-core for accessibility problems
// (labels, contrast, keyboard use). Fails on any violation not listed in tests/a11y-known.json; also fails on page errors.
// Needs puppeteer-core and axe-core (npm i --no-save) and a Chrome/Chromium (CHROME_PATH). Run: node tests/test-a11y.mjs
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
import { createRequire } from 'node:module';
const root = path.resolve(new URL('..', import.meta.url).pathname);
const req = createRequire(process.env.NODE_PATH ? path.join(process.env.NODE_PATH, 'x.js') : import.meta.url);
const puppeteer = req('puppeteer-core'); const axeSrc = fs.readFileSync(req.resolve('axe-core/axe.min.js'), 'utf8');
const known = JSON.parse(fs.readFileSync(new URL('./a11y-known.json', import.meta.url), 'utf8'));
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/json' };
const srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html'; const f = path.join(root, p); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(fs.readFileSync(f)); });
await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + srv.address().port;
const pages = ['/support/', '/privacy/', '/delete-account/', '/?now=2027-01-12T10:30&page=dash', '/?now=2027-01-12T10:30&page=agenda', '/?now=2027-01-12T10:30&page=people', '/?now=2027-01-12T10:30&page=explore'];
const br = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/chromium', headless: true, args: ['--no-sandbox'] });
let fail = 0, pass = 0;
for (const p of pages) {
  const pg = await br.newPage(); const errs = [];
  pg.on('pageerror', e => errs.push(String(e.message || e)));
  await pg.setRequestInterception(true);
  pg.on('request', q => { const u = q.url(); if (u.startsWith(base) || u.startsWith('data:') || u.startsWith('blob:')) q.continue(); else q.abort(); }); // no outside network
  await pg.goto(base + p, { waitUntil: 'load' }); await new Promise(r => setTimeout(r, 1500));
  await pg.evaluate(axeSrc);
  const res = await pg.evaluate(() => axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa'] } }));
  const bad = res.violations.filter(v => !(known[p.split('&page=')[0].split('?')[0] === '/' ? p : p] || []).concat(known['*'] || []).includes(v.id));
  for (const v of bad) { fail++; console.error('FAIL: ' + p + ': ' + v.id + ' (' + v.impact + ') ' + v.help + ' x' + v.nodes.length + ' e.g. ' + v.nodes[0].target.join(' ')); }
  for (const e of errs) { fail++; console.error('FAIL: ' + p + ': page error: ' + e); }
  if (!bad.length && !errs.length) pass++; console.log((bad.length || errs.length ? 'x ' : 'ok ') + p + ' (' + res.violations.length + ' found, ' + bad.length + ' not listed)');
  await pg.close();
}
await br.close(); srv.close(); console.log(pass + ' pages clean, ' + fail + ' problems'); process.exit(fail ? 1 : 0);
