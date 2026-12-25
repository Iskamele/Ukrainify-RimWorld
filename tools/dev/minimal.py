"""minimal.py <ModsConfig.xml>: keep only the game, its DLC, Harmony and this mod in the list of active mods"""
import sys,re
p=sys.argv[1];s=open(p,encoding='utf-8').read()
m=re.search(r'<activeMods>(.*?)</activeMods>',s,re.S)
ids=re.findall(r'<li>(.*?)</li>',m.group(1))
keep=[i for i in ids if i.lower()=='brrainz.harmony' or i.lower().startswith('ludeon.')]+['iskamele.ukrainify.rimworld']
open(p,'w',encoding='utf-8').write(s[:m.start(1)]+'\n'+''.join('    <li>%s</li>\n'%i for i in keep)+'  '+s[m.end(1):])
print(keep)
