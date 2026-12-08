import json, base64, re, sys, time
from playwright.sync_api import sync_playwright
NOW = sys.argv[1] if len(sys.argv) > 1 else '2027-01-12T10:20'
ME = {'id':'a1','first':'Pat','last':'Lee','name':'Pat Lee','title':'VP','company':'Co','email':'pat@co.example','listed':True,'photo':0}
FEED = {'summits':{'nola':{'people':[{'e':'jcritchley@mba.org','first':'Jonna','last':'Critchley','title':'Director','company':'MISMO','reg':['3001']},{'e':'pat@co.example','first':'Pat','last':'Lee','title':'VP','company':'Co','reg':['3002']}]}}}
DIR = {'people':[{'id':'a2','name':'Sam Ray','title':'CTO','company':'Lender Co','photo':0,'listed':True},{'id':'a1','name':'Pat Lee','title':'VP','company':'Co','photo':0,'listed':True}]}
FAILED = []
def J(r, body, st=200): return r.fulfill(status=st, content_type='application/json', body=json.dumps(body))
def route(r):
    u = r.request.url
    if 'open-meteo' in u: return J(r, {'daily': {}})
    if 'lambda-url' in u:
        p = u.split('.aws')[1]
        if '/att/ready' in p: return J(r, {'ok':True,'summits':[{'id':'nola','name':'2027 Winter Summit','first':'2027-01-11','last':'2027-01-14'}]})
        if '/att/me' in p: return J(r, {'me': ME})
        if '/att/directory' in p: return J(r, DIR)
        if '/att/messages' in p: return J(r, {'threads': []})
        if '/att/slides' in p: return J(r, {'slides': []})
        if '/att/renew' in p: return J(r, {'ok': True})
        if 'feed-mymismo-attendees' in p or 'f=attendees' in p: return J(r, {'content': base64.b64encode(json.dumps(FEED).encode()).decode()})
        if '/trivia/ready' in p: return J(r, {'ok':True,'month':'2027-01','quarter':'2027-Q1','board':{'secs':20,'values':[200,400,600,800,1000]},'champ':None})
        if '/trivia/board' in p: return J(r, {'month':'2027-01','players':0,'rows':[]})
        if '/trivia/session' in p: return J(r, {'error':'NOT_FOUND'}, 404)
        if '/push/' in p: return J(r, {'error':'NOT_FOUND'}, 404)
        if '/scan/me' in p: return J(r, {'role':'staff','name':'Jonna Critchley'})
        if '/scan/checkins' in p: return J(r, {'items': [], 'now': 1})
        if '/photos/list' in p: return J(r, {'items': []})
        if '/staff/stats' in p: return J(r, {'summits': []})
        if '/staff/reports' in p: return J(r, {'reports': [], 'open': 0})
        FAILED.append('relay ' + p[:80]); return J(r, {'error':'NOT_FOUND'}, 404)
    if re.search(r'^https?://(?!localhost)', u): return r.abort()
    return r.continue_()
SKIP = re.compile(r'send|submit|delete|clear|signout|sign-out|logout|-out$|ph-take|camera|^data-code|block|report|remove|forget|reset|subscribe|install|ics$|download|^data-call|pf-save|an-clear|wager|answer|tv-board|data-hq|data-web$|data-href|data-ext|data-out', re.I)
ROLES = {
 'public': "localStorage.setItem('TEST_ROLE','none')",
 'attendee': "localStorage.setItem('TEST_ROLE','att'); localStorage.setItem('tools:mymismo:att:nola', JSON.stringify({token:'t', me:%s, exp:'2027-06-01T00:00:00Z'}))" % json.dumps(ME),
 'staff': "localStorage.setItem('TEST_ACC', JSON.stringify({name:'Jonna Critchley',email:'jcritchley@mismo.org',platformAdmin:true,access:{mymismo:'admin','summit-hq':'admin','marketing-hq':'admin','meeting-trackers':'admin'}}))",
 'facilitator': "localStorage.setItem('TEST_ROLE','fac')",
}
WALK = r'''async () => {
 const wait = ms => new Promise(r => setTimeout(r, ms));
 const SKIP = new RegExp(%s, 'i');
 const seen = {}, seen2 = {}, res = [];
 const top = () => [...document.querySelectorAll('#sheets .sheet')].pop();
 const closeAll = async () => { for (let k = 0; k < 6; k++) { const s = top(); if (!s) break; const x = s.querySelector('[data-sheet-close]'); if (!x) break; x.click(); await wait(350); } };
 const odd = t => (t.match(/\bundefined\b|\bNaN\b|\[object|Staff test|until [a-z ]{0,25}goes live|isn.t set up|couldn.t|Try again|went wrong|No [a-z ]{0,20} yet/g) || []).slice(0,3).join('|');
 const attrOf = b => [...b.attributes].map(a => a.name).filter(n => n.startsWith('data-') && !/^data-(sheet-close|sheet-back)$/.test(n))[0];
 const goTab = async tab => { await closeAll(); const t = document.querySelector('[data-hq="' + tab + '"]'); if (t) { t.click(); await wait(900); } return !!t; };
 const titleOf = s => s ? ((s.getAttribute('aria-label') || '') + ' :: ' + s.querySelector('.sheet-body').innerText.trim().split('\n')[0].slice(0, 40)) : '(page) ' + ((document.querySelector('main h1, main h2')||{}).innerText||'').slice(0,40);
 for (const tab of ['home','agenda','mine','people','explore']) {
   if (!(await goTab(tab))) { res.push([tab,'(no tab)','','']); continue; }
   for (let guard = 0; guard < 80; guard++) {
     const b = [...document.querySelectorAll('main button, main a[data-go]')].find(b => { if (!b.offsetParent || b.disabled) return false; const a = attrOf(b); return a && !seen[a] && !SKIP.test(a); });
     if (!b) break;
     const attr = attrOf(b); seen[attr] = 1;
     try { b.scrollIntoView({block:'center'}); b.click(); } catch (e) { res.push([tab, attr, 'click error', '']); continue; }
     await wait(1100);
     const sh = top();
     res.push([tab, attr, titleOf(sh), odd(sh ? sh.innerText : (document.querySelector('main')||document.body).innerText)]);
     if (sh) {   /* one level down: each new kind of button inside the sheet */
       for (let g2 = 0; g2 < 10; g2++) {
         const s0 = top(); if (!s0) break;
         const b2 = [...s0.querySelectorAll('.sheet-body button, .sheet-body a[data-go]')].find(x => { if (!x.offsetParent || x.disabled) return false; const a = attrOf(x); return a && !seen2[a] && !SKIP.test(a); });
         if (!b2) break;
         const a2 = attrOf(b2); seen2[a2] = 1;
         const depth = document.querySelectorAll('#sheets .sheet').length;
         try { b2.scrollIntoView({block:'center'}); b2.click(); } catch (e) { res.push([tab, attr + ' > ' + a2, 'click error', '']); continue; }
         await wait(1000);
         const s2 = top();
         res.push([tab, attr + ' > ' + a2, titleOf(s2), odd(s2 ? s2.innerText : document.body.innerText)]);
         if (document.querySelectorAll('#sheets .sheet').length > depth) { const bk = top().querySelector('[data-sheet-back]'); if (bk) { bk.click(); await wait(400); } else break; }
         if (!top()) break;
       }
     }
     await goTab(tab);
   }
 }
 return res;
}''' % json.dumps(SKIP.pattern)
with sync_playwright() as p:
    b = p.chromium.launch()
    for role, setup in [x for x in ROLES.items() if x[0] in (sys.argv[2].split(',') if len(sys.argv)>2 else ROLES)]:
        FAILED.clear()
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True)
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)[:160]))
        pg.on('console', lambda m: errs.append('console ' + m.text[:160]) if m.type == 'error' and not re.search(r'Failed to load|ERR_|net::|lambda|status of 404', m.text) else None)
        pg.on('dialog', lambda d: (errs.append('dialog ' + d.message[:80]), d.dismiss()))
        pg.route('**/*', route)
        pg.goto('http://localhost:8765/mymismo/?now=' + NOW); pg.evaluate(setup); pg.reload(); pg.wait_for_timeout(3000)
        try: res = pg.evaluate(WALK)
        except Exception as e: res = [['WALK FAILED', str(e)[:200]]]
        print('=====', role, 'buttons tried:', len(res)); import collections; print('  per tab', collections.Counter(r_[0] for r_ in res)); print('  ', len(res))
        for r_ in res:
            if len(r_) < 4 or r_[3]: print('  ODD', r_)
        print('  sheets:', sorted(set(r_[2] for r_ in res if len(r_) > 2 and r_[2]))[:60])
        print('  errors:', errs[:8]); print('  unmocked relay:', sorted(set(FAILED))[:8])
        ctx.close()
