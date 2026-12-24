import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import merge_classification_reviews as merger


class IslamiyatTextbookMergeTests(unittest.TestCase):
    def make_review(self, root, row):
        source = root / "papers_ISL_text" / "fixture.txt"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("Assessed source wording.")
        review = root / "review.json"
        review.write_text(json.dumps([{
            "source": "papers_ISL_text/fixture.txt",
            "ref": row["ref"],
            "question": row["question"],
            "paper": row["paper"],
            "chapters": row["chapters"],
            "status": row["status"],
            "evidence": "Assessed source wording.",
            "rationale": "The assigned textbook chapter matches the assessed topic.",
            "prescribed_id": row.get("prescribed_id"),
            "chapter_status": row.get("chapter_status"),
        }]))
        return review

    def test_accepts_textbook_chapter_eight(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            review = self.make_review(root, {
                "ref": "0493/21/M/J/25 Q4(a)",
                "question": "Q4(a)",
                "paper": 2,
                "chapters": [8],
                "status": "classified",
            })
            with patch.object(merger, "ROOT", root):
                merger.merge("ISL", [review])
            chapters = root / "papers_ISL_text" / "paper2" / "CLASSIFIED"
            self.assertIn("0493/21/M/J/25 Q4(a)", (chapters / "chapter8.txt").read_text().splitlines())
            self.assertEqual(len(list(chapters.glob("chapter*.txt"))), 8)

    def test_publishes_known_chapter_for_unresolved_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            reference = "0493/11/O/N/22 Q2(a)(ii)"
            review = self.make_review(root, {
                "ref": reference,
                "question": "Q2(a)(ii)",
                "paper": 1,
                "chapters": [1],
                "status": "unresolved",
                "prescribed_id": None,
                "chapter_status": "classified",
            })
            with patch.object(merger, "ROOT", root):
                merger.merge("ISL", [review])

            chapter = root / "papers_ISL_text" / "paper1" / "CLASSIFIED" / "chapter1.txt"
            published = json.loads((root / "papers_ISL_text" / "audit" / "reviewed_records.json").read_text())
            self.assertIn(reference, chapter.read_text().splitlines())
            self.assertEqual(published[0]["status"], "unresolved")

    def test_rejects_unresolved_chapter_without_explicit_resolution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            review = self.make_review(root, {
                "ref": "0493/11/O/N/22 Q2(a)(ii)",
                "question": "Q2(a)(ii)",
                "paper": 1,
                "chapters": [1],
                "status": "unresolved",
            })
            with patch.object(merger, "ROOT", root):
                with self.assertRaises(AssertionError):
                    merger.merge("ISL", [review])
            self.assertFalse((root / "papers_ISL_text" / "paper1").exists())

    def test_unresolved_chapter_exception_does_not_apply_to_other_subjects(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "papers_BUS_text" / "fixture.txt"
            source.parent.mkdir(parents=True)
            source.write_text("Assessed source wording.")
            review = root / "review.json"
            review.write_text(json.dumps([{
                "source": "papers_BUS_text/fixture.txt",
                "ref": "0450/12/M/J/25 Q4(a)",
                "question": "Q4(a)",
                "paper": 2,
                "chapters": [1],
                "status": "unresolved",
                "chapter_status": "classified",
                "evidence": "Assessed source wording.",
                "rationale": "The chapter is known.",
            }]))
            with patch.object(merger, "ROOT", root):
                with self.assertRaises(AssertionError):
                    merger.merge("BUS", [review])


if __name__ == "__main__":
    unittest.main()
