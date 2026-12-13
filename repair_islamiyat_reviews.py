"""Prepare centrally verified records while preserving original review checkpoints."""
import json
import re
from pathlib import Path

BASE = Path('papers_ISL_text')
AUDIT = BASE / 'audit'


def normal(text):
    return re.sub(r'\s+', ' ', text).strip()


def prepare():
    older = json.loads((BASE / 'staging/review_2013_2022.json').read_text())
    repairs = dict(json.loads(Path('/tmp/opencode/islamiyat_evidence_repairs.json').read_text()))
    for index, row in enumerate(older):
        source = normal((BASE / row['source']).read_text())
        if normal(row['evidence']) in source:
            continue
        old = row['evidence']
        if index in repairs:
            excerpt = repairs[index]
        elif row.get('prescribed_id') == 'Hadith 17':
            excerpt = 'Modesty produces nothing but good.'
        elif row['ref'] == '0493/21/O/N/16 Q3(a)(i)':
            excerpt = 'the election of the caliph ‘Uthman, and'
        else:
            raise ValueError(('Unverified quotation', row['ref']))
        assert excerpt in source, row['ref']
        row.update(review_context=old, evidence=excerpt)
    recent = json.loads((BASE / 'staging/review_2023_2026.json').read_text())
    resolved = 0
    for row in recent:
        if row['status'] != 'unresolved':
            continue
        assert row.get('option_identity_uncertain'), row
        layout_path = AUDIT / 'layout_sources' / row['source']
        layout = normal(layout_path.read_text())
        evidence = normal(row['evidence'])
        position = layout.find(evidence)
        assert position >= 0, row
        labels = list(re.finditer(r'\((?:i|ii|iii|iv)\)', layout[:position]))
        assert labels, row
        label = labels[-1].group()
        old_ref = row['ref']
        question = re.sub(r'\((?:i|ii|iii|iv)\)$', label, row['question'])
        ref = re.sub(r' Q.*$', ' ' + question, old_ref)
        row.update(question=question, ref=ref, status='classified',
                   option_identity_uncertain=False, original_provisional_reference=old_ref,
                   layout_source=str(layout_path),
                   rationale=f"Layout-preserved TXT confirms option {label} for {row['prescribed_id']}. "
                             + row['rationale'].split(' TXT extraction')[0])
        resolved += 1
    rows = older + recent
    merged = {}
    duplicate_extraction_records = []
    for row in rows:
        if row['ref'] == '0493/11/O/N/22 Q2(a)':
            # This record quotes the continuation of Q2(b). Actual Q2(a)
            # already has disjoint (i)/(ii) records below.
            duplicate_extraction_records.append(row)
            continue
        assert normal(row['evidence']) in normal((BASE / row['source']).read_text()), row
        if row['status'] != 'classified':
            row['unpublished_topics'] = row['chapters']
            row['chapters'] = []
        # Some choices share one printed label. Keep their identities in the
        # audit while publishing only the actual printed question reference.
        actual_ref = re.sub(r'\s+\[.*\]$', '', row['ref'])
        actual_question = re.sub(r'\s+\[.*\]$', '', row['question'])
        row.update(ref=actual_ref, question=actual_question)
        if actual_ref in merged:
            parent = merged[actual_ref]
            assert parent['status'] == row['status'], actual_ref
            parent.setdefault('offered_choice_records', []).append(row)
            parent['chapters'] = sorted(set(parent['chapters']) | set(row['chapters']))
        else:
            merged[actual_ref] = row
    rows = list(merged.values())
    AUDIT.mkdir(exist_ok=True)
    (AUDIT / 'verified_reviews.json').write_text(json.dumps(rows, indent=2) + '\n')
    (AUDIT / 'duplicate_extraction_records.json').write_text(json.dumps(duplicate_extraction_records, indent=2) + '\n')
    (AUDIT / 'central_verification.json').write_text(json.dumps({
        'records': len(rows), 'layout_option_records_resolved': resolved,
        'classified': sum(r['status'] == 'classified' for r in rows),
        'unresolved': sum(r['status'] == 'unresolved' for r in rows),
        'original_checkpoints_preserved': True,
    }, indent=2) + '\n')
    print((AUDIT / 'central_verification.json').read_text())


if __name__ == '__main__':
    prepare()
