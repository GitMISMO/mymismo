exec(open('/tmp/mem/e2e/base.py').read())
import urllib.request as U
def attendee_signin(b, email, setup=PUBLIC):
    ctx, pg, errs = new_page(b, setup)
    js_click(pg, '[data-hq=people]'); pg.wait_for_timeout(600); js_click(pg, '[data-myprof]'); pg.wait_for_timeout(900)
    pg.fill('#si-email', email); pg.wait_for_timeout(2700); js_click(pg, '#si-send'); pg.wait_for_timeout(2500)
    code = re.search(r'\b(\d{6})\b', peek('mail')[-1]['subject']).group(1); pg.fill('#si-code', code); js_click(pg, '#si-verify'); pg.wait_for_timeout(2500)
    pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(400)
    return ctx, pg, errs
def close_all(pg): pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(400)
def open_h2h(pg):
    close_all(pg); pg.goto(APP + '?page=dash'); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelector('[data-trivia]').click()"); pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('[data-tvm=h2h]').click()"); pg.wait_for_timeout(3000)
def end_board(pg, answer=True):
    for i in range(2):
        pg.evaluate("(()=>{const t=[...document.querySelectorAll('.tb-c[data-tb]')].filter(x=>!x.disabled&&!x.classList.contains('ok')&&!x.classList.contains('no'))[0]; t&&t.click()})()"); pg.wait_for_timeout(2200)
        pg.evaluate("(()=>{const a=document.querySelector('#sheets .tg-a, #sheets [data-a]'); a&&a.click()})()"); pg.wait_for_timeout(2000)
        pg.evaluate("(()=>{const c=document.querySelector('#sheets [data-tb-next], #sheets [data-tv-next]'); c&&c.click()})()"); pg.wait_for_timeout(600)
    pg.on('dialog', lambda d: d.accept())
    js_click(pg, '#sheets [data-tb-end]'); pg.wait_for_timeout(2500)
    if answer and pg.locator('#sheets [data-fs-lock]').count():
        js_click(pg, '#sheets [data-fs-q="0.5"]'); pg.wait_for_timeout(300); js_click(pg, '#sheets [data-fs-lock]'); pg.wait_for_timeout(1500)
        if pg.locator('#fs-in').count(): pg.fill('#fs-in', 'What is MISMO?')
        pg.evaluate("(()=>{const f=document.querySelector('#sheets [data-fs-form]'); f&&f.requestSubmit()})()"); pg.wait_for_timeout(3500)
    else:
        js_click(pg, '#sheets [data-fs-skip]'); pg.wait_for_timeout(3500)
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------- Head to Head: Jo (staff) challenges Pat (attendee) ----------
    jctx, jpg, jerr = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'))
    open_h2h(jpg)
    if jpg.locator('#sheets [data-tvs-signin]').count(): js_click(jpg, '#sheets [data-tvs-signin]'); jpg.wait_for_timeout(3000)
    pctx, ppg, perr = attendee_signin(b, 'pat@lender.example')
    open_h2h(ppg)
    if ppg.locator('#sheets [data-tvs-signin]').count(): js_click(ppg, '#sheets [data-tvs-signin]'); ppg.wait_for_timeout(3000)
    ok('H2H: both players are in the lobby with their existing sign-in', jpg.locator('#sheets [data-h2-q]').count() == 1 and ppg.locator('#sheets [data-h2-q]').count() == 1, [sheet_text(jpg)[:200], sheet_text(ppg)[:200]])
    jpg.fill('#sheets [data-h2-q]', 'Pat'); jpg.wait_for_timeout(2000)
    ok('H2H: Jo finds Pat', jpg.locator('#sheets [data-h2-add]').count() >= 1, sheet_text(jpg)[:300])
    js_click(jpg, '#sheets [data-h2-add]'); jpg.wait_for_timeout(2500)
    open_h2h(ppg)
    ok('H2H: Pat sees the contact request', ppg.locator('#sheets [data-h2-accept]').count() == 1, sheet_text(ppg)[:400])
    js_click(ppg, '#sheets [data-h2-accept]'); ppg.wait_for_timeout(2500)
    open_h2h(jpg)
    ok('H2H: Jo can challenge Pat', jpg.locator('#sheets [data-h2-challenge]').count() >= 1, sheet_text(jpg)[:400])
    CALLS.clear(); js_click(jpg, '#sheets [data-h2-challenge]'); jpg.wait_for_timeout(4000)
    ok('H2H: the challenge starts Jo\'s Board', jpg.evaluate("document.querySelectorAll('.tb-c[data-tb]').length") == 30, [CALLS[-5:], sheet_text(jpg)[:200]])
    end_board(jpg)
    open_h2h(ppg)
    ok('H2H: Pat sees the challenge to play', ppg.locator('#sheets [data-h2-play]').count() >= 1, sheet_text(ppg)[:400])
    js_click(ppg, '#sheets [data-h2-play]'); ppg.wait_for_timeout(4000)
    ok('H2H: Pat plays the same Board', ppg.evaluate("document.querySelectorAll('.tb-c[data-tb]').length") == 30)
    end_board(ppg, answer=False)
    open_h2h(jpg)
    t = sheet_text(jpg)
    ok('H2H: the finished game shows in Jo\'s record', re.search(r'(Won|Lost|Tied|won|lost|tied)', t) is not None, t[:500])
    ok('H2H: no page errors', not jerr and not perr, [jerr, perr]); pctx.close(); jctx.close()
    # ---------- Trivia sign-in by emailed code for someone not signed in to MyMISMO; leaderboard ----------
    ctx, pg, errs = new_page(b, PUBLIC); pg.goto(APP + '?page=dash'); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelector('[data-trivia]').click()"); pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('[data-tvm=solo]').click()"); pg.wait_for_timeout(1200)
    pg.evaluate("(()=>{const b=[...document.querySelectorAll('#sheets [data-tv-board]')].pop(); b&&b.click()})()"); pg.wait_for_timeout(2000)
    ok('Trivia (not signed in): asks to sign in to play for real', top_sheet(pg) == 'Sign In to Play', top_sheet(pg))
    em = pg.locator('#sheets input[type=email]').first; em.fill('casey.player@example.org')
    pf = pg.locator('#sheets input[autocomplete=given-name], #sheets input[name=first], #sheets #tvs-first').first
    if pf.count(): pf.fill('Casey')
    pl = pg.locator('#sheets input[autocomplete=family-name], #sheets input[name=last], #sheets #tvs-last').first
    if pl.count(): pl.fill('Player')
    pg.wait_for_timeout(2700)
    pg.evaluate("document.querySelector('[data-tvs-a]').requestSubmit()"); pg.wait_for_timeout(2500)
    m = peek('mail')[-1]
    ok('Trivia (not signed in): the code goes to their email', m.get('to') == 'casey.player@example.org', m)
    code = re.search(r'\b(\d{6})\b', m.get('subject', '')).group(1)
    pg.fill('#tvs-c', code); pg.evaluate("document.querySelector('[data-tvs-b]').requestSubmit()"); pg.wait_for_timeout(4000)
    ok('Trivia (not signed in): signed in and the Board starts', pg.evaluate("document.querySelectorAll('.tb-c[data-tb]').length") == 30, sheet_text(pg)[:300])
    end_board(pg)
    r = json.loads(U.urlopen(RELAY + '/mymismo/trivia/board').read())
    ok('Leaderboard: players who finished a Board are on it (first name, last initial)', r.get('players', 0) >= 1 and all(re.match(r'^[A-Z][a-z]+ [A-Z]\.$', x.get('name', '')) for x in r.get('rows', [])), r)
    ok('Trivia (not signed in): no page errors', not errs, errs); ctx.close()
    # ---------- Who I Met (attendee), hide from the list, messages both ways, block ----------
    sctx, spg, serr = attendee_signin(b, 'sam@bank.example')
    spg.on('dialog', lambda d: d.accept('3002'))
    js_click(spg, '#scan-btn'); spg.wait_for_timeout(1500)
    modes = spg.evaluate("[...document.querySelectorAll('#sheets [data-hub-mode]')].map(b=>b.getAttribute('data-hub-mode'))")
    ok('Who I Met: an attendee gets only Who I Met (no check-in, no touchpoint)', modes in ([], ['met']) , modes)
    if spg.locator('#sheets [data-hub-mode=met]').count(): js_click(spg, '#sheets [data-hub-mode=met]'); spg.wait_for_timeout(500)
    js_click(spg, '#sheets [data-ci-type]'); spg.wait_for_timeout(3000)
    ok('Who I Met: the name tag number fills in the name', 'Pat Lee' in spg.evaluate("document.body.innerText"), sheet_text(spg)[:300])
    close_all(spg)
    pctx, ppg, perr = attendee_signin(b, 'pat@lender.example')
    js_click(ppg, '[data-hq=people]'); ppg.wait_for_timeout(600); js_click(ppg, '[data-ptab=attendees]'); ppg.wait_for_timeout(2500)
    card = ppg.locator('main button:has-text("Sam Roe")').first; card.click(); ppg.wait_for_timeout(1200)
    js_click(ppg, '#sheets [data-chat]'); ppg.wait_for_timeout(900); ppg.fill('#chat-text', 'Lunch at noon?'); js_click(ppg, '#compose button[type=submit]'); ppg.wait_for_timeout(2500)
    close_all(spg); spg.reload(); spg.wait_for_timeout(4000)
    js_click(spg, '#msg-btn'); spg.wait_for_timeout(2500)
    ok('Messages: Sam sees Pat\'s message in the inbox', 'Pat' in sheet_text(spg), sheet_text(spg)[:300])
    row = spg.locator('#sheets button:has-text("Pat")').first
    if row.count(): row.click(); spg.wait_for_timeout(2000)
    ok('Messages: the conversation shows the message', 'Lunch at noon?' in sheet_text(spg), sheet_text(spg)[:400])
    if spg.locator('#chat-text').count():
        spg.fill('#chat-text', 'Yes, see you there'); js_click(spg, '#compose button[type=submit]'); spg.wait_for_timeout(2500)
        ok('Messages: Sam\'s reply is saved', 'see you there' in json.dumps(peek('s3')))
    # block
    close_all(spg); js_click(spg, '[data-hq=people]'); spg.wait_for_timeout(600); js_click(spg, '[data-ptab=attendees]'); spg.wait_for_timeout(2500)
    spg.locator('main button:has-text("Pat Lee")').first.click(); spg.wait_for_timeout(1200)
    js_click(spg, '#sheets [data-block]'); spg.wait_for_timeout(2500)
    close_all(ppg); ppg.reload(); ppg.wait_for_timeout(3500)
    js_click(ppg, '[data-hq=people]'); ppg.wait_for_timeout(600); js_click(ppg, '[data-ptab=attendees]'); ppg.wait_for_timeout(2500)
    c2 = ppg.locator('main button:has-text("Sam Roe")').first
    blocked_ok = True
    if c2.count():
        c2.click(); ppg.wait_for_timeout(1200)
        if ppg.locator('#sheets [data-chat]').count():
            js_click(ppg, '#sheets [data-chat]'); ppg.wait_for_timeout(900); ppg.fill('#chat-text', 'Are you there?'); js_click(ppg, '#compose button[type=submit]'); ppg.wait_for_timeout(2500)
            blocked_ok = 'Are you there?' not in json.dumps(peek('s3'))
    ok('Block: after Sam blocks Pat, Pat can\'t message Sam', blocked_ok)
    # hide from the list
    close_all(ppg); js_click(ppg, '[data-myprof]'); ppg.wait_for_timeout(1200)
    if ppg.locator('#pf-listed').count():
        if ppg.locator('#pf-listed').is_checked(): ppg.locator('#pf-listed').uncheck()
        js_click(ppg, '#pf-save'); ppg.wait_for_timeout(2500)
    close_all(spg); spg.reload(); spg.wait_for_timeout(3500); js_click(spg, '[data-hq=people]'); spg.wait_for_timeout(600); js_click(spg, '[data-ptab=attendees]'); spg.wait_for_timeout(3000)
    ok('Hide: after Pat hides, Sam no longer sees Pat in the list', 'Pat Lee' not in spg.evaluate("document.querySelector('main').innerText"), spg.evaluate("document.querySelector('main').innerText")[:300])
    ok('attendees: no page errors', not serr and not perr, [serr, perr]); sctx.close(); pctx.close()
    # ---------- helper link: staff makes it, a helper with no sign-in checks someone in ----------
    set_clock('2027-01-12T15:00:00Z')
    jctx, jpg, jerr = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'), now='2027-01-12T10:00')
    js_click(jpg, '#scan-btn'); jpg.wait_for_timeout(1500); js_click(jpg, '#sheets [data-hub-mode=checkin]'); jpg.wait_for_timeout(500)
    js_click(jpg, '#sheets [data-hub-help]'); jpg.wait_for_timeout(1200)
    ok('Helper: Let Someone Help opens', top_sheet(jpg) == 'Let Someone Help', [top_sheet(jpg), sheet_text(jpg)[:200]])
    link = ''
    if top_sheet(jpg) == 'Let Someone Help':
        jpg.fill('#hlp-n', 'Rusty'); js_click(jpg, '#sheets [data-hlp-make]'); jpg.wait_for_timeout(2500)
        link = jpg.evaluate("[...document.querySelectorAll('#sheets .sheet')].pop()._url || ''")
    ok('Helper: a link is made by the relay', '?helper=' in link, [link, sheet_text(jpg)[:300]])
    jctx.close()
    if link:
        hctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True); hctx.add_init_script("try{localStorage.setItem('TEST_ROLE','none')}catch(e){}"); hpg = hctx.new_page(); herr = []
        hpg.on('pageerror', lambda e: herr.append(str(e)[:200])); hpg.route('**/*', route); hpg.on('dialog', lambda d: d.accept('3004'))
        hpg.goto(link.replace(APP.rstrip('/'), APP.rstrip('/')) + '&now=2027-01-12T10:00'); hpg.wait_for_timeout(4000)
        ok('Helper: the link opens the scanner for that session, no sign-in', hpg.locator('[data-ci-type]').count() >= 1, hpg.evaluate("document.body.innerText.slice(0,300)"))
        js_click(hpg, '[data-ci-type]'); hpg.wait_for_timeout(23000)
        ok('Helper: their check-in is saved, marked as theirs', any('3004' in json.dumps(v) and 'Rusty' in json.dumps(v) for k, v in peek('s3').items() if k.startswith('scan/')), [k for k in peek('s3') if k.startswith('scan/')])
        ok('Helper: no page errors', not herr, herr); hctx.close()
    # ---------- General Sessions survey (Top 3) with the gift card drawing ----------
    set_clock('2027-01-12T22:00:00Z')
    ctx, pg, errs = new_page(b, PUBLIC, now='2027-01-12T17:00')
    js_click(pg, '[data-hq=home]'); pg.wait_for_timeout(1500)
    opened = js_click(pg, '[data-survey="sessions"]'); pg.wait_for_timeout(2500)
    ok('Top 3 survey: opens on Tuesday afternoon with the sessions to pick', opened and pg.locator('#sheets [data-sv-pick]').count() >= 3, sheet_text(pg)[:300])
    pg.evaluate("""(()=>{ const s=[...document.querySelectorAll('#sheets .sheet')].pop(); let k=0; s.querySelectorAll('[data-sv-pick]').forEach(b=>{ if(k<3){ b.click(); k++; } });
      const one={}; s.querySelectorAll('[data-sv-one]').forEach(b=>{ const id=b.getAttribute('data-sv-one'); if(!one[id]){ one[id]=1; b.click(); } }); })()""")
    pg.wait_for_timeout(300); js_click(pg, '#sheets [data-sv-send]'); pg.wait_for_timeout(3000)
    ok('Top 3 survey: answers saved', 'Thank You' in sheet_text(pg), [sheet_text(pg)[:200], pg.evaluate("(document.querySelector('#sheets .sv-problem')||{}).textContent")])
    ok('Top 3 survey: no page errors', not errs, errs); ctx.close()
    ctx, pg, errs = new_page(b, PUBLIC, now='2027-01-14T15:00')
    js_click(pg, '[data-hq=home]'); pg.wait_for_timeout(1500); js_click(pg, '[data-survey="experience"]'); pg.wait_for_timeout(2500)
    pg.evaluate("""(()=>{ const s=[...document.querySelectorAll('#sheets .sheet')].pop(); const one={}; s.querySelectorAll('[data-sv-one]').forEach(b=>{ const id=b.getAttribute('data-sv-one'); if(!one[id] && b.offsetParent){ one[id]=1; b.click(); } });
      let k=0; s.querySelectorAll('[data-sv-pick]').forEach(b=>{ if(k<1 && b.offsetParent){ b.click(); k++; } });
      const d=s.querySelector('[data-sv-draw]'); if(d){ d.click(); } })()""")
    pg.wait_for_timeout(400)
    if pg.locator('#sheets [data-sv-email]').count(): pg.fill('#sheets [data-sv-email]', 'drawing.person@example.org')
    js_click(pg, '#sheets [data-sv-send]'); pg.wait_for_timeout(3000)
    st, d = 0, {}
    try:
        req = U.Request(RELAY + '/mymismo/staff/survey?summit=nola', headers={'origin':'http://localhost:8765','authorization':'Bearer ' + staff_tok('jo.staff@mismo.org','Jo Staff')}); d = json.loads(U.urlopen(req).read())
    except Exception as e: d = {'err': str(e)}
    ok('Drawing: the email is on the drawing list, kept apart from the answers', 'drawing.person@example.org' in d.get('drawing', []) and 'drawing.person' not in json.dumps(d.get('experience', {})), d.get('drawing'))
    ok('Survey results: the General Sessions answers are there for MISMO Media', d.get('sessions', {}).get('count', 0) >= 1, d.get('sessions', {}).get('count'))
    ctx.close()
    # ---------- workgroup reminder: follow a group, turn reminders on, the 5-minute job sends it ----------
    set_clock('2027-01-19T17:40:00Z')   # 1st & 3rd Tuesday 1-2pm ET group; reminder window 12:45-1:00 ET
    U.urlopen(U.Request(RELAY + '/__schedule', data=json.dumps({'groups': [{'name': 'Data Governance and Management COP', 'cadence': '1st & 3rd Tuesday', 'time': '1–2pm ET'}]}).encode(), method='POST'))
    ctx, pg, errs = new_page(b, PUBLIC, now='2027-01-19T12:40')
    key = 'wgdata-governance-and-management-cop'
    pg.evaluate("k => { localStorage.setItem('tools:mymismo:wg-follow', JSON.stringify([k])); }", key)
    pg.reload(); pg.wait_for_timeout(3000)
    js_click(pg, '#me-btn'); pg.wait_for_timeout(400); js_click(pg, '[data-me=settings]'); pg.wait_for_timeout(2500)
    js_click(pg, '#sheets [data-set="wgrem-on"]'); pg.wait_for_timeout(3500)
    subs = peek('s3').get('push/subs.json', {}).get('docs', {})
    mine = [s for s in subs.values() if key in (s.get('wg') or [])]
    ok('Workgroup reminders: the phone is saved with the group it follows', len(mine) >= 1, [list(subs.values())[-1:], pg.evaluate("localStorage.getItem('tools:mymismo:wg-follow')")])
    set_clock('2027-01-19T17:50:00Z'); n0 = len(peek('push')); t = tick()
    ok('Workgroup reminders: the job sends it 10 minutes before the meeting', t.get('wg', {}).get('sent', 0) >= 1 and len(peek('push')) > n0, t)
    t2 = tick(); ok('Workgroup reminders: sent once, not again 5 minutes later', t2.get('wg', {}).get('sent', 0) == 0, t2)
    ctx.close(); set_clock('')
print('\n'.join(RES))
