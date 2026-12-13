"""Extract Physics PDFs and inventory cover-verified qualifications (no PDF model input)."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from phys_4ph1 import extract_paper_key

ROOT = Path('papers_PHYS_text')
TOPICS = ['Forces and motion', 'Electricity', 'Waves', 'Energy resources and energy transfers',
          'Solids, liquids and gases', 'Magnetism and electromagnetism',
          'Radioactivity and particles', 'Astrophysics']

def prepare():
    ROOT.mkdir(exist_ok=True)
    records, sources, seen = [], {}, {}
    for pdf in sorted(Path('papers_PHYS').glob('*.pdf')):
        txt = ROOT / (pdf.stem + '.txt')
        result = subprocess.run(['pdftotext', '-layout', str(pdf), str(txt)], capture_output=True)
        if result.returncode:
            records.append(dict(pdf=str(pdf), status='extraction_failed'))
            continue
        text = txt.read_text(errors='replace')
        cover = text.split('\f')[0]
        codes = re.findall(r'(?i)\b(4PH1|4PH0|4420)\s*[/ ]\s*(1PR?|2PR?|\d+[A-Z]?)\b', cover)
        key = extract_paper_key(pdf.name)
        if not codes:
            # Some old covers put the code and component on separate lines.
            spec = re.search(r'\b(4PH1|4PH0|4420)\b', cover, re.I)
            comp = re.search(r'\b(1PR?|2PR?)\b', cover, re.I)
            if spec and comp:
                codes = [(spec.group(1), comp.group(1))]
        if not codes:
            records.append(dict(pdf=str(pdf), text=str(txt), status='unverified_cover'))
            continue
        spec, component = (x.upper() for x in codes[0])
        # Filename chronology is a fallback only; identity always comes from the cover.
        if not key:
            key = extract_paper_key(spec + '_' + component + '_' + pdf.name)
        date = re.search(r'(?i)\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+\d+\s+(January|June|May|November|October)\s+(20\d\d)', cover)
        if key:
            _, year, sess, _ = key.split('_', 3)
        elif date:
            month, year = date.groups()
            sess = 'jan' if month.lower() == 'january' else ('jun' if month.lower() in ('may','june') else 'nov')
        elif '202104' in pdf.name:
            year, sess = '2021', 'jun'
        else:
            records.append(dict(pdf=str(pdf), text=str(txt), status='unresolved_date', qualification=spec))
            continue
        session_ref = {'jan':'F/M','jun':'M/J','nov':'O/N'}[sess]
        ref = f"{spec}/{component}/{session_ref}/{year[-2:]}"
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        rec = dict(reference=ref, qualification=spec, component=component, year=int(year), session=sess,
                   pdf=str(pdf), text=str(txt), sha256=digest)
        if ref in seen:
            rec.update(status='duplicate_identity', canonical=seen[ref])
        else:
            seen[ref] = str(pdf)
            rec['status'] = 'eligible' if spec == '4PH1' else 'legacy_separate'
            sources[ref] = dict(pdf=str(pdf), text=str(txt), sha256=digest)
        records.append(rec)
    (ROOT / 'inventory.json').write_text(json.dumps(records, indent=2))
    (ROOT / 'paper_sources.json').write_text(json.dumps(sources, indent=2))
    print({s:sum(r['status']==s for r in records) for s in sorted({r['status'] for r in records})})

if __name__ == '__main__':
    prepare()
