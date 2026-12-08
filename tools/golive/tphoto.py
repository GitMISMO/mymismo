exec(open('/tmp/mem/tflows.py').read().split("res = []")[0])
res=[]
def ok(n, c, info=''): res.append(('PASS ' if c else 'FAIL ') + n + ('' if c else '  :: ' + str(info)[:400]))
_r2 = route2
def route3(r):
    u = r.request.url
    if 'lambda-url' in u and r.request.method == 'POST' and u.split('.aws')[1].endswith('/photos'):
        CAP.append(('POST', '/photos', (r.request.post_data or '')[:120])); return J(r, {'ok': True, 'id': 'Ptest01'})
    return _r2(r)
with sync_playwright() as p:
    b = p.chromium.launch()
    for role in ('attendee', 'staff'):
        CAP.clear()
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True); pg = ctx.new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.route('**/*', route3); pg.goto('http://localhost:8765/mymismo/?now=2027-01-12T10:20'); pg.evaluate(ROLES[role]); pg.reload(); pg.wait_for_timeout(3000)
        pg.evaluate("document.querySelector('[data-hq=home]').click()"); pg.wait_for_timeout(1000)
        pg.evaluate("document.querySelector('.ph-mini').click()"); pg.wait_for_timeout(1000)
        with pg.expect_file_chooser() as fc: pg.evaluate("document.querySelector('#sheets [data-ph-take=pick]').click()")
        fc.value.set_files('/tmp/mem/test.jpg'); pg.wait_for_timeout(2500)
        send = pg.locator('#sheets [data-ph-send]').first
        ok(role + ': photo editor has Send to MISMO', send.count() == 1, pg.evaluate("[...document.querySelectorAll('#sheets .sheet')].pop().innerText.slice(0,400)"))
        if send.count():
            send.click(); pg.wait_for_timeout(1500)
            top = pg.evaluate("[...document.querySelectorAll('#sheets .sheet')].pop().innerText.slice(0,500)")
            box = pg.locator('#sheets input[type=checkbox]')
            if box.count(): box.first.check(); 
            for t in ('Send', 'Send to MISMO', 'Submit'):
                bt = pg.locator('#sheets .sheet:last-child button:has-text("%s")' % t).last
                if bt.count() and bt.is_visible(): bt.click(); break
            pg.wait_for_timeout(45000)
            ok(role + ': photo reaches the relay', any(c[1] == '/photos' for c in CAP), [top, CAP])
        ok(role + ': no page errors', not errs, errs); ctx.close()
print('\n'.join(res))
