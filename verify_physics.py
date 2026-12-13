"""Reconcile archived 4PH1 dates and preserve review evidence before publication."""
import json
import hashlib
import re
from collections import Counter
from pathlib import Path

from merge_classification_reviews import merge, normal, ROOT

BASE = ROOT / 'papers_PHYS_text'
REVIEW = BASE / 'review_2019_2026'
DEST = BASE / 'audit' / 'verified'


def literal_excerpt(text, evidence):
    if evidence in text:
        return evidence
    # Multi-line option lists often include margin labels between lines.
    words = evidence.split()
    for width in range(min(14, len(words)), 2, -1):
        for i in range(len(words) - width + 1):
            excerpt = ' '.join(words[i:i + width])
            if excerpt in text:
                return excerpt
    raise ValueError(evidence)


def verify():
    sources = json.loads((BASE / 'paper_sources.json').read_text())
    manifest = json.loads((ROOT / 'papers_PHYS/download_manifest.json').read_text())
    coverage = json.loads((REVIEW / 'coverage.json').read_text())['sources']
    rows = json.loads((REVIEW / 'records.json').read_text())
    ocr = BASE / 'audit' / 'ocr'
    if (ocr / 'coverage.json').exists():
        recovered = json.loads((ocr / 'coverage.json').read_text())['sources']
        for paper in recovered:
            pdf = ROOT / 'papers_PHYS' / Path(paper['source']).with_suffix('.pdf').name
            sources[paper['paper_reference']] = dict(text=paper['source'],pdf=str(pdf.relative_to(ROOT)),
                sha256=hashlib.sha256(pdf.read_bytes()).hexdigest())
        coverage.extend(recovered)
        rows.extend(json.loads((ocr / 'records.json').read_text()))
    counts = Counter(r['paper_reference'] for r in rows)
    accepted, duplicates, texts = {}, {}, {}
    for paper in coverage:
        ref = paper['paper_reference']
        assert paper['identity_verified'] and counts[ref] == paper['reviewed_count'], ref
        text = normal((ROOT / paper['source']).read_text())
        if ref.endswith('/O/N/20'):
            summer = ref.replace('/O/N/', '/M/J/')
            other = normal((ROOT / sources[summer]['text']).read_text())
            assert re.findall('[a-zA-Z]{4,}', text) == re.findall('[a-zA-Z]{4,}', other)
            assert re.search(r'(May|June) 2020', paper['printed_cover_date'])
            duplicates[ref] = summer
            continue
        assert sources[ref]['text'] == paper['source'], ref
        if paper['chronology_publication_hold']:
            _, code, first, last, year = ref.split('/')
            series = {'F/M': 'jan', 'M/J': 'jun', 'O/N': 'nov'}[first + '/' + last]
            key = f'4ph1_20{year}_{series}_{code.lower()}'
            links = [r['url'] for r in manifest if r['key'] == key or (
                r['filename'] == Path(sources[ref]['pdf']).name and f'/20{year}-{series}/' in r['url'].lower())]
            assert len({url.split('/')[2] for url in links}) >= 2, ref
            assert any(url.endswith('/' + Path(sources[ref]['pdf']).name) for url in links), ref
            paper.update(archive_series_links=links, chronology_publication_hold=False,
                         date_basis='Archive series only. No sitting date asserted for undated material.')
        texts[ref] = text
        accepted[ref] = paper
    assert counts.keys() == accepted.keys() | duplicates.keys()
    result = []
    for row in rows:
        ref = row['paper_reference']
        if ref in duplicates:
            continue
        assert row['source'] == accepted[ref]['source']
        assert row['reference'] == ref + ' ' + row['question']
        evidence = normal(row['evidence'])
        if evidence not in texts[ref]:
            row['review_context'] = evidence
            row['evidence'] = literal_excerpt(texts[ref], evidence)
        if row['status'] != 'classified':
            row['unpublished_topics'], row['topics'] = row['topics'], []
        result.append(row)
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / 'coverage.json').write_text(json.dumps(dict(sources=list(accepted.values()),
        duplicate_references=duplicates, outcomes=len(result)), indent=2))
    output = DEST / 'records.json'
    output.write_text(json.dumps(result, indent=2))
    merge('PHYS', [output])
    for ref in duplicates:
        sources.pop(ref,None)
    (BASE / 'paper_sources.json').write_text(json.dumps(sources,indent=2))


if __name__ == '__main__':
    verify()
