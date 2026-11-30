// Touchpoint pictures (CN-106): checks the phone's side of POST /mymismo/scan/touchpic.
// Run: node tests/test-touchpic.mjs  (no browser needed: the functions are taken from index.html and run with stand-ins)
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
function fn(name) {
  const i = html.indexOf('function ' + name + '('); assert.ok(i >= 0, 'missing ' + name);
  let d = 0, j = html.indexOf('{', i);
  for (let k = j; k < html.length; k++) { if (html[k] === '{') d++; else if (html[k] === '}' && --d === 0) return html.slice(i, k + 1); }
}
const names = ['tpShrink', 'tpId', 'tpLive', 'tpTodo', 'tpSync', 'tpSend', 'scanKind', 'relayFetch', 'relayPaused', 'relayAfter', 'ghlIsLimit', 'ghlResetAt', 'ghlHit', 'ghlResume', 'ghlLine', 'ghlAnswer'];
let pass = 0; const ok = (c, m) => { assert.ok(c, m); pass++; };

function world({ role = 'staff', status = () => 200 } = {}) {
  const store = {}, calls = [], big = {};
  const ctx = {
    TP_MAX: 700000, TPS: { off: 0 }, RELAY: 'https://relay', S: { sid: 'winter-2027' },
    load: (k, d) => (k in store ? JSON.parse(store[k]) : d), save: (k, v) => { store[k] = JSON.stringify(v); },
    scanRole: () => role, scanTok: () => 'tok', scanEvents: () => [{ id: 'ev-mba-annual' }],
    myScans: ev => ctx.load('scans:' + ev, []), saveScans: (l, ev) => ctx.save('scans:' + ev, l),
    tpGet: (id, cb) => cb(big[id] || ''),
    fetch: async (url, o) => { const b = JSON.parse(o.body); calls.push({ url, b, auth: o.headers.Authorization }); const st = status(b), r = { status: st, ok: st >= 200 && st < 300, text: async () => '{}', clone: () => r }; return r; },
    GHL: { until: 0, t: 0, wait: [], held: 0 }, setTimeout: () => 0, clearTimeout: () => {},
    Promise, Date, Number, JSON, String, Math, document: null,
  };
  vm.createContext(ctx); vm.runInContext(names.map(fn).join('\n'), ctx);
  return { ctx, store, calls, big };
}
const pic = 'data:image/jpeg;base64,' + 'A'.repeat(2000);

// 1. a synced staff touchpoint sends its picture (the bigger copy when the phone has it), once
{
  const w = world(); w.big['n-' + (1000).toString(36)] = 'data:image/jpeg;base64,' + 'B'.repeat(5000);
  w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic, picV: 5 }, { at: 2000, kind: 'Someone I Met', synced: true, pic, picV: 5 }, { at: 3000, kind: 'Touchpoint', synced: false, pic, picV: 5 }], 'winter-2027');
  await w.ctx.tpSync();
  ok(w.calls.length === 1, 'only the synced touchpoint is sent (not Who I Met, not an unsynced one)');
  ok(w.calls[0].url === 'https://relay/mymismo/scan/touchpic' && w.calls[0].auth === 'Bearer tok', 'route and staff sign-in');
  ok(w.calls[0].b.summit === 'winter-2027' && w.calls[0].b.id === 'n-rs' && w.calls[0].b.data.includes('BBBB'), 'summit, same n-<at> id, bigger copy');
  ok(w.ctx.myScans('winter-2027')[0].picSent === 5, 'marked sent with its version');
  ok(w.ctx.tpLive() === true, 'route answered: the line under the picture can show');
  await w.ctx.tpSync(); ok(w.calls.length === 1, 'never sent twice');
  const l = w.ctx.myScans('winter-2027'); l[0].picV = 9; w.ctx.saveScans(l, 'winter-2027');
  await w.ctx.tpSync(); ok(w.calls.length === 2, 'a retaken picture is sent again');
}
// 2. no bigger copy (taken before CN-106): the square on the phone goes
{
  const w = world(); w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic }], 'winter-2027');
  await w.ctx.tpSync(); ok(w.calls[0].b.data === pic, 'falls back to the square picture'); ok(w.ctx.myScans('winter-2027')[0].picSent === 1, 'version 1 when none');
}
// 3. 409 NOT_YET: kept, tried on the next sync
{
  let n = 0; const w = world({ status: () => (n++ ? 200 : 409) });
  w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic, picV: 2 }], 'winter-2027');
  await w.ctx.tpSync(); ok(!w.ctx.myScans('winter-2027')[0].picSent, '409: not marked sent');
  await w.ctx.tpSync(); ok(w.ctx.myScans('winter-2027')[0].picSent === 2, 'sent on the next sync');
}
// 3b. a picture the relay can't use (400) isn't retried every sync
{
  const w = world({ status: () => 400 }); w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic, picV: 3 }], 'winter-2027');
  await w.ctx.tpSync(); await w.ctx.tpSync(); ok(w.calls.length === 1, '400: not retried');
}
// 4. 404 before request 12 is live: stays on the phone, waits ten minutes, shows nothing
{
  const w = world({ status: () => 404 });
  w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic }, { at: 1001, kind: 'Touchpoint', synced: true, pic }], 'winter-2027');
  await w.ctx.tpSync();
  ok(w.calls.length === 1, '404 stops this round');
  ok(!w.ctx.myScans('winter-2027')[0].picSent, 'still on the phone, not marked sent');
  ok(w.ctx.tpLive() === false, 'nothing about it shows');
  await w.ctx.tpSync(); ok(w.calls.length === 1, 'waits before trying again');
  w.ctx.TPS.off = Date.now() - 601000; await w.ctx.tpSync(); ok(w.calls.length === 2, 'tries again later');
}
// 5. Remove the Picture sends remove: true once
{
  const w = world(); w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, picGone: true }], 'ev-mba-annual');
  await w.ctx.tpSync();
  ok(w.calls.length === 1 && w.calls[0].b.remove === true && !('data' in w.calls[0].b) && w.calls[0].b.summit === 'ev-mba-annual', 'remove: true, under its own event');
  ok(!w.ctx.myScans('ev-mba-annual')[0].picGone, 'not sent twice');
  await w.ctx.tpSync(); ok(w.calls.length === 1, 'done');
}
// 6. facilitators and attendees never send pictures
for (const role of ['facilitator', 'attendee']) {
  const w = world({ role }); w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic }], 'winter-2027');
  await w.ctx.tpSync(); ok(w.calls.length === 0, role + ': nothing leaves the phone');
}
// 7. shrinking: at most 1200 px on the long side, quality 0.8 first, lower until it fits under 700 KB
{
  const made = [];
  const mk = (sizeAt) => ({ createElement: () => { const c = { width: 0, height: 0, getContext: () => ({ drawImage() {} }), toDataURL: (t, q) => { made.push({ w: c.width, h: c.height, q: Math.round(q * 10) / 10 }); return 'data:image/jpeg;base64,' + 'A'.repeat(sizeAt(c, q)); } }; return c; } });
  const w = world();
  w.ctx.document = mk(() => 400000); let s = w.ctx.tpShrink({ naturalWidth: 4032, naturalHeight: 3024 });
  ok(made[0].w === 1200 && made[0].h === 900 && made[0].q === 0.8 && s.length <= 700000, '4032x3024 becomes 1200x900 at 0.8');
  made.length = 0; w.ctx.document = mk((c, q) => (q > 0.65 ? 900000 : 600000)); s = w.ctx.tpShrink({ naturalWidth: 3024, naturalHeight: 4032 });
  ok(made[0].h === 1200 && made.at(-1).q === 0.6 && s.length <= 700000, 'lower quality when it is too big');
  made.length = 0; w.ctx.document = mk((c) => (c.width > 1000 ? 900000 : 300000)); s = w.ctx.tpShrink({ naturalWidth: 4000, naturalHeight: 3000 });
  ok(made.at(-1).w === 900 && s.length <= 700000, 'smaller still if quality alone is not enough');
  made.length = 0; w.ctx.document = mk(() => 400000); w.ctx.tpShrink({ naturalWidth: 800, naturalHeight: 600 });
  ok(made[0].w === 800, 'never enlarged');
}
// 8. the card line and the wording
ok(html.includes("'>Goes to Member 360 with your note.</p>'"), 'the line under the picture');
ok(/sc\.pic && scanRole\(\) === 'staff' && tpLive\(\)/.test(html), 'staff only, and only once the route answers');
console.log('touchpoint pictures: ' + pass + ' checks passed');
