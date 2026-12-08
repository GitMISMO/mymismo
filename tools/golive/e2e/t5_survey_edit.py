exec(open('/tmp/mem/e2e/base.py').read())
import urllib.request as U
def api(method, path, body=None, tok=None):
    h = {'content-type':'application/json','origin':'http://localhost:8765'}
    if tok: h['authorization'] = 'Bearer ' + tok
    req = U.Request(RELAY + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method=method)
    try: r = U.urlopen(req); return r.status, json.loads(r.read() or b'{}')
    except U.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
JO = staff_tok('jo.staff@mismo.org', 'Jo Staff')
set_clock('2027-01-14T21:00:00Z')
st, d = api('GET', '/mymismo/staff/survey/questions?summit=nola', tok=JO)
ok('MISMO Media can read the editable questions', st == 200 and not d.get('locked', {}).get('experience'), [st, d.get('locked'), d.get('answers')])
ex = d['surveys']['experience']
ex['qs'].insert(2, {'id':'q7','kind':'several','req':True,'q':'Which days were you there?','max':2,'opts':[{'id':'mon','t':'Monday'},{'id':'tue','t':'Tuesday'},{'id':'wed','t':'Wednesday'}]})
ex['qs'][1]['q'] = 'Overall, how satisfied were you with the {summit}? (edited)'
st, d = api('POST', '/mymismo/staff/survey/questions', dict(summit='nola', survey='experience', **ex), tok=JO)
ok('an edit is saved from MISMO Media\'s side', st == 200, d)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg, errs = new_page(b, PUBLIC, now='2027-01-14T15:00')
    js_click(pg, '[data-hq=home]'); pg.wait_for_timeout(1500)
    js_click(pg, '[data-survey="experience"]'); pg.wait_for_timeout(2500)
    t = sheet_text(pg)
    ok('the app shows the edited wording, with the summit\'s name', '2027 Winter Summit? (edited)' in t, t[:600])
    ok('the app shows the new pick-several question', 'Which days were you there?' in t and '0 of 2 picked' in t, t[:800])
    pg.evaluate("""(()=>{ const s=[...document.querySelectorAll('#sheets .sheet')].pop();
      const one={}; s.querySelectorAll('[data-sv-one]').forEach(b=>{ const id=b.getAttribute('data-sv-one'); if(!one[id] && b.offsetParent){ one[id]=1; b.click(); } });
      let k=0; s.querySelectorAll('[data-sv-pick="q7"]').forEach(b=>{ if(k<2){ b.click(); k++; } }); })()""")
    pg.wait_for_timeout(300)
    third = pg.evaluate("(()=>{ const b=[...document.querySelectorAll('[data-sv-pick=\"q7\"]')][2]; b.click(); return document.querySelector('[data-count=\"q7\"]').textContent })()")
    ok('pick several stops at its limit', third == '2 of 2 picked', third)
    js_click(pg, '#sheets [data-sv-send]'); pg.wait_for_timeout(3000)
    ok('the answer to the edited survey is accepted by the relay', 'Thank You' in sheet_text(pg), [sheet_text(pg)[:200], pg.evaluate("(document.querySelector('#sheets .sv-problem')||{}).textContent")])
    ok('no page errors', not errs, errs); ctx.close()
st, d = api('GET', '/mymismo/staff/survey?summit=nola', tok=JO)
resp = d.get('experience', {}).get('responses', [])
ok('results carry the edited questions and the answer by choice id', st == 200 and any(q['id'] == 'q7' for q in d['questions']['experience']['qs']) and any(sorted(r['answers'].get('q7', [])) == ['mon','tue'] for r in resp), [d.get('questions', {}).get('experience', {}).get('qs', [])[:3], resp[-1:]])
st, d = api('GET', '/mymismo/staff/survey/questions?summit=nola', tok=JO)
ok('the survey is locked after its first answer', d['locked']['experience'] is True, d.get('locked'))
ex = d['surveys']['experience']; ex['qs'].pop(3)
st, d2 = api('POST', '/mymismo/staff/survey/questions', dict(summit='nola', survey='experience', **ex), tok=JO)
ok('removing a question is refused once answers are in', st == 409, [st, d2])
set_clock('')
print('\n'.join(RES))
