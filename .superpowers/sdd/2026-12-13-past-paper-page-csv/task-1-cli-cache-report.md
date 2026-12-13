# Task 1 follow-up report

## Changes

- Added mutually exclusive required `--validate-only` and `--publish` CLI modes. Both accept the six `--review SUBJECT=PATH` inputs and use shared validation; validate-only returns the number of chapter mappings and creates no CSV, backup, or manifest. Publish retains the existing backup-before-replacement flow and manifest output.
- Added per-`verify()` PDF page-count caching keyed by resolved PDF path. `page_counts` injection remains supported.
- Added CLI coverage for no-output validation and publishing, plus repeated-PDF count and out-of-range page coverage.

## Verification

Command: `python -m unittest tests.test_page_csvs -v`

Result: **PASS**, 10 tests ran in 4.380 seconds.

The cache regression test verifies six PDF count lookups for six unique PDFs even though each PDF has two mapped question rows. It also confirms that a page outside the reported count still makes verification fail.

## Scope and concerns

Only `build_page_csvs.py`, `verify_page_csvs.py`, `tests/test_page_csvs.py`, and this report are part of this change. Existing unrelated working-tree edits were left untouched. No outstanding concerns identified.
