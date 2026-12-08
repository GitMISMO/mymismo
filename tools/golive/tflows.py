import json, re, base64
exec(open('/tmp/mem/tgolive.py').read().split("SKIP = re.compile")[0])
ROLES = {
 'public': "localStorage.setItem('TEST_ROLE','none')",
 'attendee': "localStorage.setItem('TEST_ROLE','att'); localStorage.setItem('tools:mymismo:att:nola', JSON.stringify({token:'t', me:%s, exp:'2027-06-01T00:00:00Z'}))" % json.dumps(ME),
 'staff': "localStorage.setItem('TEST_ACC', JSON.stringify({name:'Jonna Critchley',email:'jcritchley@mismo.org',platformAdmin:true,access:{mymismo:'admin','summit-hq':'admin','marketing-hq':'admin','meeting-trackers':'admin'}}))",
 'facilitator': "localStorage.setItem('TEST_ROLE','fac')",
}
CAP = []
base_route = route
def route2(r):
    u = r.request.url
    if 'lambda-url' in u and r.request.method in ('POST', 'PUT'):
        p = u.split('.aws')[1]; body = r.request.post_data or ''
        CAP.append((r.request.method, p, body[:300]))
        if p.endswith('/att/code'): return J(r, {'ok': True})
        if p.endswith('/att/verify'): return J(r, {'token': 'tok2', 'me': dict(ME, listed=False), 'expiresAt': '2027-06-01T00:00:00Z'})
        if p.endswith('/att/profile'): b = json.loads(body or '{}'); return J(r, {'me': dict(ME, **{k: v for k, v in b.items() if k in ('title','company','about')})})
        if p.endswith('/att/message'): return J(r, {'ok': True, 'thread': {'with': {'id': 'a2', 'name': 'Sam Ray'}, 'messages': []}})
        if p.endswith('/scan/lookup'): return J(r, {'people': {'3002': {'name': 'Pat Lee', 'company': 'Co'}}})
        if p.endswith('/scan/checkins'): return J(r, {'ok': True, 'saved': 1})
    return base_route(r)
res = []
def ok(n, c, info=''): res.append(('PASS ' if c else 'FAIL ') + n + ('' if c else '  :: ' + str(info)[:300]))
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(setup):
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.route('**/*', route2); pg.goto('http://localhost:8765/mymismo/?now=2027-01-12T10:20'); pg.evaluate(setup); pg.reload(); pg.wait_for_timeout(3000)
        return ctx, pg, errs
    # A: a registered attendee signs in from the My Profile tab
    CAP.clear(); ctx, pg, errs = page("localStorage.setItem('TEST_ROLE','none')")
    pg.evaluate("document.querySelector('[data-hq=people]').click()"); pg.wait_for_timeout(800)
    ok('A My Profile tab shows for someone not signed in', pg.locator('[data-myprof]').count() == 1)
    pg.evaluate("document.querySelector('[data-myprof]').click()"); pg.wait_for_timeout(800)
    pg.fill('#si-email', 'pat@co.example'); pg.wait_for_timeout(2600); pg.evaluate("document.querySelector('#si-send').click()"); pg.wait_for_timeout(1200)
    ok('A code is asked for', any(c[1].endswith('/att/code') for c in CAP), CAP)
    ok('A code form shows', pg.locator('#si-code').is_visible())
    pg.fill('#si-code', '123456'); pg.evaluate("document.querySelector('#si-verify').click()"); pg.wait_for_timeout(1500)
    saved = pg.evaluate("localStorage.getItem('tools:mymismo:att:nola')")
    ok('A signed in and kept on the phone', bool(saved) and 'tok2' in saved, saved)
    top = pg.evaluate("(()=>{const s=[...document.querySelectorAll('#sheets .sheet')].pop();return s?s.getAttribute('aria-label'):''})()")
    ok('A welcome opens My Profile', top == 'My Profile', top)
    ok('A no page errors', not errs, errs); ctx.close()
    # B: an attendee edits and saves their profile from the tab
    CAP.clear(); ctx, pg, errs = page(ROLES['attendee'])
    pg.evaluate("document.querySelector('[data-hq=people]').click()"); pg.wait_for_timeout(800); pg.evaluate("document.querySelector('[data-myprof]').click()"); pg.wait_for_timeout(800)
    pg.fill('#pf-title', 'SVP, Operations'); pg.evaluate("document.querySelector('#pf-save').click()"); pg.wait_for_timeout(1200)
    put = [c for c in CAP if c[1].endswith('/att/profile')]
    ok('B profile save sends the new title', put and 'SVP, Operations' in put[0][2], CAP)
    ok('B saved message shows', 'aved' in pg.evaluate("(document.querySelector('#pf-msg')||{}).innerText||''"), pg.evaluate("(document.querySelector('#pf-msg')||{}).innerText"))
    # C: message another attendee

    pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('[data-ptab=attendees]').click()"); pg.wait_for_timeout(1200)
    card = pg.locator('main button:has-text("Sam Ray")').first
    ok('C directory lists other attendees', card.count() == 1, pg.evaluate("document.querySelector('main').innerText.slice(0,400)"))
    if card.count():
        card.click(); pg.wait_for_timeout(900)
        chat = pg.locator('#sheets [data-chat]').first
        ok('C profile has Message', chat.count() == 1)
        if chat.count():
            chat.click(); pg.wait_for_timeout(800); pg.fill('#chat-text', 'See you at the General Sessions'); pg.evaluate("document.querySelector('#compose button[type=submit]').click()"); pg.wait_for_timeout(1200)
            ok('C message sent to the relay', any(c[1].endswith('/att/message') and 'General Sessions' in c[2] for c in CAP), CAP)
    ok('B/C no page errors', not errs, errs); ctx.close()
    # D: staff check someone in by typing the number
    CAP.clear(); ctx, pg, errs = page(ROLES['staff'])
    pg.on('dialog', lambda d: d.accept('3002'))
    has_scan = pg.evaluate("!!document.querySelector('#scan-btn') && !document.querySelector('#scan-btn').hidden")
    ok('D staff have the scan button', has_scan)
    if has_scan:
        pg.evaluate("document.querySelector('#scan-btn').click()"); pg.wait_for_timeout(1500)
        mode = pg.locator('#sheets button:has-text("Check-In")').first
        if mode.count(): mode.click(); pg.wait_for_timeout(800)
        t = pg.locator('#sheets [data-ci-type]').first
        ok('D Type the Number is there', t.count() == 1, pg.evaluate("document.body.innerText.slice(-600)"))
        if t.count():
            t.click(); pg.wait_for_timeout(23000)
            ok('D check-in sent to the relay', any(c[1].endswith('/scan/checkins') and '3002' in c[2] for c in CAP), CAP)
            ok('D the person shows as checked in', 'Pat Lee' in pg.evaluate("document.body.innerText"), pg.evaluate("document.querySelector('#sheets').innerText.slice(0,600)"))
    ok('D no page errors', not errs, errs); ctx.close()
print('\n'.join(res))
