"""us.py <dll>: the string constants of an assembly, to see which texts and keys a mod really uses"""
import sys,re
b=open(sys.argv[1],'rb').read()
for m in re.finditer(rb'(?:[\x20-\x7e]\x00){4,}',b): print(m.group().decode('utf-16le'))
