"""s.py <pack> <step>: every step-th item of a translated pack, English and Ukrainian, to read"""
import json,sys
f,step=sys.argv[1],int(sys.argv[2])
a={l.split('\t')[0]:l.rstrip('\n').split('\t')[1] for l in open(f'local/packs/{f}.tsv') if l.strip()}
for i in json.load(open(f'local/packs/{f}.json'))['items']:
    if int(i['n'])%step==0: print(i['n'],i['key'].split('|')[-1][:60],'|',i['en'][:500],'\n   ',a[i['n']][:500])
