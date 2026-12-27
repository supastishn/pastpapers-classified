"""Reviewed question-type tags for Omar's Physics question filters."""

import json
from pathlib import Path

TAGS = {
    'solve': 'Solve',
    'explain': 'Explain / discuss / describe',
    'plan': 'Plan experiment',
    'experiment': 'Improve experiment',
}

TAG_HELP = {
    'solve': 'Calculations, data handling, diagrams, multiple choice and short factual answers',
    'explain': 'Questions requiring extended writing, reasoning or evaluation',
    'plan': 'Questions planning or designing an experiment or investigation',
    'experiment': 'Questions improving an experimental method or the quality of its results',
}


def load_study_tags(path, references):
    """Require an explicit reviewed tag for every unique published reference."""
    assignments = json.loads(Path(path).read_text(encoding='utf-8'))['tags']
    expected = set(references)
    if set(assignments) != expected:
        raise ValueError(f'Physics tag coverage mismatch: missing={sorted(expected - set(assignments))[:5]}, '
                         f'extra={sorted(set(assignments) - expected)[:5]}')
    for ref, tag in assignments.items():
        if not isinstance(tag, str) or tag not in TAGS:
            raise ValueError(f'Invalid Physics tag: {ref}: {tag!r}')
    return assignments
