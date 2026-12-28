"""Chemistry skills and reviewed Paper 6 source assignments."""
import json
from pathlib import Path

TAGS = {
    'definition': 'Definitions',
    'formula': 'Formulae',
    'equation': 'Equations',
    'balancing': 'Balancing equations',
    'short': 'Short answer',
    'error': 'Errors & improvements',
    'improvement': 'Improve experiment',
    'plan': 'Plan experiment',
    'apparatus': 'Name apparatus',
    'readings': 'Readings & tables',
    'calculation': 'Calculations',
    'graph': 'Graphs',
    'observations': 'Observations',
    'identification': 'Identify substances',
    'explanation': 'Explain & conclude',
    'diagram': 'Draw / label',
    'method': 'Describe method',
}

TAG_HELP = {
    'definition': 'Define a term or give its meaning',
    'formula': 'Write or deduce a chemical formula',
    'balancing': 'Write, complete or balance a chemical symbol equation, ionic equation or half-equation',
    'equation': 'Write, balance or complete equations',
    'short': 'State, select or complete an answer',
    'error': 'Find mistakes in apparatus or diagrams, state sources of error, and explain or suggest improvements',
    'improvement': 'Suggest or explain changes that improve the accuracy, reliability or method',
    'plan': 'Plan or design an experiment or investigation',
    'apparatus': 'Name or choose equipment shown or needed for a task',
    'readings': 'Record, complete or read values from tables and instruments',
    'calculation': 'Calculate or work out a quantity',
    'graph': 'Plot or read a graph, including spotting an inaccurate point or result',
    'observations': 'State observations, colours or colour changes',
    'identification': 'Identify a substance, ion, gas or type of reaction',
    'explanation': 'Explain, justify, compare, predict or conclude',
    'diagram': 'Draw, label, complete or annotate a diagram',
    'method': 'Describe a practical method, test or procedure',
}


def load_study_tags(path, references):
    """Require an explicit, valid tag list for every unique Paper 6 reference."""
    assignments = json.loads(Path(path).read_text(encoding='utf-8'))['tags']
    expected = set(references)
    missing = sorted(expected - set(assignments))
    extra = sorted(set(assignments) - expected)
    if missing or extra:
        raise ValueError(f'Chemistry Paper 6 tag coverage mismatch: missing={missing[:5]}, extra={extra[:5]}')
    for ref, tag_list in assignments.items():
        if not isinstance(tag_list, list) or not tag_list:
            raise ValueError(f'Chemistry Paper 6 tags must be a non-empty list: {ref}: {tag_list!r}')
        if len(set(tag_list)) != len(tag_list):
            raise ValueError(f'Duplicate Chemistry Paper 6 tag: {ref}: {tag_list!r}')
        if tag_list != sorted(tag_list):
            raise ValueError(f'Chemistry Paper 6 tags must be sorted: {ref}: {tag_list!r}')
        for tag in tag_list:
            if not isinstance(tag, str) or tag not in TAGS:
                raise ValueError(f'Invalid Chemistry Paper 6 tag: {ref}: {tag!r}')
    return assignments
