"""mk.py <set>: contexts of a set; mk.py <set> names|texts <pack> [parts]: a pack of everything left"""
import sys,subprocess; sys.path.insert(0,'tools'); import pack
S,T=pack.load(sys.argv[1]); ctx=sorted({r['context'] for k,r in S.items() if k not in T})
if len(sys.argv)<3: print(ctx)
else: print(subprocess.run(['python3','tools/pack.py','make',sys.argv[1],','.join(ctx)]+sys.argv[2:],capture_output=True,text=True))
