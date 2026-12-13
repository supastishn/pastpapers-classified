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

## Round 1 fix

Addressed both review findings:

- Mapped rows now require nonempty `source_pdf`, `source_sha256`, and `evidence`. Null-page rows retain the existing behavior and require a limitation instead.
- The verifier now requires the manifest provenance row list to match the CSV row count and checks each manifest question against the corresponding CSV question before checking hashes or page bounds.
- Added regression coverage for each missing mapped-row provenance field and for both truncated and reordered manifest records.

Command:

```text
python -m unittest tests.test_page_csvs -v
```

Output:

```text
test_publisher_rejects_missing_mapped_row_provenance (tests.test_page_csvs.PageCsvTests.test_publisher_rejects_missing_mapped_row_provenance) ... ok
test_publisher_validates_six_inputs_before_writing_any_sidecar (tests.test_page_csvs.PageCsvTests.test_publisher_validates_six_inputs_before_writing_any_sidecar) ... ok
test_publishes_and_verifies_all_six_subjects (tests.test_page_csvs.PageCsvTests.test_publishes_and_verifies_all_six_subjects) ... ok
test_rejects_page_outside_known_pdf_page_count (tests.test_page_csvs.PageCsvTests.test_rejects_page_outside_known_pdf_page_count) ... ok
test_round_trip_preserves_order_duplicates_quotes_and_blank_pages (tests.test_page_csvs.PageCsvTests.test_round_trip_preserves_order_duplicates_quotes_and_blank_pages) ... ok
test_verifier_rejects_truncated_or_misaligned_manifest_rows (tests.test_page_csvs.PageCsvTests.test_verifier_rejects_truncated_or_misaligned_manifest_rows) ... ok

----------------------------------------------------------------------
Ran 6 tests in 3.258s

OK
```
