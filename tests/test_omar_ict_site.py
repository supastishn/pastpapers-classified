from collections import Counter
import csv
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import unittest

from ict_study_grouping import apply_study_grouping
from ict_study_tags import CHAPTER_TAGS, load_study_tags
from prepare_ict_classifications import normalized, reference_sort_key, validate_question_coverage
from sync_omar_ict_site import build

ROOT = Path(__file__).resolve().parents[1]


class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.chapter = None
        self.card = None
        self.template_depth = 0
        self.live_frames = 0
        self.field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section' and 'data-chapter' in attrs:
            self.chapter = int(attrs['data-chapter'])
        if tag == 'article':
            self.card = {'chapter': self.chapter, 'question': '', 'topic': '', 'order': [], 'links': [], 'frames': [],
                         'tags': attrs.get('data-tags', '').split(), 'tag_buttons': []}
        if tag == 'template':
            self.template_depth += 1
        if tag == 'iframe' and not self.template_depth:
            self.live_frames += 1
        if not self.card:
            return
        self.card['order'].append(tag + (':' + attrs.get('class', '') if tag == 'p' else ''))
        if tag == 'p' and 'topic-intro' in attrs.get('class', '').split():
            self.field = 'topic'
        if tag == 'h3':
            self.field = 'question'
        if tag == 'a' and 'pdf' in attrs.get('class', '').split():
            self.card['links'].append(attrs['href'])
        if tag == 'button' and 'question-tag' in attrs.get('class', '').split():
            self.card['tag_buttons'].append(attrs['data-tag'])
        if tag == 'iframe':
            self.card['frames'].append(attrs)

    def handle_data(self, data):
        if self.card and self.field:
            self.card[self.field] += data

    def handle_endtag(self, tag):
        if tag == 'template':
            self.template_depth -= 1
        if tag in ('p', 'h3'):
            self.field = None
        if tag == 'article':
            self.cards.append(self.card)
            self.card = None


class OmarIctSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((ROOT / 'papers_ICT_text/audit/reviewed_records.json').read_text())
        cls.map = json.loads((ROOT / 'papers_ICT_text/audit/mark_scheme_pages.json').read_text())['references']
        cls.policy = json.loads((ROOT / 'papers_ICT_research/study_grouping.json').read_text())
        cls.tags = load_study_tags(ROOT / 'papers_ICT_research/study_tags.json', cls.rows)
        cls.dom = Cards()
        cls.dom.feed((ROOT / 'omars_studies/index.html').read_text())

    def test_publication_and_site_are_reproducible(self):
        batches = sorted((ROOT / 'papers_ICT_research/staging').glob('*/records.json'))
        original = [r for p in batches for r in json.loads(p.read_text())['records']]
        self.assertEqual(apply_study_grouping(original, ROOT / 'papers_ICT_research/study_grouping.json'), self.rows)
        sources = json.loads((ROOT / 'papers_ICT_text/audit/source_coverage.json').read_text())
        validate_question_coverage(sources, self.rows)
        outputs, _ = build(ROOT)
        for p, data in outputs.items():
            self.assertEqual(p.read_bytes(), data, str(p))

    def test_exact_membership_order_counts_pages_and_topics(self):
        counts = Counter(r['chapter'] for r in self.rows if r['chapter'] <= 4)
        self.assertEqual(len(self.dom.cards), sum(counts.values()))
        self.assertGreater(counts[1], 263)  # Reviewed robotics additions.
        self.assertEqual({c: counts[c] for c in (2, 3, 4)}, {2: 332, 3: 117, 4: 300})
        for chapter, count in sorted(counts.items()):
            cards = [c for c in self.dom.cards if c['chapter'] == chapter]
            expected = sorted((r for r in self.rows if r['chapter'] == chapter), key=reference_sort_key)
            self.assertEqual(len(cards), count)
            self.assertEqual([c['question'] for c in cards], [r['question'] for r in expected])
            for card, row in zip(cards, expected):
                self.assertTrue(card['topic'].strip())
                self.assertEqual(card['tags'], self.tags.get(f'{chapter}:{row["question"]}', []))
                self.assertEqual(card['tag_buttons'], card['tags'])
                self.assertTrue(all(tag in CHAPTER_TAGS[chapter] for tag in card['tags']))
                self.assertEqual(card['order'][1], 'p:focus topic-intro')
                self.assertLess(card['order'].index('p:focus topic-intro'), card['order'].index('h3'))
                ms = self.map[row['question']]
                links = [f'../{row["source_pdf"]}#page={row["page"]}', f'../{ms["mark_scheme"]}#page={ms["page"]}']
                self.assertEqual(card['links'], links)
                self.assertEqual([f['data-pdf-src'] for f in card['frames']], links)
                self.assertTrue(all('src' not in f for f in card['frames']))
            for suffix in ('.txt', '.csv'):
                self.assertEqual((ROOT / f'omars_studies/paper1/chapter{chapter}{suffix}').read_bytes(),
                                 (ROOT / f'papers_ICT_text/paper1/CLASSIFIED/chapter{chapter}{suffix}').read_bytes())
        self.assertEqual(self.dom.live_frames, 0)

    def test_topic_labels_follow_the_assessed_device_or_software(self):
        topics = json.loads((ROOT / 'papers_ICT_text/audit/study_topics.json').read_text())
        expected = {
            '1:0417/13/M/J/26 Q5': 'Types of computer',
            '1:0417/11/O/N/25 Q5': 'Processors and internal hardware',
            '1:0417/12/F/M/23 Q1': 'System and application software',
            '2:0417/12/F/M/17 Q1(a)': 'Barcode input',
            '2:0417/12/F/M/17 Q1(b)': 'Microphone input',
            '2:0417/12/F/M/17 Q1(d)': 'Biometric eye scans',
            '2:0417/12/F/M/19 Q6': 'Output devices',
            '4:0417/13/O/N/25 Q4': 'Biometric authentication',
            '4:0417/13/O/N/25 Q7': 'Electronic conferencing',
        }
        for key, label in expected.items():
            self.assertEqual(topics[key]['label'], label, key)

    def test_tags_cover_assessed_objectives_and_chapter_three_has_none(self):
        expected = {
            '1:0417/12/F/M/26 Q1': ['hardware', 'software'],
            '1:0417/13/M/J/26 Q5': ['types-of-computer'],
            '1:0417/12/M/J/24 Q5': ['guis'],
            '1:0417/13/M/J/24 Q8': ['emerging-technology'],
            '2:0417/12/F/M/17 Q1(a)': ['dde-inputs'],
            '2:0417/12/F/M/17 Q1(b)': ['non-dde-inputs'],
            '2:0417/12/F/M/17 Q1(d)': ['dde-inputs'],
            '2:0417/12/F/M/19 Q6': ['output-devices'],
            '4:0417/13/O/N/25 Q4': ['biometrics'],
            '4:0417/13/O/N/25 Q7': ['conferencing'],
        }
        for key, tags in expected.items():
            self.assertEqual(self.tags[key], tags, key)
        for card in self.dom.cards:
            if card['chapter'] == 3:
                self.assertEqual(card['tags'], [])
                self.assertEqual(card['tag_buttons'], [])
        self.assertTrue(any(not tags for key, tags in self.tags.items() if key.startswith('4:')))

    def test_robotics_additions_preserve_original_assignments_and_exclude_expert_systems(self):
        keys = {(r['chapter'], r['question']) for r in self.rows}
        additions = [a for a in self.policy['adjustments'] if a['action'] == 'add' and a['chapter'] == 1]
        self.assertTrue(additions)
        for ref in ('0417/11/O/N/11 Q16', '0417/12/M/J/22 Q11', '0417/12/O/N/25 Q5(c)'):
            self.assertIn((1, ref), keys)
        for item in additions:
            self.assertIn((item['source_chapter'], item['source_question']), keys)
            self.assertIn((1, item['question']), keys)
            self.assertIn('emerging-technology', self.tags[f'1:{item["question"]}'])
            self.assertNotIn('expert system', item['rationale'].lower())
            self.assertIn(item['question'], self.map)

    def test_biometrics_and_related_authentication_are_in_chapter_four(self):
        actual = {r['question'] for r in self.rows if r['chapter'] == 4}
        for ref in ['0417/13/O/N/25 Q4', '0417/13/M/J/24 Q3', '0417/11/O/N/24 Q8',
                    '0417/12/O/N/24 Q10', '0417/12/O/N/22 Q9(c)', '0417/13/M/J/15 Q14(a)',
                    '0417/12/F/M/26 Q6', '0417/12/M/J/26 Q4', '0417/12/M/J/14 Q12(b)',
                    '0417/12/M/J/25 Q3', '0417/13/M/J/17 Q6(b)']:
            self.assertIn(ref, actual)
        # Mixed safety, personal-data and verification parts must not leak in.
        self.assertIn('0417/11/M/J/22 Q12(c)', actual)
        self.assertNotIn('0417/11/M/J/22 Q12', actual)
        self.assertNotIn('0417/11/O/N/17 Q10(c)', actual)
        self.assertNotIn('0417/13/O/N/18 Q11(b)', actual)
        self.assertNotIn('0417/12/F/M/21 Q9(c)', actual)
        keys = {(r['chapter'], r['question']) for r in self.rows}
        for item in self.policy['adjustments']:
            if item['action'] == 'add':
                self.assertIn((item['source_chapter'], item['source_question']), keys)
                self.assertIn((item['chapter'], item['question']), keys)

    def test_standalone_internet_topics_are_relocated_without_losing_cloud(self):
        keys = {(r['chapter'], r['question']) for r in self.rows}
        for item in self.policy['adjustments']:
            if item['action'] == 'move':
                self.assertNotIn((4, item['source_question']), keys)
                self.assertIn((10, item['question']), keys)
        self.assertIn((4, '0417/11/O/N/25 Q8(a)'), keys)
        self.assertNotIn((4, '0417/11/O/N/25 Q8'), keys)
        self.assertNotIn((4, '0417/11/O/N/25 Q8(b)'), keys)
        self.assertIn((10, '0417/11/O/N/25 Q8(b)'), keys)
        self.assertIn((4, '0417/11/O/N/21 Q8(b)'), keys)  # authentication beside intranet part
        self.assertNotIn((4, '0417/11/O/N/21 Q8(a)'), keys)

    def test_new_mark_scheme_pages_contain_reviewed_question_labels(self):
        cache = {}
        for ref, record in self.map.items():
            if 'evidence' not in record:
                continue
            pdf = record['mark_scheme']
            if pdf not in cache:
                text = subprocess.run(['pdftotext', '-layout', str(ROOT / pdf), '-'],
                                      capture_output=True, check=True, text=True).stdout
                cache[pdf] = text.split('\f')
            self.assertIn(normalized(record['evidence']), normalized(cache[pdf][record['page'] - 1]), ref)
        self.assertGreaterEqual(sum('evidence' in r for r in self.map.values()), 115)
        fixed = [c for c in self.dom.cards if c['question'] == '0417/11/O/N/24 Q3(b)']
        self.assertEqual(len(fixed), 2)
        for card in fixed:
            self.assertTrue(card['links'][1].endswith('_ms_11.pdf#page=6'))


if __name__ == '__main__':
    unittest.main()
