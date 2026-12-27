"""Write the prompt files, one per chunk of positions and arm (plain, brief), to prompts/.
usage: python3 prompts.py <batch> <positions per chunk>   (run from position_test/)"""
import json,re,sys,glob,os
os.makedirs('prompts',exist_ok=True)
batch=sys.argv[1];size=int(sys.argv[2])
S=sorted(json.load(open(f'positions/sel_{batch}.json')),key=lambda p:p['pair'])
O=json.load(open('card_texts.json'))
D='../meta/standard/gauntlet/'
def dl(n):
    t=open(glob.glob(D+n+'_*')[0]).read();return re.search(r'\[Main\]\n(.*?)\[Side',t,re.S)[1].strip().replace('\n',', ')
R=lambda f:open(f'briefings/{f}.md').read().strip()
chunks=[S[i:i+size] for i in range(0,len(S),size)]
for ci,C in enumerate(chunks):
    body='\n\n'.join('=== POSITION %s\n%s\nOptions:\n%s'%(p['id'],p['text'],'\n'.join('%s) %s'%(chr(65+k),p['options'][i][:420]) for k,i in enumerate(p['order']))) for p in C)
    names=[n for n in O if n.split(' //')[0] in body]
    txt='\n'.join('- '+O[n] for n in names)
    for arm in('plain','brief'):
        h="You are playing Magic: The Gathering (Standard, best of one). Each position below is independent. For each one choose the single option that gives you the best chance of winning the game. #numbers only tell copies apart. The options are the only ones allowed; after your choice the turn continues normally, so other plays you can still afford may follow.\n\n"
        if arm=='brief':
            for a in sorted({p['pair'][:2] for p in C}): h+=f"BRIEFING (positions whose id starts with {a}v)\n{R('deck'+a)}\nYour main deck: {dl(a)}\n\n"
            for b in sorted({p['pair'][3:] for p in C}): h+=f"MATCHUP BRIEFING (positions whose id contains v{b}-)\n{R('opp'+b)}\nTypical opposing main deck: {dl(b)}\n\n"
        open(f'prompts/{batch}_{ci}_{arm}.md','w').write(h+'CARD TEXTS\n'+txt+'\n\nPOSITIONS\n'+body+'\n')
print(len(chunks))
