exec(open('/tmp/mem/e2e/base.py').read())
import datetime
with sync_playwright() as p:
    b = p.chromium.launch()
    exp = (datetime.datetime.utcnow() + datetime.timedelta(days=60)).strftime('%Y-%m-%dT%H:%M:%SZ')
    tok = staff_tok('jo.staff@mismo.org', 'Jo Staff')
    me = {'name': 'Jo Staff', 'email': 'jo.staff@mismo.org', 'access': {'mymismo': 'admin', 'summit-hq': 'admin'}}
    # the shared sign-in has ended; MyMISMO's own sign-in is still good
    setup = "localStorage.setItem('TEST_ROLE','none'); localStorage.setItem('tools:mymismo:mm-staff', JSON.stringify(%s))" % json.dumps({'token': tok, 'exp': exp, 'me': me})
    ctx, pg, errs = new_page(b, setup)
    st = pg.evaluate("({me: !document.getElementById('me-btn').hidden, txt: document.getElementById('me-btn').innerText.trim(), gear: !document.getElementById('set-btn').hidden})")
    ok('shared sign-in ended: the chip still shows, with her initials', st['me'] and st['txt'] == 'JS', st)
    pg.screenshot(path='/tmp/chip.png', clip={'x':0,'y':0,'width':390,'height':80})
    js_click(pg, '#me-btn'); pg.wait_for_timeout(500)
    t = pg.evaluate("(document.getElementById('me-menu')||{}).innerText||''")
    ok('its menu: her name, MISMO staff, My MISMO Tools, Settings, Sign Out', 'Jo Staff' in t and 'MISMO staff' in t and 'My MISMO Tools' in t and 'Settings' in t and 'Sign Out' in t, t)
    ok('no page errors', not errs, errs); ctx.close()
    # shared sign-in still on: the shared chip, not a second one
    ctx, pg, errs = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'))
    ok('shared sign-in on: MyMISMO\'s chip stays hidden (no double chip)', pg.evaluate("document.getElementById('me-btn').hidden"))
    ctx.close()
print('\n'.join(RES))
