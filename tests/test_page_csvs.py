import csv
import hashlib
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from build_page_csvs import read_page_csv, write_page_csv, publish
from verify_page_csvs import validate_page, verify


class PageCsvTests(unittest.TestCase):
    def test_viewer_csv_parser_and_page_url_builder(self):
        app_source = (Path(__file__).parents[1] / "app.js").read_text(encoding="utf-8")

        def function_source(name):
            match = re.search(rf"function {name}\([^)]*\) \{{", app_source)
            self.assertIsNotNone(match, f"{name} must be defined in app.js")
            start = match.start()
            depth = 0
            for index in range(match.end() - 1, len(app_source)):
                if app_source[index] == "{":
                    depth += 1
                elif app_source[index] == "}":
                    depth -= 1
                    if depth == 0:
                        return app_source[start:index + 1]
            self.fail(f"Could not find end of {name}")

        functions = "\n".join(function_source(name) for name in ("parseChapterCsv", "validateChapterCsv", "parseChapterText", "buildChapterPdfUrl", "buildSearchTerm", "buildPaperUrls"))
        script = functions + "\n" + r'''
const PAPACAMBRIDGE_UPLOAD_BASE = 'https://archive.test/upload/';
const PAPACAMBRIDGE_DOWNLOAD_BASE = 'https://archive.test/download?files=';
const prefixQCheckbox = { checked: true };
const paperAliases = new Map([['0620_s26_qp_42.pdf', 'bundled-0620_s26_qp_42.pdf'], ['0610_s09_qp_32.pdf', '0610_s09_qp_3.pdf']]);
const biology = buildPaperUrls({subjectCode:'0610', paperCode:'32', sessionCode:'s', yearTwoDigit:'09', docType:'qp', questionNumber:'1'}, undefined, 18);
if (biology.viewerPdfUrl !== 'https://archive.test/upload/0610_s09_qp_3.pdf#page=18') throw new Error('Bundled Biology URL failed');
const physicsPaperSources = new Map([['4PH1/1P/M/J/26', { pdf: 'local/physics-variant-4ph1-1p-mj26.pdf' }]]);
const rows = parseChapterCsv('question,page\r\n"0610/42/F/M/26 Q3, (a)",12\r\n0610/41/O/N/25 Q2,\r\n');
if (rows.length !== 2 || rows[0].reference !== '0610/42/F/M/26 Q3, (a)' || rows[0].page !== 12 || rows[1].page !== null) throw new Error('CSV parser fixture failed');
const expected = parseChapterText('Q1\nQ2\n');
if (validateChapterCsv('question,page\nQ1,2\nQ2,\n', expected)[0].page !== 2) throw new Error('ordered CSV validation failed');
let mismatched = false;
try { validateChapterCsv('question,page\nQ2,2\nQ1,\n', expected); } catch { mismatched = true; }
if (!mismatched) throw new Error('mismatched question order accepted');
for (const bad of ['0', '-1', '1.5', 'abc']) {
  let rejected = false;
  try { parseChapterCsv('question,page\nQ1,' + bad + '\n'); } catch { rejected = true; }
  if (!rejected) throw new Error('Malformed page accepted: ' + bad);
}
if (buildChapterPdfUrl('https://example.test/paper.pdf', 'Q1', 3) !== 'https://example.test/paper.pdf#page=3') throw new Error('page URL failed');
if (buildChapterPdfUrl('https://example.test/paper.pdf', 'Q2(b)', null) !== 'https://example.test/paper.pdf#search=Q2(b)') throw new Error('blank page fallback failed');
if (buildChapterPdfUrl('https://example.test/paper.pdf', 'Q2', 0) !== 'https://example.test/paper.pdf#search=Q2') throw new Error('invalid page fallback failed');
const maths = buildPaperUrls({ subjectCode: '0580', paperCode: '42', sessionCode: 's', yearTwoDigit: '26', docType: 'qp', questionNumber: '3' }, undefined, 12);
if (maths.viewerPdfUrl !== 'https://archive.test/upload/0580_s26_qp_42.pdf#page=12') throw new Error('Maths URL failed');
const chemistry = buildPaperUrls({ subjectCode: '0620', paperCode: '42', sessionCode: 's', yearTwoDigit: '26', docType: 'qp', questionNumber: '3' }, undefined, 7);
if (!chemistry.viewerPdfUrl.includes('bundled-0620_s26_qp_42.pdf#page=7')) throw new Error('Chemistry alias URL failed');
const physics = buildPaperUrls({ board: 'edexcel', paperCode: '1P', sessionCode: 'jun', yearTwoDigit: '26', docType: 'qp', questionNumber: '3' }, undefined, 4);
if (physics.viewerPdfUrl !== 'local/physics-variant-4ph1-1p-mj26.pdf#page=4') throw new Error('Physics manifest URL failed');
physicsPaperSources.clear();
const unresolvedPhysics = buildPaperUrls({ board: 'edexcel', paperCode: '1P', sessionCode: 'jun', yearTwoDigit: '26', docType: 'qp', questionNumber: '3' }, undefined, 4);
if (unresolvedPhysics.viewerPdfUrl !== 'https://www.physicsandmathstutor.com/past-papers/gcse-physics/edexcel-igcse-paper-1/') throw new Error('Unresolved Physics source must preserve the generic URL without a page fragment');
'''
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_text_reference_parser_keeps_legacy_order_and_duplicates(self):
        app_source = (Path(__file__).parents[1] / "app.js").read_text(encoding="utf-8")
        match = re.search(r"function parseChapterText\([^)]*\) \{", app_source)
        self.assertIsNotNone(match, "parseChapterText must be defined in app.js")
        start = match.start()
        depth = 0
        for index in range(match.end() - 1, len(app_source)):
            if app_source[index] == "{": depth += 1
            elif app_source[index] == "}":
                depth -= 1
                if depth == 0:
                    function = app_source[start:index + 1]
                    break
        script = function + "\nconst rows = parseChapterText('Chapter 1: Example\\nQ2\\nQ1\\nQ1\\n'); if (JSON.stringify(rows.map(row => row.reference)) !== JSON.stringify(['Q2', 'Q1', 'Q1'])) throw new Error('legacy TXT order failed');"
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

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

    def test_validate_only_validates_all_subjects_without_creating_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            command = ["python", str(Path(__file__).parents[1] / "build_page_csvs.py"), "--root", str(root)]
            for subject in ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS"):
                subject_root = root / f"papers_{subject}_text"
                chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                chapter.parent.mkdir(parents=True)
                chapter.write_text("Chapter 1: Example\nQ1\n", encoding="utf-8")
                review = root / f"{subject}.json"
                review.write_text(json.dumps({"chapters": {"paper1/CLASSIFIED/chapter1.txt": [
                    {"question": "Q1", "page": None, "source_pdf": "", "evidence": "",
                     "source_sha256": "", "limitation": "page unavailable"}
                ]}}), encoding="utf-8")
                command.extend(("--review", f"{subject}={review}"))
            command.append("--validate-only")
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(list(root.glob("papers_*_text/**/*.csv")), [])
            self.assertFalse((root / "page_csv_manifest.json").exists())
            self.assertFalse((root / ".page_csv_backups").exists())
            command[-1] = "--publish"
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((root / "page_csv_manifest.json").is_file())
            self.assertEqual(len(list(root.glob("papers_*_text/**/*.csv"))), 6)

    def test_publishes_and_verifies_all_six_subjects(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reviews = {}
            for subject in ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS"):
                subject_root = root / f"papers_{subject}_text"
                source_pdf = subject_root / "paper1/source.pdf"
                source_pdf.parent.mkdir(parents=True)
                source_pdf.write_bytes(b"fixture PDF source")
                source_hash = hashlib.sha256(source_pdf.read_bytes()).hexdigest()
                chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                chapter.parent.mkdir(parents=True)
                chapter.write_text("Chapter 1: Example\nQ2\nQ1\nQ1\n", encoding="utf-8")
                audit = subject_root / "audit/page_mapping"
                audit.mkdir(parents=True)
                review = audit / "review.json"
                rows = [
                    {"question": question, "page": page,
                     "source_pdf": str(source_pdf.relative_to(root)), "evidence": evidence,
                     "source_sha256": source_hash, "limitation": limitation}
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
            page_counts = {str(path.relative_to(root)): 2 for path in root.glob("papers_*_text/paper1/source.pdf")}
            self.assertEqual(verify(root, page_counts=page_counts), 6)
            self.assertEqual(read_page_csv(root / "papers_BIO_text/paper1/CLASSIFIED/chapter1.csv"), [
                {"question": "Q2", "page": 2},
                {"question": "Q1", "page": None},
                {"question": "Q1", "page": 1},
            ])

    def test_verifier_queries_repeated_pdf_once_and_rejects_out_of_range_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reviews = {}
            source_paths = []
            for subject in ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS"):
                subject_root = root / f"papers_{subject}_text"
                source_pdf = subject_root / "paper1/source.pdf"
                source_pdf.parent.mkdir(parents=True)
                source_pdf.write_bytes(b"fixture PDF source")
                source_paths.append(source_pdf.resolve())
                digest = hashlib.sha256(source_pdf.read_bytes()).hexdigest()
                chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                chapter.parent.mkdir(parents=True)
                chapter.write_text("Chapter 1: Example\nQ1\nQ2\n", encoding="utf-8")
                review = subject_root / "audit/page_mapping/review.json"
                review.parent.mkdir(parents=True)
                rows = [{"question": question, "page": page,
                         "source_pdf": str(source_pdf.relative_to(root)), "evidence": f"PDF page {page}",
                         "source_sha256": digest, "limitation": ""}
                        for question, page in (("Q1", 1), ("Q2", 2))]
                review.write_text(json.dumps({"chapters": {"paper1/CLASSIFIED/chapter1.txt": rows}}), encoding="utf-8")
                reviews[subject] = review
            publish(root, reviews)
            with patch("verify_page_csvs.pdf_page_count", return_value=1) as page_count:
                with self.assertRaisesRegex(ValueError, "outside PDF page count 1"):
                    verify(root)
            self.assertEqual(page_count.call_count, 6)
            self.assertEqual({Path(call.args[0]).resolve() for call in page_count.call_args_list}, set(source_paths))

    def test_publisher_rejects_missing_mapped_row_provenance(self):
        for missing_field in ("source_pdf", "source_sha256", "evidence"):
            with self.subTest(field=missing_field), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                reviews = {}
                for subject in ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS"):
                    subject_root = root / f"papers_{subject}_text"
                    chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                    chapter.parent.mkdir(parents=True)
                    chapter.write_text("Chapter 1: Example\nQ1\n", encoding="utf-8")
                    audit = subject_root / "audit/page_mapping"
                    audit.mkdir(parents=True)
                    review = audit / "review.json"
                    row = {"question": "Q1", "page": 1, "source_pdf": "paper.pdf",
                           "evidence": "PDF page 1", "source_sha256": "a" * 64, "limitation": ""}
                    row[missing_field] = ""
                    review.write_text(json.dumps({"chapters": {"paper1/CLASSIFIED/chapter1.txt": [row]}}), encoding="utf-8")
                    reviews[subject] = review
                with self.assertRaises(ValueError):
                    publish(root, reviews)
                self.assertEqual(list(root.glob("papers_*_text/**/chapter1.csv")), [])

    def test_verifier_rejects_truncated_or_misaligned_manifest_rows(self):
        for alteration in ("truncate", "reorder", "page"):
            with self.subTest(alteration=alteration), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                reviews = {}
                for subject in ("BIO", "BUS", "CHEM", "ISL", "MATH", "PHYS"):
                    subject_root = root / f"papers_{subject}_text"
                    source_pdf = subject_root / "paper1/source.pdf"
                    source_pdf.parent.mkdir(parents=True)
                    source_pdf.write_bytes(b"fixture PDF source")
                    source_hash = hashlib.sha256(source_pdf.read_bytes()).hexdigest()
                    chapter = subject_root / "paper1/CLASSIFIED/chapter1.txt"
                    chapter.parent.mkdir(parents=True, exist_ok=True)
                    chapter.write_text("Chapter 1: Example\nQ1\nQ2\n", encoding="utf-8")
                    audit = subject_root / "audit/page_mapping"
                    audit.mkdir(parents=True)
                    review = audit / "review.json"
                    rows = [{"question": question, "page": page,
                             "source_pdf": str(source_pdf.relative_to(root)), "evidence": f"PDF page {page}",
                             "source_sha256": source_hash, "limitation": ""}
                            for question, page in (("Q1", 1), ("Q2", 2))]
                    review.write_text(json.dumps({"chapters": {"paper1/CLASSIFIED/chapter1.txt": rows}}), encoding="utf-8")
                    reviews[subject] = review
                publish(root, reviews)
                manifest_path = root / "page_csv_manifest.json"
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                records = manifest["chapters"][0]["rows"]
                if alteration == "truncate":
                    manifest["chapters"][0]["rows"] = records[:1]
                elif alteration == "page":
                    records[0]["page"] = 2
                else:
                    manifest["chapters"][0]["rows"] = list(reversed(records))
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                page_counts = {
                    row["source_pdf"]: 2
                    for chapter in manifest["chapters"]
                    for row in chapter["rows"]
                }
                with self.assertRaises(ValueError):
                    verify(root, page_counts=page_counts)


if __name__ == "__main__":
    unittest.main()
