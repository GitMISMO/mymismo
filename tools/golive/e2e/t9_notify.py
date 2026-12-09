exec(open('/tmp/mem/e2e/base.py').read())
import urllib.request as U, datetime
def subs(): return (peek('s3').get('push/subs.json') or {}).get('docs', {})
with sync_playwright() as p:
    b = p.chromium.launch()
    # ---- staff: signed in for the summit on their own; no attendee sign-in row ----
    n0 = len(peek('mail'))
    ctx, pg, errs = new_page(b, staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin'))
    pg.wait_for_timeout(2000)
    ok('Staff: signed in for the summit on opening, with no emailed code', len(peek('mail')) == n0 and pg.evaluate("Object.keys(localStorage).some(k=>/att:/.test(k) && /token/.test(localStorage.getItem(k)))"))
    js_click(pg, '#me-btn'); pg.wait_for_timeout(400); js_click(pg, '[data-me=settings]'); pg.wait_for_timeout(2500)
    t = sheet_text(pg)
    ok('Settings (staff): no Summit Attendees sign-in row', 'Sign in with your registration email' not in t and pg.locator('#sheets [data-set="att-in"]').count() == 0, t[:400])
    ok('Settings (staff): shown as signed in for the summit', 'Signed in as a summit attendee' in t, t[:300])
    ok('Settings: no My Schedule section', 'sessions starred' not in t and 'starred\n' not in t.split('Notifications')[0], t)
    # ---- Turn On Notifications: one tap, everything on ----
    ok('Settings: Turn On Notifications row while everything is off', pg.locator('#sheets [data-set="push-all"]').count() == 1, t[:800])
    js_click(pg, '#sheets [data-set="push-all"]'); pg.wait_for_timeout(3500)
    mine = [s for s in subs().values() if s.get('news')]
    e = mine[-1] if mine else {}
    ok('Turn On: summit alerts, news, workgroup and session reminders all saved for the phone', e.get('summit') == 'nola' and e.get('news') is True and isinstance(e.get('wg'), list) and isinstance(e.get('ses'), list), e)
    t = sheet_text(pg)
    ok('Turn On: every switch shows On', t.count('On. ') >= 3 and 'Session Reminders' in t and pg.locator('#sheets [data-set="push-all"]').count() == 0 and pg.locator('#sheets .tgl.on').count() >= 4, [pg.locator('#sheets .tgl.on').count(), t[:900]])
    # ---- star a session: the list goes to the relay with the right time ----
    close = "[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"
    pg.evaluate(close); pg.wait_for_timeout(300)
    js_click(pg, '[data-hq=agenda]'); pg.wait_for_timeout(1500)
    star = pg.evaluate("(()=>{const b=[...document.querySelectorAll('.star[data-star]')].find(x=>x.getAttribute('aria-pressed')!=='true'); if(!b) return ''; b.click(); return b.getAttribute('data-star');})()")
    pg.wait_for_timeout(4500)
    e = [s for s in subs().values() if s.get('news')][-1]
    info = pg.evaluate("id => { const c = document.querySelector('.star[data-star=\"'+CSS.escape(id)+'\"]').closest('.card, .sess, article, li, a, div'); return (c.closest('[data-open]')||c).innerText; }", star) if star else ''
    if 'sessions:' not in str(info): pass
    ok('Starring a session sends it to the relay', star and len(e.get('ses', [])) == 1, [star, e.get('ses')])
    if star and e.get('ses'):
        x = e['ses'][0]; local = datetime.datetime.utcfromtimestamp(x['at'] / 1000) - datetime.timedelta(hours=6)   # New Orleans in January: UTC-6
        shown = local.strftime('%I:%M').lstrip('0') + (' AM' if local.hour < 12 else ' PM')
        ok('The session time is right (New Orleans time, as shown on its card)', local.strftime('%Y-%m-%d') >= '2027-01-11' and local.strftime('%Y-%m-%d') <= '2027-01-14' and shown in info and x['t'] in info, [x, shown, local.isoformat(), info[:200]])
        # ---- 8 minutes before: the reminder goes out ----
        set_clock(datetime.datetime.utcfromtimestamp(x['at'] / 1000 - 8 * 60).strftime('%Y-%m-%dT%H:%M:%SZ'))
        n0 = len(peek('push')); r = tick()
        ok('8 minutes before the session: the reminder is sent', len(peek('push')) > n0, r)
        set_clock('')
    # ---- turn Session Reminders off: the others stay on ----
    js_click(pg, '#me-btn'); pg.wait_for_timeout(400); js_click(pg, '[data-me=settings]'); pg.wait_for_timeout(2000)
    js_click(pg, '#sheets [data-set="sesrem-off"]'); pg.wait_for_timeout(3000)
    e = [s for s in subs().values() if s.get('news')][-1]
    ok('Session Reminders off: removed from the phone, other switches kept', 'ses' not in e and e.get('summit') == 'nola' and e.get('news') is True, e)
    ok('staff: no page errors', not errs, errs); ctx.close()
    # ---- attendee phone: the one-time card on My Dashboard ----
    ctx, pg, errs = new_page(b, PUBLIC)
    pg.goto(APP + '?page=dash&now=2027-01-12T10:20'); pg.wait_for_timeout(3500)
    ok('My Dashboard: Turn On Notifications card', pg.locator('[data-push-all]').count() == 1)
    js_click(pg, '[data-push-no]'); pg.wait_for_timeout(800)
    ok('Not Now hides it', pg.locator('[data-push-all]').count() == 0)
    pg.reload(); pg.wait_for_timeout(3000)
    ok('...and it stays hidden', pg.locator('[data-push-all]').count() == 0)
    # ---- My Schedule page has Clear My Schedule ----
    pg.goto(APP + '?page=agenda&now=2027-01-12T10:20'); pg.wait_for_timeout(3000)
    pg.evaluate("(()=>{const b=document.querySelector('.star[data-star]'); b&&b.click()})()"); pg.wait_for_timeout(500)
    js_click(pg, '[data-hq=mine]'); pg.wait_for_timeout(1500)
    ok('My Schedule: Clear My Schedule button', pg.locator('[data-mine-clear]').count() == 1, pg.evaluate("document.querySelector('main').innerText.slice(0,300)"))
    js_click(pg, '[data-mine-clear]'); pg.wait_for_timeout(300); js_click(pg, '[data-mine-clear]'); pg.wait_for_timeout(800)
    ok('Clear My Schedule (tap twice): cleared', pg.evaluate("JSON.parse(localStorage.getItem('tools:mymismo:schedule:nola')||'[]').length") == 0)
    # ---- sponsors whose site can't be pictured get the website card ----
    pg.evaluate("(()=>{const a=document.createElement('button');a.setAttribute('data-open','sp:fico');document.body.appendChild(a);a.click();a.remove();})()"); pg.wait_for_timeout(1500)
    ok('FICO: website window with its logo and address', pg.locator('#sheets .pk-fall').count() == 1 and 'fico.com' in sheet_text(pg), sheet_text(pg)[:300])
    pg.evaluate(close); pg.wait_for_timeout(300)
    pg.evaluate("(()=>{const a=document.createElement('button');a.setAttribute('data-open','sp:xactus');document.body.appendChild(a);a.click();a.remove();})()"); pg.wait_for_timeout(1500)
    ok('A sponsor with a picture still shows its picture', pg.locator('#sheets .pk-shot img[data-peek]').count() == 1 and pg.locator('#sheets .pk-fall').count() == 0)
    ok('attendee: no page errors', not errs, errs); ctx.close()
print('\n'.join(RES))
