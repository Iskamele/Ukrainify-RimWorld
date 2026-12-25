"""align.py <file> [set ...], lines "english|set:Context to copy from": every other label with that English takes its translation and forms.
Prints lines for fix.py; default: all mods"""
import sys,re; sys.path.insert(0,'tools'); import pack,rw
A=sys.argv[2:] or list(rw.MODS); D={s:pack.load(s) for s in A}
for line in open(sys.argv[1],encoding='utf-8'):
    if '|' not in line: continue
    en,ref=line.strip().split('|'); s,c=ref.split(':')
    S,T=D[s]; r=[k for k in T if k in S and S[k]['kind']=='label' and S[k]['context']==c and S[k]['en'].strip().lower()==en and k+'=forms' in T]
    if not r: print('NO REF',line.strip(),file=sys.stderr); continue
    uk,f=T[r[0]]['uk'],T[r[0]+'=forms']['uk']
    for x in A:
        S2,T2=D[x]
        for k in T2:
            if k in S2 and S2[k]['kind']=='label' and S2[k]['en'].strip().lower()==en and T2[k]['uk'].lower()!=uk.lower():
                print(k+'\t'+uk)
                if k+'=forms' in T2: print(k+'=forms\t'+f)
