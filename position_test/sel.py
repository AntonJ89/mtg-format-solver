"""Sample positions from dump/<pair>.jsonl, written by `mtgsim.PositionRunner dump`.
usage: python3 sel.py <batch> <how many> <pair,pair,...>   (run from position_test/)"""
import json,random,re,sys,glob,collections
random.seed(20261226)
batch=sys.argv[1]; want=int(sys.argv[2]); pairs=sys.argv[3].split(',')
used=set()
for f in glob.glob('positions/sel_*.json'): used|={p['id'] for p in json.load(open(f))}
P=[]
for pr in pairs:
    for l in open(f'dump/{pr}.jsonl'):
        try:p=json.loads(l)
        except: continue
        p['pair']=pr;P.append(p)
def ok(p):
    o=p['options']
    if p['turn']<3 or len(set(o))<2 or p['id'] in used: return False
    if all(x.startswith('Play land') for x in o): return False
    life=int(re.search(r'Life: you (-?\d+)',p['text'])[1])
    if life<=0: return False
    if p['mode']=='END_STEP' and len(o)<3: return False
    return True
P=[p for p in P if ok(p)]
share={'MAIN':.46,'RESPOND':.2,'ATTACK':.16,'BLOCK':.12,'BLOCKED':.03,'END_STEP':.03}
random.shuffle(P)
P.sort(key=lambda p:-min(len(p['options']),3))   # prefer 3+ options, random within
cnt=collections.Counter();pc=collections.Counter();gt=set();S=[]
for relax in (1,2):
  for p in P:
    if len(S)>=want: break
    g=re.sub(r'-d\d+$','',p['id'])
    if p in S or (g,p['turn']) in gt: continue
    if pc[p['pair']]>=-(-want//len(pairs)): continue
    if relax==1 and cnt[p['mode']]>=share[p['mode']]*want: continue
    S.append(p);cnt[p['mode']]+=1;pc[p['pair']]+=1;gt.add((g,p['turn']))
for p in S:
    order=list(range(len(p['options'])));random.shuffle(order);p['order']=order  # letter i -> option order[i]
json.dump(S,open(f'positions/sel_{batch}.json','w'))
print(len(S),cnt,pc)
