import json, re, time, hmac, hashlib, base64, urllib.request
from playwright.sync_api import sync_playwright
RELAY = 'http://localhost:8790'
APP = 'http://localhost:8765/mymismo/'
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def staff_tok(email, name='X'):
    now = int(time.time()); h = b64u(json.dumps({'alg':'HS256','typ':'JWT'}).encode()); b = b64u(json.dumps({'sub':email,'name':name,'iat':now,'exp':now+90*86400}).encode())
    return h + '.' + b + '.' + b64u(hmac.new(b'mymismo-e2e-secret', (h + '.' + b).encode(), hashlib.sha256).digest())
def peek(what):
    return json.loads(urllib.request.urlopen(RELAY + '/__' + what).read())
def set_clock(iso):
    return urllib.request.urlopen(urllib.request.Request(RELAY + '/__clock?to=' + iso, method='POST')).read()
def tick():
    return json.loads(urllib.request.urlopen(urllib.request.Request(RELAY + '/__tick', method='POST')).read())
CALLS = []
def route(r):
    u = r.request.url
    if 'lambda-url' in u:
        path = u.split('.aws', 1)[1]
        CALLS.append(r.request.method + ' ' + path.split('?')[0])
        try:
            resp = r.fetch(url=RELAY + path)
            return r.fulfill(response=resp)
        except Exception as e:
            return r.fulfill(status=502, body=str(e))
    if 'open-meteo' in u: return r.fulfill(status=200, content_type='application/json', body='{"daily":{}}')
    if re.search(r'^https?://(?!localhost)', u): return r.abort()
    return r.continue_()
PUSH_STUB = r'''(() => {
  const key = new Uint8Array(65); key[0] = 4; for (let i = 1; i < 65; i++) key[i] = i;
  const auth = new Uint8Array(16).map((_, i) => i + 1);
  const b64u = a => btoa(String.fromCharCode(...a)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  let sub = null;
  const mk = async () => { const kp = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']); const raw = new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey));
    return { endpoint: 'https://fcm.googleapis.com/fcm/send/e2e-' + Math.random().toString(36).slice(2), toJSON() { return { endpoint: this.endpoint, keys: { p256dh: b64u(raw), auth: b64u(auth) } }; }, unsubscribe() { sub = null; return Promise.resolve(true); } }; };
  const pm = { async subscribe() { sub = sub || await mk(); return sub; }, getSubscription() { return Promise.resolve(sub); } };
  if (!window.PushManager) window.PushManager = function () {};
  try { Object.defineProperty(navigator.serviceWorker, 'ready', { get: () => Promise.resolve({ pushManager: pm, showNotification() {} }) }); } catch (e) {}
  try { Object.defineProperty(Notification, 'permission', { get: () => 'granted' }); Notification.requestPermission = () => Promise.resolve('granted'); } catch (e) {}
})();'''
RES = []
def ok(name, cond, info=''):
    RES.append(('PASS ' if cond else 'FAIL ') + name + ('' if cond else '  :: ' + str(info)[:500]))
    print(RES[-1], flush=True)
def new_page(b, setup_js, now='2027-01-12T10:20'):
    ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
    ctx.add_init_script(PUSH_STUB)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.route('**/*', route)
    pg.goto(APP + '?now=' + now); pg.evaluate(setup_js); pg.reload(); pg.wait_for_timeout(3500)
    return ctx, pg, errs
def js_click(pg, sel): return pg.evaluate("(s => { const e = document.querySelector(s); if (!e) return false; e.click(); return true; })", sel)
def top_sheet(pg): return pg.evaluate("(()=>{const s=[...document.querySelectorAll('#sheets .sheet')].pop();return s?s.getAttribute('aria-label'):''})()")
def sheet_text(pg): return pg.evaluate("(()=>{const s=[...document.querySelectorAll('#sheets .sheet')].pop();return s?s.innerText:''})()")
def staff_setup(email, name, access):
    return "localStorage.setItem('TEST_ACC', JSON.stringify(%s)); localStorage.setItem('TEST_TOK', %s)" % (json.dumps({'name':name,'email':email,'platformAdmin': access=='admin','access': {'mymismo':'admin','summit-hq':'admin','marketing-hq':'admin','meeting-trackers':'admin'} if access=='admin' else access}), json.dumps(staff_tok(email, name)))
PUBLIC = "localStorage.setItem('TEST_ROLE','none')"
