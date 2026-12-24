"""Apply reviewed ICT chapter overlaps and Omar's requested study grouping."""

import json
from pathlib import Path


def apply_study_grouping(records, policy_path):
    policy_path = Path(policy_path)
    if not policy_path.exists():
        return records
    policy = json.loads(policy_path.read_text(encoding='utf-8'))
    original = {(row['chapter'], row['question']): row for row in records}
    if len(original) != len(records):
        raise ValueError('duplicate chapter assignments in study grouping inputs')
    result = {key: dict(row) for key, row in original.items()}
    seen = set()
    for item in policy['adjustments']:
        source_key = (item['source_chapter'], item['source_question'])
        if source_key not in original:
            raise ValueError(f'Study grouping source missing: {source_key}')
        target_key = (item['chapter'], item['question'])
        if target_key in seen:
            raise ValueError(f'Duplicate study adjustment: {target_key}')
        seen.add(target_key)
        source = original[source_key]
        if item['action'] not in ('add', 'move', 'replace'):
            raise ValueError(f'Invalid study adjustment action: {item["action"]}')
        if not item['reason'].strip():
            raise ValueError('Study adjustments require a reason')
        row = dict(source)
        row.update({field: item[field] for field in ('question', 'chapter', 'page', 'evidence', 'rationale')
                    if field in item})
        row['classification_provenance'] = {
            'original_chapter': item['source_chapter'],
            'original_question': item['source_question'],
            'policy': policy_path.name,
            'reason': item['reason'],
        }
        if item['action'] in ('move', 'replace'):
            result.pop(source_key, None)
        if target_key in result and target_key != source_key:
            # An existing cross-classification already preserves this objective.
            continue
        result[target_key] = row
    return list(result.values())
