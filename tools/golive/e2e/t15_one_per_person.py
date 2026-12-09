exec(open('/tmp/mem/e2e/base.py').read())
def people(names): return [{'id': 'p%d' % i, 'name': n, 'title': t, 'company': c, 'about': '', 'linkedin': '', 'website': '', 'phone': '', 'email': '', 'photo': 0, 'joined': j} for i, (n, t, c, j) in enumerate(names)]
DIR = people([('Jo Smith', 'Director', 'MISMO', False), ('Jo Smith', 'Director', 'MISMO', False),
              ('Ann Lee', 'Senior Practitioner', 'MISMO', False), ('Ann Lee', 'Senior Practitioner', 'PhoenixTeam', True),
              ('Bo Ray', 'Commissioner', 'Mississippi Department of Banking & Consumer Finance', False), ('Bo Ray', 'Commissioner', 'Mississippi Department of Banking and Consumer Finance', False),
              ('Cy Fox', 'Analyst', 'Acme Lending', False), ('Cy Fox', 'Engineer', 'Beta Bank', False),
              ('Pat Lee', 'Loan Officer', 'Lender Co', False)])
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = new_page(b, PUBLIC)
    pg.route(re.compile(r'.*/mymismo/att/directory.*'), lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps({'people': DIR, 'listed': True}), headers={'access-control-allow-origin':'*'}))
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(600); js_click(pg, '[data-myprof]'); pg.wait_for_timeout(900)
    pg.fill('#si-email', 'pat@lender.example'); pg.wait_for_timeout(2700); js_click(pg, '#si-send'); pg.wait_for_timeout(2500)
    code = re.search(r'\b(\d{6})\b', peek('mail')[-1]['subject']).group(1); pg.fill('#si-code', code); js_click(pg, '#si-verify'); pg.wait_for_timeout(2500)
    pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(400)
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(600); js_click(pg, '[data-ptab=attendees]'); pg.wait_for_timeout(2500)
    rows = pg.evaluate("[...document.querySelectorAll('#pg-people .people .person')].map(b=>b.querySelector('.n').innerText.trim()+' | '+b.querySelector('.r').innerText.trim())")
    print(rows); print('ME', pg.evaluate("(()=>{const k=Object.keys(localStorage).find(k=>/att:nola/.test(k)); return k+' '+JSON.stringify((JSON.parse(localStorage.getItem(k)||'{}')).me||null).slice(0,300)})()"), pg.evaluate("document.querySelector('#pg-people').innerHTML.slice(0,700)"))
    ok('You is first, with your name', rows and rows[0].startswith('Pat Lee') and 'You' in rows[0], rows[:2])
    ok('you appear only once', sum(1 for r in rows if r.startswith('Pat Lee')) == 1, rows)
    ok('a person registered twice at MISMO shows once', sum(1 for r in rows if r.startswith('Jo Smith')) == 1)
    ok('MISMO and their own firm: once, their profile wins', [r for r in rows if r.startswith('Ann Lee')] == ['Ann Lee | Senior Practitioner, PhoenixTeam'], [r for r in rows if r.startswith('Ann Lee')])
    ok('"&" and "and" in the company: once', sum(1 for r in rows if r.startswith('Bo Ray')) == 1)
    ok('two people with the same name at different companies: both stay', sum(1 for r in rows if r.startswith('Cy Fox')) == 2)
    ok('the count matches what\'s listed', pg.evaluate("document.querySelector('.att-count').innerText").startswith(str(len(rows))), [pg.evaluate("document.querySelector('.att-count').innerText"), len(rows)])
    js_click(pg, '#pg-people .person.you'); pg.wait_for_timeout(900)
    ok('tapping You opens My Profile', top_sheet(pg) == 'My Profile' or pg.locator('#pf-save').count() == 1, top_sheet(pg))
    ok('no page errors', not errs, errs); ctx.close()
print('\n'.join(RES))
