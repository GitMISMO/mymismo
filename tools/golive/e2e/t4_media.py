exec(open('/tmp/mem/e2e/base.py').read())
from PIL import Image; Image.new('RGB',(1200,900),(40,90,160)).save('/tmp/mem/e2e/pic.jpg')
def attendee_signin(b, email):
    ctx, pg, errs = new_page(b, PUBLIC)
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(600); js_click(pg, '[data-myprof]'); pg.wait_for_timeout(900)
    pg.fill('#si-email', email); pg.wait_for_timeout(2700); js_click(pg, '#si-send'); pg.wait_for_timeout(2500)
    code = re.search(r'\b(\d{6})\b', peek('mail')[-1]['subject']).group(1); pg.fill('#si-code', code); js_click(pg, '#si-verify'); pg.wait_for_timeout(2500)
    pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(400)
    return ctx, pg, errs
with sync_playwright() as p:
    b = p.chromium.launch()
    # photo from an attendee
    ctx, pg, errs = attendee_signin(b, 'sam@bank.example')
    js_click(pg, '[data-hq=home]'); pg.wait_for_timeout(900); js_click(pg, '.ph-mini'); pg.wait_for_timeout(1000)
    with pg.expect_file_chooser() as fc: pg.evaluate("document.querySelector('#sheets [data-ph-take=pick]').click()")
    fc.value.set_files('/tmp/mem/e2e/pic.jpg'); pg.wait_for_timeout(2500)
    js_click(pg, '#sheets [data-ph-send]'); pg.wait_for_timeout(1200)
    box = pg.locator('#sheets input[type=checkbox]')
    if box.count(): box.first.check()
    for t in ('Send', 'Send to MISMO'):
        bt = pg.locator('#sheets .sheet:last-child button:has-text("%s")' % t).last
        if bt.count() and bt.is_visible(): bt.click(); break
    pg.wait_for_timeout(45000)
    ok('photo: an attendee\'s photo reaches the relay', any(k.startswith('photos/nola') for k in peek('s3')), [k for k in peek('s3') if 'photo' in k])
    ok('photo (attendee): no page errors', not errs, errs); ctx.close()
    # Rae reviews: count, pick, send to MISMO Media
    ctx, pg, errs = new_page(b, staff_setup('rae.reviewer@mismo.org', 'Rae Reviewer', 'admin')); pg.on('dialog', lambda d: d.accept())
    js_click(pg, '[data-hq=home]'); pg.wait_for_timeout(2500)
    cnt = pg.evaluate("(()=>{const e=document.querySelector('.ph-mini [data-ph-new]'); return e && !e.hidden ? e.textContent : ''})()")
    ok('photo review: Rae sees "1 New" on Snap the Summit', cnt == '1 New', cnt)
    js_click(pg, '.ph-mini'); pg.wait_for_timeout(1500); js_click(pg, '#sheets [data-ph-review]'); pg.wait_for_timeout(2500)
    ok('photo review: the submission is listed', pg.locator('#sheets [data-phr=picked]').count() >= 1, sheet_text(pg)[:300])
    js_click(pg, '#sheets [data-phr=picked]'); pg.wait_for_timeout(1500); js_click(pg, '#sheets [data-phr-tab=picked]'); pg.wait_for_timeout(800)
    CALLS.clear(); print('picked tab:', sheet_text(pg)[:300].replace(chr(10),' | '))
    js_click(pg, '#sheets [data-phr-send]'); pg.wait_for_timeout(1500); print('after send:', CALLS, sheet_text(pg)[:200].replace(chr(10),' | '))
    bt = pg.locator('#sheets .sheet:last-child button:has-text("Send")').last
    if bt.count() and bt.is_visible() and not pg.evaluate("[...document.querySelectorAll('#sheets [data-phr-send]')].length"): bt.click()
    pg.wait_for_timeout(4000)
    gh = peek('gh')
    ok('photo review: picks reach MISMO Media\'s photo inbox', any(k.startswith('Org/MediaData:incoming/summit-photos') for k in gh), [k for k in gh if 'Media' in k][:5])
    ok('photo review: no page errors', not errs, errs); ctx.close()
    # survey, nobody signed in
    set_clock('2027-01-14T21:00:00Z'); ctx, pg, errs = new_page(b, PUBLIC, now='2027-01-14T15:00')
    js_click(pg, '[data-hq=home]'); pg.wait_for_timeout(1200)
    opened = js_click(pg, '[data-survey="experience"]') or js_click(pg, '[data-survey]')
    pg.wait_for_timeout(1200)
    ok('survey: opens', opened and 'Survey' in (top_sheet(pg) or '') + sheet_text(pg)[:80], [top_sheet(pg), sheet_text(pg)[:150]])
    for _ in range(3):
        pg.evaluate("""(()=>{ const s=[...document.querySelectorAll('#sheets .sheet')].pop(); const done={};
          s.querySelectorAll('[data-sv-one]').forEach(b=>{ const id=b.getAttribute('data-sv-one'); if(!done[id] && b.offsetParent){ done[id]=1; if(!b.classList.contains('on')) b.click(); } });
          const pk={}; s.querySelectorAll('[data-sv-pick]').forEach(b=>{ const id=b.getAttribute('data-sv-pick'); pk[id]=(pk[id]||0)+1; if(pk[id]<=2 && b.offsetParent && !b.classList.contains('on')) b.click(); });
          const rw={}; s.querySelectorAll('[data-sv-rate]').forEach(b=>{ const k=b.getAttribute('data-sv-rate')+'|'+b.getAttribute('data-row'); if(!rw[k] && b.getAttribute('data-v')==='4' && b.offsetParent){ rw[k]=1; b.click(); } });
          s.querySelectorAll('textarea, input[type=text]').forEach(t=>{ if(t.offsetParent && !t.value){ t.value='Great summit'; t.dispatchEvent(new Event('input',{bubbles:true})); } }); })()""")
        pg.wait_for_timeout(400)
    pg.wait_for_timeout(500); js_click(pg, '#sheets [data-sv-send]'); pg.wait_for_timeout(3000)
    print('survey problem:', pg.evaluate("(document.querySelector('#sheets .sv-problem')||{}).textContent"))
    ok('survey: answers saved on the relay', any(k.startswith('survey/nola') for k in peek('s3')), [sheet_text(pg)[:200], [k for k in peek('s3') if 'survey' in k]])
    ok('survey: thank-you shows', 'Thank You' in sheet_text(pg), sheet_text(pg)[:200])
    ok('survey: no page errors', not errs, errs); ctx.close(); set_clock('')
    # notifications: all three switches, then a summit alert reaches the phone
    ctx, pg, errs = attendee_signin(b, 'pat@lender.example')
    js_click(pg, '#me-btn'); pg.wait_for_timeout(400); js_click(pg, '[data-me=settings]'); pg.wait_for_timeout(2500)
    CALLS.clear(); print('settings:', top_sheet(pg), sheet_text(pg)[sheet_text(pg).find('Notifications'):][:500].replace(chr(10),' | ')); 
    for k in ('alerts-on', 'news-on', 'wgrem-on'):
        js_click(pg, '#sheets [data-set="%s"]' % k); pg.wait_for_timeout(3500)
        if top_sheet(pg) != 'Settings': pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(500); js_click(pg, '#me-btn'); pg.wait_for_timeout(400); js_click(pg, '[data-me=settings]'); pg.wait_for_timeout(2500)
    print('push calls:', [c for c in CALLS if 'push' in c]); txt = sheet_text(pg)
    subs = peek('s3').get('push/subs.json', {}).get('docs', {})
    e = list(subs.values())[0] if subs else {}
    ok('notifications: Summit Alerts, News and Workgroup Reminders saved on the relay', e.get('summit') == 'nola' and e.get('news') is True and isinstance(e.get('wg'), list), e)
    ok('notifications: Settings shows them on, no error', "couldn't" not in txt.lower(), txt[txt.find('Notifications'):][:400])
    import urllib.request as U
    req = U.Request(RELAY + '/mymismo/push/send', data=json.dumps({'summit':'nola','title':'Room change','body':'The API session moved to Salon C.','session':''}).encode(), headers={'content-type':'application/json','origin':'http://localhost:8765','authorization':'Bearer ' + staff_tok('jo.staff@mismo.org','Jo Staff')}, method='POST')
    r = json.loads(U.urlopen(req).read())
    ok('notifications: a Summit Alert from MISMO Media is delivered to the phone', r.get('sent', 0) >= 1 and len(peek('push')) >= 1, r)
    ok('notifications: no page errors', not errs, errs); ctx.close()
print('\n'.join(RES))
