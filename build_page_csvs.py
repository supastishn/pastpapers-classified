"""Validate reviewed page mappings and publish chapter CSV sidecars."""

import argparse
import csv
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

SUBJECTS = ("BIO", "BUS", "CHEM", "ICT", "ISL", "MATH", "PHYS")
REQUIRED_REVIEW_FIELDS = {"question", "page", "source_pdf", "evidence", "source_sha256", "limitation"}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_chapter_references(path):
    references = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        value = line.strip()
        if value and not value.lower().startswith("chapter "):
            references.append(value)
    return references


def write_page_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("question", "page"))
        for row in rows:
            page = row["page"]
            writer.writerow((row["question"], "" if page is None else page))


def read_page_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["question", "page"]:
            raise ValueError(f"{path}: expected CSV header question,page")
        result = []
        for line, record in enumerate(reader, 2):
            if record["question"] is None or not record["question"].strip():
                raise ValueError(f"{path}:{line}: question must not be empty")
            raw_page = record["page"]
            if raw_page == "":
                page = None
            else:
                try:
                    page = int(raw_page)
                except (TypeError, ValueError) as error:
                    raise ValueError(f"{path}:{line}: page must be a positive integer or blank") from error
                if page < 1:
                    raise ValueError(f"{path}:{line}: page must be positive")
            result.append({"question": record["question"], "page": page})
        return result


def _load_review(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("chapters"), dict):
        raise ValueError(f"{path}: expected an object with a chapters mapping")
    return data["chapters"]


def _validate_input(subject_root, review_path):
    chapter_mappings = _load_review(review_path)
    validated = []
    found = {str(path.relative_to(subject_root)): path for path in subject_root.glob("paper*/CLASSIFIED/chapter*.txt")}
    if not found:
        raise ValueError(f"{subject_root}: no classified chapter text files found")
    if set(chapter_mappings) != set(found):
        missing = sorted(set(found) - set(chapter_mappings))
        extra = sorted(set(chapter_mappings) - set(found))
        raise ValueError(f"{review_path}: chapter set mismatch; missing={missing}, extra={extra}")
    for relative, chapter_path in found.items():
        rows = chapter_mappings[relative]
        if not isinstance(rows, list):
            raise ValueError(f"{review_path}: {relative} must map to a list")
        expected = read_chapter_references(chapter_path)
        actual = []
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or set(row) != REQUIRED_REVIEW_FIELDS:
                raise ValueError(f"{review_path}: {relative} row {index + 1} must use exact review schema")
            if not isinstance(row["question"], str) or not row["question"]:
                raise ValueError(f"{review_path}: {relative} row {index + 1} has invalid question")
            page = row["page"]
            if page is not None and (isinstance(page, bool) or not isinstance(page, int) or page < 1):
                raise ValueError(f"{review_path}: {relative} row {index + 1} page must be positive integer or null")
            if not all(isinstance(row[field], str) for field in ("source_pdf", "evidence", "source_sha256")):
                raise ValueError(f"{review_path}: {relative} row {index + 1} has invalid provenance fields")
            limitation = row["limitation"]
            if limitation is None and page is not None:
                limitation = ""
            if not isinstance(limitation, str):
                raise ValueError(f"{review_path}: {relative} row {index + 1} has invalid limitation")
            if page is None and not limitation.strip():
                raise ValueError(f"{review_path}: {relative} row {index + 1} needs a limitation for a blank page")
            if page is not None and limitation:
                raise ValueError(f"{review_path}: {relative} mapped row must have empty limitation")
            if page is not None and not all(row[field].strip() for field in ("source_pdf", "evidence", "source_sha256")):
                raise ValueError(
                    f"{review_path}: {relative} mapped row {index + 1} needs source_pdf, evidence, and source_sha256"
                )
            actual.append(row["question"])
        if actual != expected:
            raise ValueError(f"{review_path}: reference sequence mismatch for {relative}")
        csv_path = chapter_path.with_suffix(".csv")
        validated.append((csv_path, rows, chapter_path))
    return validated


def _validated_inputs(root, review_paths):
    root = Path(root)
    validated = []
    for subject in SUBJECTS:
        subject_root = root / f"papers_{subject}_text"
        if subject == "ICT" and subject not in review_paths and not subject_root.exists():
            continue
        if subject not in review_paths:
            raise ValueError(f"missing review input for {subject}")
        validated.extend((subject, item) for item in _validate_input(subject_root, review_paths[subject]))
    return root, validated


def validate_only(root, review_paths):
    """Validate every published subject review without writing output files."""
    _, validated = _validated_inputs(root, review_paths)
    return len(validated)


def publish(root, review_paths):
    """Validate every published subject review before writing any CSV."""
    root, validated = _validated_inputs(root, review_paths)
    aliases = {}
    for subject, (_, rows, _) in validated:
        if subject in ("ICT", "PHYS", "CHEM"):
            continue  # These have dedicated source manifests.
        for row in rows:
            parts = row["question"].split()[0].split("/")
            if len(parts) != 5 or not row["source_pdf"]:
                continue
            code, paper, month, _, year = parts
            session = {"F": "m", "M": "s", "O": "w"}[month]
            requested = f"{code}_{session}{year}_qp_{paper}.pdf"
            actual = Path(row["source_pdf"]).name
            if aliases.setdefault(requested, actual) != actual:
                raise ValueError(f"Conflicting source PDFs for {requested}")
    aliases = {key: value for key, value in aliases.items() if key != value}
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    existing = [(subject, path, sha256_file(path)) for subject, (path, _, _) in validated if path.exists()]
    backups = root / ".page_csv_backups" / timestamp
    if existing:
        backups.mkdir(parents=True, exist_ok=False)
        manifest = []
        for subject, path, digest in existing:
            relative = path.relative_to(root)
            target = backups / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            manifest.append({"path": str(relative), "sha256": digest})
        (backups / "backup_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    audit = []
    for subject, (csv_path, rows, chapter_path) in validated:
        write_page_csv(csv_path, rows)
        audit.append({"subject": subject, "chapter": str(chapter_path.relative_to(root)),
                      "csv": str(csv_path.relative_to(root)), "chapter_sha256": sha256_file(chapter_path),
                      "rows": [{**row, "source_sha256": row["source_sha256"]} for row in rows]})
    (root / "page_pdf_aliases.json").write_text(json.dumps(aliases, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest_path = root / "page_csv_manifest.json"
    manifest_path.write_text(json.dumps({"created_utc": timestamp, "chapters": audit}, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--review", action="append", metavar="SUBJECT=PATH", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--validate-only", action="store_true")
    mode.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    reviews = {}
    for item in args.review:
        if "=" not in item:
            parser.error(f"invalid --review value {item!r}; expected SUBJECT=PATH")
        subject, path = item.split("=", 1)
        if subject in reviews:
            parser.error(f"duplicate --review input for {subject}")
        reviews[subject] = path
    if args.validate_only:
        print(f"Validated {validate_only(args.root, reviews)} chapter mappings")
    else:
        print(publish(args.root, reviews))


if __name__ == "__main__":
    main()
