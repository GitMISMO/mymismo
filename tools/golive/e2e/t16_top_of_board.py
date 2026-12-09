exec(open('/tmp/mem/e2e/base.py').read())
with sync_playwright() as p:
    b = p.chromium.launch()
    for rows, want in (([], None), ([{'rank': 1, 'name': 'Rusty E.', 'score': 9000, 'right': 20}, {'rank': 2, 'name': 'Jo S.', 'score': 8000, 'right': 18}], 'Rusty E.')):
        ctx, pg, errs = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'))
        pg.route(re.compile(r'.*/mymismo/trivia/board.*'), (lambda body: (lambda r: r.fulfill(status=200, content_type='application/json', body=body, headers={'access-control-allow-origin':'*'})))(json.dumps({'month': '2026-12', 'players': len(rows), 'rows': rows})))
        pg.goto(APP + '?page=dash'); pg.wait_for_timeout(3500)
        t = pg.evaluate("(document.querySelector('.w-trivia')||{}).innerText||'(no trivia card)'")
        if want: ok('leader shows: Top of the Board is the real #1 (%s), not the viewer' % want, 'Top of the Board' in t and want in t and 'Jo S.' not in t.split('Top of the Board')[1][:30], t[:300])
        else: ok('nobody has a score: no Top of the Board line (was the viewer\'s own name)', 'Top of the Board' not in t and 'Jo S.' not in t, t[:300])
        ok('no page errors', not errs, errs); ctx.close()
print('\n'.join(RES))
