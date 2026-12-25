# -*- coding: utf-8 -*-
"""active mods: which have Ukrainian, how much English text each holds (an estimate: common text fields of Defs, Keyed);
writes local/modlist.json for candidates.py. macOS paths"""
import re, json, sys, xml.etree.ElementTree as ET
from pathlib import Path
H = Path.home()/'Library/Application Support'
G = H/'Steam/steamapps/common/RimWorld'
roots = [H/'Steam/steamapps/workshop/content/294100', G/'RimWorld.app/Mods', G/'Mods']
active = [li.text.strip().lower() for li in ET.parse(H/'RimWorld/Config/ModsConfig.xml').getroot().find('activeMods')]
FIELD = re.compile(r'<(label|labelShort|labelPlural|description|reportString|jobString|letterText|letterLabel|baseDescription|title|titleShort|pawnSingular|pawnsPlural|verb|gerund|helpText|text|customLabel|labelNoun|deathMessage|beginLetter|successMessage|inspectLine|skillLabel|theme|member|adjective)>([^<]{2,})</\1>')
RULE = re.compile(r'<li>([^<>]*?->[^<]+|[^<>]*?-&gt;[^<]+)</li>')
def attr(root, name):
    e = root.find(name)
    return (e.text or '').strip() if e is not None else ''
mods = {}
ukr_targets = []
for r in roots:
    for d in r.iterdir() if r.exists() else []:
        a = next((p for p in d.glob('[Aa]bout/[Aa]bout.xml')), None)
        if not a: continue
        try: x = ET.parse(a).getroot()
        except ET.ParseError: continue
        pid = attr(x, 'packageId').lower()
        if pid in active or pid + '_steam' in active: mods.setdefault(pid, (d, attr(x, 'name') or d.name, attr(x, 'author')))
def folders(d):
    vs = [p for p in d.iterdir() if p.is_dir() and re.fullmatch(r'v?1\.\d', p.name)]
    best = max(vs, key=lambda p: float(p.name.strip('v')), default=None)
    return [p for p in (d, d/'Common', best) if p and p.exists()], best
out = []
for pid, (d, name, author) in mods.items():
    langs = {p.name for p in d.glob('**/Languages/*') if p.is_dir()} | {p.stem for p in d.glob('**/Languages/*.tar')}
    top, best = folders(d)
    texts = {}
    files = set()
    old = lambda f: any(re.fullmatch(r'v?1\.\d', part) and (not best or part != best.name) for part in f.relative_to(d).parts)
    for f in d.glob('**/*.xml'):
        rel = f.relative_to(d).parts
        if old(f): continue
        if 'Defs' in rel or 'Patches' in rel:
            t = f.read_text(encoding='utf-8', errors='replace')
            t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
            for m in FIELD.finditer(t): texts[m[2].strip()] = 'def'
            for m in RULE.finditer(t): texts[m[1].strip()] = 'rule'
        elif 'Languages' in rel and 'English' in rel:
            t = re.sub(r'<!--.*?-->', '', f.read_text(encoding='utf-8', errors='replace'), flags=re.S)
            for m in re.finditer(r'<([\w.\-]+)>([^<]{2,})</\1>', t): texts[m[2].strip()] = 'key'
    kinds = list(texts.values())
    out.append(dict(id=pid, name=name, author=author, ukr=any('krain' in l for l in langs), rus=any('ussian' in l for l in langs),
                    n=len(texts), chars=sum(map(len, texts)), keys=kinds.count('key'), defs=kinds.count('def'), rules=kinds.count('rule'),
                    han=sum(bool(re.search('[\u4e00-\u9fff]', t)) for t in texts), dir=str(d)))
json.dump(out, open('local/modlist.json', 'w'), ensure_ascii=False)
no = [m for m in out if not m['ukr']]
print('active', len(active), 'found', len(out), 'with Ukrainian', len(out)-len(no), 'without', len(no), 'of them with text', sum(m['n']>5 for m in no))
print('missing', [a for a in active if a.replace('_steam','') not in mods and not a.startswith('ludeon')][:20])
for m in sorted(no, key=lambda m: -m['chars']): 
    if m['n'] > 5: print(m['chars']//1000, 'k', m['n'], 'k%d d%d r%d' % (m['keys'], m['defs'], m['rules']), m['name'][:60], '|', m['author'][:25], '|', m['id'], 'HAN%d' % m['han'] if m['han'] > 5 else '')
