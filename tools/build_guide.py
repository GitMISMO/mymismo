#!/usr/bin/env python3
"""Build MyMISMO's Hotel and Travel guide, and the summit's welcome, from the website.

Reads the public page https://www.mismo.org/events/hotel (kept by the website's Claude in Higher Logic) and writes
data/guide.json, so the app always says exactly what the website says: the venue, the room block and its booking
link, getting here and around, what to expect, where to eat and things to do.

Run by .github/workflows/guide.yml every morning, on any change to this file, and by hand (Run workflow).
If the page can't be read, or comes back without its venue and cards, nothing is written: the app keeps the last
good guide and the job fails, so the Failure Watcher sees it.

It also reads https://www.mismo.org/events/summit for the summit's welcome on MyMISMO's summit Home: the title and
subtitle (The Next Chapter Starts in New Orleans; New Orleans. New Ideas. Lasting Change.), the paragraphs under
them, At a Glance and the Register Now link, into data/event.json. Each page is checked on its own; one that can't
be read keeps its last good copy.

And it reads https://www.mismo.org/events/agenda for the logos the website shows on sessions ("Sponsored by",
"Presented by", "Powered by"), with each one's day, start time and title, into data/agenda-tags.json, so the app
tags the same sessions the website does (MISMO Link Office Hours, sponsored workgroups and breaks), plus each
group's "Learn More About This Group" video, which the app plays in place.

Usage: python3 tools/build_guide.py [--html saved.html] [--out data/guide.json] [--summit-html saved.html] [--event-out data/event.json] [--agenda-html saved.html] [--tags-out data/agenda-tags.json]
"""
import http.client, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

URL = 'https://www.mismo.org/events/hotel'
SUMMIT_URL = 'https://www.mismo.org/events/summit'
AGENDA_URL = 'https://www.mismo.org/events/agenda'
GROUPS_URL = 'https://www.mismo.org/get-involved/participate-in-a-mismo-workgroup'
EDU_URL = 'https://www.mismo.org/events-education/educational-offerings'
ABOUT_URL = 'https://www.mismo.org/about-mismo'
LEADERSHIP_URL = 'https://www.mismo.org/mismo-leadership'
SCHEDULE_URL = 'https://www.mismo.org/get-involved/meeting-schedule'
MEMBERSHIP_URL = 'https://www.mismo.org/membership'
IIF_URL = 'https://www.mismo.org/membership/iif'
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs), parent, []

    def text(self):
        out = []
        for k in self.kids:
            out.append(k if isinstance(k, str) else ('' if k.tag in ('script', 'style', 'svg') else k.text()))
        return re.sub(r'\s+', ' ', ' '.join(out)).strip()

    def elems(self):
        return [k for k in self.kids if isinstance(k, Node)]

    def find_all(self, pred):
        found = []
        for k in self.elems():
            if pred(k):
                found.append(k)
            found.extend(k.find_all(pred))
        return found

    def find(self, pred):
        r = self.find_all(pred)
        return r[0] if r else None

    def classes(self):
        return (self.attrs.get('class') or '').split()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('root', [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.kids.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if data.strip():
            self.cur.kids.append(data)


def clean_url(u, base='https://www.mismo.org/events/'):
    u = (u or '').strip()
    if u and not re.match(r'^[a-z]+:', u, re.I) and not u.startswith('#'):
        u = urllib.parse.urljoin(base, u)
    return u if re.match(r'^https://[^\s"<>]+$', u) else '' if re.match(r'^https://[^\s"<>]+$', u) else ''


def card(n):
    """A .mismo-grid-card: kind and distance (two spans), name (h3), then its paragraphs; a link when it is an <a>."""
    spans = [s.text() for s in n.find_all(lambda x: x.tag == 'span')]
    h3 = n.find(lambda x: x.tag == 'h3')
    ps = [p.text() for p in n.find_all(lambda x: x.tag == 'p') if p.text()]
    c = {'name': h3.text() if h3 else ''}
    if len(spans) >= 2:
        c['kind'], c['distance'] = spans[0], spans[1]
    elif spans:
        c['kind'] = spans[0]
    if n.tag == 'a':
        c['url'] = clean_url(n.attrs.get('href'))
        if ps:
            c['address'] = ps[0]
        if len(ps) > 1:
            c['text'] = ' '.join(ps[1:])
    else:
        c['text'] = '\n\n'.join(ps)
    return c


def build(html):
    t = Tree()
    t.feed(html)
    root = t.root
    out = {'source': URL}
    # The site's own header can carry an h1 of its own, so the hero is the h1 whose box holds the dates and venue line.
    heroes = [h.parent for h in root.find_all(lambda x: x.tag == 'h1')
              if h.parent.find(lambda x: x.tag == 'span' and x.parent.tag == 'p')]
    if heroes:
        hero = heroes[0]
        ps = [p for p in hero.elems() if p.tag == 'p']
        if ps:
            out['summit'] = ps[0].text()
        spans = [s.text() for s in hero.find_all(lambda x: x.tag == 'span' and x.parent.tag == 'p')]
        if spans:
            out['dates'] = spans[0]
            if len(spans) > 1:
                out['venue'] = spans[1]
        addr = [p.text() for p in ps if re.search(r'\d{5}', p.text())]
        if addr:
            out['address'] = addr[0]
    book = root.find(lambda x: x.tag == 'a' and 'book your room' in x.text().lower())
    if book is not None:
        out['book'] = clean_url(book.attrs.get('href'))
    sections = []
    for h2 in root.find_all(lambda x: x.tag == 'h2'):
        box = h2.parent
        sibs = box.elems()
        i = sibs.index(h2)
        eyebrow = sibs[i - 1].text() if i > 0 and sibs[i - 1].tag == 'p' else ''
        intro = next((s.text() for s in sibs[i + 1:] if s.tag == 'p' and s.text()), '')
        cards = [card(c) for c in box.find_all(lambda x: 'mismo-grid-card' in x.classes())]
        cards = [c for c in cards if c.get('name')]
        notes = [s.text() for s in sibs[i + 1:] if s.tag == 'p' and s.text() and s.text() != intro]
        sec = {'id': re.sub(r'[^a-z0-9]+', '-', eyebrow.lower()).strip('-') or re.sub(r'[^a-z0-9]+', '-', h2.text().lower()).strip('-'),
               'eyebrow': eyebrow, 'title': h2.text(), 'intro': intro, 'cards': cards}
        if notes:
            sec['note'] = notes[-1]
        rb = box.find(lambda x: x.tag == 'h3' and x.find(lambda y: False) is None and 'reserve' in x.text().lower())
        if rb is not None:
            rbox = rb.parent
            rps = [p.text() for p in rbox.elems() if p.tag == 'p' and p.text()]
            sec['roomBlock'] = {'eyebrow': rps[0] if rps else '', 'title': rb.text(), 'text': ' '.join(rps[1:])}
        if cards or sec.get('roomBlock'):
            sections.append(sec)
    out['sections'] = sections
    # If the hero couldn't be read, the room block names the hotel and the dates.
    rb = next((x['roomBlock'] for x in sections if x.get('roomBlock')), None)
    venue = next((x for x in sections if x['id'] == 'the-venue'), None)
    if venue and not out.get('venue'):
        out['venue'] = venue['title']
    if not out.get('address'):
        hit = root.find(lambda x: x.tag == 'p' and re.fullmatch(r'\d+ [^,]+, [^,]+, [A-Z]{2} \d{5}', x.text() or ''))
        if hit is not None:
            out['address'] = hit.text()
    if rb and not out.get('dates'):
        m = re.search(r'([A-Z][a-z]+ \d{1,2}\s*[\u2013-]\s*\d{1,2}, \d{4})', rb['text'])
        if m:
            out['dates'] = m.group(1)
    return out


def good(g):
    """Only a guide with the venue, the booking link and at least eight cards is published."""
    n = sum(len(s['cards']) for s in g.get('sections', []))
    return bool(g.get('venue') and g.get('dates') and g.get('book') and n >= 8)


MONTH = r'(January|February|March|April|May|June|July|August|September|October|November|December)'


def build_event(html):
    """The summit page: the hero (name, dates, venue, Register Now) and the welcome section under it."""
    t = Tree()
    t.feed(html)
    root = t.root
    ev = {'source': SUMMIT_URL}
    heroes = [h.parent for h in root.find_all(lambda x: x.tag == 'h1')
              if any(p.tag == 'p' and re.search(MONTH + r' \d', p.text()) for p in h.parent.elems())]
    if heroes:
        hero = heroes[0]
        ev['name'] = hero.find(lambda x: x.tag == 'h1').text()
        ps = [p for p in hero.elems() if p.tag == 'p' and p.text()]
        m = re.match(MONTH + r' [\d\u2013\-, ]+\d{4}', ps[0].text())
        if m:
            ev['dates'] = m.group(0).strip()
            ev['venue'] = ps[0].text()[m.end():].strip()
        if len(ps) > 1:
            ev['tagline'] = ps[1].text()
    reg = root.find(lambda x: x.tag == 'a' and x.text().lower().startswith('register now'))
    if reg is not None:
        ev['register'] = clean_url(reg.attrs.get('href'))
    for h2 in root.find_all(lambda x: x.tag == 'h2'):
        sibs = h2.parent.elems()
        i = sibs.index(h2)
        after = sibs[i + 1:]
        body = next((d for d in after if d.tag == 'div' and len(d.find_all(lambda x: x.tag == 'p')) >= 3), None)
        if body is None:
            continue
        ev['eyebrow'] = sibs[i - 1].text().title() if i > 0 and sibs[i - 1].tag == 'p' else ''
        ev['title'] = h2.text()
        sub = next((p for p in after if p.tag == 'p' and p.text()), None)
        ev['subtitle'] = sub.text() if sub is not None else ''
        cols = body.elems()
        paras, glance = [], []
        for col in cols:
            ps = [p for p in col.find_all(lambda x: x.tag == 'p') if p.text()]
            if ps and ps[0].text().strip().lower() == 'at a glance':
                rest = [p.text() for p in ps[1:]]
                k = 0
                while k < len(rest):
                    if re.match(MONTH + r' \d', rest[k]) and k + 1 < len(rest) and not re.match(MONTH + r' \d', rest[k + 1]):
                        glance.append({'when': rest[k], 'what': rest[k + 1]})
                        k += 2
                    else:
                        k += 1
            else:
                for p in ps:
                    # a paragraph that is only a link (the "Will you join us?" line) is the Register button in the app
                    # the short closing question ("Will you join us to create lasting change?") leads into Register Now
                    if len(p.text()) < 90 and p.text().endswith('?'):
                        ev['closer'] = p.text()
                        continue
                    paras.append(p.text())
        ev['paragraphs'] = paras
        ev['glance'] = glance
        break
    return ev


def logo_name(src):
    """viant-eye-logo_viant-eye-primary-logo….png -> Viant Eye; cotality-logo.png -> Cotality; xactus_logo_color….png -> Xactus;
    4We32U8Sv2l8AyPNC19t_asurity_registered-logo_rgb.png -> Asurity"""
    f = src.rsplit('/', 1)[-1].split('?')[0]
    base = re.split(r'[-_]logo', f, maxsplit=1, flags=re.I)[0]
    base = re.sub(r'\.[a-z]+$', '', base, flags=re.I)
    base = re.sub(r'^[A-Za-z0-9]{16,}_', '', base)   # the website's upload id in front (4We32U8Sv2l8AyPNC19t_asurity_registered-logo_rgb.png)
    words = [w for w in re.split(r'[-_\s]+', base) if w and w.lower() not in ('registered', 'rgb', 'cmyk', 'trimmed', 'primary', 'color', 'colour', 'final', 'web', 'hires')]
    return ' '.join(w.capitalize() for w in words)


def build_tags(html):
    """The website agenda's "Sponsored by" / "Presented by" plates, each with its day, start time and session title."""
    t = Tree()
    t.feed(html)
    root = t.root
    out = {'source': AGENDA_URL, 'tags': [], 'videos': []}
    day, cards = None, 0
    # "Learn More About This Group" opens a pop-up (div.agd-vid#vid-…) holding the group's YouTube video
    vids = {}
    for v in root.find_all(lambda x: 'agd-vid' in x.classes() and x.attrs.get('id')):
        fr = v.find(lambda x: x.tag == 'iframe')
        m = re.search(r'(?:embed/|youtu\.be/|v=)([\w-]{11})', fr.attrs.get('src', '')) if fr is not None else None
        if m:
            vids[v.attrs['id']] = m.group(1)
    def walk(n):
        nonlocal day, cards
        for k in n.elems():
            cls = k.classes()
            if 'agd-dayhead' in cls:
                m = re.search(MONTH + r' (\d{1,2}), (\d{4})', k.text())
                if m:
                    mon = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'].index(m.group(1)) + 1
                    day = '%s-%02d-%02d' % (m.group(3), mon, int(m.group(2)))
                continue
            if 'agd-card' in cls or 'agd-break' in cls:
                cards += 1
                learn = k.find(lambda x: 'agd-learn' in x.classes())
                if learn is not None:
                    vid = vids.get(learn.attrs.get('href', '').lstrip('#'))
                    h3 = k.find(lambda x: x.tag == 'h3')
                    if vid and h3 is not None and not any(v['title'] == h3.text() for v in out['videos']):
                        out['videos'].append({'title': h3.text(), 'youtube': vid})
                plate = k.find(lambda x: 'agd-sp' in x.classes() or 'agd-bsp' in x.classes())
                if plate is not None and day:
                    if 'agd-card' in cls:
                        h3 = k.find(lambda x: x.tag == 'h3')
                        title = h3.text() if h3 is not None else ''
                        tm = k.find(lambda x: 'agd-time' in x.classes())
                        when = tm.text() if tm is not None else ''
                    else:
                        st = k.find(lambda x: x.tag == 'strong')
                        title = st.text() if st is not None else ''
                        b = k.find(lambda x: x.tag == 'b')
                        when = b.text() if b is not None else ''
                    lab = plate.find(lambda x: x.tag == 'span')
                    label = lab.text() if lab is not None else 'Sponsored by'
                    pw = re.search(r',?\s*Powered by (.+)$', title)
                    a = plate.find(lambda x: x.tag == 'a')
                    img = plate.find(lambda x: x.tag == 'img')
                    logo = clean_url(img.attrs.get('src')) if img is not None else ''
                    tag = {'date': day, 'start': (re.match(r'\d{1,2}:\d{2}\s*[AP]M', when.strip()) or [''])[0],
                           'title': title[:pw.start()].strip() if pw else title,
                           'label': 'Powered by' if pw else label,
                           'name': pw.group(1).strip() if pw else logo_name(logo),
                           'url': clean_url(a.attrs.get('href')) if a is not None else '', 'logo': logo}
                    if tag['title'] and tag['logo']:
                        out['tags'].append(tag)
                continue
            walk(k)
    walk(root)
    out['cards'] = cards
    return out


def build_groups(html):
    """The website's Communities and Workgroups list: each group's name, page, kind, area, one-line purpose and when it meets,
    so a workgroup's session in the app can link to the group's own page on mismo.org."""
    t = Tree()
    t.feed(html)
    out, seen = [], set()
    for a in t.root.find_all(lambda x: x.tag == 'a' and x.find(lambda y: y.tag == 'h3') is not None):
        href = (a.attrs.get('href') or '').split('?')[0].split('#')[0].strip()
        if not href or href.startswith(('http', 'mailto:', '#')):
            continue
        slug = href.rstrip('/').split('/')[-1]
        if not re.fullmatch(r'[a-z0-9][a-z0-9()-]{1,80}', slug) or slug in seen or slug == 'sponsorship':
            continue
        name = a.find(lambda y: y.tag == 'h3').text()
        p = a.find(lambda y: y.tag == 'p')
        meet = a.find(lambda y: 'wgmeet' in y.classes())
        tags = [s.text() for s in a.find_all(lambda y: y.tag == 'span' and not y.classes() and y.parent.tag == 'div')][:2]
        if not name:
            continue
        seen.add(slug)
        out.append({'name': name, 'url': 'https://www.mismo.org/get-involved/' + slug, 'area': tags[0] if tags else '',
                    'kind': tags[1] if len(tags) > 1 else '', 'about': p.text() if p is not None else '', 'meets': meet.text() if meet is not None else ''})
    return {'source': GROUPS_URL, 'groups': out}


def build_ai_series(html):
    """The AI Webinar Series card on the website's Education page (#ai-series): each session's date, title and MBA page,
    and the time every session runs. Kept on the website by hand; the app follows whatever it says."""
    t = Tree()
    t.feed(html)
    sec = t.root.find(lambda x: x.attrs.get('id') == 'ai-series')
    out = {'source': EDU_URL + '#ai-series', 'series': 'AI Webinar Series', 'host': 'MBA Education and MISMO', 'start': '', 'end': '', 'note': '', 'sessions': []}
    # Dec 18, 2026: the website now puts each session in <li data-ed="ai" data-date data-time data-title><a href=MBA page>, and
    # #ai-series is only the intro paragraph; read those first, and fall back to the older single #ai-series card below
    lis = t.root.find_all(lambda x: x.tag == 'li' and x.attrs.get('data-ed') == 'ai')
    if lis:
        for li in lis:
            a = li.find(lambda x: x.tag == 'a' and 'mba.org' in (x.attrs.get('href') or ''))
            d = (li.attrs.get('data-date') or '').strip()
            # the link's own words first (data-title leaves out "&"), data-title if the link has no "date - title" form
            lm = re.match(MONTH + r' (\d{1,2}), (\d{4})\s*(?:[\u2014\u2013\u00b7|-]+)\s*(.+)$', a.text()) if a is not None else None
            ti = lm.group(4).strip() if lm else (li.attrs.get('data-title') or '').strip()
            if a is None or not re.match(r'\d{4}-\d{2}-\d{2}$', d) or not ti:
                continue
            out['sessions'].append({'date': d, 'title': ti, 'url': (a.attrs.get('href') or '').split('?')[0]})
            if not out['start']:
                tm = re.match(r'\s*(\d{1,2}:\d{2})\s*(?:[\u2013-]|to)\s*(\d{1,2}:\d{2})\s*([AP]M)', li.attrs.get('data-time') or '')
                if tm:
                    out['start'], out['end'] = tm.group(1) + ' ' + tm.group(3), tm.group(2) + ' ' + tm.group(3)
        if sec is not None:
            n = re.search(r'(MISMO members attend.*?(?:MBA\.org\.|\.\s|\.$))', sec.text())
            out['note'] = n.group(1).strip() if n else ''
        if out['sessions']:
            return out
    if sec is None:
        return out
    txt = sec.text()
    m = re.search(r'runs\s+(\d{1,2}:\d{2})\s*(?:[\u2013-]|to)\s*(\d{1,2}:\d{2})\s*([AP]M)', txt)
    if m:
        out['start'], out['end'] = m.group(1) + ' ' + m.group(3), m.group(2) + ' ' + m.group(3)
    n = re.search(r'(MISMO members attend.*?(?:MBA\.org\.|\.\s))', txt)
    out['note'] = n.group(1).strip() if n else ''
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
    for a in sec.find_all(lambda x: x.tag == 'a' and 'mba.org' in (x.attrs.get('href') or '')):
        mm = re.match(MONTH + r' (\d{1,2}), (\d{4})\s*(?:[\u2014\u2013\u00b7|-]+)\s*(.+)$', a.text())
        if not mm:
            continue
        out['sessions'].append({'date': '%s-%02d-%02d' % (mm.group(3), months.index(mm.group(1)) + 1, int(mm.group(2))), 'title': mm.group(4).strip(),
                                'url': (a.attrs.get('href') or '').split('?')[0]})
    return out


def build_faces(about_html, leadership_html):
    """Public headshots already on mismo.org, for MyMISMO's attendee list (Jonna, Nov 26, 2026): the MISMO team on
    About MISMO (#mismo-team: li > img.ppav + .ppnm > b name + .ppti title) and the Board on MISMO Leadership
    (.bdcard: img, .bdnm name, .bdti title, .bdco company, .bdbadge Chair or Vice Chair)."""
    people = []
    if about_html:
        t = Tree(); t.feed(about_html)
        team = t.root.find(lambda n: n.attrs.get('id') == 'mismo-team')
        for li in (team.find_all(lambda n: n.tag == 'li') if team else []):
            img, nm = li.find(lambda n: n.tag == 'img'), li.find(lambda n: n.tag == 'b')
            ti = li.find(lambda n: 'ppti' in n.classes())
            photo = clean_url(img.attrs.get('src', '').split('?')[0], 'https://www.mismo.org/') if img else ''
            if nm and nm.text() and photo:
                people.append({'name': nm.text(), 'title': ti.text() if ti else '', 'company': 'MISMO', 'photo': photo, 'kind': 'staff'})
    if leadership_html:
        t = Tree(); t.feed(leadership_html)
        for c in t.root.find_all(lambda n: 'bdcard' in n.classes()):
            img = c.find(lambda n: n.tag == 'img')
            nm, ti, co, bd = [c.find(lambda n, k=k: k in n.classes()) for k in ('bdnm', 'bdti', 'bdco', 'bdbadge')]
            photo = clean_url(img.attrs.get('src', '').split('?')[0], 'https://www.mismo.org/') if img else ''
            if nm and nm.text() and photo:
                people.append({'name': nm.text(), 'title': ti.text() if ti else '', 'company': co.text() if co else '', 'photo': photo,
                               'kind': 'board', 'role': bd.text() if bd else ''})
    return {'people': people}


def build_wg_sponsors(html):
    """The Workgroup Meeting Schedule page's sponsor tags ("Sponsored by" and the sponsor's logo on a group's card), so the
    app's Join a Workgroup page shows the same sponsors. Each tag belongs to the card whose bold group name comes before it."""
    # the page's own sponsor list (var SP = {"<group name as in schedule.json>": {n: sponsor, l: logo, h: height}}), which
    # puts the tags on the cards; else the tags themselves
    m = re.search(r'var\s+SP\s*=\s*(\{.*?\})\s*;', html, re.S)
    if m:
        try:
            sp = json.loads(re.sub(r'([{,])\s*([A-Za-z_]\w*)\s*:', r'\1"\2":', m.group(1)))
            out = [{'name': k, 'sponsor': str(v.get('n') or '').strip(), 'logo': str(v.get('l') or '').split('?')[0] if str(v.get('l') or '').startswith('https://') else ''}
                   for k, v in sp.items() if isinstance(v, dict) and v.get('n')]
            if out:
                return {'source': SCHEDULE_URL, 'groups': out}
        except ValueError:
            pass
    t = Tree()
    t.feed(html)
    out, seen = [], set()
    for tag in t.root.find_all(lambda x: any('sponsor-tag' in c for c in x.classes())):
        img = tag.find(lambda y: y.tag == 'img')
        sponsor = ((img.attrs.get('alt') if img is not None else '') or '').strip()
        logo = ((img.attrs.get('src') if img is not None else '') or '').split('?')[0].strip()
        card, name = tag.parent, ''
        while card is not None and card.tag != 'root' and not name:
            hit = card.find(lambda y: y.tag == 'div' and 'font-size: 17px' in (y.attrs.get('style') or '') and 'bold' in (y.attrs.get('style') or ''))
            name = hit.text() if hit is not None else ''
            card = card.parent
        if not (name and sponsor) or name in seen:
            continue
        seen.add(name)
        out.append({'name': name, 'sponsor': sponsor, 'logo': logo if logo.startswith('https://') else ''})
    return {'source': SCHEDULE_URL, 'groups': out}


def build_membership(mem_html, iif_html):
    """Jonna, Dec 17, 2026 ("yes" to making MyMISMO's membership details update by themselves): the Compare Levels table on
    mismo.org/membership (each level's name, Standard or Champion, price, and every row's four values), the eight core
    benefits, the amount that unlocks membership through the Innovation Investment Fund, and the per-loan fee from
    mismo.org/membership/iif. MyMISMO's Membership pages show these; until this file exists they show the copy typed in on
    Nov 28, 2026."""
    t = Tree()
    t.feed(mem_html)
    root = t.root
    out = {'source': MEMBERSHIP_URL, 'iifSource': IIF_URL, 'levels': [], 'rows': [], 'core': [], 'iif': {}}
    lv = root.find(lambda x: 'mb-lv' in x.classes())
    if lv is not None:
        for row in lv.find_all(lambda x: 'mb-row' in x.classes()):
            cells = [c for c in row.elems() if 'mb-cell' in c.classes()]
            if 'mb-head' in row.classes():
                for c in cells:
                    get = lambda k: (c.find(lambda x: k in x.classes()) or Node('x', [], None)).text()
                    price = re.sub(r'[^0-9]', '', get('mb-price'))
                    out['levels'].append({'name': get('mb-lname'), 'tier': get('mb-tag'), 'price': int(price) if price else 0, 'top': get('mb-best')})
                continue
            lab = row.find(lambda x: 'mb-lab' in x.classes())
            spans = [k for k in lab.elems() if k.tag == 'span'] if lab is not None else []
            label = spans[0].text() if spans else (lab.text() if lab is not None else '')
            note = spans[1].text() if len(spans) > 1 and not spans[1].find(lambda x: x.tag == 'a') else ''
            vals = []
            for c in cells:
                if c.find(lambda x: 'mb-yes' in x.classes()) is not None:
                    vals.append('check')
                elif c.find(lambda x: 'mb-no' in x.classes()) is not None:
                    vals.append('none')
                else:
                    nn = c.find(lambda x: 'mb-nn' in x.classes())
                    u = c.find(lambda x: 'mb-u' in x.classes())
                    v = nn.text() if nn is not None else c.text()
                    vals.append(int(v) if re.fullmatch(r'\d+', v) else v)
                    if u is not None and not note:
                        note = u.text()[:1].upper() + u.text()[1:]
            if label and vals:
                out['rows'].append({'t': label, 'note': note, 'v': vals})
    for ul in root.find_all(lambda x: x.tag == 'ul'):
        par = ul.parent
        if par is not None and 'Core Benefits Included' in par.text():
            out['core'] = [re.sub(r'^\s*\u2713\s*', '', li.text()).strip() for li in ul.elems() if li.tag == 'li']
            break
    m = re.search(r'Paying \$([\d,]+) or more unlocks', re.sub(r'\s+', ' ', mem_html))
    if m:
        out['iif']['unlocks'] = int(m.group(1).replace(',', ''))
    m = re.search(r'The fee is \$(\d+(?:\.\d{1,2})?) per loan', re.sub(r'<[^>]+>', ' ', iif_html)) or re.search(r'\$(\d+(?:\.\d{1,2})?) per loan', re.sub(r'<[^>]+>', ' ', iif_html))
    if m:
        out['iif']['perLoan'] = float(m.group(1))
    return out


def good_membership(m):
    lv, rows = m.get('levels') or [], m.get('rows') or []
    return (len(lv) >= 2 and all(l['name'] and l['price'] > 0 for l in lv) and len(rows) >= 3 and all(len(r['v']) == len(lv) for r in rows)
            and len(m.get('core') or []) >= 5 and 0.05 <= (m.get('iif') or {}).get('perLoan', 0) <= 10 and (m.get('iif') or {}).get('unlocks', 0) > 0)


def good_event(e):
    return bool(e.get('title') and e.get('subtitle') and e.get('dates') and e.get('paragraphs'))


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (MyMISMO guide; +https://resources.mismo.org/mymismo/)', 'Accept': 'text/html'})
    # the website now and then answers with a server error or drops the connection for a moment: try again before failing
    for wait in (5, 20, None):
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')
        except (OSError, http.client.HTTPException) as e:
            if wait is None or (isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429):
                raise
            print('%s: %s; trying again in %d seconds.' % (url, e, wait), file=sys.stderr)
            time.sleep(wait)


def write(out, g, what):
    try:
        prev = json.load(open(out, encoding='utf-8'))
    except Exception:
        prev = None
    if prev and {k: v for k, v in prev.items() if k != 'updated'} == g:
        print(what + ': no change.')
        return
    g = {'updated': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), **g}
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(g, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print(what + ': wrote', out)


def main(argv):
    opts = dict(zip([a for a in argv if a != '--skip-membership'][::2], [a for a in argv if a != '--skip-membership'][1::2]))
    only_files = '--html' in opts or '--summit-html' in opts or '--agenda-html' in opts or '--groups-html' in opts or '--edu-html' in opts or '--about-html' in opts or '--schedule-html' in opts or '--membership-html' in opts
    failed = 0
    if '--html' in opts or not only_files:
        html = open(opts['--html'], encoding='utf-8').read() if '--html' in opts else fetch(URL)
        g = build(html)
        if good(g):
            write(opts.get('--out', 'data/guide.json'), g, 'Hotel and Travel')
        else:
            print('The Hotel and Travel page did not have its venue, booking link and cards; nothing written.', file=sys.stderr)
            print(json.dumps(g, indent=1)[:2000], file=sys.stderr)
            failed = 1
    if '--summit-html' in opts or not only_files:
        html = open(opts['--summit-html'], encoding='utf-8').read() if '--summit-html' in opts else fetch(SUMMIT_URL)
        e = build_event(html)
        if good_event(e):
            write(opts.get('--event-out', 'data/event.json'), e, 'Summit welcome')
        else:
            print('The Summit page did not have its title, subtitle, dates and paragraphs; nothing written.', file=sys.stderr)
            print(json.dumps(e, indent=1)[:2000], file=sys.stderr)
            failed = 1
    if '--agenda-html' in opts or not only_files:
        html = open(opts['--agenda-html'], encoding='utf-8').read() if '--agenda-html' in opts else fetch(AGENDA_URL)
        tg = build_tags(html)
        if tg.get('cards', 0) >= 4:
            tg.pop('cards')
            write(opts.get('--tags-out', 'data/agenda-tags.json'), tg, 'Agenda sponsor tags')
        else:
            print('The Agenda page did not have its day and session cards; nothing written.', file=sys.stderr)
            failed = 1
    if '--edu-html' in opts or not only_files:
        html = open(opts['--edu-html'], encoding='utf-8').read() if '--edu-html' in opts else fetch(EDU_URL)
        ai = build_ai_series(html)
        if ai['sessions'] and ai['start']:
            write(opts.get('--edu-out', 'data/ai-webinars.json'), ai, 'AI Webinar Series')
        else:
            print('The Education page did not have the AI Webinar Series sessions; nothing written.', file=sys.stderr)
            failed = 1
    if '--groups-html' in opts or not only_files:
        html = open(opts['--groups-html'], encoding='utf-8').read() if '--groups-html' in opts else fetch(GROUPS_URL)
        gr = build_groups(html)
        if len(gr['groups']) >= (2 if '--groups-html' in opts else 10):
            write(opts.get('--groups-out', 'data/workgroups.json'), gr, 'Workgroups')
        else:
            print('The Communities and Workgroups page did not have its group cards; nothing written.', file=sys.stderr)
            failed = 1
    if '--schedule-html' in opts or not only_files:
        html = open(opts['--schedule-html'], encoding='utf-8').read() if '--schedule-html' in opts else fetch(SCHEDULE_URL)
        ws = build_wg_sponsors(html)
        # a page with its group cards but no sponsor tags is fine (no group sponsored); a page without the cards is not
        if 'ms-list' in html or '--schedule-html' in opts:
            if '--schedule-html' in opts and not ws['groups']:
                print('The test schedule page gave no sponsor tags; the parser no longer reads the layout.', file=sys.stderr)
                failed = 1
            else:
                write(opts.get('--wg-sponsors-out', 'data/wg-sponsors.json'), ws, 'Workgroup sponsors')
        else:
            print('The Workgroup Meeting Schedule page did not have its group list; nothing written.', file=sys.stderr)
            failed = 1
    if '--about-html' in opts or not only_files:
        ab = open(opts['--about-html'], encoding='utf-8').read() if '--about-html' in opts else fetch(ABOUT_URL)
        ld = open(opts['--leadership-html'], encoding='utf-8').read() if '--leadership-html' in opts else fetch(LEADERSHIP_URL)
        fc = build_faces(ab, ld)
        staff = sum(1 for p in fc['people'] if p['kind'] == 'staff'); board = len(fc['people']) - staff
        if staff >= (2 if '--about-html' in opts else 5) and board >= (2 if '--about-html' in opts else 8):
            write(opts.get('--faces-out', 'data/faces.json'), fc, 'Website headshots (MISMO team and Board)')
        else:
            print('About MISMO or MISMO Leadership did not have the team and Board headshots (%d staff, %d board); nothing written.' % (staff, board), file=sys.stderr)
            failed = 1
    # Jonna, Dec 17, 2026 ("we dont change them that often"): the 5-minute Website Watch skips these two pages; the Hotel
    # and Travel Guide job reads them with everything else, morning and afternoon
    if '--membership-html' in opts or (not only_files and '--skip-membership' not in argv):
        mh = open(opts['--membership-html'], encoding='utf-8').read() if '--membership-html' in opts else fetch(MEMBERSHIP_URL)
        ih = open(opts['--iif-html'], encoding='utf-8').read() if '--iif-html' in opts else fetch(IIF_URL)
        mb = build_membership(mh, ih)
        if good_membership(mb):
            write(opts.get('--membership-out', 'data/membership.json'), mb, 'Membership levels and the IIF fee')
        else:
            print('The Membership or IIF page did not have the levels, prices, rows, core benefits and fee; nothing written.', file=sys.stderr)
            print(json.dumps(mb, indent=1)[:2000], file=sys.stderr)
            failed = 1
    return failed


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
