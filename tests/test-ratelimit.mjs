// GitHub's hourly limit (CN-014, CN-117): checks relayFetch, the one door every relay call goes through, and the timed
// re-reads. Run: node tests/test-ratelimit.mjs  (no browser needed: the functions are taken from index.html and run with
// stand-ins, on a clock the test moves by hand)
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
function fn(name) {
  const i = html.indexOf('function ' + name + '('); assert.ok(i >= 0, 'missing ' + name);
  let d = 0, j = html.indexOf('{', i);
  for (let k = j; k < html.length; k++) { if (html[k] === '{') d++; else if (html[k] === '}' && --d === 0) return html.slice(i, k + 1); }
}
const names = ['relayFetch', 'relayPaused', 'relayAfter', 'relayEvery', 'ghlIsLimit', 'ghlResetAt', 'ghlHit', 'ghlResume', 'ghlLine', 'ghlAnswer',
  'tpTodo', 'tpSync', 'tpSend', 'tpId', 'tpLive', 'scanKind'];
let pass = 0; const ok = (c, m) => { assert.ok(c, m); pass++; };
const tick = () => new Promise(r => setImmediate(r));
const settle = async () => { for (let i = 0; i < 8; i++) await tick(); };

function world(answer) {
  let now = 1_800_000_000_000; const timers = [], calls = [], store = {}, body = { kids: [] };
  const FakeDate = class extends Date { static now() { return now; } };
  const doc = {
    hidden: false, body: { appendChild: el => body.kids.push(el) },
    getElementById: id => body.kids.find(k => k.id === id) || null,
    createElement: () => { const el = { id: '', className: '', textContent: '', attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, remove() { body.kids.splice(body.kids.indexOf(el), 1); } }; return el; },
  };
  const mk = (status, text = '{}', headers = {}) => { const r = { status, ok: status >= 200 && status < 300, headers: { get: k => headers[k] ?? null }, text: async () => text, json: async () => JSON.parse(text), clone: () => r }; return r; };
  class FakeResponse { constructor(t, o) { Object.assign(this, mk(o.status, t)); } }
  const ctx = {
    GHL: { until: 0, t: 0, wait: [], held: 0, input: now },
    Date: FakeDate, Promise, JSON, Number, String, Math, isNaN, Response: FakeResponse, document: doc,
    setTimeout: (f, ms) => { timers.push({ at: now + ms, f }); return timers.length; }, clearTimeout: () => {},
    fetch: async (url, o) => { calls.push({ url, o }); const a = answer(url, o, calls.length); return mk(...a); },
    RELAY: 'https://relay', S: { sid: 'winter-2027' }, TPS: { off: 0 },
    load: (k, d) => (k in store ? JSON.parse(store[k]) : d), save: (k, v) => { store[k] = JSON.stringify(v); },
    scanRole: () => 'staff', scanTok: () => 'tok', scanEvents: () => [],
    myScans: ev => ctx.load('scans:' + ev, []), saveScans: (l, ev) => ctx.save('scans:' + ev, l), tpGet: (id, cb) => cb(''),
  };
  vm.createContext(ctx); vm.runInContext(names.map(fn).join('\n'), ctx);
  const advance = async ms => { now += ms; for (const t of timers.splice(0).sort((a, b) => a.at - b.at)) { if (t.at <= now) t.f(); else timers.push(t); } await settle(); };
  return { ctx, calls, body, advance, now: () => now };
}

// 1. an ordinary read goes straight through
{
  const w = world(() => [200, '{"a":1}']);
  const r = await w.ctx.relayFetch('https://relay/mymismo/att/messages', { method: 'GET' });
  ok(r.status === 200 && w.calls.length === 1, 'a read goes out once');
  ok(!w.ctx.relayPaused(), 'no pause');
}
// 2. a 429 pauses every read for 5 minutes; reads in the pause don't go out; they go again after
{
  const w = world(() => [429, '{"error":"RATE_LIMITED"}']);
  await w.ctx.relayFetch('https://relay/a'); ok(w.ctx.relayPaused(), '429 pauses');
  const r = await w.ctx.relayFetch('https://relay/b'); ok(r.status === 429 && w.calls.length === 1, 'a read in the pause answers 429 without going out');
  await w.advance(299_000); ok(w.ctx.relayPaused(), 'still paused at 4:59');
  await w.advance(2_000); ok(!w.ctx.relayPaused(), 'over after 5 minutes');
}
// 3. the other two ways a rate limit shows up: RATE_LIMITED with another status, GitHub's message through a 403
{
  const w = world(() => [503, '{"error":"RATE_LIMITED"}']); await w.ctx.relayFetch('https://relay/a'); ok(w.ctx.relayPaused(), 'error RATE_LIMITED pauses');
  const v = world(() => [403, '{"message":"API rate limit exceeded for user ID 326650000."}']); await v.ctx.relayFetch('https://relay/a'); ok(v.ctx.relayPaused(), "'rate limit exceeded' pauses");
  const x = world(() => [500, '{"message":"Something else"}']); await x.ctx.relayFetch('https://relay/a'); ok(!x.ctx.relayPaused(), 'another error does not pause');
  const y = world(() => [404, 'Not Found']); await y.ctx.relayFetch('https://relay/a'); ok(!y.ctx.relayPaused(), 'a 404 does not pause');
}
// 4. the reset time it gives is kept when it's later than 5 minutes (seconds, ms, ISO, Retry-After); never shorter than 5
{
  const w = world(() => [429, JSON.stringify({ error: 'RATE_LIMITED', resetAt: Math.floor((1_800_000_000_000 + 1_200_000) / 1000) })]);
  await w.ctx.relayFetch('https://relay/a'); await w.advance(600_000); ok(w.ctx.relayPaused(), 'reset in 20 minutes (epoch seconds): still paused at 10');
  await w.advance(601_000); ok(!w.ctx.relayPaused(), 'over at the reset time');
  const v = world(() => [429, JSON.stringify({ error: 'RATE_LIMITED', reset: new Date(1_800_000_000_000 + 900_000).toISOString() })]);
  await v.ctx.relayFetch('https://relay/a'); await v.advance(800_000); ok(v.ctx.relayPaused(), 'ISO reset time kept');
  const x = world(() => [429, '{}', { 'Retry-After': '600' }]); await x.ctx.relayFetch('https://relay/a'); await x.advance(500_000); ok(x.ctx.relayPaused(), 'Retry-After kept');
  const y = world(() => [429, JSON.stringify({ retryAfter: 30 })]); await y.ctx.relayFetch('https://relay/a'); await y.advance(60_000); ok(y.ctx.relayPaused(), 'a reset sooner than 5 minutes still waits 5');
}
// 5. a forced 429 on a save: kept, the quiet line shows, sent once the pause is over, and the caller gets the real answer
{
  const w = world((url, o, n) => (n === 1 ? [429, '{"error":"RATE_LIMITED","message":"rate limit exceeded"}'] : [200, '{"ok":true}']));
  let got = null; w.ctx.relayFetch('https://relay/mymismo/att/profile', { method: 'POST', body: '{"title":"VP"}' }).then(r => { got = r; });
  await settle();
  ok(got === null, 'the save is not answered (nothing taken back)');
  const line = w.body.kids.find(k => k.id === 'ghl-line'); ok(line && /save shortly/.test(line.textContent), 'quiet line: will save shortly');
  ok(w.ctx.GHL.held === 1, 'one save held');
  await w.advance(200_000); ok(w.calls.length === 1 && got === null, 'nothing sent during the pause');
  await w.advance(102_000);
  ok(w.calls.length === 2 && w.calls[1].o.body === '{"title":"VP"}', 'sent after the pause with the same change');
  ok(got && got.status === 200, 'the caller gets the real answer');
  ok(!w.body.kids.find(k => k.id === 'ghl-line') && w.ctx.GHL.held === 0, 'the line goes once it saves');
}
// 6. a save made during the pause waits for it instead of going out
{
  const w = world((url, o, n) => (n === 1 ? [429, '{}'] : [200, '{}']));
  await w.ctx.relayFetch('https://relay/a');
  let got = null; w.ctx.relayFetch('https://relay/mymismo/att/send', { method: 'POST', body: '{"text":"hi"}' }).then(r => { got = r; }); await settle();
  ok(w.calls.length === 1 && got === null && w.body.kids.length === 1, 'held with the line, nothing sent');
  await w.advance(301_000); ok(w.calls.length === 2 && got.status === 200, 'sent after the pause');
}
// 7. a lookup sent as POST is a read: it doesn't wait, it answers 429 in the pause
{
  const w = world((url, o, n) => (n === 1 ? [429, '{}'] : [200, '{}']));
  await w.ctx.relayFetch('https://relay/a');
  const r = await w.ctx.relayFetch('https://relay/mymismo/scan/lookup', { read: true, method: 'POST', body: '{}' });
  ok(r.status === 429 && w.calls.length === 1, 'lookup answers at once without going out');
  ok(!('read' in (w.calls[0].o || {})), 'the read flag is not passed to fetch');
}
// 8. a touchpoint picture that hits the limit stays unsent, then goes after the pause (marked sent once)
{
  const w = world((url, o, n) => (n === 1 ? [429, '{"error":"RATE_LIMITED"}'] : [200, '{}']));
  w.ctx.saveScans([{ at: 1000, kind: 'Touchpoint', synced: true, pic: 'data:image/jpeg;base64,AAAA', picV: 2 }], 'winter-2027');
  let done = false; w.ctx.tpSync().then(() => { done = true; }); await settle();
  ok(!w.ctx.myScans('winter-2027')[0].picSent && !done, 'picture kept, not marked sent');
  await w.advance(301_000);
  ok(done && w.calls.length === 2 && w.ctx.myScans('winter-2027')[0].picSent === 2, 'sent after the pause and marked sent');
}
// 9. timings: 2 minutes, 3 when no one has touched the app for 5 minutes
{
  const w = world(() => [200, '{}']);
  ok(w.ctx.relayEvery() === 120000, 'busy: every 2 minutes');
  await w.advance(301_000); ok(w.ctx.relayEvery() === 180000, 'idle: every 3 minutes');
}
// 10. the page itself: every relay call goes through relayFetch, and the old fast timers are gone
{
  ok(!/[^y]fetch\(RELAY/.test(html.replace(/relayFetch\(RELAY/g, '')), 'no relay call skips relayFetch');
  ok(!/setTimeout\(pollMessages, document\.hidden \? 180000 : 45000\)/.test(html), 'messages no longer every 45 seconds');
  ok(/if \(!A\.token \|\| document\.hidden\) return;/.test(html), 'messages: nothing read in a hidden tab');
  ok(!/pull\(\); \}, 10000\)/.test(html) && !/if \(remote\) pull\(paint\); \}, 30000\)/.test(html), 'Attendance Now and photo review no longer every 10 and 30 seconds');
  ok((html.match(/relayEvery\(\)/g) || []).length >= 4, 'messages, Attendance Now and photo review use relayEvery');
  ok(/if \(relayPaused\(\)\) return;/.test(html) && /lookupDue\(/.test(html), 'scan sync waits out the pause and looks names up at most every 15 minutes');
}
console.log('rate limit: ' + pass + ' checks passed');
