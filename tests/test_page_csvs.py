import csv
import json
import tempfile
import unittest
from pathlib import Path

from build_page_csvs import read_page_csv, write_page_csv, publish
from verify_page_csvs import validate_page, verify


class PageCsvTests(unittest.TestCase):
    def test_round_trip_preserves_order_duplicates_quotes_and_blank_pages(self):
        rows = [
            {"question": '0610/42/F/M/26 Q3, "part a"', "page": 12},
            {"question": "0610/42/F/M/26 Q3, \"part a\"", "page": None},
            {"question": "0610/41/O/N/24 Q3(b)", "page": 1},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "chapter1.csv"
            write_page_csv(path, rows)
            self.assertEqual(read_page_csv(path), rows)
            self.assertEqual(path.read_bytes().splitlines()[0], b"question,page")

    def test_rejects_page_outside_known_pdf_page_count(self):
        with self.assertRaises(ValueError):
            validate_page(8, 7)

    def test_publisher_validates_six_inputs_before_writing_any_sidecar(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subjects = ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS")
            reviews = {}
            for subject in subjects:
                subject_root = root / f"papers_{subject}_text"
                chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                chapter.parent.mkdir(parents=True)
                chapter.write_text("Chapter 1: Example\nQ1\nQ1\n", encoding="utf-8")
                audit = subject_root / "audit/page_mapping"
                audit.mkdir(parents=True)
                review = audit / "review.json"
                review.write_text(json.dumps({"chapters": {"paper1/CLASSIFIED/chapter1.txt": [
                    {"question": "Q1", "page": None, "source_pdf": "paper.pdf",
                     "evidence": "unavailable", "source_sha256": "", "limitation": "no PDF"},
                    {"question": "Q1", "page": 1, "source_pdf": "paper.pdf",
                     "evidence": "PDF page 1", "source_sha256": "", "limitation": ""},
                ]}}), encoding="utf-8")
                reviews[subject] = review
            reviews["PHYS"].write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                publish(root, reviews)
            self.assertEqual(list(root.glob("papers_*_text/**/chapter1.csv")), [])

    def test_publishes_and_verifies_all_six_subjects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reviews = {}
            for subject in ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS"):
                subject_root = root / f"papers_{subject}_text"
                chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                chapter.parent.mkdir(parents=True)
                chapter.write_text("Chapter 1: Example\nQ2\nQ1\nQ1\n", encoding="utf-8")
                audit = subject_root / "audit/page_mapping"
                audit.mkdir(parents=True)
                review = audit / "review.json"
                rows = [
                    {"question": question, "page": page, "source_pdf": "", "evidence": evidence,
                     "source_sha256": "", "limitation": limitation}
                    for question, page, evidence, limitation in (
                        ("Q2", 2, "PDF page 2", ""),
                        ("Q1", None, "", "source unavailable"),
                        ("Q1", 1, "PDF page 1", ""),
                    )
                ]
                review.write_text(json.dumps({"chapters": {"paper1/CLASSIFIED/chapter1.txt": rows}}), encoding="utf-8")
                reviews[subject] = review
            manifest = publish(root, reviews)
            self.assertTrue(manifest.is_file())
            self.assertEqual(verify(root), 6)
            self.assertEqual(read_page_csv(root / "papers_BIO_text/paper1/CLASSIFIED/chapter1.csv"), [
                {"question": "Q2", "page": 2},
                {"question": "Q1", "page": None},
                {"question": "Q1", "page": 1},
            ])


if __name__ == "__main__":
    unittest.main()
