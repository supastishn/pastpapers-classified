"""Validate reviewed TXT evidence and merge subject staging into chapter lists."""

import argparse
import hashlib
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOPICS = {"BUS": 6, "ISL": 8, "MATH": 9, "PHYS": 8}
CODES = {"BUS": "0450", "ISL": "0493", "MATH": "0580", "PHYS": "4PH1"}
MATH_TITLES = ["Number", "Algebra and graphs", "Coordinate geometry", "Geometry", "Mensuration", "Trigonometry", "Transformations and vectors", "Probability", "Statistics"]


def normal(text):
    return re.sub(r"\s+", " ", text).strip()


def merge(subject, paths, validate_only=False):
    base = ROOT / f"papers_{subject}_text"
    chapters = defaultdict(set)
    outcomes = []
    seen = set()
    outcome_identities = set()
    source_cache = {}
    source_hashes = {}
    for path in paths:
        rows = json.loads(path.read_text())
        if isinstance(rows, dict):
            rows = rows['records']
        assert isinstance(rows, list), path
        for row in rows:
            if row["status"] == "paper_audit" or row.get('publish') is False:
                continue
            status = row["status"]
            assert status in {"classified", "retired", "unresolved"}, row
            source = row.get("source") or row.get("file")
            source_path = ROOT / source
            if not source_path.is_file() and (base / source).is_file():
                source_path = base / source
            if not source_path.is_file():
                matches = list(base.rglob(Path(source).name))
                matches = [m for m in matches if "CLASSIFIED" not in m.parts]
                assert len(matches) == 1, (source, matches)
                source_path = matches[0]
            if source_path not in source_cache:
                source_cache[source_path] = source_path.read_text(errors="replace")
                source_hashes[source_path] = hashlib.sha256(source_path.read_bytes()).hexdigest()
            text = source_cache[source_path]
            evidence = row.get("evidence")
            assert evidence and normal(evidence) in normal(text), (path, row)
            assert row.get("reason") or row.get("rationale"), row
            question = str(row["question"]).removeprefix("Q")
            question = re.sub(r'\(([a-z])\(([ivx]+)\)\)', r'(\1)(\2)', question)
            assert re.fullmatch(r"\d+(?:\([a-z0-9]+\))*", question, re.I), row
            ref = row.get("reference") or row.get("ref")
            if subject == 'BUS' and ref and row.get('component') and row.get('session') and row.get('year'):
                # Review checkpoints may use the source stem internally.
                # Publication always uses the cover component and exam date.
                component = row['component'].split('/')[-1]
                session = {'May/June': 'M/J', 'October/November': 'O/N',
                           'February/March': 'F/M'}[row['session']]
                ref = f"{CODES[subject]}/{component}/{session}/{str(row['year'])[-2:]} Q{question}"
            if not ref:
                match = re.fullmatch(r"(\d{4})_([msw])(\d\d)_qp_(\d+)", source_path.stem)
                assert match, source_path
                code, session, year, component = match.groups()
                component = str(row.get('cover_component') or component).split('/')[-1]
                ref = f"{code}/{component}/{dict(m='F/M', s='M/J', w='O/N')[session]}/{year} Q{question}"
            if subject == 'MATH':
                assert re.fullmatch(r'0580/(?:0?[24]|[24][123])/(?:F/M|M/J|O/N)/\d\d Q' + re.escape(question), ref), ref
                row['paper_calculator'] = ('non_calculator' if int(ref.split(' ')[0][-2:]) >= 25
                                           and ref.split('/')[1].lstrip('0').startswith('2') else 'calculator_permitted')
            assert ref.startswith(CODES[subject] + "/"), ref
            identity = ref.upper()
            outcome_identity = (identity, row.get('variant'))
            assert outcome_identity not in outcome_identities, f"Repeated outcome: {ref}"
            outcome_identities.add(outcome_identity)
            seen.add(identity)
            component = ref.split("/")[1]
            paper = int(component[0]) if component[0] != "0" else int(component)
            topics = row.get("topics", row.get("chapters", []))
            chapter_status = row.get("chapter_status")
            publishable = status == "classified" or (
                subject == "ISL" and status == "unresolved" and chapter_status == "classified"
            )
            if chapter_status is not None:
                assert chapter_status in {"classified", "unresolved"}, row
            assert bool(topics) == publishable, row
            assert all(isinstance(t, int) and 1 <= t <= TOPICS[subject] for t in topics), row
            if publishable:
                for topic in topics:
                    chapters[(paper, topic)].add(ref)
            outcomes.append(dict(row, reference=ref, source=str(source_path.relative_to(ROOT)),
                                 source_sha256=source_hashes[source_path]))
    assert outcomes, "No reviewed outcomes supplied"
    for ref, variant in outcome_identities:
        for part in re.finditer(r'\(', ref):
            assert (ref[:part.start()], variant) not in outcome_identities, f'Overlapping parent and subpart: {ref}'
    if subject == "PHYS":
        for path in paths:
            coverage = json.loads((path.parent / 'coverage.json').read_text())
            held = [s['source'] for s in coverage['sources'] if s.get('chronology_publication_hold')]
            assert not held, f'Physics chronology requires resolution before publication: {held}'
    if validate_only:
        print(json.dumps({'subject': subject, 'validated_outcomes': len(outcomes),
                          'source_texts': len(source_cache), 'publication': False}))
        return
    # Publication occurs only after every input record has passed validation.
    audit = base / "audit"
    backup = audit / "preexisting_classified"
    backup.mkdir(parents=True, exist_ok=True)
    papers = {2, 4} if subject == "MATH" else {1, 2}
    for paper in papers:
        dest = base / f"paper{paper}" / "CLASSIFIED"
        dest.mkdir(parents=True, exist_ok=True)
        for old in dest.glob("chapter*.txt"):
            saved = backup / f"paper{paper}_{old.name}"
            if not saved.exists():
                shutil.copy2(old, saved)
        for topic in range(1, TOPICS[subject] + 1):
            refs = sorted(chapters[(paper, topic)])
            header = f"Chapter {topic}: {MATH_TITLES[topic-1]}\n" if subject == "MATH" and paper == 4 else ""
            (dest / f"chapter{topic}.txt").write_text(header + "".join(r + "\n" for r in refs))
    (audit / "reviewed_records.json").write_text(json.dumps(outcomes, indent=2) + "\n")
    report = {"subject": subject, "review_files": [str(p) for p in paths],
              "source_texts": len(source_cache), "question_outcomes": len(outcomes),
              "statuses": dict(Counter(r["status"] for r in outcomes)),
              "published_entries": sum(map(len, chapters.values())),
              "coverage_note": "Merge validation checks supplied records; compare batch coverage against the complete source inventory separately."}
    (audit / "merge_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("subject", choices=TOPICS)
    parser.add_argument("reviews", nargs="+", type=Path)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    merge(args.subject, args.reviews, args.validate_only)
