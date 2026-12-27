import json,sys,glob,os
D='/home/user/mtg-format-solver/meta/standard/gauntlet/'
batches,samples,first,out=sys.argv[1].split(','),sys.argv[2],sys.argv[3],sys.argv[4]
only=set(open(sys.argv[5]).read().split()) if len(sys.argv)>5 else None
with open(out,'w') as f:
    for b in batches:
        for p in json.load(open(f'sel_{b}.json')):
            if only is not None and p['id'] not in only: continue
            if os.path.exists(f"roll/{p['id']}_{first}.jsonl"): continue
            pr,g,_=p['id'].split('-')
            f.write(' '.join([glob.glob(D+pr[:2]+'_*')[0],glob.glob(D+pr[3:]+'_*')[0],pr,g[1:],str(p.get('seed',5)),samples,first,p['id']])+'\n')
