"""Print the positions where Claude lost and gained the most against Forge. usage: python3 look.py <losses> <gains>"""
import score as s,collections
A,S,val=s.A,s.S,s.val
ms=[('haiku','brief'),('sonnet','brief'),('opus','brief'),('haiku','plain'),('sonnet','plain'),('opus','plain')]
r=[]
for i in val:
    if i not in s.base: continue
    d=[100*(val[i][A[k][i]]-s.base[i]) for k in ms if i in A[k] and val[i][A[k][i]] is not None]
    r.append((sum(d)/len(d),i))
r.sort()
import sys
for x,i in r[:int(sys.argv[1])]+r[-int(sys.argv[2]):]:
    print('%+.0f'%x,i,S[i]['mode'],'| FORGE:',S[i]['options'][0][:110],[None if v is None else round(100*v) for v in val[i]])
    for k,n in collections.Counter(A[m][i] for m in ms if i in A[m]).most_common(): print('     ',n,'x',S[i]['options'][k][:110])
