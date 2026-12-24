import importlib
import json
import tempfile
import unittest
from pathlib import Path

from build_page_csvs import read_chapter_references, read_page_csv


class IctClassificationTests(unittest.TestCase):
    def prepare(self, root):
        pdf = root / 'papers/0417_s26_qp_12.pdf'
        pdf.parent.mkdir()
        pdf.write_bytes(b'%PDF fixture')
        txt = root / 'papers_ICT_text/source_layout/0417_s26_qp_12.txt'
        txt.parent.mkdir(parents=True)
        txt.write_text('0417/12\nMay/June 2026\n\f2\n1 (a) Describe RAM.\n1 (b) State an output device.\n\f')
        original = root / 'papers_txt/0417_s26_qp_12.txt'
        original.parent.mkdir()
        original.write_text(txt.read_text())
        records = [
            dict(question='0417/12/M/J/26 Q1(a)', chapter=1,
                 source_pdf='papers/0417_s26_qp_12.pdf',
                 source_txt='papers_txt/0417_s26_qp_12.txt', page=2,
                 evidence='1 (a) Describe RAM.', limitation='', rationale='RAM is an internal memory component.'),
            dict(question='0417/12/M/J/26 Q1(b)', chapter=2,
                 source_pdf='papers/0417_s26_qp_12.pdf',
                 source_txt='papers_txt/0417_s26_qp_12.txt', page=None,
                 evidence='', limitation='Exact part (b) layout unreadable in source.',
                 rationale='Output device identification.'),
        ]
        batch = root / 'batch.json'
        batch.write_text(json.dumps(dict(records=records, sources=[dict(
            source_pdf='papers/0417_s26_qp_12.pdf', source_txt='papers_txt/0417_s26_qp_12.txt',
            outcomes=['0417/12/M/J/26 Q1(a)', '0417/12/M/J/26 Q1(b)'], unresolved=[]) ])))
        return batch

    def api(self):
        return importlib.import_module('prepare_ict_classifications').publish_ict

    def test_validates_without_writing_then_publishes_matching_sidecars(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            result = publish(root, [batch])
            self.assertEqual(result['rows'], 2)
            self.assertEqual(list(root.glob('**/CLASSIFIED/*.csv')), [])
            result = publish(root, [batch], write=True)
            self.assertEqual(result['mapped'], 1)
            for chapter in root.glob('papers_ICT_text/paper1/CLASSIFIED/*.txt'):
                self.assertEqual(read_chapter_references(chapter),
                                 [r['question'] for r in read_page_csv(chapter.with_suffix('.csv'))])
            self.assertTrue((root / result['manifest']).is_file())

    def test_rejects_wrong_source_identity_before_writing(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            data['records'][0]['question'] = '0417/11/M/J/26 Q1(a)'
            batch.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'identity'):
                publish(root, [batch], write=True)
            self.assertEqual(list(root.glob('**/CLASSIFIED/*')), [])

    def test_rejects_evidence_from_another_physical_page(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            data['records'][0]['page'] = 1
            batch.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'evidence'):
                publish(root, [batch], write=True)
            self.assertEqual(list(root.glob('**/CLASSIFIED/*')), [])

    def test_rejects_duplicate_chapter_assignments(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            data['records'].append(data['records'][0])
            batch.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                publish(root, [batch])

    def test_requires_coverage_of_all_available_sources(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            (root / 'papers_txt/0417_w25_qp_11.txt').write_text('unreviewed source')
            with self.assertRaisesRegex(ValueError, 'coverage'):
                publish(root, [batch])

    def test_orders_questions_newest_first_across_sources(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            old = dict(data['records'][0])
            old.update(question='0417/12/O/N/25 Q1(a)',
                       source_pdf='papers/0417_w25_qp_12.pdf',
                       source_txt='papers_txt/0417_w25_qp_12.txt')
            for folder, extension in [('papers', '.pdf'), ('papers_txt', '.txt'),
                                      ('papers_ICT_text/source_layout', '.txt')]:
                original = root / folder / ('0417_s26_qp_12' + extension)
                (root / folder / ('0417_w25_qp_12' + extension)).write_bytes(original.read_bytes())
            data['records'].insert(0, old)
            data['sources'].append(dict(source_pdf=old['source_pdf'], source_txt=old['source_txt'],
                                        outcomes=[old['question']], unresolved=[]))
            batch.write_text(json.dumps(data))
            publish(root, [batch], write=True)
            questions = read_chapter_references(root / 'papers_ICT_text/paper1/CLASSIFIED/chapter1.txt')
            self.assertEqual(questions, ['0417/12/M/J/26 Q1(a)', '0417/12/O/N/25 Q1(a)'])

    def test_orders_sessions_newest_first_within_the_same_year(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            original = dict(data['records'][0])
            data['records'] = []
            data['sources'] = []
            for session_code, filename, session in [
                ('F/M', '0417_m26_qp_12', 'm'),
                ('M/J', '0417_s26_qp_12', 's'),
                ('O/N', '0417_w26_qp_12', 'w'),
            ]:
                for folder, extension in [('papers', '.pdf'), ('papers_txt', '.txt'),
                                          ('papers_ICT_text/source_layout', '.txt')]:
                    target = root / folder / (filename + extension)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    source = root / folder / ('0417_s26_qp_12' + extension)
                    target.write_bytes(source.read_bytes())
                reference = f'0417/12/{session_code}/26 Q1(a)'
                record = dict(original, question=reference,
                              source_pdf=f'papers/{filename}.pdf',
                              source_txt=f'papers_txt/{filename}.txt')
                data['records'].append(record)
                data['sources'].append(dict(source_pdf=record['source_pdf'],
                                            source_txt=record['source_txt'],
                                            outcomes=[reference], unresolved=[]))
            batch.write_text(json.dumps(data))
            publish(root, [batch], write=True)
            chapter = root / 'papers_ICT_text/paper1/CLASSIFIED/chapter1.txt'
            self.assertEqual(read_chapter_references(chapter), [
                '0417/12/O/N/26 Q1(a)', '0417/12/M/J/26 Q1(a)', '0417/12/F/M/26 Q1(a)'])

    def test_rejects_a_source_with_no_review_outcomes(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            data['sources'][0]['outcomes'] = []
            batch.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'outcomes'):
                publish(root, [batch], write=True)
            self.assertEqual(list(root.glob('**/CLASSIFIED/*')), [])

    def test_rejects_question_records_missing_from_reviewed_outcomes(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            data['sources'][0]['outcomes'] = ['Q1(a)']
            batch.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'coverage mismatch'):
                publish(root, [batch])

    def test_rejects_unstructured_unresolved_outcomes(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            data = json.loads(batch.read_text())
            data['sources'][0]['unresolved'] = ['Q1(b) was retired']
            data['sources'][0]['outcomes'] = ['Q1(a)']
            batch.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'status/reason'):
                publish(root, [batch])

    def test_allows_classified_question_with_unresolved_mixed_detail(self):
        validate = importlib.import_module('prepare_ict_classifications').validate_question_coverage
        source = dict(
            source_pdf='papers/0417_s26_qp_12.pdf',
            source_txt='papers_txt/0417_s26_qp_12.txt',
            outcomes=['0417/12/M/J/26 Q1'],
            unresolved=[dict(question='0417/12/M/J/26 Q1', status='unresolved',
                             reason='An unlettered table includes one out-of-syllabus detail.')],
            question_outcomes=[dict(question='0417/12/M/J/26 Q1', status='partial',
                                    classified_references=['0417/12/M/J/26 Q1'],
                                    audit_references=['0417/12/M/J/26 Q1'])])
        record = dict(question='0417/12/M/J/26 Q1', source_pdf=source['source_pdf'],
                      source_txt=source['source_txt'])
        validate([source], [record])

    def test_grouping_preserves_original_overlap_and_combined_manifest(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            policy = root / 'papers_ICT_research/study_grouping.json'
            policy.parent.mkdir()
            adjustment = dict(action='add', source_chapter=1, source_question='0417/12/M/J/26 Q1(a)',
                              chapter=4, question='0417/12/M/J/26 Q1(a)', reason='Reviewed overlap fixture.')
            policy.write_text(json.dumps({'adjustments': [adjustment]}))
            sentinel = {'subject': 'BIO', 'chapter': 'unrelated-user-data'}
            (root / 'page_csv_manifest.json').write_text(json.dumps({'chapters': [sentinel]}))
            result = publish(root, [batch], write=True)
            self.assertEqual(result['rows'], 3)
            saved = json.loads((root / 'papers_ICT_text/audit/reviewed_records.json').read_text())
            self.assertEqual({r['chapter'] for r in saved if r['question'].endswith('Q1(a)')}, {1, 4})
            self.assertEqual(next(r for r in saved if r['chapter'] == 4)['classification_provenance']['original_chapter'], 1)
            combined = json.loads((root / 'page_csv_manifest.json').read_text())
            self.assertEqual(combined['chapters'][0], sentinel)
            self.assertEqual(sum(r['subject'] == 'ICT' for r in combined['chapters']), 3)

    def test_grouping_invalid_evidence_is_rejected_before_publication(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            policy = root / 'papers_ICT_research/study_grouping.json'
            policy.parent.mkdir()
            policy.write_text(json.dumps({'adjustments': [dict(
                action='add', source_chapter=1, source_question='0417/12/M/J/26 Q1(a)',
                chapter=4, question='0417/12/M/J/26 Q1(a)', page=2,
                evidence='Invented evidence', reason='Invalid fixture')]}))
            with self.assertRaisesRegex(ValueError, 'evidence'):
                publish(root, [batch], write=True)
            self.assertEqual(list(root.glob('**/CLASSIFIED/*')), [])

    def test_republication_preserves_edited_chapter(self):
        publish = self.api()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = self.prepare(root)
            publish(root, [batch], write=True)
            chapter = root / 'papers_ICT_text/paper1/CLASSIFIED/chapter1.txt'
            edited = chapter.read_text() + '0417/12/M/J/26 Q2\n'
            chapter.write_text(edited)
            with self.assertRaisesRegex(ValueError, 'edits'):
                publish(root, [batch], write=True)
            self.assertEqual(chapter.read_text(), edited)


if __name__ == '__main__':
    unittest.main()
