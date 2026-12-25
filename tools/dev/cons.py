"""cons.py [set ...]: the same English label with another Ukrainian across these sets (default: all mods)"""
import sys,collections; sys.path.insert(0,'tools'); import pack,rw
A=sys.argv[1:] or list(rw.MODS); d=collections.defaultdict(lambda:collections.defaultdict(list))
for s in A:
    S,T=pack.load(s)
    for k in T:
        if k in S and S[k]['kind']=='label': d[S[k]['en'].strip().lower()][T[k]['uk'].strip()].append(k)
n=0
for e,v in sorted(d.items()):
    if len({x.lower() for x in v})>1: n+=1; print(e,'=>',' || '.join(f"{u} [{','.join(sorted({k.split('|')[0]+':'+k.split('|')[2] for k in ks}))}]" for u,ks in v.items()))
print(n)
