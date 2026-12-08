exec(open('/tmp/mem/tflows.py').read().split("res = []")[0])
res=[]
def ok(n, c, info=''): res.append(('PASS ' if c else 'FAIL ') + n + ('' if c else '  :: ' + str(info)[:400]))
MODE={'s':200}
def route4(r):
    u=r.request.url
    if 'lambda-url' in u and u.split('.aws')[1].endswith('/att/session'):
        CAP.append(('POST','/att/session',r.request.post_data))
        return J(r, {'token':'tok-staff','me':dict(ME, name='Jonna Critchley', first='Jonna', last='Critchley', listed=False),'expiresAt':'2027-06-01T00:00:00Z'}) if MODE['s']==200 else J(r, {'error':'NOT_FOUND'}, 404)
    return route2(r)
with sync_playwright() as p:
    b=p.chromium.launch()
    for st in (200, 404):
        MODE['s']=st; CAP.clear()
        ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True); pg=ctx.new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.route('**/*', route4); pg.goto('http://localhost:8765/mymismo/?now=2027-01-12T10:20'); pg.evaluate(ROLES['staff']); pg.reload(); pg.wait_for_timeout(3000)
        pg.evaluate("document.querySelector('[data-hq=people]').click()"); pg.wait_for_timeout(800)
        ok(f'[{st}] no Staff View note', 'Staff View' not in pg.evaluate("document.querySelector('main').innerText"))
        pg.evaluate("document.querySelector('[data-myprof]').click()"); pg.wait_for_timeout(1800)
        top=pg.evaluate("(()=>{const s=[...document.querySelectorAll('#sheets .sheet')].pop();return s?s.getAttribute('aria-label'):''})()")
        if st==200:
            ok('[200] staff go straight to My Profile, no code', top=='My Profile' and any(c[1]=='/att/session' for c in CAP), [top, CAP])
            ok('[200] no code was asked for', not any(c[1].endswith('/att/code') for c in CAP))
        else:
            ok('[404] not registered or not live: the attendee sign-in shows', top=='Sign In', top)
            ok('[404] no staff chip for someone already signed in as staff', pg.locator('#si-staff').count()==0)
        ok(f'[{st}] no page errors', not errs, errs); ctx.close()
    ctx=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True); pg=ctx.new_page()
    pg.route('**/*', route4); pg.goto('http://localhost:8765/mymismo/?now=2027-01-12T10:20'); pg.evaluate("localStorage.setItem('TEST_ROLE','none')"); pg.reload(); pg.wait_for_timeout(3000)
    pg.evaluate("document.querySelector('[data-hq=people]').click()"); pg.wait_for_timeout(600); pg.evaluate("document.querySelector('[data-myprof]').click()"); pg.wait_for_timeout(1000)
    chip=pg.locator('#si-staff')
    ok('signed out: Staff and Contractors chip at the top of sign-in', chip.count()==1 and chip.is_visible(), pg.evaluate("[...document.querySelectorAll('#sheets .sheet')].pop().innerText.slice(0,300)"))
    pg.screenshot(path='/tmp/mem/chip.png'); ctx.close()
print('\n'.join(res))
