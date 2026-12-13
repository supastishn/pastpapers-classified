"""Freeze completed checkpoints and assign only remaining Chemistry TXT sources."""
import json
from pathlib import Path

BASE = Path('papers_CHEM_text/audit')
CHECKPOINTS = ['review_2002_2011', 'review_2012_2021', 'review_2022_2026', 'early_2002_2009']


def main():
    inventory = json.loads((BASE / 'inventory.json').read_text())
    covered = {}
    for folder in CHECKPOINTS:
        for row in json.loads((BASE / folder / 'coverage.json').read_text()):
            assert row['stem'] not in covered, row['stem']
            covered[row['stem']] = row
    tasks = {name: [] for name in ['early', 'mcq', 'theory_2014_2017', 'theory_2018_2021', 'practical']}
    for row in inventory:
        if not row['eligible'] or row['stem'] in covered:
            continue
        if row['year'] < 2010:
            task = 'early'
        elif row['group'] == 2:
            task = 'mcq'
        elif row['group'] == 4:
            task = 'theory_2014_2017' if row['year'] <= 2017 else 'theory_2018_2021'
        else:
            task = 'practical'
        tasks[task].append(row)
    for name, rows in tasks.items():
        folder = BASE / ('finish_' + name)
        folder.mkdir(exist_ok=True)
        (folder / 'tasks.json').write_text(json.dumps(rows, indent=2))
        print(name, len(rows))
    queue = json.loads(Path('classification_queue.json').read_text())
    interrupted = queue.pop('active')
    for batch in interrupted:
        batch['state'] = 'interrupted_checkpoint_preserved'
        queue.setdefault('completed', []).append(batch)
    queue['active'] = []
    queue['pending'] = []
    queue['scope'] = 'Chemistry only; preserve all completed records; five classification workers maximum.'
    Path('classification_queue.json').write_text(json.dumps(queue, indent=2) + '\n')


if __name__ == '__main__':
    main()
