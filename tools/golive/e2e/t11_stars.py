exec(open('/tmp/mem/e2e/base.py').read())
with sync_playwright() as p:
    b = p.chromium.launch()
    starred = []
    for n in range(3):   # three attendee phones star sessions; the first session gets 3 stars, the second 2, the third 1
        ctx, pg, errs = new_page(b, PUBLIC)
        pg.goto(APP + '?page=agenda&now=2027-01-12T10:20'); pg.wait_for_timeout(2500)
        ids = pg.evaluate("n => [...document.querySelectorAll('.star[data-star]')].map(b=>b.getAttribute('data-star')).filter(i=>!/brk|break|lunch/i.test(i)).slice(0, 3 - n)", n)
        for i in ids: pg.evaluate("i => document.querySelector('.star[data-star=\"'+CSS.escape(i)+'\"]').click()", i); pg.wait_for_timeout(200)
        pg.wait_for_timeout(4500); starred.append(ids)
        ok('phone %d: no page errors' % n, not errs, errs); ctx.close()
    st = peek('s3').get('survey/stars-nola.json', {}).get('docs', {})
    ok('the three phones\' stars are saved, with no phone id in the file', len(st) == 3 and 'device' not in json.dumps(st), st)
    ctx, pg, errs = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'))
    js_click(pg, '#scan-btn'); pg.wait_for_timeout(1500); js_click(pg, '#sheets [data-hub-mode=checkin]'); pg.wait_for_timeout(600); js_click(pg, '#sheets [data-attend]') or js_click(pg, '#sheets [data-ci-stats]'); pg.wait_for_timeout(4500)
    t = sheet_text(pg)
    ok('Attendance Now: Most Starred Sessions and Least Starred Sessions', 'Most Starred Sessions' in t and 'Least Starred Sessions' in t and 'On 3 phones' in t, t[:1500])
    first = t.split('Most Starred Sessions')[1].split('Least Starred')[0] if 'Most Starred Sessions' in t else ''
    ok('Most Starred: the top session shows 3', '\n3\n' in first or first.strip().split('\n')[3:4] == ['3'] or ' 3\n' in first, first[:300])
    least = t.split('Least Starred Sessions')[1] if 'Least Starred Sessions' in t else ''
    ok('Least Starred: sessions nobody starred show 0', '\n0' in least, least[:300])
    pg.evaluate("(()=>{const b=document.querySelector('#sheets .an-ses [data-open^=\"s:\"]'); b&&b.click()})()"); pg.wait_for_timeout(1500)
    ok('tapping one opens the session', top_sheet(pg) not in ('Attendance Now', ''), top_sheet(pg))
    ok('staff: no page errors', not errs, errs); ctx.close()
print('\n'.join(RES))
