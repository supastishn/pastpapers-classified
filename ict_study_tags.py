"""Reviewed chapter tags for Omar's ICT question filters."""

import json
from pathlib import Path

CHAPTER_TAGS = {
    1: {
        'hardware': 'Hardware',
        'software': 'Software',
        'types-of-computer': 'Types of computer',
        'guis': 'GUIs',
        'emerging-technology': 'Emerging technology (Robots / AI / VR / AR)',
    },
    2: {
        'non-dde-inputs': 'Non-DDE inputs',
        'dde-inputs': 'DDE inputs',
        'output-devices': 'Output devices',
    },
    3: {},
    4: {
        'network-devices': 'Network devices',
        'types-of-network': 'Types of network',
        'conferencing': 'Conferencing',
        'wifi-and-bluetooth': 'Wi-Fi and Bluetooth',
        'antimalware': 'Anti-malware',
        'passwords': 'Passwords',
        'biometrics': 'Biometrics',
        'tokens': 'Tokens (physical and digital)',
    },
}

TAG_HELP = {
    'guis': 'Graphical user interfaces and comparisons with other user interfaces',
    'non-dde-inputs': 'Manual input devices, including keyboards, pointing devices, cameras and microphones',
    'dde-inputs': 'Direct data entry, including readers, recognition devices and sensors',
}


def load_study_tags(path, records):
    """Require an explicit reviewed outcome for every tagged-chapter record."""
    assignments = json.loads(Path(path).read_text(encoding='utf-8'))['tags']
    expected = {f'{row["chapter"]}:{row["question"]}': row['chapter']
                for row in records if row['chapter'] in (1, 2, 4)}
    if assignments.keys() != expected.keys():
        raise ValueError(f'Study tag coverage mismatch: missing={sorted(expected.keys() - assignments.keys())}, '
                         f'extra={sorted(assignments.keys() - expected.keys())}')
    for key, tags in assignments.items():
        chapter = expected[key]
        if (not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags)
                or len(tags) != len(set(tags)) or any(tag not in CHAPTER_TAGS[chapter] for tag in tags)):
            raise ValueError(f'Invalid study tags: {key}: {tags!r}')
        if chapter in (1, 2) and not tags:
            raise ValueError(f'Missing study tags: {key}')
        assignments[key] = [tag for tag in CHAPTER_TAGS[chapter] if tag in tags]
    return assignments
