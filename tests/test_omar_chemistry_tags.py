import csv
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

from chemistry_tags import TAGS, TAG_HELP, load_study_tags
from sync_omar_chemistry_site import build, pdf_for

ROOT = Path(__file__).resolve().parents[1]


class ChemistryCards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards = []
        self.card = None
        self.chapter = None
        self.field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section' and 'data-chapter' in attrs:
            self.chapter = attrs['data-chapter']
        if tag == 'article':
            self.card = {
                'chapter': self.chapter,
                'paper': attrs.get('data-paper'),
                'reference': '',
                'tags': attrs.get('data-tags', '').split(),
                'tag_buttons': [],
            }
        if not self.card:
            return
        if tag == 'a' and 'pdf' in attrs.get('class', '').split():
            key = 'ms' if 'mark-scheme' in attrs['class'] else 'qp'
            self.card[key] = attrs['href']
        if tag == 'h3':
            self.field = 'reference'
        if tag == 'button' and 'question-tag' in attrs.get('class', '').split():
            self.card['tag_buttons'].append(attrs.get('data-tag'))

    def handle_data(self, data):
        if self.card and self.field:
            self.card['reference'] += data

    def handle_endtag(self, tag):
        if tag == 'h3':
            self.field = None
        if tag == 'article':
            self.cards.append(self.card)
            self.card = None


class OmarChemistryTagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page_path = ROOT / 'omars_studies/chemistry/index.html'
        cls.before = cls.page_path.read_bytes()
        cls.manifest_before = (ROOT / 'omars_studies/chemistry/manifest.json').read_bytes()
        cls.total = build(ROOT)
        cls.page = cls.page_path.read_text(encoding='utf-8')
        cls.manifest = json.loads((ROOT / 'omars_studies/chemistry/manifest.json').read_text())
        asset = cls.page_path.with_name('study-tags.js').read_text()
        cls.published = json.loads(asset.removeprefix('window.studyTags = ').removesuffix(';\n'))
        cls.dom = ChemistryCards()
        cls.dom.feed(cls.page)
        cls.tags = json.loads((ROOT / 'papers_CHEM_research/study_tags.json').read_text())['tags']
        cls.paper6_cards = [card for card in cls.dom.cards if card['paper'] == '6']
        cls.other_cards = [card for card in cls.dom.cards if card['paper'] != '6']

    def test_build_is_reproducible(self):
        self.assertEqual(self.page_path.read_bytes(), self.before)
        self.assertEqual((ROOT / 'omars_studies/chemistry/manifest.json').read_bytes(), self.manifest_before)

    def test_written_parts(self):
        tags = self.published['tags']
        written = {c['reference'] for c in self.dom.cards if c['paper'] != '2'}
        self.assertEqual(set(tags), written)
        self.assertEqual({c['paper'] for c in self.dom.cards}, {'2', '4', '6'})
        self.assertFalse(any(ref.startswith('0620/5') for ref in written))
        self.assertGreaterEqual(len(written), 8941)
        for ref, skills in tags.items():
            self.assertTrue(skills)
            self.assertEqual(sorted(set(skills)), skills)
            self.assertTrue(set(skills) <= TAGS.keys())
            if '(' in ref:
                self.assertNotIn(ref.split('(')[0], written)
        prefix = '0620/62/M/J/24 Q2'
        self.assertIn('readings', tags[prefix+'(a)'])
        self.assertEqual(tags[prefix+'(g)'], ['calculation'])
        self.assertEqual(tags[prefix+'(e)(ii)'], ['explanation'])
        self.assertEqual(tags['0620/42/M/J/24 Q2(d)'], ['balancing', 'equation'])
        self.assertEqual(tags['0620/61/O/N/19 Q2(d)'], ['error', 'improvement'])
        self.assertEqual(tags['0620/61/O/N/19 Q2(b)'], ['graph'])

    def test_chapters_are_specific_to_each_written_part(self):
        written = [c for c in self.dom.cards if c['paper'] != '2']
        chapters = {c['reference']: int(c['chapter']) for c in written}
        self.assertEqual(len(chapters), len(written))
        expected = {'(a)': 3, '(b)(i)': 2, '(b)(ii)': 2, '(b)(iii)': 1,
                    '(b)(iv)': 2, '(c)(i)': 4, '(c)(ii)': 4}
        prefix = '0620/41/M/J/24 Q3'
        self.assertEqual({k.removeprefix(prefix): v for k, v in chapters.items()
                          if k.startswith(prefix)}, expected)
        for component in ('41', '43'):
            prefix = f'0620/{component}/M/J/21 Q3'
            self.assertEqual(chapters[prefix + '(c)(i)'], 4)
            self.assertEqual(chapters[prefix + '(d)(ii)'], 4)
            self.assertEqual(chapters[prefix + '(f)(i)'], 1)
        self.assertEqual(chapters['0620/06/O/N/07 Q4 (table)'], 12)

    def test_reviewed_chapters_follow_the_task(self):
        chapters = {c['reference']: int(c['chapter']) for c in self.dom.cards if c['paper'] != '2'}
        for ref, chapter in {
            '0620/03/O/N/06 Q2(i)': 1,      # Physical state at room temperature
            '0620/42/M/J/24 Q3(e)': 5,      # Bond energy in ammonia production
            '0620/43/O/N/17 Q3(b)': 9,      # Blast furnace reactions
            '0620/61/O/N/15 Q3(a)': 4,      # Identify electrolysis from the stem
            '0620/62/F/M/26 Q1(b)(i)': 12,  # Test for chlorine during electrolysis
            '0620/62/O/N/16 Q1(c)': 12,     # Separation of dyes
        }.items():
            self.assertEqual(chapters[ref], chapter, ref)

    def test_bundled_variant_does_not_extend_previous_question(self):
        for component in ('31', '32'):
            prefix = f'0620/{component}/M/J/09 Q9(c)'
            self.assertEqual({c['reference'] for c in self.dom.cards if c['reference'].startswith(prefix)},
                             {prefix + '(i)', prefix + '(ii)'})

    def test_balancing_equations(self):
        tags = self.published['tags']
        for ref in ('0620/41/M/J/24 Q5(c)', '0620/43/O/N/17 Q3(b)',
                    '0620/42/M/J/16 Q4(f)', '0620/43/M/J/18 Q5(b)(iii)',
                    '0620/32/M/J/15 Q5(c)', '0620/41/M/J/26 Q6(a)(iv)'):
            self.assertTrue({'balancing', 'equation'} <= set(tags[ref]), ref)
        for ref in ('0620/32/M/J/15 Q5(a)', '0620/41/O/N/24 Q6(e)',
                    '0620/42/O/N/24 Q4(a)', '0620/43/M/J/16 Q5(b)(iii)',
                    '0620/42/F/M/17 Q4(b)(i)'):
            self.assertNotIn('balancing', tags[ref], ref)

    def test_apparatus_naming(self):
        tags = self.published['tags']
        self.assertEqual([label for label in TAGS.values() if 'apparatus' in label.lower()],
                         ['Name apparatus'])
        for ref in ('0620/41/M/J/20 Q5(c)(i)', '0620/61/M/J/13 Q1(a)',
                    '0620/62/F/M/15 Q1(a)', '0620/63/M/J/12 Q1(a)',
                    '0620/63/O/N/25 Q1(d)', '0620/62/M/J/26 Q1(a)',
                    '0620/61/M/J/25 Q1(c)', '0620/62/O/N/14 Q3(a)'):
            self.assertIn('apparatus', tags[ref], ref)
        for ref in ('0620/43/M/J/18 Q5(c)(ii)', '0620/63/M/J/12 Q1(b)',
                    '0620/61/O/N/22 Q1(e)', '0620/63/M/J/23 Q1(a)(i)',
                    '0620/61/M/J/24 Q2(f)(iii)', '0620/62/F/M/16 Q1(b)(i)'):
            self.assertNotIn('apparatus', tags[ref], ref)

    def test_manual_experiment_review(self):
        tags = self.published['tags']
        for ref in ('0620/41/O/N/22 Q1(d)', '0620/42/M/J/25 Q5(b)(v)'):
            self.assertEqual(tags[ref], ['identification'])
        for ref in ('0620/6/O/N/02 Q7', '0620/63/M/J/12 Q7', '0620/61/M/J/17 Q4(b)(i)',
                    '0620/61/M/J/17 Q4(b)(ii)', '0620/06/O/N/07 Q7', '0620/61/O/N/15 Q6'):
            self.assertIn('plan', tags[ref])
        for ref in ('0620/62/M/J/24 Q2(h)',
                    '0620/6/O/N/05 Q7(b)', '0620/63/O/N/20 Q1(d)',
                    '0620/63/O/N/25 Q1(c)', '0620/63/O/N/25 Q1(f)'):
            self.assertTrue({'error', 'improvement', 'plan'}.isdisjoint(tags[ref]), ref)
        self.assertEqual(tags['0620/63/O/N/11 Q3(b)'], ['graph'])
        self.assertNotIn('0620/5/M/J/08 Q1(h)(i)', tags)
        for ref in ('0620/61/O/N/25 Q1(d)', '0620/63/M/J/15 Q4(l)'):
            self.assertTrue({'error', 'improvement'}.issubset(tags[ref]), ref)

    def test_all_local_paper6_papers_classified(self):
        papers = {str(p.relative_to(ROOT)) for p in (ROOT / 'papers_CHEM').glob('0620_*_qp_6*.pdf')}
        self.assertGreaterEqual(len(papers), 126)
        published = set()
        for card in self.paper6_cards:
            ref = card['reference']
            path = pdf_for(ref)
            published.add(path)
            self.assertTrue(self.published['tags'][ref])
            self.assertIn(int(card['chapter']), range(1, 13))
            for kind in ('qp', 'ms'):
                url, page = card[kind].split('#page=')
                self.assertEqual(url, '../../' + path.replace('_qp_', f'_{kind}_'))
                self.assertGreater(int(page), 1, ref)
        self.assertEqual(papers, published)
        for ref in self.tags:
            self.assertTrue(any(c['reference'].startswith(ref) for c in self.paper6_cards), ref)

    def test_exports(self):
        entries = Counter()
        for path in self.page_path.parent.glob('paper*/CLASSIFIED/chapter*.csv'):
            with path.open() as handle:
                for row in csv.DictReader(handle):
                    entries[path.parents[1].name[5:], path.stem[7:], row['question']] += 1
                    self.assertGreater(int(row['page']), 0)
        self.assertEqual(entries, Counter((c['paper'], c['chapter'], c['reference']) for c in self.dom.cards))

    def test_tag_filter_and_manifest_counts(self):
        self.assertIn('id="tag"', self.page)
        self.assertEqual(self.published['labels'], TAGS)
        self.assertEqual(self.published['help'], TAG_HELP)
        self.assertEqual(self.manifest['questions'], len(self.dom.cards))
        self.assertEqual(self.manifest['paper6_questions'], len(self.paper6_cards))
        self.assertEqual(self.manifest['paper6_unique_questions'], len({c['reference'] for c in self.paper6_cards}))
        counts = Counter((tag, c['chapter']) for c in self.dom.cards
                         for tag in self.published['tags'].get(c['reference'], []))
        for tag in TAGS:
            expected = {str(n): counts[tag, str(n)] for n in range(1, 13)}
            self.assertEqual(self.manifest['tag_chapters'][tag], expected)
            self.assertEqual(self.manifest['tags'][tag], sum(expected.values()))

    def test_tag_file_can_be_loaded_against_unique_references(self):
        loaded = load_study_tags(ROOT / 'papers_CHEM_research/study_tags.json', list(self.tags))
        self.assertEqual(loaded, self.tags)

    def test_reviewed_rules_are_encoded(self):
        # Source-of-error and improvement questions are tagged as error.
        for reference, tags in self.tags.items():
            if 'improvement' in tags:
                self.assertIn('error', tags, reference)
        for reference in ('0620/61/O/N/19 Q2', '0620/62/M/J/17 Q2', '0620/62/O/N/25 Q2'):
            self.assertIn('error', self.tags[reference], reference)
        self.assertIn('improvement', self.tags['0620/61/O/N/19 Q2'])
        # Identifying mistakes remains an error task.
        for reference in ('0620/63/O/N/13 Q2', '0620/63/O/N/25 Q1', '0620/62/F/M/25 Q1'):
            self.assertIn('error', self.tags[reference], reference)
        # An inaccurate point or result is a graph question, not an error question.
        inaccurate = '0620/63/M/J/15 Q2'
        self.assertIn('graph', self.tags[inaccurate])
        self.assertNotIn('error', self.tags[inaccurate])
        # "Describe ... Experiment 2" and similar result/method questions are not plans.
        for reference in ('0620/61/O/N/11 Q2', '0620/61/M/J/23 Q2', '0620/63/M/J/18 Q2'):
            self.assertNotIn('plan', self.tags[reference], reference)

    def test_pdf_accordion_viewer_is_present_on_both_pages(self):
        physics_page = (ROOT / 'omars_studies/physics/index.html').read_text(encoding='utf-8')
        viewer = (ROOT / 'omars_studies/pdf-viewer.js').read_text(encoding='utf-8')
        self.assertIn('inline-pdf-toggle', viewer)
        self.assertIn('pdf-frame-template', viewer)
        self.assertIn("createElement('details')", viewer)
        self.assertIn('Show full ${kind}', viewer)
        for page in (self.page, physics_page):
            self.assertIn('src="../pdf-viewer.js"', page)
            self.assertIn('class="pdf"', page)
            self.assertIn('.inline-pdf-toggle', page)
            self.assertIn('.pdf-viewer iframe', page)


if __name__ == '__main__':
    unittest.main()
