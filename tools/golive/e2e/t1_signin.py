exec(open('/tmp/mem/e2e/base.py').read())
with sync_playwright() as p:
    b = p.chromium.launch()
    # A. a registered attendee (not staff) signs in from the My Profile tab with the emailed code
    ctx, pg, errs = new_page(b, PUBLIC)
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(800)
    ok('A My Profile tab is there', pg.locator('[data-myprof]').count() == 1)
    js_click(pg, '[data-myprof]'); pg.wait_for_timeout(1000)
    ok('A sign-in shows the Staff and Contractors chip at the top', pg.locator('#si-staff').count() == 1)
    n0 = len(peek('mail'))
    pg.fill('#si-email', 'pat@lender.example'); pg.wait_for_timeout(2700); js_click(pg, '#si-send'); pg.wait_for_timeout(2500)
    mails = peek('mail')
    ok('A the code email goes to the attendee', len(mails) == n0 + 1 and mails[-1].get('to') == 'pat@lender.example', mails[-1:] )
    code = re.search(r'\b(\d{6})\b', mails[-1].get('subject','')).group(1) if len(mails) > n0 else ''
    pg.fill('#si-code', code); js_click(pg, '#si-verify'); pg.wait_for_timeout(2500)
    ok('A signed in and kept on the phone', 'token' in (pg.evaluate("localStorage.getItem('tools:mymismo:att:nola')") or ''), '')
    js_click(pg, '[data-myprof]'); pg.wait_for_timeout(1200)
    ok('A My Profile tab opens the profile once signed in', top_sheet(pg) == 'My Profile', top_sheet(pg))
    if pg.locator('#pf-title').count():
        pg.fill('#pf-title', 'Chief Technology Officer'); js_click(pg, '#pf-save'); pg.wait_for_timeout(2000)
        s3 = peek('s3'); saved = json.dumps(s3)
        ok('A profile saved on the relay', 'Chief Technology Officer' in saved, list(s3.keys())[:10])
    pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(600)
    js_click(pg, '[data-ptab=attendees]'); pg.wait_for_timeout(2500)
    txt = pg.evaluate("document.querySelector('main').innerText")
    ok('A attendee list shows people from registration', 'Sam' in txt and 'Roe' in txt, txt[:300])
    card = pg.locator('main button:has-text("Sam Roe")').first
    if card.count():
        card.click(); pg.wait_for_timeout(1200)
        chat = pg.locator('#sheets [data-chat]').first
        ok('A attendee card has Message', chat.count() == 1, sheet_text(pg)[:300])
        if chat.count():
            chat.click(); pg.wait_for_timeout(1000); pg.fill('#chat-text', 'Hi Sam, see you at the General Sessions'); js_click(pg, '#compose button[type=submit]'); pg.wait_for_timeout(2000)
            ok('A message saved on the relay', 'see you at the General Sessions' in json.dumps(peek('s3')), '')
    ok('A no page errors', not errs, errs); ctx.close()
    # B. staff (Jo, @mismo.org, registered as @mba.org): list without sign-in, My Profile without a code
    ctx, pg, errs = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'))
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(800); js_click(pg, '[data-ptab=attendees]'); pg.wait_for_timeout(3000)
    txt = pg.evaluate("document.querySelector('main').innerText")
    ok('B staff see the attendee list with no attendee sign-in', 'Pat' in txt and 'Lee' in txt, txt[:400])
    ok('B no Staff View note', 'Staff View' not in txt)
    n0 = len(peek('mail'))
    js_click(pg, '[data-myprof]'); pg.wait_for_timeout(3000)
    ok('B staff open My Profile with no emailed code', top_sheet(pg) == 'My Profile' and len(peek('mail')) == n0, [top_sheet(pg), sheet_text(pg)[:200]])
    ok('B the profile is their registration (Jo Staff, MISMO)', 'Jo' in sheet_text(pg), sheet_text(pg)[:300])
    pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(500)
    js_click(pg, '[data-ptab=attendees]'); pg.wait_for_timeout(2500)
    card = pg.locator('main button:has-text("Pat Lee")').first
    if card.count():
        card.click(); pg.wait_for_timeout(1200)
        chat = pg.locator('#sheets [data-chat]').first
        ok('B staff can message an attendee', chat.count() == 1, sheet_text(pg)[:300])
        if chat.count():
            chat.click(); pg.wait_for_timeout(1000); pg.fill('#chat-text', 'Welcome to New Orleans, Pat'); js_click(pg, '#compose button[type=submit]'); pg.wait_for_timeout(2000)
            ok('B message saved on the relay', 'Welcome to New Orleans' in json.dumps(peek('s3')))
    else: ok('B attendee card for Pat found', False, pg.evaluate("document.querySelector('main').innerText.slice(0,500)"))
    ok('B no page errors', not errs, errs); ctx.close()
    # C. contractor (MISMO Resources sign-in, registered): My Profile with no code
    ctx, pg, errs = new_page(b, staff_setup('casey@contractor.example', 'Casey Contractor', {'summit-hq':'view'}))
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(800); n0 = len(peek('mail'))
    js_click(pg, '[data-myprof]'); pg.wait_for_timeout(3000)
    ok('C contractor opens My Profile with no emailed code', top_sheet(pg) == 'My Profile' and len(peek('mail')) == n0, [top_sheet(pg), sheet_text(pg)[:200]])
    ok('C no page errors', not errs, errs); ctx.close()
print('\n'.join(RES))
