"""Score the answers against Forge's AI by the rules in METHOD.md. usage: python3 score.py   (run from position_test/)"""
import json,glob,re,collections,random,sys
S={}
for f in glob.glob('positions/sel_*.json'):
    for p in json.load(open(f)): S[p['id']]=p
W=collections.defaultdict(dict);bad=0
for f in glob.glob('playouts/options.jsonl'):
    for l in open(f):
        try:r=json.loads(l)
        except: continue
        if r['hash']!=S[r['id']]['hash']: bad+=1;continue
        W[r['id']][r['first']]=r['wins']
FREE={}
for f in glob.glob('playouts/forge_unforced.jsonl'):
    for l in open(f):
        r=json.loads(l)
        if r['hash']==S[r['id']]['hash']: FREE[r['id']]=r['wins'][0]
FORCED_HOLD=lambda i:S[i]['mode']=='MAIN' and S[i]['options'][0].startswith('Cast nothing')
A=collections.defaultdict(dict)
for f in glob.glob('answers/*.json'):
    m=re.search(r'(\d+)_(\d+)_(plain|brief)_(\w+)\.json',f)
    try:d=json.load(open(f))
    except Exception as e: print('BAD',f,e);continue
    for i,v in d.items():
        k=ord(str(v['pick']).strip()[0].upper())-65
        if i in S and 0<=k<len(S[i]['order']): A[(m[4],m[3])][i]=S[i]['order'][k]
        else: print('odd',f,i,v)
mean=lambda x:sum(x)/len(x) if x else float('nan')
val={};halves={};base={};basehalf={}
for i,w in W.items():
    n=len(S[i]['options']);full=[];ok=True
    for o in range(n):
        v=[x for k in sorted(w) for x in w[k][o]]
        full.append(None if any(x is None for x in v) or not v else v)
    if full[0] is None or sum(v is not None for v in full)<2: continue
    if FORCED_HOLD(i):
        if i not in FREE: continue
        b=[FREE[i][k+j] for k in sorted(w) for j in range(len(w[k][0]))]  # the same deals
        if any(x is None for x in b): continue
    else: b=full[0]
    base[i]=mean(b);basehalf[i]=(mean(b[::2]),mean(b[1::2]))
    val[i]=[None if v is None else mean(v) for v in full]
    halves[i]=[None if v is None else (mean(v[::2]),mean(v[1::2])) for v in full]
def boot(d):
    G=collections.defaultdict(list)
    for i,x in d.items(): G[re.sub(r'-d\d+$','',i)].append(x)
    ks=list(G);random.seed(1);r=[]
    for _ in range(2000):
        s=[x for k in random.choices(ks,k=len(ks)) for x in G[k]];r.append(mean(s))
    r.sort();return r[50],r[1949]
if __name__=='__main__':
    print('positions',len(S),'rolled',len(W),'usable',len(val),'hash mismatch',bad)
    keys=[(m,a) for m in('haiku','sonnet','opus') for a in('plain','brief')]
    ids=[i for i in val if all(i in A[k] and val[i][A[k][i]] is not None for k in keys)]
    print('common ids',len(ids),'forge mean',round(100*mean([base[i] for i in ids]),1),'random',round(100*mean([mean([x for x in val[i] if x is not None]) for i in ids]),1))
    for k in keys:
        d={i:100*(val[i][A[k][i]]-base[i]) for i in ids}
        clear={}
        for i in ids:
            for h in(0,1):
                q=[x[h] for x in halves[i] if x]
                if max(q)-min(q)>=.15: clear.setdefault(i,[]).append(100*(halves[i][A[k][i]][1-h]-basehalf[i][1-h]))
        c={i:mean(v) for i,v in clear.items()}
        lo,hi=boot(d);cl,ch=boot(c) if c else(0,0)
        print(k,'vs forge %+.1f (%.1f..%.1f)'%(mean(list(d.values())),lo,hi),'| clear n=%d %+.1f (%.1f..%.1f)'%(len(c),mean(list(c.values())),cl,ch),'| same as forge %d%%'%(100*mean([A[k][i]==0 for i in ids])), {m:'%+.1f/%d'%(mean([d[i] for i in ids if S[i]['mode']==m]),sum(S[i]['mode']==m for i in ids)) for m in('MAIN','RESPOND','ATTACK','BLOCK')})

    for m in('haiku','sonnet','opus'):
        d={i:100*(val[i][A[(m,'brief')][i]]-val[i][A[(m,'plain')][i]]) for i in ids}
        print(m,'briefing effect %+.1f (%.1f..%.1f)'%(mean(list(d.values())),*boot(d)),'changed pick in',sum(A[(m,'brief')][i]!=A[(m,'plain')][i] for i in ids))
    for x,y in(('opus','haiku'),('opus','sonnet')):
        d={i:mean([100*(val[i][A[(x,a)][i]]-val[i][A[(y,a)][i]]) for a in('plain','brief')]) for i in ids}
        print(x,'minus',y,'%+.1f (%.1f..%.1f)'%(mean(list(d.values())),*boot(d)))
    d={i:mean([100*(val[i][A[k][i]]-base[i]) for k in keys]) for i in ids}
    print('all six vs forge %+.1f (%.1f..%.1f)'%(mean(list(d.values())),*boot(d)))
    for p in sorted({S[i]['pair'][:2] for i in ids}):
        e={i:v for i,v in d.items() if S[i]['pair'][:2]==p};print(' deck',p,len(e),'%+.1f (%.1f..%.1f)'%(mean(list(e.values())),*boot(e)))
    c={}
    for i in ids:
        for h in(0,1):
            o=max((k for k in range(len(val[i])) if halves[i][k]),key=lambda k:halves[i][k][h]);c.setdefault(i,[]).append(100*(halves[i][o][1-h]-basehalf[i][1-h]))
    c={i:mean(v) for i,v in c.items()};print('best option by playouts vs forge %+.1f (%.1f..%.1f)'%(mean(list(c.values())),*boot(c)))
