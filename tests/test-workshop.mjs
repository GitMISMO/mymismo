// CN-439: the Workshop running order (summits.<id>.wk) is read like gs: node tests/test-workshop.mjs [path/to/agenda.json]
import fs from 'node:fs'; import vm from 'node:vm';
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.error('FAIL: ' + m); } };
const html = fs.readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const fn = n => { const i = html.indexOf('function ' + n + '('); if (i < 0) throw new Error('missing ' + n); let d = 0, j = html.indexOf('{', i); for (let k = j; ; k++) { if (html[k] === '{') d++; else if (html[k] === '}' && --d === 0) return html.slice(i, k + 1); } };
const feed = process.argv[2] ? JSON.parse(fs.readFileSync(process.argv[2], 'utf8')) : null;
const wk = feed ? feed.summits.nola.wk : { room: 'La Salle A', day: 'Monday', sessions: [
  { start: '1:30 PM', end: '1:40 PM', title: 'Welcome', people: [{ name: 'A B' }] }, { start: '1:40 PM', end: '2:00 PM', title: 'FRAME', people: [{ name: 'C D' }] }, { start: '2:00 PM', end: '3:00 PM', title: 'GSE', people: [{ name: 'E F' }] }] };
const code = ['wkSession', 'wkSegs', 'allSessions', 'sessionById', 'gsSegs', 'gsSession', 'isBlock', 'cmpSlot'].map(fn).join('\n');
const mins = t => { const m = /(\d+):(\d+)\s*(AM|PM)/i.exec(t); return (+m[1] % 12 + (/pm/i.test(m[3]) ? 12 : 0)) * 60 + +m[2]; };
const S = { sessions: [{ id: 'workshop@mon', type: 'Workshop', day: 'Monday', date: '2027-01-11', room: 'La Salle A', title: 'Workshop', a: 810, b: 1020 }], gs: null };
S.wk = { ...wk, items: wk.sessions.map((g, i) => ({ i, a: mins(g.start), b: mins(g.end), kind: g.kind || '', title: g.title, desc: '', sponsor: '', sponsors: [], brk: !!g.brk, people: g.people || [], menu: '' })) };
const ctx = vm.createContext({ S }); vm.runInContext(code, ctx);
const segs = vm.runInContext('wkSegs()', ctx);
ok(segs.length === 3, 'all three Workshop sessions become rows (' + segs.length + ')');
ok(segs.every(x => x.type === 'Workshop' && x.parent === 'workshop@mon' && x.room === 'La Salle A' && x.seg.people.length), 'each row has the room, parent and its speakers');
ok(vm.runInContext('sessionById("wkx:1")', ctx).title === wk.sessions[1].title, 'a Workshop row opens by its id');
ok(vm.runInContext('allSessions()', ctx).length === 4, 'the Workshop itself stays beside its sessions');
ok(/S\.wk = s\.wk/.test(html) && /parts\.push\(\{ role: p\.role \|\| '', gs: g, day: S\.wk\.day, wk: true \}\)/.test(html), 'index.html reads wk and adds its speakers');
{ const l = vm.runInContext('allSessions().filter(function(x){return x.a===810}).sort(cmpSlot)', ctx); ok(l.length === 2 && l[0].id === 'workshop@mon' && l[1].id === 'wkx:0', 'CN-440: at 1:30 PM the Workshop tile is first, Welcome right below'); }
{ // CN-441: the block header names the tile, its time range and sponsors
  const m = /\[\['General Session', S.gs\][\s\S]*?\n  \}\);\n/.exec(html); ok(!!m, 'CN-441 header block exists');
  const S2 = { sessions: [{ id: 'workshop@mon', type: 'Workshop', title: 'Workshop', a: 810, b: 1020, sponsors: [], sponsor: '' }], gs: null, wk: { header: { title: 'AI Governance in Practice Workshop', start: '1:30 PM', end: '5:00 PM', sponsors: ['Dark Matter Technologies', 'Guidehouse'] } } };
  const c2 = vm.createContext({ S: S2, mins, spList: x => x.sponsors || [] }); vm.runInContext(m[0], c2);
  const w = S2.sessions[0]; ok(w.title === 'AI Governance in Practice Workshop' && w.a === 810 && w.b === 1020 && w.sponsors.join('|') === 'Dark Matter Technologies|Guidehouse', 'header sets title, times and both sponsors');
}
{ // CN-442: the fields sit straight on the block
  const m = /\[\['General Session', S.gs\][\s\S]*?\n  \}\);\n/.exec(html);
  const S3 = { sessions: [{ id: 'workshop@mon', type: 'Workshop', title: 'Workshop', a: 0, b: 0, sponsors: [], sponsor: '' }], gs: null, wk: { title: 'AI Governance in Practice Workshop: Lessons from Lenders and Regulators', start: '1:30 PM', end: '5:00 PM', sponsors: ['Dark Matter Technologies', 'Guidehouse'] } };
  const c3 = vm.createContext({ S: S3, mins, spList: x => x.sponsors || [] }); vm.runInContext(m[0], c3);
  const w = S3.sessions[0]; ok(w.title.startsWith('AI Governance') && w.a === 810 && w.b === 1020 && w.sponsors.length === 2, 'direct block fields set title, times, sponsors');
}
console.log(`${pass} checks passed`); process.exit(fail ? 1 : 0);
