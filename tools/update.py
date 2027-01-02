#!/usr/bin/env python3
"""Add study material to index.html from a JSON patch, then raise the offline version in sw.js.

Usage: python3 tools/update.py patch.json     (add --check to validate only)
       python3 tools/update.py --show         (courses, topics, lectures, files, assignments, exam dates)

Saved answers go BY POSITION: lectures, cards and questions are only ever added at the end.
Patch (every key optional):
{"scan":"YYYY-MM-DD",
 "lectures":{"<k>":[{"d":"YYYY-MM-DD","t":"title","len":"1:40","sum":["<b>מושג:</b> ..."],"hl":[],"ex":[],"task":[],
                     "cards":[["q","a"]],"quiz":[{"q":"","o":["","","",""],"a":0,"e":"","t":"topic"}],
                     "src":"summary" (recording summary), "slides" or "captions","rec":678861}]},
 "mat":{"<k>":["new file name"]},
 "asg":[{"id":"dec-ex6","k":"dec","t":"","n":"","d":"YYYY-MM-DD or null","tm":"23:59","sub":0,"u":"https://el1.netanya.ac.il/..."}],
 "exam":{"<k>":{"a":"","b":"","room":""}},
 "topics":{"<k>":{"<exact title>":{"w":"שבוע 9","p":["..."]}}}}
"asg" with an existing id changes only the given fields. "topics" marks a topic as taught and may replace its text."""
import json,re,sys,os,random,subprocess
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));H=R+'/index.html';D=json.JSONDecoder();KS=['fin','hr','ops','dec','wri']
DATE=re.compile(r'^20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$');TIME=re.compile(r'^([01]?\d|2[0-3]):[0-5]\d$')
def span(s,n):
    i=s.index(f'const {n}=')+len(f'const {n}=');o,e=D.raw_decode(s,i);return o,i,e
def put(s,n,o):
    _,i,e=span(s,n);return s[:i]+json.dumps(o,ensure_ascii=False).replace('</','<\\/')+s[e:]
def need(c,m):
    if not c:sys.exit('ERROR: '+m)
def text(x,m,html=False):
    need(isinstance(x,str) and x.strip(),m+': empty text')
    left=re.sub(r'</?b>|<span class="f">|</span>','',x) if html else x
    need(not re.search(r'<[a-zA-Z/!]',left),m+': only <b> and <span class="f"> are allowed')
    need(not re.search(r'(?<!\d)\d{9}(?!\d)|[\w.]+@[\w.]+\.\w+',x),m+': looks like an ID number or e-mail; the site is public')
def live(s):
    """the page's own data as it is after the updates, read with node"""
    a=s.index('const C27A=');b=s.index('const tsF=');js='const MAT='+json.dumps(span(s,'MAT')[0])+';'+s[a:b]
    js+=';process.stdout.write(JSON.stringify({C:C27A,A:ASG,R:REC,L:Object.fromEntries(Object.entries(LEC).map(([k,v])=>[k,v.map(l=>({d:l.d,t:l.t}))])),M:MAT}))'
    return json.loads(subprocess.run(['node','-'],input=js,capture_output=True,text=True,check=True).stdout)
def main(a):
    s=open(H,encoding='utf8').read();V=live(s)
    if a==['--show']:
        for c in V['C']:
            k=c['k'];print(k,c['name'],'mid',c['mid'],c.get('ex'),'|',c['sched'])
            for t in c['topics']:print('   topic',t['w'],'|',t['t'],'| NOT TAUGHT YET' if t.get('later') else '')
            for l in V['L'][k]:print('   lecture',l['d'],l['t'],'rec',V['R'].get(k,{}).get(l['d'][5:]))
            print('   files',' ; '.join(V['M'][k]))
        for x in V['A']:print('asg',json.dumps(x,ensure_ascii=False))
        print(re.search(r"const SCAN='[\d-]+'",s)[0]);return
    P=json.load(open(a[0],encoding='utf8'));need(set(P)<={'scan','lectures','mat','asg','exam','topics'},'unknown key in patch');log=[]
    LEC,_,_=span(s,'LEC');M,_,_=span(s,'MAT');U,_,_=span(s,'AUTO');C={c['k']:c for c in V['C']}
    for k,ls in P.get('lectures',{}).items():
        need(k in KS,'unknown course '+k);oq={q['q'] for l in LEC[k] for q in l.get('quiz',[])}
        for l in sorted(ls,key=lambda x:x['d']):
            m=f"{k} {l['d']}";need(DATE.match(l['d']),m+': bad date');need(l['d']>LEC[k][-1]['d'],m+': lectures are only added after the last one ('+LEC[k][-1]['d']+')')
            need(l.get('src') in('captions','slides','summary'),m+': src must be captions, slides or summary');text(l['t'],m);need(l.get('sum'),m+': no summary')
            n={'d':l['d'],'t':l['t'],'len':l.get('len',''),'src':l['src']}
            for f in('sum','hl','ex','task'):n[f]=l.get(f,[]);[text(x,m,1) for x in n[f]]
            n['cards']=l.get('cards',[]);[(text(q,m),text(b,m)) for q,b in n['cards']];n['quiz']=[]
            for q in l.get('quiz',[]):
                [text(x,m) for x in [q['q'],q['e'],*q['o']]];need(len(q['o'])==4==len(set(q['o'])) and q['a'] in range(4),m+': four different options and a valid answer: '+q['q']);need(q['q'] not in oq,m+': question exists: '+q['q']);oq.add(q['q'])
                o=q['o'][:];right=o[q['a']];random.Random(q['q']).shuffle(o);n['quiz'].append({'q':q['q'],'o':o,'a':o.index(right),'e':q['e'],'t':q.get('t') or 'מההרצאות'})
            if l.get('rec'):need(isinstance(l['rec'],int),m+': rec is a number');U['rec'].setdefault(k,{})[l['d'][5:]]=l['rec']
            LEC[k].append(n);log.append(f"+lecture {m} {l['t']} ({len(n['cards'])} cards, {len(n['quiz'])} questions)")
    for k,v in P.get('mat',{}).items():
        need(k in KS,'unknown course '+k)
        for x in v:
            text(x,k)
            if x not in M[k]:M[k].append(x);log.append(f'+file {k} {x}')
    ids={x['id'] for x in V['A']}
    for x in P.get('asg',[]):
        i=x['id'];need(i in ids or (x.get('k') in KS and x.get('t')),'new assignment needs k and t: '+i);need(x.get('d') is None or DATE.match(x['d']),'bad date in '+i);need(not x.get('tm') or TIME.match(x['tm']),'bad hour in '+i);need(not x.get('u') or x['u'].startswith('https://el1.netanya.ac.il/'),'bad link in '+i)
        o=next((y for y in U['asg'] if y['id']==i),None);log.append(('~' if i in ids else '+')+'assignment '+i)
        if o:o.update(x)
        else:U['asg'].append(x if i in ids else {'d':None,**x})
    for k,e in P.get('exam',{}).items():
        need(k in C and C[k].get('ex'),k+' has no exam');need(set(e)<={'a','b','room'} and all(DATE.match(e[f]) for f in('a','b') if f in e),k+': bad exam');log.append(f"~exam {k} {C[k]['ex']} -> {e}");U['exam'].setdefault(k,{}).update(e)
    for k,ts in P.get('topics',{}).items():
        for t,v in ts.items():
            need(any(z['t']==t for z in C[k]['topics']),f'{k}: no such topic {t}');need(set(v)<={'w','p'},k+': bad topic');[text(x,k,1) for x in v.get('p',[])];U['topics'].setdefault(k,{}).setdefault(t,{}).update(v);log.append(f'~topic {k} {t}')
    for n,o in(('LEC',LEC),('MAT',M),('AUTO',U)):s=put(s,n,o)
    if 'scan' in P:need(DATE.match(P['scan']),'bad scan');s=re.sub(r"const SCAN='[\d-]+'",f"const SCAN='{P['scan']}'",s)
    live(s);print('\n'.join(log) or 'nothing to add')
    if '--check' in a:return
    open(H,'w',encoding='utf8').write(s)
    w=open(R+'/sw.js',encoding='utf8').read();w2=re.sub(r"const CACHE='nac-v(\d+)'",lambda m:f"const CACHE='nac-v{int(m[1])+1}'",w);need(w2!=w,'sw.js');open(R+'/sw.js','w',encoding='utf8').write(w2)
if __name__=='__main__':need(len(sys.argv)>1,__doc__);main(sys.argv[1:])
