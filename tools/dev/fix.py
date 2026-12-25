"""fix.py <file>: lines key<TAB>Ukrainian -> merged into translation/texts (src taken from the source). A key may be of any set."""
import sys,subprocess; sys.path.insert(0,'tools'); import pack
out=[];c={}
for l in open(sys.argv[1]):
    if not l.strip(): continue
    k,u=l.rstrip('\n').split('\t'); s=k.split('|')[0]
    S=c.setdefault(s,pack.load(s))[0]; b=k[:-6] if k.endswith('=forms') else k
    if b not in S: sys.exit('no key '+k)
    out.append(f"{k}\t{u}\t{S[b]['src']}")
open('local/packs/fix.batch','w').write('\n'.join(out)+'\n')
print(subprocess.run(['python3','tools/merge.py','local/packs/fix.batch','--status','ai'],capture_output=True,text=True))
