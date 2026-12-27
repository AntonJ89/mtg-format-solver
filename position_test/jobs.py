"""Write the queue file for `mtgsim.PositionRunner queue`.
usage: python3 jobs.py 1,2,3,4 <deals> <first deal> <out.txt> [file with the ids to include]   (run from position_test/)"""
import json,sys,glob,os
D=os.path.realpath('../meta/standard/gauntlet')+'/'
batches,samples,first,out=sys.argv[1].split(','),sys.argv[2],sys.argv[3],sys.argv[4]
only=set(open(sys.argv[5]).read().split()) if len(sys.argv)>5 else None
with open(out,'w') as f:
    for b in batches:
        for p in json.load(open(f'positions/sel_{b}.json')):
            if only is not None and p['id'] not in only: continue
            pr,g,_=p['id'].split('-')
            f.write(' '.join([glob.glob(D+pr[:2]+'_*')[0],glob.glob(D+pr[3:]+'_*')[0],pr,g[1:],str(p.get('seed',5)),samples,first,p['id']])+'\n')
