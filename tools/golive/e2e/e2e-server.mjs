/* Copy of the end-to-end test kept for the record: everyone in it is made up. Runs beside the relay code (index.mjs). */
/* End-to-end test server: the relay's real code (MBA Relay Requests 14 to 16: requests 13 to 26) on http://localhost:8790,
 * with stand-ins only for what lives outside it: GitHub, the S3 bucket, the Power Automate mail flow and the phones' push
 * services. The real MyMISMO app (test copy on :8765) talks to it. Made-up people only, except the staff names.
 * Run: node e2e-server.mjs   (GET /__mail, /__push, /__s3, /__gh to see what was sent and saved; POST /__tick to run
 * the scheduled jobs). */
import http from 'node:http';
import { pbkdf2Sync, createECDH } from 'node:crypto';
import { readFileSync } from 'node:fs';
const ORIGIN = 'http://localhost:8765';
Object.assign(process.env, { GITHUB_TOKEN: 'ghp_test', AUTH_SECRET: 'mymismo-e2e-secret', PROJECTS_REPO: 'Org/Config', DIRECTORY_REPO: 'Org/Accounts', MAIL_FLOW_URL: 'https://flow.example/mail', MYMISMO_BUCKET: 'test' });
{ const vk = createECDH('prime256v1'); vk.generateKeys(); const u = b => Buffer.from(b).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); process.env.MYMISMO_VAPID_PUBLIC = u(vk.getPublicKey()); process.env.MYMISMO_VAPID_PRIVATE = u(vk.getPrivateKey()); }
let N = 100; const sha = () => (N++).toString(16).padEnd(40, 'c'); const repo = {};
const put = (key, data, message = 'seed') => { (repo[key] = repo[key] || []).push({ sha: sha(), data, message }); };
const pb = pw => { const s = 'cc'.repeat(16); return `pbkdf2$1000$${s}$${pbkdf2Sync(pw, Buffer.from(s, 'hex'), 1000, 32, 'sha256').toString('hex')}`; };
const ALL = { mymismo: 'admin', 'summit-hq': 'admin', 'meeting-trackers': 'admin', 'marketing-hq': 'admin' };
put('Org/Accounts:access.json', { people: {
  'jo.staff@mismo.org': { name: 'Jo Staff', hash: pb('x'), platformAdmin: true, access: ALL },
  'rae.reviewer@mismo.org': { name: 'Rae Reviewer', hash: pb('x'), platformAdmin: true, access: ALL },
  'tessa@facilitator.example': { name: 'Tessa Facilitator', hash: pb('x'), access: { mymismo: 'staff', 'meeting-trackers': 'staff', 'summit-hq': 'view' } },
  'casey@contractor.example': { name: 'Casey Contractor', hash: pb('x'), access: { 'summit-hq': 'view' } } } });
put('Org/SummitData:data/feed-mymismo-attendees.json', { updated: new Date().toISOString(), summits: {
  nola: { name: '2027 Winter Summit', first: '2027-01-11', last: '2027-01-14', people: [
    { e: 'jo.staff@mba.org', first: 'Jo', last: 'Staff', company: 'MISMO', title: 'Director of Programs & Operations', reg: ['3001'] },
    { e: 'pat@lender.example', first: 'Pat', last: 'Lee', company: 'Lender Co', title: 'CTO', reg: ['3002'] },
    { e: 'sam@bank.example', first: 'Sam', last: 'Roe', company: 'Bank Inc', title: 'VP Data', reg: ['3003'] },
    { e: 'casey@contractor.example', first: 'Casey', last: 'Contractor', company: 'Contract Co', title: 'Consultant', reg: ['3004'] },
    { e: 'tessa@facilitator.example', first: 'Tessa', last: 'Facilitator', company: 'Fac Co', title: 'Chair', reg: ['3005'] }] } } });
const bank = JSON.parse(readFileSync('/home/claude/mymismo/data/trivia-draft.json', 'utf8'));
put('Org/MyMismoData:trivia/questions.json', { questions: bank.questions, finals: bank.finals });
put('Org/Config:projects.json', {
  mymismo: { repo: 'Org/MyMismoData', origin: ORIGIN, writable: [], attendees: true, attendeeFeed: { repo: 'Org/SummitData', path: 'data/feed-mymismo-attendees.json' },
    trivia: true, survey: true, scan: true, photos: true, push: true, wgRemind: true, alertSenders: ['jo.staff@mismo.org'],
    mediaReviewers: ['rae.reviewer@mismo.org', 'jo.staff@mismo.org'], mediaInbox: { repo: 'Org/MediaData', branch: 'main', dir: 'incoming/summit-photos' } },
  'summit-hq': { repo: 'Org/SummitData', origin: ORIGIN, writable: ['data/'] } });
const mails = [], pushes = [];
const R = (status, j, h = {}) => ({ status, ok: status < 300, headers: { get: k => h[k.toLowerCase()] ?? null }, json: async () => j, text: async () => JSON.stringify(j), arrayBuffer: async () => new ArrayBuffer(0) });
globalThis.fetch = async (url, opts = {}) => {
  const method = (opts.method || 'GET').toUpperCase(); url = String(url);
  if (url === 'https://flow.example/mail') { mails.push(JSON.parse(opts.body)); return R(202, {}); }
  if (/^https:\/\/fcm\.googleapis\.com\//.test(url)) { pushes.push({ url, at: Date.now() }); return R(201, {}); }
  const m = url.match(/^https:\/\/api\.github\.com\/repos\/([^/]+\/[^/]+)\/contents\/([^?]+)/);
  if (!m) return R(404, {});
  const key = m[1] + ':' + decodeURIComponent(m[2]), h = repo[key];
  if (method === 'GET') { const v = h && h[h.length - 1];
    if (!v) { const pre = key + '/', names = Object.keys(repo).filter(k => k.startsWith(pre) && !k.slice(pre.length).includes('/')).map(k => ({ name: k.slice(pre.length), type: 'file', sha: repo[k].at(-1).sha })); return names.length ? R(200, names) : R(404, {}); }
    return R(200, { sha: v.sha, content: Buffer.from(typeof v.data === 'string' ? v.data : JSON.stringify(v.data)).toString('base64') }, { etag: '"' + v.sha + '"' }); }
  if (method === 'PUT') { const body = JSON.parse(opts.body), cur = h && h[h.length - 1];
    if ((cur ? cur.sha : undefined) !== (body.sha || undefined)) return R(409, {});
    const txt = Buffer.from(body.content, 'base64').toString(); let data; try { data = JSON.parse(txt); } catch { data = '[binary ' + txt.length + ' bytes]'; }
    put(key, data, body.message); return R(200, { content: { sha: repo[key].at(-1).sha } }); }
  return R(405, {});
};
const S3 = new Map(); let tag = 1;
const store = {
  async get(k) { const v = S3.get(k); return v ? { status: 200, body: v.body, etag: v.etag } : { status: 404 }; },
  async put(k, body, etag) { const v = S3.get(k); if (etag ? !v || v.etag !== etag : !!v) return { status: 409 }; const e = '"e' + (tag++) + '"'; S3.set(k, { body, etag: e }); return { status: 200, etag: e }; },
  async list(prefix, deep) { return [...S3.keys()].filter(k => k.startsWith(prefix) && (deep || !k.slice(prefix.length).includes('/'))).map(k => ({ name: k.slice(prefix.length), sha: S3.get(k).etag })); }
};
let OFFSET = 0; const realNow = Date.now.bind(Date); Date.now = () => realNow() + OFFSET;
const mod = await import('./index.mjs');
mod.__setHotStore(store, 'Org/MyMismoData');
const reset = () => { for (const f of ['__resetProjectsCache', '__resetGithubCache', '__resetAccessCache', '__resetMyMismoLimits']) if (typeof mod[f] === 'function') mod[f](); };
http.createServer(async (req, res) => {
  const chunks = []; for await (const c of req) chunks.push(c); const body = Buffer.concat(chunks).toString();
  const u = new URL(req.url, 'http://x');
  const cors = { 'Access-Control-Allow-Origin': ORIGIN, 'Access-Control-Allow-Headers': 'content-type, authorization', 'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS' };
  if (u.pathname.startsWith('/__')) {
    const out = u.pathname === '/__mail' ? mails : u.pathname === '/__push' ? pushes : u.pathname === '/__s3' ? Object.fromEntries([...S3].map(([k, v]) => [k, JSON.parse(v.body)])) :
      u.pathname === '/__gh' ? Object.fromEntries(Object.entries(repo).map(([k, v]) => [k, v.at(-1).data])) : null;
    if (u.pathname === '/__clock') { OFFSET = u.searchParams.get('to') ? Date.parse(u.searchParams.get('to')) - realNow() : 0; res.writeHead(200, cors); return res.end('{}'); }
    if (u.pathname === '/__tick') { const a = await mod.handler({ mymismoMirror: true }, { getRemainingTimeInMillis: () => 60000 }).catch(e => ({ err: String(e) })); const b = await mod.handler({ mymismoWgRemind: true }, { getRemainingTimeInMillis: () => 60000 }).catch(e => ({ err: String(e) })); res.writeHead(200, { 'content-type': 'application/json', ...cors }); return res.end(JSON.stringify({ mirror: a, wg: b })); }
    res.writeHead(200, { 'content-type': 'application/json', ...cors }); return res.end(JSON.stringify(out));
  }
  reset();
  const headers = {}; for (const [k, v] of Object.entries(req.headers)) headers[k.toLowerCase()] = v;
  const r = await mod.handler({ rawPath: u.pathname, rawQueryString: u.search.slice(1), queryStringParameters: u.search ? Object.fromEntries(u.searchParams) : undefined,
    requestContext: { http: { method: req.method, sourceIp: '198.51.100.' + (1 + (N % 200)) } }, headers, body: body || undefined }).catch(e => ({ statusCode: 500, body: JSON.stringify({ error: String(e && e.stack || e) }) }));
  res.writeHead(r.statusCode || 200, { ...(r.headers || {}), ...cors, 'content-type': (r.headers && r.headers['Content-Type']) || 'application/json' });
  res.end(r.body || '');
}).listen(8790, () => console.log('e2e relay on :8790'));
