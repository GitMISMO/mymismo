"""Is there a summit sponsor whose website has no picture yet? (Jonna, Dec 8, 2026: "New sponsor the mini site needs to
be automatically applied".) Website Watch runs this every 5 minutes; when a sponsor in a summit's feed
(resources.mismo.org/sponsors/<season>-<year>.json) has a website the picture job hasn't tried yet, it prints the
addresses and exits 0, and Website Watch starts the Hotel and Travel Guide job, which takes the pictures. Exits 1 otherwise.
Sites already tried (a picture, a bot check, or captured by hand) don't count, so a site that blocks pictures doesn't
start the job again every 5 minutes."""
import json, re, sys, urllib.parse, urllib.request


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'MyMISMO Website Watch', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


def host_of(url):
    try:
        return urllib.parse.urlparse(url).hostname.replace('www.', '') if url else ''
    except Exception:
        return ''


def main():
    try:
        index = json.load(open('data/peeks/index.json', encoding='utf-8'))
    except Exception:
        return 1
    tried = set(index) | set(index.get('_blocked', {})) | set(index.get('_kept', {}))
    new = []
    try:
        ag = get('https://resources.mismo.org/summit-agenda/agenda.json')
    except Exception as e:
        print('agenda not read:', e); return 1
    for s in ag.get('summits', {}).values():
        m = re.match(r'^(\d{4})\s+(\w+)', s.get('name', ''))
        if not m:
            continue
        try:
            sp = get('https://resources.mismo.org/sponsors/%s-%s.json' % (m.group(2).lower(), m.group(1)))
        except Exception:
            continue
        for x in sp.get('sponsors', []):
            h = host_of(x.get('url'))
            if h and re.match(r'^[a-z0-9.-]+$', h) and h not in tried and h not in new:
                new.append(h)
    if new:
        print('New sponsor websites without a picture:', ', '.join(new)); return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
