"""Validate document-reviewed ICT records and publish standard chapter TXT/CSVs."""

import argparse
import json
import re
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from build_page_csvs import _validate_input, sha256_file, write_page_csv
from ict_study_grouping import apply_study_grouping


CHAPTERS = {
    1: 'Types and components of computer systems',
    2: 'Input and output devices',
    3: 'Storage devices and media',
    4: 'Networks and the effects of using them',
    5: 'The effects of using IT',
    6: 'ICT applications',
    7: 'The systems life cycle',
    8: 'Safety and security',
    9: 'Audience',
    10: 'Communication',
    11: 'File management',
    12: 'Images',
    13: 'Layout',
    14: 'Styles',
    15: 'Proofing',
    16: 'Graphs and charts',
    17: 'Document production',
    18: 'Databases',
    19: 'Presentations',
    20: 'Spreadsheets',
    21: 'Website authoring',
}
REFERENCE = re.compile(r'^0417/(\d{1,2})/(F/M|M/J|O/N)/(\d{2}) Q([1-9]\d*)((?:\([a-z0-9]+\))*)$')
FILENAME = re.compile(r'^0417_([msw])(\d{2})_qp_(\d{1,2})$')
SESSIONS = {'F/M': 'm', 'M/J': 's', 'O/N': 'w'}


def normalized(value):
    return ' '.join(value.split())


def reference_parts(question):
    match = REFERENCE.fullmatch(question)
    if not match or int(match[1]) not in (1, 10, 11, 12, 13):
        raise ValueError(f'invalid ICT theory reference: {question!r}')
    return match


def reference_sort_key(row):
    match = reference_parts(row['question'])
    parts = re.findall(r'\(([^)]+)\)', match[5])
    roman = {'i': 1, 'ii': 2, 'iii': 3, 'iv': 4, 'v': 5, 'vi': 6, 'vii': 7, 'viii': 8, 'ix': 9, 'x': 10}
    subparts = tuple((0, part) if i == 0 else (1, roman.get(part, 99), part)
                     for i, part in enumerate(parts))
    return (-int(match[3]), -{'F/M': 1, 'M/J': 2, 'O/N': 3}[match[2]],
            int(match[1]), int(match[4]), subparts)


def _checked_source(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f'missing or invalid local source: {relative}')
    return path


def coverage_reference(value, source_pdf):
    """Normalize older batch Qn notation and verify the exact source identity."""
    source = FILENAME.fullmatch(Path(source_pdf).stem)
    if not source or not isinstance(value, str):
        raise ValueError(f'invalid coverage reference: {value!r}')
    session = {'m': 'F/M', 's': 'M/J', 'w': 'O/N'}[source[1]]
    prefix = f'0417/{int(source[3])}/{session}/{source[2]} '
    if value.startswith('Q'):
        value = prefix + value
    match = reference_parts(value)
    if (int(match[1]), match[2], match[3]) != (int(source[3]), session, source[2]):
        raise ValueError(f'coverage source identity mismatch: {value}')
    return prefix + value.split(' ', 1)[1]


def contains_reference(parent, child):
    return child == parent or child.startswith(parent + '(')


def validate_question_coverage(sources, records):
    records_by_source = defaultdict(set)
    for row in records:
        records_by_source[row['source_txt']].add(coverage_reference(row['question'], row['source_pdf']))
    for source in sources:
        outcomes = [coverage_reference(value, source['source_pdf']) for value in source['outcomes']]
        if len(outcomes) != len(set(outcomes)):
            raise ValueError(f'duplicate outcomes: {source["source_txt"]}')
        unresolved = source['unresolved']
        if any(not isinstance(item, dict) or not {'question', 'status', 'reason'}.issubset(item)
               or item['status'] not in ('retired', 'retired_detail', 'unresolved')
               or not isinstance(item['reason'], str) or not item['reason'].strip()
               for item in unresolved):
            raise ValueError(f'unresolved outcomes need question/status/reason objects: {source["source_txt"]}')
        unresolved_refs = [coverage_reference(item['question'], source['source_pdf']) for item in unresolved]
        partial_audit_refs = set()
        for outcome in source.get('question_outcomes', []):
            if not isinstance(outcome, dict) or outcome.get('status') != 'partial':
                continue
            question = coverage_reference(outcome.get('question'), source['source_pdf'])
            classified = [coverage_reference(value, source['source_pdf'])
                          for value in outcome.get('classified_references', [])]
            audited = [coverage_reference(value, source['source_pdf'])
                       for value in outcome.get('audit_references', [])]
            if question in classified and question in audited:
                partial_audit_refs.add(question)
        fully_unresolved_refs = [coverage_reference(item['question'], source['source_pdf'])
                                 for item in unresolved
                                 if item['status'] != 'retired_detail'
                                 and coverage_reference(item['question'], source['source_pdf'])
                                 not in partial_audit_refs]
        actual = records_by_source[source['source_txt']]
        reviewed = actual | set(unresolved_refs)
        missing = [value for value in outcomes
                   if not any(contains_reference(value, ref) or contains_reference(ref, value) for ref in reviewed)]
        extra = [value for value in reviewed if not any(contains_reference(ref, value) for ref in outcomes)]
        overlaps = [value for value in actual
                    if any(contains_reference(value, ref) or contains_reference(ref, value)
                           for ref in fully_unresolved_refs)]
        if missing or extra or overlaps:
            raise ValueError(f'question coverage mismatch for {source["source_txt"]}: '
                             f'missing={missing}, extra={extra}, published_unresolved={overlaps}')


def publish_ict(root, batch_paths, write=False):
    """Validate every source and record before optionally writing any publication."""
    root = Path(root)
    records, sources = [], []
    for path in batch_paths:
        batch = json.loads(Path(path).read_text(encoding='utf-8'))
        if not isinstance(batch.get('records'), list) or not isinstance(batch.get('sources'), list):
            raise ValueError(f'{path}: expected records and sources lists')
        records.extend(batch['records'])
        sources.extend(batch['sources'])
    available = {str(p.relative_to(root)) for p in (root / 'papers_txt').glob('0417_*_qp_*.txt')}
    reviewed = [source['source_txt'] for source in sources]
    if len(reviewed) != len(set(reviewed)):
        raise ValueError('duplicate source coverage between batches')
    if set(reviewed) != available:
        raise ValueError(f'source coverage mismatch: missing={sorted(available - set(reviewed))}, '
                         f'extra={sorted(set(reviewed) - available)}')
    if not records:
        raise ValueError('no reviewed ICT records')
    coverage = {source['source_txt']: source for source in sources}
    for source in sources:
        _checked_source(root, source['source_txt'])
        _checked_source(root, source['source_pdf'])
        if Path(source['source_pdf']).stem != Path(source['source_txt']).stem:
            raise ValueError(f'source identity mismatch: {source}')
        if not isinstance(source.get('outcomes'), list) or not source['outcomes']:
            raise ValueError(f'source coverage needs reviewed outcomes: {source["source_txt"]}')
        if not isinstance(source.get('unresolved'), list):
            raise ValueError(f'source coverage needs an unresolved list: {source["source_txt"]}')
    # Validate original source coverage before applying the explicit reviewed overlay.
    validate_question_coverage(sources, records)
    records = apply_study_grouping(records, root / 'papers_ICT_research/study_grouping.json')
    pages, hashes, seen = {}, {}, set()
    chapters = defaultdict(list)
    required = {'question', 'chapter', 'source_pdf', 'source_txt', 'page', 'evidence', 'limitation', 'rationale'}
    for row in records:
        if not isinstance(row, dict) or not required.issubset(row):
            raise ValueError(f'incomplete classified record: {row}')
        match = reference_parts(row['question'])
        chapter = row['chapter']
        if isinstance(chapter, bool) or not isinstance(chapter, int) or chapter not in CHAPTERS:
            raise ValueError(f'invalid chapter: {chapter}')
        if (chapter, row['question']) in seen:
            raise ValueError(f'duplicate chapter assignment: {chapter}: {row["question"]}')
        seen.add((chapter, row['question']))
        source = FILENAME.fullmatch(Path(row['source_pdf']).stem)
        if not source or (source[1], source[2], int(source[3])) != (SESSIONS[match[2]], match[3], int(match[1])):
            raise ValueError(f'source identity mismatch: {row["question"]}: {row["source_pdf"]}')
        if (row['source_txt'] not in coverage or
                coverage[row['source_txt']]['source_pdf'] != row['source_pdf'] or
                Path(row['source_txt']).stem != Path(row['source_pdf']).stem):
            raise ValueError(f'source coverage identity mismatch: {row["question"]}')
        if not all(isinstance(row[field], str) for field in ('evidence', 'limitation', 'rationale')):
            raise ValueError(f'invalid evidence/limitation/rationale types: {row["question"]}')
        if not row['rationale'].strip():
            raise ValueError(f'missing classification rationale: {row["question"]}')
        pdf = _checked_source(root, row['source_pdf'])
        if row['source_pdf'] not in hashes:
            hashes[row['source_pdf']] = sha256_file(pdf)
            layout = root / 'papers_ICT_text/source_layout' / (pdf.stem + '.txt')
            pages[row['source_pdf']] = layout.read_text(encoding='utf-8').split('\f')
        page = row['page']
        if page is None:
            if not row['limitation'].strip():
                raise ValueError(f'blank page needs a concrete limitation: {row["question"]}')
        else:
            physical = pages[row['source_pdf']]
            if isinstance(page, bool) or not isinstance(page, int) or page < 1 or page > len(physical):
                raise ValueError(f'invalid physical page: {row["question"]}: {page}')
            if row['limitation']:
                raise ValueError(f'mapped row must have empty limitation: {row["question"]}')
            evidence = normalized(row['evidence'])
            if not evidence or evidence not in normalized(physical[page - 1]):
                raise ValueError(f'evidence not on physical page {page}: {row["question"]}')
        chapters[chapter].append({key: row[key] for key in
                                 ('question', 'page', 'source_pdf', 'evidence', 'limitation')} |
                                 {'source_sha256': hashes[row['source_pdf']]})
    validate_question_coverage(sources, records)
    for rows in chapters.values():
        rows.sort(key=reference_sort_key)
    manifest_relative = 'papers_ICT_text/audit/page_csv_manifest.json'
    report = dict(sources=len(sources), rows=len(records), chapters=len(chapters),
                  mapped=sum(row['page'] is not None for row in records),
                  blank_pages=sum(row['page'] is None for row in records), manifest=manifest_relative)
    if not write:
        return report

    subject_root = root / 'papers_ICT_text'
    existing = list(subject_root.glob('paper*/CLASSIFIED/chapter*.*'))
    manifest_path = root / manifest_relative
    if existing:
        if not manifest_path.exists():
            raise ValueError('existing ICT classifications have no provenance manifest; refusing to overwrite')
        old = json.loads(manifest_path.read_text(encoding='utf-8'))
        for item in old['chapters']:
            if sha256_file(root / item['chapter']) != item['chapter_sha256']:
                raise ValueError(f'existing chapter has edits: {item["chapter"]}')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = root / 'classification_backups' / (stamp + '_ict')
        for path in existing + [manifest_path]:
            target = backup / path.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)

    audit = subject_root / 'audit'
    audit.mkdir(parents=True, exist_ok=True)
    review = {'chapters': {f'paper1/CLASSIFIED/chapter{chapter}.txt': rows
                           for chapter, rows in sorted(chapters.items())}}
    # All semantic checks above finish before the first chapter write.
    for relative, rows in review['chapters'].items():
        path = subject_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(row['question'] + '\n' for row in rows), encoding='utf-8')
        write_page_csv(path.with_suffix('.csv'), rows)
    review_path = audit / 'page_mapping/review.json'
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_text(json.dumps(review, indent=2) + '\n', encoding='utf-8')
    _validate_input(subject_root, review_path)
    manifest = {'created_utc': datetime.now(timezone.utc).isoformat(), 'chapters': []}
    for relative, rows in review['chapters'].items():
        path = subject_root / relative
        manifest['chapters'].append(dict(subject='ICT', chapter=str(path.relative_to(root)),
                                         csv=str(path.with_suffix('.csv').relative_to(root)),
                                         chapter_sha256=sha256_file(path), rows=rows))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    # Keep the combined sidecar manifest in sync without rebuilding other subjects.
    combined_path = root / 'page_csv_manifest.json'
    if combined_path.exists():
        combined = json.loads(combined_path.read_text(encoding='utf-8'))
        combined['chapters'] = [item for item in combined['chapters'] if item.get('subject') != 'ICT'] + manifest['chapters']
        combined_path.write_text(json.dumps(combined, indent=2) + '\n', encoding='utf-8')
    (audit / 'reviewed_records.json').write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')
    (audit / 'source_coverage.json').write_text(json.dumps(sources, indent=2) + '\n', encoding='utf-8')
    (audit / 'publication_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    source_manifest = {}
    for source in sources:
        stem = FILENAME.fullmatch(Path(source['source_pdf']).stem)
        session = {'m': 'F/M', 's': 'M/J', 'w': 'O/N'}[stem[1]]
        # Both spellings resolve historical cover component 01 to filename component 1.
        for component in {stem[3], str(int(stem[3])), stem[3].zfill(2)}:
            source_manifest[f'0417/{component}/{session}/{stem[2]}'] = {'pdf': source['source_pdf']}
    (subject_root / 'paper_sources.json').write_text(json.dumps(source_manifest, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--batch', type=Path, action='append', required=True)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    print(json.dumps(publish_ict(args.root, args.batch, write=args.publish), indent=2))


if __name__ == '__main__':
    main()
