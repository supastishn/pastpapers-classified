"""Chemistry-only inventory and provenance for reviewed classification."""
import hashlib
import json
import re
import subprocess
import argparse
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'papers_CHEM_text'
AUDIT = BASE / 'audit'
TOPICS = {1:'States of matter',2:'Atoms, elements and compounds',3:'Stoichiometry',4:'Electrochemistry',5:'Chemical energetics',6:'Chemical reactions',7:'Acids, bases and salts',8:'The Periodic Table',9:'Metals',10:'Chemistry of the environment',11:'Organic chemistry',12:'Experimental techniques and chemical analysis'}
NAME = re.compile(r'0620_([msw])(\d{2})_qp_(\d+)')

def inventory():
    AUDIT.mkdir(exist_ok=True)
    dest = AUDIT / 'sources'
    dest.mkdir(exist_ok=True)
    sources = {}
    for p in sorted(BASE.rglob('*.txt')):
        if 'audit' in p.parts or 'CLASSIFIED' in p.parts:
            continue
        if NAME.fullmatch(p.stem):
            sources.setdefault(p.stem, {'texts': [], 'pdf': None})['texts'].append(str(p.relative_to(ROOT)))
    for p in sorted((ROOT/'papers_CHEM').glob('*.pdf')):
        if NAME.fullmatch(p.stem):
            sources.setdefault(p.stem, {'texts': [], 'pdf': None})['pdf'] = str(p.relative_to(ROOT))
    result=[]
    for stem, item in sorted(sources.items()):
        sess, yy, component=NAME.fullmatch(stem).groups()
        year=2000+int(yy); paper=int(component.lstrip('0')[0])
        group = (2 if paper==1 else 4 if paper==3 else paper) if year<=2015 else paper
        eligible = paper in ([1,3,5,6] if year<=2015 else [2,4,5,6])
        out=dest/(stem+'.txt')
        if item['pdf']:
            subprocess.run(['pdftotext','-layout',str(ROOT/item['pdf']),str(out)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        elif item['texts']:
            out.write_text((ROOT/item['texts'][0]).read_text(errors='replace'))
        text=out.read_text(errors='replace')
        item.update(stem=stem,year=year,session=sess,component=component,group=group,eligible=eligible,source=str(out.relative_to(ROOT)),sha256=hashlib.sha256(out.read_bytes()).hexdigest(),cover=text[:5000])
        result.append(item)
    (AUDIT/'inventory.json').write_text(json.dumps(result,indent=2))
    (AUDIT/'topics.json').write_text(json.dumps(TOPICS,indent=2))
    print('Sources:',len(result),'eligible:',sum(x['eligible'] for x in result))

def labels(question):
    result=[];parent=None
    for part in str(question).split(','):
        part=part.strip()
        if ' ' in part: continue
        if re.match(r'^\d+',part):parent=re.match(r'^\d+',part).group()
        elif parent: part=parent+part
        match=re.fullmatch(r'(\d+)((?:\([a-z0-9]+(?:[–-][a-z0-9]+)?\))*)',part)
        if not match: raise ValueError(part)
        number,suffix=match.groups();parts=re.findall(r'\(([^)]+)\)',suffix);expanded=[[]]
        roman=['i','ii','iii','iv','v','vi','vii','viii','ix','x','xi','xii','xiii','xiv','xv']
        for depth,piece in enumerate(parts):
            if '–' in piece or '-' in piece:
                first,last=re.split('[–-]',piece)
                if first in roman and last in roman and (depth>0 or len(first)>1 or len(last)>1):
                    values=roman[roman.index(first):roman.index(last)+1]
                elif len(first)==len(last)==1 and first.isalpha() and last.isalpha():
                    values=[chr(n) for n in range(ord(first),ord(last)+1)]
                else: raise ValueError(f'Unsupported question range: {part}')
                if not values: raise ValueError(f'Reversed question range: {part}')
            else:values=[piece]
            expanded=[prefix+[value] for prefix in expanded for value in values]
        result.extend(number+''.join(f'({x})' for x in seq) for seq in expanded)
    yield from result


def publish(partial=False):
    inventory_rows=json.loads((AUDIT/'inventory.json').read_text())
    sources={r['stem']:r for r in inventory_rows}
    queue=json.loads((ROOT/'classification_queue.json').read_text())
    batches=[b for b in queue['active'] + queue.get('completed', []) if b['subject']=='CHEM']
    records=[]; coverage=[]
    for batch in batches:
        a,b=batch['years']; folder=ROOT/batch['output']
        if partial and not all((folder/name).exists() for name in ('records.json','coverage.json')):
            continue
        batch_records=json.loads((folder/'records.json').read_text())
        batch_coverage=json.loads((folder/'coverage.json').read_text())
        assert isinstance(batch_records,list) and isinstance(batch_coverage,list), folder
        for row in batch_records:
            assert a<=sources[row['stem']]['year']<=b, row
        records.extend(batch_records);coverage.extend(batch_coverage)
    covered={r['stem']:r for r in coverage}
    assert len(covered)==len(coverage), 'Duplicate source coverage'
    counts=Counter(r['stem'] for r in records)
    years={}
    ready=set()
    for src in inventory_rows:
        if not src['eligible']:
            continue
        stem=src['stem']; review=covered.get(stem,{})
        year=years.setdefault(src['year'],dict(eligible=0,reviewed=0,remaining=[]))
        year['eligible']+=1
        if counts[stem] and counts[stem]==review.get('record_count') and review.get('review_complete',True):
            ready.add(stem)
            year['reviewed']+=1
        else:
            year['remaining'].append(stem)
    (AUDIT/'year_coverage.json').write_text(json.dumps(dict(sorted(years.items())),indent=2)+'\n')
    if not partial and any(y['remaining'] for y in years.values()):
        raise ValueError('Incomplete review. See year_coverage.json or use snapshot for finished papers.')
    records=[r for r in records if r['stem'] in ready]
    override_file=AUDIT/'evidence_overrides.json'
    overrides={(r['stem'],r['question']):r['evidence'] for r in json.loads(override_file.read_text())} if override_file.exists() else {}
    scoped_groups=defaultdict(list)
    for r in records:
        src=sources[r['stem']]
        component=str(r.get('cover_component') or src['component']).split('/')[-1]
        scoped_groups[(r['stem'],component,str(r['question']))].append(r)
    seen=set(); by_source=defaultdict(list); chapters=defaultdict(set)
    texts={}; holds=[]
    for r in records:
        stem=r['stem']; src=sources[stem]
        assert src['eligible'], f'Core-only record: {stem}'
        component=str(r.get('cover_component') or src['component']).split('/')[-1]
        assert component.lstrip('0')[0]==src['component'].lstrip('0')[0],stem
        key=(stem,component,str(r['question']),r.get('scope'))
        assert key not in seen, f'Duplicate record {key}'
        seen.add(key);by_source[(stem,component)].append(r)
        assert r['status'] in {'classified','retired','unresolved'},r
        assert r.get('reason') and r.get('evidence'),r
        topics=r['topics']
        assert (bool(topics) if r['status']=='classified' else not topics),r
        assert all(isinstance(t,int) and t in TOPICS for t in topics),r
        if stem not in texts:
            data=(ROOT/src['source']).read_bytes()
            assert hashlib.sha256(data).hexdigest()==src['sha256'],stem
            texts[stem]=re.sub(r'\s+',' ',data.decode(errors='replace')).strip()
        # Ignore layout whitespace when verifying a quoted source passage.
        norm=lambda s:re.sub(r'\s+',' ',s).strip()
        evidence=norm(r['evidence'])
        if (stem,str(r['question'])) in overrides:
            r['review_context']=evidence
            evidence=norm(overrides[(stem,str(r['question']))])
            r['evidence']=evidence
        if evidence not in texts[stem]:
            words=evidence.split()
            excerpt=next((fragment for width in range(min(len(words),16),3,-1)
                          for i in range(len(words)-width+1)
                          if (fragment:=' '.join(words[i:i+width])) in texts[stem]),None)
            if not excerpt:
                holds.append(dict(stem=stem,question=r['question'],reason='Check quotation'))
                continue
            r.update(review_context=evidence,evidence=excerpt)
        if r['status']=='classified':
            session={'m':'F/M','s':'M/J','w':'O/N'}[src['session']]
            peers=scoped_groups[(stem,component,str(r['question']))]
            if len(peers)>1 and any(peer['status']!='classified' for peer in peers):
                holds.append(dict(stem=stem,question=r['question'],scope=r.get('scope'),reason='Shared printed label includes retired or unresolved task'))
                continue
            if any(' ' in part.strip() for part in str(r['question']).split(',')):
                holds.append(dict(stem=stem,question=r['question'],reason='Shared printed label'))
            for label in labels(r['question']):
                ref=f"0620/{component}/{session}/{str(src['year'])[-2:]} Q{label}"
                for topic in topics:
                    chapters[(src['group'],topic)].add(ref)
    assert ready and ready == {stem for stem,component in by_source}
    for stem, rows in by_source.items():
        outcomes=defaultdict(list)
        for r in rows:
            for q in labels(r['question']):outcomes[q].append(r)
        questions=list(outcomes)
        for q,peers in outcomes.items():
            if len(peers)>1:
                scopes=[r.get('scope') for r in peers]
                assert all(scopes) and len(scopes)==len(set(scopes)) and len({r['question'] for r in peers})==1, f'Overlapping outcomes: {stem} Q{q}'
        for question in questions:
            assert not any(other.startswith(question+'(') for other in questions), f'Overlapping parent/child outcomes: {stem} Q{question}'
    # Preserve earlier chapter files as provenance before replacing reviewed output.
    backup=AUDIT/'preexisting_classified';backup.mkdir(exist_ok=True)
    for group in [2,4,5,6]:
        folder=BASE/f'paper{group}'/'CLASSIFIED';folder.mkdir(parents=True,exist_ok=True)
        for old in folder.glob('chapter*.txt'):
            save=backup/f'paper{group}_{old.name}'
            if not save.exists():save.write_bytes(old.read_bytes())
        for topic in TOPICS:
            refs=sorted(chapters[(group,topic)])
            header=f'Chapter {topic}: {TOPICS[topic]}\n' if group==4 else ''
            (folder/f'chapter{topic}.txt').write_text(header+'\n'.join(refs)+ ('\n' if refs else ''))
    (AUDIT/'publication_holds.json').write_text(json.dumps(holds,indent=2))
    (AUDIT/('snapshot_records.json' if partial else 'all_records.json')).write_text(json.dumps(records,indent=2))
    report={'sources':len(sources),'provisionally_eligible_sources':sum(r['eligible'] for r in inventory_rows),'reviewed_sources':len(by_source),'outcomes':dict(Counter(r['status'] for r in records)),'published_references':sum(map(len,chapters.values())),'coverage_entries':len(coverage)}
    report['reviewed_sources']=len(ready)
    if partial:
        report['snapshot']=True
        report['reviewed_references']=report.pop('published_references')
    (AUDIT/('snapshot.json' if partial else 'verification.json')).write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',nargs='?',default='inventory',choices=['inventory','publish','snapshot'])
    args=parser.parse_args()
    inventory() if args.action=='inventory' else publish(args.action=='snapshot')
