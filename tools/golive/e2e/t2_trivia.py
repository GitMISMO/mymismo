exec(open('/tmp/mem/e2e/base.py').read())
def play_board(pg, label, squares=3):
    pg.evaluate("document.querySelector('[data-trivia]') && document.querySelector('[data-trivia]').click()"); pg.wait_for_timeout(1200)
    pg.evaluate("(()=>{const b=document.querySelector('[data-tvm=solo]'); b&&b.click()})()"); pg.wait_for_timeout(1500)
    n0 = len(peek('mail')); CALLS.clear()
    pg.evaluate("(()=>{const b=[...document.querySelectorAll('#sheets [data-tv-board]')].pop(); b&&b.click()})()"); pg.wait_for_timeout(4000)
    return n0
with sync_playwright() as p:
    b = p.chromium.launch()
    for who, setup in (('staff', staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin')), ('attendee', None)):
        if who == 'attendee':
            # a signed-in attendee (Sam), signed in through the real relay first
            ctx, pg, errs = new_page(b, PUBLIC)
            js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(600); js_click(pg, '[data-myprof]'); pg.wait_for_timeout(900)
            pg.fill('#si-email', 'sam@bank.example'); pg.wait_for_timeout(2700); js_click(pg, '#si-send'); pg.wait_for_timeout(2500)
            code = re.search(r'\b(\d{6})\b', peek('mail')[-1]['subject']).group(1); pg.fill('#si-code', code); js_click(pg, '#si-verify'); pg.wait_for_timeout(2500)
            pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())")
            pg.goto(APP + '?page=dash'); pg.wait_for_timeout(3000)
        else:
            ctx, pg, errs = new_page(b, setup)
            pg.goto(APP + '?page=dash'); pg.wait_for_timeout(3000)
        n0 = play_board(pg, who)
        ok(f'{who}: Play the Board uses the existing sign-in (no Trivia code)', any('/trivia/session' in c for c in CALLS) and len(peek('mail')) == n0 and not any('/trivia/code' in c for c in CALLS), CALLS)
        ok(f'{who}: the server Board started', any('/trivia/play/start' in c for c in CALLS), CALLS)
        cells = pg.evaluate("document.querySelectorAll('.tb-c[data-tb]').length")
        ok(f'{who}: 30 squares on the Board', cells == 30, cells)
        clock = (re.search(r'(\d:\d\d)\s*left', pg.evaluate("[...document.querySelectorAll('#sheets .sheet')].pop().innerText")) or [None, ''])[1]
        ok(f'{who}: round clock starts at 2:00', clock.startswith('2:00') or clock.startswith('1:5'), clock)
        played = 0; clues = []
        for i in range(3):
            if not pg.evaluate("(()=>{const t=[...document.querySelectorAll('.tb-c[data-tb]')].filter(x=>!x.disabled&&!x.classList.contains('ok')&&!x.classList.contains('no'))[0]; if(!t) return false; t.click(); return true})()"): break
            pg.wait_for_timeout(2500)
            clues.append(pg.evaluate("(()=>{const s=[...document.querySelectorAll('#sheets .sheet')].pop(); return s? s.innerText.slice(0,300):''})()"))
            pg.evaluate("(()=>{const a=document.querySelector('#sheets .tg-a, #sheets [data-a]'); if(a) a.click()})()"); pg.wait_for_timeout(2000)
            pg.evaluate("(()=>{const c=document.querySelector('#sheets [data-tb-next], #sheets .tbq-next, #sheets [data-tv-next]'); if(c) c.click()})()"); pg.wait_for_timeout(700)
            played += 1
        ok(f'{who}: squares answered through the server', sum(1 for c in CALLS if '/trivia/play/answer' in c) >= 1, [c for c in CALLS if 'trivia' in c][-6:])
        ok(f'{who}: clues read "this/these" and replies are "What is/Who is"', all(re.search(r'\b(this|these|This|These)\b', c) for c in clues) and all(re.search(r'(What|Who) (is|are) ', c) for c in clues), clues[:1])
        ok(f'{who}: no page errors', not errs, errs); ctx.close()
    s3 = peek('s3'); keys = [k for k in s3 if k.startswith('trivia/')]
    ok('trivia players and games saved on the relay', any('players' in k for k in keys) and any('game' in k or 'play' in k for k in keys), keys[:12])
print('\n'.join(RES))
