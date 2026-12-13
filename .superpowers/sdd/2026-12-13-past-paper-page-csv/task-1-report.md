# Task 1 report: CSV format and publication verifier

## Status

Implemented and committed the shared page CSV publisher, verifier, and standard-library unit tests.

## Changes

- Added `build_page_csvs.py` with UTF-8 CSV read/write helpers, duplicate/order preserving chapter-reference parsing, exact review schema and reference sequence validation, and a publisher that validates all six subject inputs before backing up or writing any sidecars.
- Publication backs up existing CSV sidecars under `.page_csv_backups/<UTC timestamp>/`, records their SHA-256 hashes, and emits `page_csv_manifest.json` containing chapter hashes and mapping provenance.
- Added `verify_page_csvs.py` to compare CSV references/order against chapter text, validate positive and known PDF page bounds, check available source PDF hashes, and compare chapter hashes with the publication snapshot. It uses `pdfinfo` for page counts when installed; callers can also supply known page counts to `verify`.
- Added `tests/test_page_csvs.py` covering quoted fields, duplicate refs and ordering, blank pages, invalid upper page bounds, pre-write validation across six subjects, and a six subject publish/verify round trip.

## Verification

- `python -m unittest tests.test_page_csvs -v` — 4 tests passed.
- `python -m py_compile build_page_csvs.py verify_page_csvs.py tests/test_page_csvs.py` — passed.
- `git diff --check` — passed.
- Existing chapter `.txt` files were not included in the change or commit.

## Constraints and limitations

- Mapping review JSON is expected to have a top-level `chapters` object keyed by paths relative to each `papers_<SUBJECT>_text` directory; each chapter maps to rows using the exact schema in the task brief.
- Page range verification requires a known PDF page count. The verifier discovers it through `pdfinfo` when available, or accepts explicit counts through its Python API. If neither supplies a count, positive page values can still be checked, but upper-bound verification cannot be established.
- Publisher and verifier are implemented for Task 1; this task did not create subject mapping review files or publish real chapter CSV sidecars.
