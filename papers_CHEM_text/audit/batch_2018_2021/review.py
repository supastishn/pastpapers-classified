import json,re,pathlib,sys
ROOT=pathlib.Path('papers_CHEM_text/audit/batch_2018_2021')
INV=[x for x in json.load(open('papers_CHEM_text/audit/inventory.json')) if 2018<=x['year']<=2021]
def questions(x):
 t=pathlib.Path(x['source']).read_text()
 starts=list(re.finditer(r'^\s{0,3}(\d{1,2})\s{2,}(?=\S)',t,re.M))
 # Only the sequential question run is used; page numbers have no text on same line.
 out={}; expected=1
 for i,m in enumerate(starts):
  n=int(m[1])
  if n!=expected: continue
  end=starts[i+1].start() if i+1<len(starts) else len(t)
  out[str(n)]=t[m.start():end]; expected+=1
 return out
def compact(t):
 lines=[]
 for l in t.splitlines():
  if re.search(r'© UCLES|\[Turn over|^\s*BLANK PAGE|Permission to reproduce|Cambridge International|^\s*0620/|^\s*The Periodic Table',l):continue
  l=re.sub(r'\.{3,}',' ',l)
  l=' '.join(l.split())
  if l and not l.isdigit(): lines.append(l)
 return '\n'.join(lines)
if __name__=='__main__':
 for x in INV:
  if x['eligible'] and any(a in x['stem'] for a in sys.argv[1:]):
   print('\n###',x['stem'])
   for n,t in questions(x).items(): print(compact(t))
