exec(open('/tmp/mem/e2e/base.py').read())
SCAN = r"""(label) => {
  const lum = c => { const srgb = /^color\(srgb/.test(c); const m = c.match(/[\d.]+/g); if (!m) return null; let [r,g,b,a] = m.map(Number); if (srgb) { r *= 255; g *= 255; b *= 255; } if (a === 0) return null;
    const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return { L: .2126*f(r) + .7152*f(g) + .0722*f(b), a: a === undefined ? 1 : a }; };
  const out = [];
  const root = [...document.querySelectorAll('#sheets .sheet')].pop() || document.querySelector('main');
  for (const el of root.querySelectorAll('*')) {
    if (!el.offsetParent && el.tagName !== 'BODY') continue;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1); if (!own) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    const fg = lum(cs.color); if (!fg) continue;
    let bg = null, p = el, img = false;
    while (p) { const s = getComputedStyle(p); if (s.backgroundImage && s.backgroundImage !== 'none') { img = true; break; } const l = lum(s.backgroundColor); if (l && l.a > .5) { bg = l; break; } p = p.parentElement; }
    if (img || !bg) continue;
    const hi = Math.max(fg.L, bg.L), lo = Math.min(fg.L, bg.L), cr = (hi + .05) / (lo + .05);
    if (cr < 3) out.push(label + ' | ' + el.tagName.toLowerCase() + '.' + (el.className || '').toString().split(' ')[0] + ' | ' + cr.toFixed(2) + ' | ' + el.textContent.trim().slice(0, 40));
  }
  return out;
}"""
DARK = "localStorage.setItem('mismo.portal.theme','dark');"
res = set()
def scan(pg, label):
    for x in pg.evaluate(SCAN, label): res.add(x)
    res.add('SCANNED ' + label + ' :: ' + str(pg.evaluate("(([...document.querySelectorAll('#sheets .sheet')].pop()||{}).getAttribute||(()=>'main')).call([...document.querySelectorAll('#sheets .sheet')].pop()||document.body,'aria-label')")))
def opened(pg, sel, label, wait=1800):
    if js_click(pg, sel): pg.wait_for_timeout(wait); scan(pg, label); pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch()
    for who, setup in (('staff', staff_setup('jo.staff@mismo.org', 'Jo Staff', 'admin') + ';' + DARK), ('public', PUBLIC + ';' + DARK)):
        ctx, pg, errs = new_page(b, setup)
        for page in ('home', 'agenda', 'mine', 'people', 'dash', 'explore'):
            pg.goto(APP + '?page=' + page + '&now=2027-01-12T10:20'); pg.wait_for_timeout(2500); scan(pg, who + ' ' + page)
            if page == 'agenda':
                opened(pg, '[data-open^="s:"]', who + ' session')
            if page == 'people':
                opened(pg, '[data-open^="p:"]', who + ' speaker')
            if page == 'dash':
                for sel in ('[data-trivia]', '[data-wg]', '[data-open^="sp:"]'):
                    opened(pg, sel, who + ' ' + sel)
        pg.goto(APP + '?page=dash&now=2027-01-12T10:20'); pg.wait_for_timeout(2500)
        # workgroups: open the Join a Workgroup page and one group
        def btn(attr): pg.evaluate("a => { const x = document.createElement('button'); x.setAttribute(a[0], a[1]); document.body.appendChild(x); x.click(); x.remove(); }", attr)
        btn(['data-groups', '']); pg.wait_for_timeout(3000); scan(pg, who + ' workgroups')
        for k in pg.evaluate("[...document.querySelectorAll('#sheets [data-wg]')].slice(0,40).map(b=>b.getAttribute('data-wg'))")[::6]:
            pg.evaluate("k => document.querySelector('#sheets [data-wg=\"'+k+'\"]').click()", k); pg.wait_for_timeout(2200); scan(pg, who + ' wg ' + k)
            pg.evaluate("(()=>{const b=[...document.querySelectorAll('#sheets [data-sheet-back]')].pop(); b && b.click()})()"); pg.wait_for_timeout(600)
        pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(300)
        for spk in ('xactus', 'fico', 'sagent', 'optimal-blue'):
            btn(['data-open', 'sp:' + spk]); pg.wait_for_timeout(1500); scan(pg, who + ' sponsor ' + spk); pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(300)
        js_click(pg, '#me-btn'); pg.wait_for_timeout(400); js_click(pg, '[data-me=settings]'); pg.wait_for_timeout(1800); scan(pg, who + ' settings')
        pg.evaluate("[...document.querySelectorAll('[data-sheet-close]')].forEach(x=>x.click())"); pg.wait_for_timeout(300)
        if who == 'staff':
            js_click(pg, '#scan-btn'); pg.wait_for_timeout(1500); scan(pg, 'staff scanner')
            opened(pg, '#sheets [data-attend]', 'staff attendance now', 2500)
        ctx.close()
print('\n'.join(sorted(res)))
