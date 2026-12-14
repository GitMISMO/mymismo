#!/usr/bin/env python3
"""MyMISMO's certification programs, certified provider pages and home-page pictures.

0. Programs: each organization certification's directory page on the website (eClose, RON, eVault, Product, FRAME
   Advisory Partner, Certified Consultant) lists who holds it, with logo and profile page. Written to
   data/programs.json, so the app's Certifications page shows every program with everyone certified in it.

1. Providers: for every company in the certification feeds (resources.mismo.org/certified/new-certifications.json and
   providers.json, published by the Certification Management System), reads its page on the website
   (www.mismo.org/standards-resources/<slug>) and writes data/providers.json: name, tagline, logo, website, the
   certifications held (with their badges) and About. The app shows these in place, exactly as the website says.
2. Pictures: a small picture of each summit sponsor's and certified provider's home page, saved as
   data/peeks/<host>.jpg (600 x 450), so the app shows it at once instead of waiting for it to be made.
   The pictures come from a public screenshot service (s0.wp.com/mshots), asked again until the real picture is ready.
   A few sites block that service; their pictures were captured by hand and are listed in index['_kept'] (host, or
   host-<last part of the page's address> for one page of a site), and this job leaves them alone.

A page or picture that can't be read keeps its last good copy. Run by .github/workflows/guide.yml.
Usage: python3 tools/build_providers.py [--provider-html saved.html]   (the second form only checks the parser)
"""
import io, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(__file__))
from build_guide import Tree, clean_url, write  # noqa: E402

UA = {'User-Agent': 'Mozilla/5.0 (MyMISMO; +https://resources.mismo.org/mymismo/)'}
FEEDS = 'https://resources.mismo.org/certified/'
SR = 'https://www.mismo.org/standards-resources/'
OC = SR + 'certification/organization-certifications/'
# key, the directory page that lists who holds it, the page about the certification
PROGRAMS = [('ron', 'ron-certified-providers', 'ron'), ('eclose', 'eclosing-certified-providers', 'eclose'),
            ('evault', 'evault-certified-providers', 'evault'), ('product', 'certified-product-providers', 'product'),
            ('frame-advisory-partner', 'frame-advisory-partners', 'frame-advisory-partner'),
            ('certified-consultant', 'certified-consultants', 'certified-consultant')]


def get(url, timeout=30, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        b = r.read()
        return b if raw else b.decode('utf-8', 'replace')


def parse_provider(html, slug):
    t = Tree(); t.feed(html); root = t.root
    hero = None
    for h1 in root.find_all(lambda x: x.tag == 'h1'):
        box = h1.parent
        if box.find(lambda x: x.tag == 'a' and x.text().lower().startswith('visit')) is not None:
            hero = box; break
    if hero is None:
        return None
    base = 'https://www.mismo.org/standards-resources/'
    h1 = hero.find(lambda x: x.tag == 'h1')
    sub = hero.find(lambda x: x.tag == 'p' and 'data-sub' in x.attrs)
    visit = hero.find(lambda x: x.tag == 'a' and x.text().lower().startswith('visit'))
    logo_img = None
    if hero.parent is not None:
        for sib in hero.parent.elems():
            if sib is not hero:
                logo_img = sib.find(lambda x: x.tag == 'img') or logo_img
    p = {'slug': slug, 'name': h1.text(), 'tagline': sub.text() if sub is not None else '',
         'website': clean_url(visit.attrs.get('href'), base) if visit is not None else '',
         'logo': clean_url(logo_img.attrs.get('src'), base) if logo_img is not None else '',
         'tags': [s.text() for s in hero.find_all(lambda x: x.tag == 'span') if s.text()],
         'certs': [], 'about': []}
    held = root.find(lambda x: x.tag == 'h2' and x.text().lower().startswith('certifications held'))
    if held is not None:
        for a in held.parent.find_all(lambda x: x.tag == 'a'):
            img = a.find(lambda x: x.tag == 'img'); divs = [d.text() for d in a.find_all(lambda x: x.tag == 'div') if d.text()]
            if divs:
                p['certs'].append({'title': divs[0], 'badge': clean_url(img.attrs.get('src'), base) if img is not None else '', 'url': clean_url(a.attrs.get('href'), base)})
    about = root.find(lambda x: x.tag == 'h2' and x.text().lower().startswith('about'))
    if about is not None:
        p['aboutTitle'] = about.text()
        p['about'] = [x.text() for x in about.parent.elems() if x.tag == 'p' and x.text()]
    return p


def parse_directory(html):
    """A directory page: its title, and each a.mismo-provider-card (logo, name, profile slug)."""
    t = Tree(); t.feed(html); root = t.root
    h1s = [h for h in root.find_all(lambda x: x.tag == 'h1') if h.text()]
    title = h1s[1].text() if len(h1s) > 1 else (h1s[0].text() if h1s else '')
    members = []
    # cards are a.mismo-provider-card on most pages; FRAME's page has the same card without the class
    for a in root.find_all(lambda x: x.tag == 'a' and ('mismo-provider-card' in x.classes() or (
            x.find(lambda y: y.tag == 'img') is not None and 'view profile' in x.text().lower()))):
        spans = [x for x in a.elems() if x.tag == 'span']
        name = next((x.text() for x in spans if x.text() and not x.text().lower().startswith('view profile')), '')
        img = a.find(lambda x: x.tag == 'img')
        slug = (a.attrs.get('href') or '').split('?')[0].rstrip('/').rsplit('/', 1)[-1]
        if name and re.match(r'^[a-z0-9-]+$', slug):
            members.append({'name': name, 'slug': slug, 'logo': clean_url(img.attrs.get('src'), SR) if img is not None else ''})
    return {'title': re.sub(r'\s+', ' ', title), 'members': members}


def program_blurb(html):
    t = Tree(); t.feed(html); root = t.root
    h1s = [h for h in root.find_all(lambda x: x.tag == 'h1') if h.text()]
    title = h1s[1].text() if len(h1s) > 1 else (h1s[0].text() if h1s else '')
    p = next((x.text() for x in root.find_all(lambda x: x.tag == 'p') if len(x.text()) > 70), '')
    return re.sub(r'\s+', ' ', title), p


def host_of(url):
    try:
        return urllib.parse.urlparse(url).hostname.replace('www.', '') if url else ''
    except Exception:
        return ''


PAGES = [('mismo-link', 'https://www.mismo.org/standards-resources/mismo-link')]
BAD_PAGE = re.compile(r'security verification|forbidden|access denied|been blocked|seeing this page|not a bot|network appears|'
                      r'security check|just a moment|attention required|page not found|\b404\b|enable javascript|unusual traffic|'
                      # Jonna, Dec 13, 2026: Sagent's picture was Cloudflare's "Web server is returning an unknown error" (520)
                      r'web server is returning|server is down|error code:? ?\d{3}|bad gateway|service unavailable|gateway time-?out|'
                      r'origin (web )?server|connection timed out|internal server error|temporarily unavailable', re.I)


def bad_picture(im):
    """True when the picture is a bot check, an error page, or a blank or still-loading page rather than the home page.
    Reads the words on it (tesseract, when the machine has it) and how much of it is plain white."""
    g = im.convert('L').resize((60, 45))
    px = list(g.getdata())
    white = sum(1 for p in px if p > 242) / float(len(px))
    words = ''
    if shutil.which('tesseract'):
        try:
            buf = io.BytesIO(); im.convert('RGB').save(buf, 'PNG')
            words = subprocess.run(['tesseract', 'stdin', 'stdout'], input=buf.getvalue(), capture_output=True, timeout=60).stdout.decode('utf-8', 'ignore')
            words = re.sub(r'\s+', ' ', words).strip()
        except Exception:
            words = ''
        if BAD_PAGE.search(words):
            return True
        return len(words) < 12 and white > 0.85
    return white > 0.97


_PW = {}
CLOSE_POPUPS = r"""
() => {
  const vw = innerWidth, vh = innerHeight;
  /* Jonna, Dec 13, 2026: Dark Matter's picture still had its cookie bar, a chat box and the page dimmed behind them.
     Cookie tools often live in shadow roots, so every root is searched; the most private choice is pressed when there is one. */
  const roots = [document];
  for (let i = 0; i < roots.length && i < 400; i++) for (const el of roots[i].querySelectorAll('*')) if (el.shadowRoot) roots.push(el.shadowRoot);
  const all = sel => roots.flatMap(r => [...r.querySelectorAll(sel)]);
  const words = /^(close|dismiss|no thanks|not now|maybe later|reject|reject all|reject all cookies|reject cookies|decline|decline all|deny|deny all|only necessary|necessary only|strictly necessary only|use necessary cookies only|essential only|only essential|accept essentials only|continue without accepting|×|✕|x)$/i;
  for (const el of all('button, [role=button], [aria-label]:not(a[href]), a[role=button]')) {
    const t = (el.getAttribute('aria-label') || el.textContent || '').trim().replace(/\s+/g, ' ');
    const r = el.getBoundingClientRect();
    if (r.width && r.height && words.test(t)) { try { el.click(); } catch (e) {} }
  }
  const tool = /onetrust|cookie|consent|gdpr|usercentrics|truste|osano|cookiebot|cky-|termly|iubenda|didomi|qc-cmp|hs-banner|hubspot-messages|drift|intercom|livechat|zendesk|qualified|chat-?widget|chatbot|tidio|crisp|olark|hs-web-interactives|ot-sdk/i;
  /* anything still floating over the page (a dialog, a cookie bar, a chat bubble, a sign-up box, a dimming layer) is taken away */
  for (const el of all('*')) {
    if (!el.isConnected) continue;
    const cs = getComputedStyle(el), tag = el.tagName, r = el.getBoundingClientRect();
    const named = tool.test((typeof el.className === 'string' ? el.className : '') + ' ' + el.id + ' ' + tag);
    const floating = cs.position === 'fixed' || cs.position === 'sticky' || el.getAttribute('role') === 'dialog' || el.getAttribute('aria-modal') === 'true';
    if (!floating && !(named && tag !== 'HTML' && tag !== 'BODY' && r.height < vh)) continue;
    if (!named && (tag === 'HEADER' || tag === 'NAV' || el.closest('header, nav'))) continue;    /* keep the site's own menu bar */
    if (!named && r.top <= 2 && r.height < vh * 0.2 && r.width > vw * 0.8 && !/cookie|consent|banner|alert|notice|promo/i.test((typeof el.className === 'string' ? el.className : '') + ' ' + el.id)) continue;
    el.remove();
  }
  /* a cookie notice that isn't floating: the box holding the words, if it sits low on the page */
  for (const el of all('div, section, aside, form')) {
    if (!el.isConnected || el.children.length > 40) continue;
    const t = (el.textContent || '').replace(/\s+/g, ' ');
    if (t.length < 600 && /we use cookies|this (web)?site uses cookies|cookie (policy|settings|preferences)|manage cookies|accept all cookies|allow all/i.test(t) && el.getBoundingClientRect().top > vh * 0.45) el.remove();
  }
  for (const f of all('iframe')) { const r = f.getBoundingClientRect(); if (r.width < 520 && r.top > vh * 0.4) f.remove(); }   /* chat boxes */
  for (const el of [document.documentElement, document.body]) { el.style.overflow = 'auto'; el.style.filter = 'none'; el.style.opacity = '1'; }
  window.scrollTo(0, 0);
}
"""


def shoot(url):
    """A 1200 x 900 picture of url taken by our own browser now, with pop-ups closed; None if it can't be taken."""
    try:
        if 'ctx' not in _PW:
            from playwright.sync_api import sync_playwright
            _PW['pw'] = sync_playwright().start()
            _PW['b'] = _PW['pw'].chromium.launch()
            _PW['ctx'] = _PW['b'].new_context(viewport={'width': 1200, 'height': 900}, locale='en-US', timezone_id='America/Chicago',
                                              user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36')
        pg = _PW['ctx'].new_page()
        try:
            resp = pg.goto(url, wait_until='domcontentloaded', timeout=45000)
            if resp is not None and resp.status >= 400:   # an error page (e.g. Cloudflare's 520) is never a site's picture
                print('  the site answered our browser with an error:', url, resp.status)
                return 'BAD'
            try:
                pg.wait_for_load_state('networkidle', timeout=15000)
            except Exception:
                pass
            pg.wait_for_timeout(3500)                 # pop-ups usually arrive a moment after the page
            pg.keyboard.press('Escape')
            pg.evaluate(CLOSE_POPUPS)
            pg.wait_for_timeout(800)
            pg.evaluate(CLOSE_POPUPS)                 # some close one box and open another
            pg.wait_for_timeout(500)
            try:
                txt = pg.inner_text('body', timeout=5000)[:4000]
            except Exception:
                txt = ''
            if BAD_PAGE.search(txt[:1500]) and len(txt) < 3000:   # a short page saying error or bot check, not a home page
                print('  the page our browser got is an error or bot check:', url)
                return 'BAD'
            return pg.screenshot(type='png')
        finally:
            pg.close()
    except Exception as e:
        print('  our browser could not take the picture:', url, str(e)[:160])
        return None


def peek(url, out_dir, index, name=None):
    """Save a 600x450 picture of url's home page; True when saved (or already fresh, under a week old).
    A site that shows a bot check or an error instead of its home page is recorded in index['_blocked'] and gets no
    picture (the app shows none for it); it's tried again after a week."""
    host = name or host_of(url)   # a page other than a home page is saved under its own name
    if not host or not re.match(r'^[a-z0-9.-]+$', host):
        return False
    blocked = index.setdefault('_blocked', {})
    path = os.path.join(out_dir, host + '.jpg')
    if host in index.get('_kept', {}) and os.path.exists(path):   # captured by hand (the site blocks the screenshot service)
        return True
    ours = index.setdefault('_ours', {})   # pictures our own browser took; one from the screenshot service is tried again next run
    if os.path.exists(path) and host in ours and time.time() - index.get(host, 0) < 3 * 86400:   # every 3 days (was 7), so a holiday banner goes soon after the holiday
        return True
    from PIL import Image
    # Jonna, Dec 5, 2026 ("I don't think this is right": NORTA's picture showed a bus and a holiday-gift ad, Audubon's a
    # Thanksgiving pop-up on Dec 5): pictures are taken by our own browser here, today, with pop-ups closed. The old
    # screenshot service kept its own copies for weeks; it's used only when our browser can't open the page.
    b = shoot(url)
    if b == 'BAD':
        b = None
        # a site that's only down for now keeps the good picture it already has (Jonna, Dec 13, 2026)
        if os.path.exists(path) and host in index and host not in blocked:
            try:
                if not bad_picture(Image.open(path)):
                    print('  kept its last good picture:', host); return True
            except Exception:
                pass
    if b:
        im = Image.open(io.BytesIO(b))
        if not bad_picture(im):
            blocked.pop(host, None)
            im = im.convert('RGB').resize((600, 450), Image.LANCZOS)
            os.makedirs(out_dir, exist_ok=True)
            im.save(path, 'JPEG', quality=78, optimize=True, progressive=True)
            index[host] = int(time.time()); ours[host] = 1
            return True
        print('  our browser got a bot check or error page:', host)
    if host in blocked and time.time() - blocked[host] < 7 * 86400:   # the screenshot service is tried again after a week
        return False
    src = 'https://s0.wp.com/mshots/v1/' + urllib.parse.quote(url, safe='') + '?w=1200&h=900'
    for n in range(8):
        try:
            b = get(src + ('&r=%d' % n if n else ''), timeout=40, raw=True)
            im = Image.open(io.BytesIO(b))
            if im.width >= 1000:
                if bad_picture(im):
                    print('  not the home page (bot check or error):', host)
                    if os.path.exists(path) and host in index and host not in blocked:
                        try:
                            if not bad_picture(Image.open(path)):
                                print('  kept its last good picture:', host); return True
                        except Exception:
                            pass
                    blocked[host] = int(time.time()); index.pop(host, None)
                    if os.path.exists(path):
                        os.remove(path)
                    return False
                blocked.pop(host, None)
                im = im.convert('RGB').resize((600, 450), Image.LANCZOS)
                os.makedirs(out_dir, exist_ok=True)
                im.save(path, 'JPEG', quality=78, optimize=True, progressive=True)
                index[host] = int(time.time())
                return True
        except Exception as e:
            print('  picture try', n, host, e)
        time.sleep(5)
    return False


def recheck(out_dir, index):
    """Check the pictures already saved (made before this check existed) and drop any that aren't a home page."""
    from PIL import Image
    blocked = index.setdefault('_blocked', {})
    for f in sorted(os.listdir(out_dir)) if os.path.isdir(out_dir) else []:
        if not f.endswith('.jpg'):
            continue
        host = f[:-4]
        if host in index.get('_kept', {}):
            continue
        try:
            bad = bad_picture(Image.open(os.path.join(out_dir, f)))
        except Exception:
            bad = True
        if bad:
            print('  dropped (not the home page):', host)
            os.remove(os.path.join(out_dir, f)); index.pop(host, None); blocked[host] = int(time.time())


def main(argv):
    opts = dict(zip(argv[::2], argv[1::2]))
    if '--directory-html' in opts:
        d = parse_directory(open(opts['--directory-html'], encoding='utf-8').read())
        print(json.dumps(d, indent=1))
        return 0 if len(d['members']) >= 3 and d['title'] else 1
    if '--provider-html' in opts:
        p = parse_provider(open(opts['--provider-html'], encoding='utf-8').read(), 'test')
        ok = p and p['name'] and p['website'] and p['certs'] and p['about']
        print(json.dumps(p, indent=1))
        return 0 if ok else 1
    failed = 0
    new = json.loads(get(FEEDS + 'new-certifications.json'))
    prov = json.loads(get(FEEDS + 'providers.json'))
    slugs = []
    for c in new.get('certifications', []) + prov.get('providers', []):
        s = c.get('slug')
        if s and re.match(r'^[a-z0-9-]+$', s) and s not in slugs:
            slugs.append(s)
    # the programs and everyone in them
    try:
        prevp = {p['key']: p for p in json.load(open('data/programs.json', encoding='utf-8')).get('programs', [])}
    except Exception:
        prevp = {}
    progs = []
    for key, directory, about in PROGRAMS:
        try:
            d = parse_directory(get(SR + directory))
            ttl, blurb = program_blurb(get(OC + about))
            if not d['members']:
                raise ValueError('no members')
            progs.append({'key': key, 'title': ttl or d['title'], 'blurb': blurb, 'about': OC + about, 'directory': SR + directory, 'members': d['members']})
        except Exception as e:
            print('program', key, e)
            if key in prevp:
                progs.append(prevp[key])
        time.sleep(0.5)
    if len(progs) >= 4:
        write('data/programs.json', {'source': SR + 'certification', 'programs': progs}, 'Certification programs')
    else:
        print('Fewer than 4 certification programs could be read; nothing written.', file=sys.stderr); failed = 1
    for pg in progs:
        for m in pg['members']:
            if m['slug'] not in slugs:
                slugs.append(m['slug'])
    try:
        prev = json.load(open('data/providers.json', encoding='utf-8')).get('providers', {})
    except Exception:
        prev = {}
    out = {}
    for s in slugs:
        try:
            p = parse_provider(get('https://www.mismo.org/standards-resources/' + s), s)
        except Exception as e:
            p = None; print('provider page', s, e)
        if p and p['name']:
            out[s] = p
        elif s in prev:
            out[s] = prev[s]
        time.sleep(0.5)
    if len(out) >= 10:
        write('data/providers.json', {'source': 'https://www.mismo.org/standards-resources/', 'providers': out}, 'Certified providers')
    else:
        print('Fewer than 10 provider pages could be read; nothing written.', file=sys.stderr); failed = 1
    # pictures: sponsors of every summit in the agenda, and the providers' websites
    sites = [p.get('website') for p in out.values() if p.get('website')]
    try:
        ag = json.loads(get('https://resources.mismo.org/summit-agenda/agenda.json'))
        for s in ag.get('summits', {}).values():
            m = re.match(r'^(\d{4})\s+(\w+)', s.get('name', ''))
            if not m:
                continue
            try:
                sp = json.loads(get('https://resources.mismo.org/sponsors/%s-%s.json' % (m.group(2).lower(), m.group(1))))
                sites += [x.get('url') for x in sp.get('sponsors', []) if x.get('url')]
            except Exception:
                pass
    except Exception as e:
        print('agenda', e)
    # the companies on the website agenda's "Sponsored by" and "Powered by" plates (workgroup sponsors like Cotality and
    # Asurity, MISMO Link's Viant Eye): their sponsor pop-ups show a picture of their website too (Jonna, Nov 27, 2026)
    try:
        sites += [t.get('url') for t in json.load(open('data/agenda-tags.json', encoding='utf-8')).get('tags', []) if (t.get('url') or '').startswith('https://')]
    except Exception as e:
        print('agenda tags', e)
    guide_pages = []
    # the restaurants and things to do on Explore (from the Hotel and Travel guide): their home pages
    try:
        for sec in json.load(open('data/guide.json', encoding='utf-8')).get('sections', []):
            for c in sec.get('cards', []):
                u = c.get('url') or ''
                if u.startswith('https://') and host_of(u):
                    sites.append('https://' + urllib.parse.urlsplit(u).netloc + '/')
                    # Jonna, Dec 5, 2026: a card that links to one page of a site (the St. Charles Streetcar's NORTA page)
                    # gets a picture of that page, not of the site's home page (NORTA's home page showed a bus and a
                    # holiday-gift ad); saved as host-<last part of the address>, which the app looks for first
                    seg = urllib.parse.urlsplit(u).path.rstrip('/').split('/')[-1]
                    if seg and re.match(r'^[a-z0-9-]+$', seg):
                        guide_pages.append((host_of(u) + '-' + seg, u))
    except Exception as e:
        print('guide places', e)
    try:
        index = json.load(open('data/peeks/index.json', encoding='utf-8'))
    except Exception:
        index = {}
    if not index.get('_checked'):
        recheck('data/peeks', index); index['_checked'] = 1
    seen = set(); made = 0
    for u in sites:
        h = host_of(u)
        if not h or h in seen:
            continue
        seen.add(h)
        if peek(u, 'data/peeks', index):
            made += 1
    # pages the app shows beside sessions (MISMO Link Office Hours shows the MISMO Link page), and the guide's one-page links
    for name, u in PAGES + guide_pages:
        if peek(u, 'data/peeks', index, name):
            made += 1
    os.makedirs('data/peeks', exist_ok=True)
    with open('data/peeks/index.json', 'w', encoding='utf-8') as f:
        json.dump(index, f, indent=1, sort_keys=True); f.write('\n')
    print('Pictures ready:', made, 'of', len(seen))
    return failed


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
