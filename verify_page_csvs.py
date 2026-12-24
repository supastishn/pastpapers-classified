"""Verify published page CSV sidecars against chapter lists and provenance."""

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

from build_page_csvs import read_chapter_references, read_page_csv, sha256_file


def validate_page(page, page_count=None):
    if isinstance(page, bool) or not isinstance(page, int) or page < 1:
        raise ValueError("page must be a positive integer")
    if page_count is not None and page > page_count:
        raise ValueError(f"page {page} is outside PDF page count {page_count}")
    return True


def pdf_page_count(path):
    executable = shutil.which("pdfinfo")
    if not executable:
        return None
    result = subprocess.run([executable, str(path)], check=True, capture_output=True, text=True)
    match = re.search(r"^Pages:\s+(\d+)\s*$", result.stdout, re.MULTILINE)
    return int(match.group(1)) if match else None


def verify(root, manifest_path=None, page_counts=None):
    root = Path(root)
    manifest_path = Path(manifest_path or root / "page_csv_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = []
    resolved_page_counts = {}
    source_hashes = {}
    for chapter in manifest.get("chapters", []):
        chapter_path = root / chapter["chapter"]
        csv_path = root / chapter["csv"]
        try:
            if sha256_file(chapter_path) != chapter["chapter_sha256"]:
                errors.append(f"{chapter_path}: chapter text hash changed")
            expected = read_chapter_references(chapter_path)
            rows = read_page_csv(csv_path)
            if [row["question"] for row in rows] != expected:
                errors.append(f"{csv_path}: references/order differ from chapter text")
            provenance_rows = chapter.get("rows")
            if not isinstance(provenance_rows, list):
                errors.append(f"{csv_path}: manifest rows must be a list")
                continue
            if len(provenance_rows) != len(rows):
                errors.append(
                    f"{csv_path}: manifest row count {len(provenance_rows)} does not match CSV row count {len(rows)}"
                )
                continue
            if any(not isinstance(provenance, dict) or provenance.get("question") != row["question"]
                   for row, provenance in zip(rows, provenance_rows)):
                errors.append(f"{csv_path}: manifest question sequence does not match CSV")
                continue
            for row, provenance in zip(rows, provenance_rows):
                if row["page"] != provenance.get("page"):
                    errors.append(f"{csv_path}: {row['question']}: page differs from reviewed mapping")
                source = provenance.get("source_pdf", "")
                source_hash = provenance.get("source_sha256", "")
                if source_hash:
                    source_path = Path(source)
                    if not source_path.is_absolute():
                        source_path = root / source_path
                    if not source_path.is_file():
                        errors.append(f"{csv_path}: source PDF missing: {source}")
                    else:
                        if source_path not in source_hashes:
                            source_hashes[source_path] = sha256_file(source_path)
                        if source_hashes[source_path] != source_hash:
                            errors.append(f"{csv_path}: source PDF hash changed: {source}")
                if row["page"] is not None:
                    count = (page_counts or {}).get(source)
                    if count is None and source:
                        source_path = Path(source)
                        if not source_path.is_absolute():
                            source_path = root / source_path
                        if source_path.is_file():
                            source_path = source_path.resolve()
                            if source_path not in resolved_page_counts:
                                resolved_page_counts[source_path] = pdf_page_count(source_path)
                            count = resolved_page_counts[source_path]
                    try:
                        validate_page(row["page"], count)
                    except ValueError as error:
                        errors.append(f"{csv_path}: {row['question']}: {error}")
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f"{chapter.get('csv', chapter)}: {error}")
    if errors:
        raise ValueError("\n".join(errors))
    return len(manifest.get("chapters", []))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    print(f"Verified {verify(args.root, args.manifest)} chapters")


if __name__ == "__main__":
    main()
