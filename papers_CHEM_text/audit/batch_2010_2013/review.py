import json,re,pathlib,hashlib
ROOT=pathlib.Path('papers_CHEM_text/audit/batch_2010_2013')
inventory=[x for x in json.load(open('papers_CHEM_text/audit/inventory.json')) if 2010<=x['year']<=2013]
def questions(item):
    text=pathlib.Path(item['source']).read_text()
    starts=list(re.finditer(r'^ {0,3}(\d{1,2}) +(?=\S)',text,re.M))
    out={}; last=0
    for i,m in enumerate(starts):
        n=int(m[1])
        if n!=last+1: continue
        end=next((z.start() for z in starts[i+1:] if int(z[1])==n+1),len(text))
        q=text[m.start():end]
        q=re.split(r'\n\s*(?:BLANK PAGE|The Periodic Table of)',q)[0]
        out[str(n)]=q;last=n
    return out
def compact(q):
    q=re.sub(r'© UCLES[^\n]*|\b0620/\d\d/[^\n]*|\[Turn over','',q)
    q=re.sub(r'\.{4,}',' … ',q)
    return '\n'.join(' '.join(l.split()) for l in q.splitlines() if l.strip() and not re.fullmatch(r'\s*\d+\s*',l))
if __name__=='__main__':
    import sys
    if len(sys.argv)>1:
        for item in inventory:
            if item['stem'] not in sys.argv[1:]:continue
            print('\n###',item['stem'])
            print(compact(pathlib.Path(item['source']).read_text().split('\f')[0]))
            for n,q in questions(item).items():print('\nQ'+n+' '+compact(q))
    else:
        for x in inventory:
            print(x['stem'],x['eligible'],list(questions(x)))
