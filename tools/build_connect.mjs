// Jonna, Dec 17, 2026 ("yes" to MyMISMO's MISMO Connect links updating by themselves): reads www.mismo.org's All
// Communities list signed in as the systems account (systems@mismo.org, the same sign-in the Higher Logic jobs use) and
// matches each workgroup in data/workgroups.json to its community, into data/connect.json. Read only: it opens the list
// and its page buttons, nothing else. A group it can't find this time keeps its last link; if too few match, or the
// sign-in isn't shared with this repository, nothing is written.
//   Run by GitMISMO/mismo-connections .github/workflows/mymismo-connect-links.yml, where the systems sign-in
//   (HL_SYSTEMS_USERNAME, HL_SYSTEMS_PASSWORD) lives with the other Higher Logic jobs; it saves data/connect.json here.
//   node tools/build_connect.mjs                   sign in and update data/connect.json
//   node tools/build_connect.mjs --list f.json     match a saved list [[name, href], ...] instead (the checks use this)
import fs from 'node:fs';

const SITE = 'https://www.mismo.org';
const OUT = 'data/connect.json';
const STOP = new Set(['the', 'and', 'of', 'for', 'to', 'a', 'an', 'mismo']);
const EXP = { dwg: ['development', 'workgroup'], cop: ['community', 'practice'], awg: ['architecture', 'workgroup'] };
export function toks(s) {
  const out = new Set();
  String(s || '').replace(/\.\.\.\s*$/, '').toLowerCase().replace(/e-?mortgage/g, 'emortgage').replace(/[^a-z0-9#]+/g, ' ').split(' ').forEach(w => {
    if (!w || STOP.has(w)) return;
    if (EXP[w]) { EXP[w].forEach(x => out.add(x)); return; }
    out.add(w.replace(/^controller$/, 'control'));
  });
  return out;
}
const skip = n => /^z\s/i.test(n) || /voting site|announcement site|working site|\btest\b|repository|build site|resource center|changes$/i.test(n);
const kind = t => t.has('workgroup') ? 'wg' : t.has('community') ? 'cop' : 'other';

export function match(groups, list) {
  const cands = list.filter(([n]) => n && !skip(n)).map(([n, h]) => ({ name: n, t: toks(n), cut: /\.\.\.\s*$/.test(n), h: h.startsWith('http') ? h : SITE + '/communities/' + h.replace(/^K:/, 'community-home?CommunityKey=') }));
  const out = {};
  for (const g of groups) {
    const gt = toks(g);
    let best = null, bs = 0, bj = 0;
    for (const c of cands) {
      if (kind(c.t) !== kind(gt)) continue;
      const inter = [...gt].filter(w => c.t.has(w)).length;
      const score = inter / Math.min(gt.size, c.t.size), jac = inter / (gt.size + c.t.size - inter);
      if (score > bs || (score === bs && jac > bj)) { best = c; bs = score; bj = jac; }
    }
    // every word of the shorter name is in the longer one (a truncated name counts its words only), and at least half overall
    if (best && bs >= 0.99 && (bj >= 0.5 || best.cut)) out[g] = best.h;
  }
  return out;
}

function save(groups, found, how) {
  let prev = {}; try { prev = JSON.parse(fs.readFileSync(OUT, 'utf8')).groups || {}; } catch (e) {}
  const merged = {}; for (const g of groups) { const u = found[g] || prev[g]; if (u) merged[g] = u; }
  if (JSON.stringify(merged) === JSON.stringify(prev)) { console.log('MISMO Connect links: no change.'); return; }
  const doc = { note: 'Each workgroup\'s MISMO Connect community (members-only, on www.mismo.org). Read from All Communities ' + how + '. Keyed by the name in data/workgroups.json; a group not found on a run keeps its last link.', updated: new Date().toISOString().slice(0, 10), groups: merged };
  fs.writeFileSync(OUT, JSON.stringify(doc, null, 1) + '\n');
  const added = Object.keys(merged).filter(g => merged[g] !== prev[g]);
  console.log('MISMO Connect links: wrote ' + OUT + (added.length ? ' (new or changed: ' + added.join(', ') + ')' : ''));
}

async function readSite() {
  const U = String(process.env.HL_SYSTEMS_USERNAME || '').trim(), P = String(process.env.HL_SYSTEMS_PASSWORD || '');
  if (!U || !P) return { waiting: true };
  const { chromium } = await import('playwright-core');
  const exe = ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser'].find(p => fs.existsSync(p));
  const browser = await chromium.launch({ headless: true, ...(exe ? { executablePath: exe } : {}) });
  const page = await browser.newPage();
  try {
    await page.goto(SITE + '/HigherLogic/Security/OAUTH/SignIn.aspx?ReturnUrl=' + encodeURIComponent(SITE + '/communities/allcommunities'), { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('input[name="Username"], input[type="password"]', { timeout: 60000 });
    await page.fill('input[name="Username"], input[name="username"], input[type="email"]', U);
    await page.fill('input[name="Password"], input[type="password"]', P);
    await page.click('button[name="button"][value="login"], button[type="submit"], input[type="submit"]');
    await page.waitForURL(u => !/identity\.mba\.org/i.test(String(u)), { timeout: 60000 });
    await page.goto(SITE + '/communities/allcommunities', { waitUntil: 'domcontentloaded', timeout: 60000 });
    const list = [], seen = new Set();
    for (let pg = 1; pg <= 10; pg++) {
      await page.waitForSelector('.community-list h3 a', { timeout: 30000 });
      const rows = await page.$$eval('.community-list h3 a', as => as.map(a => [a.textContent.trim(), a.getAttribute('href') || '']));
      const fresh = rows.filter(r => !seen.has(r[1])); fresh.forEach(r => { seen.add(r[1]); list.push(r); });
      if (!fresh.length) break;
      const next = page.locator('a.NumericButton', { hasText: new RegExp('^\\s*' + (pg + 1) + '\\s*$') }).first();
      if (!(await next.count())) break;
      const first = rows[0] && rows[0][1];
      await next.click();
      await page.waitForFunction(f => { const a = document.querySelector('.community-list h3 a'); return a && a.getAttribute('href') !== f; }, first, { timeout: 30000 }).catch(() => {});
    }
    return { list };
  } finally { await browser.close(); }
}

if (import.meta.url === 'file://' + process.argv[1]) {
  const groups = JSON.parse(fs.readFileSync('data/workgroups.json', 'utf8')).groups.map(g => g.name);
  const i = process.argv.indexOf('--list');
  let list, how;
  if (i > 0) { list = JSON.parse(fs.readFileSync(process.argv[i + 1], 'utf8')); how = 'a saved copy'; }
  else {
    const r = await readSite();
    if (r.waiting) { console.log('The HL_SYSTEMS_USERNAME and HL_SYSTEMS_PASSWORD secrets aren\'t shared with this repository, so the MISMO Connect links stay as they are.'); if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, 'MISMO Connect links: waiting for the systems sign-in to be shared with GitMISMO/mymismo.\n'); process.exit(0); }
    list = r.list; how = 'signed in as the systems account, ' + new Date().toISOString().slice(0, 10);
  }
  const found = match(groups, list);
  const n = Object.keys(found).length;
  console.log('Matched ' + n + ' of ' + groups.length + ' workgroups to their communities (' + list.length + ' communities read).');
  if (n < Math.min(20, groups.length - 3)) { console.error('Too few workgroups matched; nothing written.'); process.exit(1); }
  if (i > 0 && process.argv.includes('--check')) {
    const prev = JSON.parse(fs.readFileSync(OUT, 'utf8')).groups; const bad = Object.keys(prev).filter(g => found[g] && found[g] !== prev[g]);
    const miss = Object.keys(prev).filter(g => !found[g]);
    console.log('differs: ' + JSON.stringify(bad) + ' missing: ' + JSON.stringify(miss)); process.exit(0);
  }
  save(groups, found, how);
}
