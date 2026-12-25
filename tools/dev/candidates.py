# -*- coding: utf-8 -*-
"""candidates from the dump of the game: exact unique characters per mod without Ukrainian
(run dump.sh and mods.py first)"""
import json,re,sys
from pathlib import Path
sys.path.insert(0,'tools'); import rw
D=Path.home()/'Library/Application Support/RimWorld/UkrainifyDump'
M={m['id']:m for m in json.load(open('local/modlist.json'))}
done=set(rw.SETS.values()); out=[]
for f in D.glob('*.tsv'):
    pid=f.stem
    if pid in done or pid.startswith('ludeon') or pid not in M: continue
    rows=[l.split('\t') for l in f.read_text(encoding='utf-8').splitlines()]
    en={r[3] for r in rows if len(r)>3 and not re.match(r'(Blueprint|Frame)_',r[2])}
    cyr=sum(bool(re.search('[А-Яа-яіїє]',t)) for t in en); en={t for t in en if not re.search('[А-Яа-яіїє]',t)}
    out.append((sum(map(len,en)),len(en),cyr,M[pid]))
out.sort(key=lambda x:-x[0]); json.dump([(c,n,m['id'],m['dir'].rsplit('/',1)[-1]) for c,n,_,m in out if not m['ukr']],open('local/candidates.json','w'))
print(len(out),'sum k',sum(x[0] for x in out)//1000)
for c,n,cy,m in out[:95]: print(f"{c/1000:.0f}k {n} {'UKR ' if m['ukr'] else ''}{m['name'][:58]} | {m['author'][:22]} | {m['id']} {'cyr%d'%cy if cy>5 else ''}")
