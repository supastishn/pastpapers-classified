from html.parser import HTMLParser
import json
import re
from collections import defaultdict, Counter
from pathlib import Path
import unittest

from physics_tags import TAGS, TAG_HELP, load_study_tags
from sync_omar_physics_site import build

ROOT = Path(__file__).resolve().parents[1]


class PhysicsCards(HTMLParser):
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
            self.card = {'chapter': self.chapter, 'code': attrs.get('data-paper-code'), 'reference': '', 'tags': attrs.get('data-tags', '').split(),
                         'tag_buttons': []}
        if not self.card:
            return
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


class OmarPhysicsTagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page_path = ROOT / 'omars_studies/physics/index.html'
        cls.before = cls.page_path.read_bytes()
        cls.manifest_before = (ROOT / 'omars_studies/physics/manifest.json').read_bytes()
        cls.total = build(ROOT)
        cls.page = cls.page_path.read_text(encoding='utf-8')
        cls.manifest = json.loads((ROOT / 'omars_studies/physics/manifest.json').read_text())
        asset = cls.page_path.with_name('study-tags.js').read_text()
        cls.published = json.loads(asset.removeprefix('window.studyTags = ').removesuffix(';\n'))
        cls.dom = PhysicsCards()
        cls.dom.feed(cls.page)
        cls.tags = json.loads((ROOT / 'papers_PHYS_research/study_tags.json').read_text())['tags']

    def test_build_is_reproducible(self):
        self.assertEqual(self.page_path.read_bytes(), self.before)
        self.assertEqual((ROOT / 'omars_studies/physics/manifest.json').read_bytes(), self.manifest_before)

    def test_every_published_card_has_exactly_one_valid_tag(self):
        self.assertEqual(Counter(c["code"] for c in self.dom.cards), {"4PH1": 1999, "4PH0": 2008, "4420": 1216})
        self.assertEqual(sum(q.startswith("4PH1/") for q in self.tags), 1955)
        for card in self.dom.cards:
            self.assertIn(card['reference'], self.tags)
            self.assertEqual(card['tags'], [])
            self.assertEqual(card['tag_buttons'], [])
            tag = self.tags[card['reference']]
            self.assertEqual(self.published['tags'][card['reference']], [tag])
            self.assertIn(tag, TAGS)

    def test_legacy_question_coverage(self):
        sources = json.loads((ROOT / 'papers_PHYS_text/paper_sources.json').read_text())
        actual = defaultdict(set)
        for card in self.dom.cards:
            ref, number = card['reference'].split(' Q')
            self.assertEqual(card['code'], ref.split('/')[0])
            self.assertIn(card['chapter'], '12345678')
            actual[ref].add(int(number.split('(')[0]))
        self.assertEqual(set(actual), set(sources))
        for ref, source in sources.items():
            if ref.startswith('4PH1/'):
                continue
            text = (ROOT / source['text']).read_text()
            pattern = r'Total for Question\s*(\d+)' if ref.startswith('4PH0/') else r'\bQ(\d+)\b'
            self.assertEqual(actual[ref], set(map(int, re.findall(pattern, text, re.I))), ref)

    def test_tag_filter_and_manifest_counts(self):
        self.assertIn('id="tag"', self.page)
        self.assertEqual(self.published['labels'], TAGS)
        self.assertEqual(self.published['help'], TAG_HELP)
        self.assertNotIn('data-tags=', self.page)
        expected = {tag: sum(1 for card in self.dom.cards if self.tags[card['reference']] == tag) for tag in TAGS}
        self.assertEqual(sum(expected.values()), self.total)
        self.assertEqual(self.manifest['tags'], expected)
        self.assertEqual(sum(self.manifest['tags'].values()), self.manifest['questions'])
        self.assertIn('src="study-tags.js?v=3"', self.page)
        self.assertIn('src="../question-filters.js?v=7"', self.page)

    def test_tag_file_can_be_loaded_against_unique_references(self):
        loaded = load_study_tags(ROOT / 'papers_PHYS_research/study_tags.json', list(self.tags))
        self.assertEqual(loaded, self.tags)


if __name__ == '__main__':
    unittest.main()
