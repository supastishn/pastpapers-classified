# Task 2: Website CSV Support Report

## Status

Implemented website support for validated `question,page` sidecars in `app.js`. Chapter text files remain the source of displayed question references. A sidecar is applied only when it parses successfully and its complete ordered reference sequence, including duplicates, exactly matches the text chapter. Parse and sequence errors are logged to the console and the viewer falls back to the text rows.

## Changes

- Added strict CSV parsing for the `question,page` header, quoted fields, positive integer pages, and blank pages.
- Added chapter row parsing and full sequence validation.
- Added sidecar discovery beside remote chapter text URLs and local folder uploads.
- Carried each page with its exact displayed row through filtering and question opening.
- Added `#page=N` to the already resolved PDF URL for a positive mapped page. Blank or invalid pages use the existing question-search behavior.
- Kept Chemistry alias lookup and Physics `paper_sources.json` selection in the URL-building path.
- Added browser-independent JavaScript fixtures to `tests/test_page_csvs.py` for CSV parsing, malformed pages, TXT order and duplicates, order mismatch rejection, URL fragments, Maths, bundled Chemistry, and manifest-mapped Physics.

No chapter text or page data was changed.

## Verification

- `python -m unittest tests.test_page_csvs` — passed, 8 tests.
- `node --check app.js` — passed.
- `git diff --check -- app.js tests/test_page_csvs.py` — passed.

The full Python test verifies the shared publisher/verifier. The viewer behavior is verified through extracted browser-independent JavaScript functions; no full browser automation was available or run.

## Self-review and concerns

- A missing sidecar (HTTP non-success) silently retains the legacy TXT list. A present but malformed or mismatched sidecar logs an error and retains TXT.
- The mapping is only used after the exact question reference has been parsed by the existing paper-reference parser, preserving paper and variant resolution from that reference.
- For local folder uploads, a sidecar is paired by its relative path after replacing the chapter `.txt` extension with `.csv`.
- The lightweight parser supports standard CSV quoting and escaped quote characters and rejects malformed quoting/page values. It does not impose a separate file-size limit.

## Commit

The implementation, tests, and this report are included together in the Task 2 commit.

## Round 1 review fix

Physics page fragments now require a resolved `paper_sources.json` `sourcePath` for a question paper. Without that exact source, the viewer retains the prior generic Physics URL without applying the mapped page. The focused browser-independent URL fixture clears the Physics source map, supplies a page mapping, and checks that the generic URL has no fragment.

Verification:

```text
$ python -m unittest tests.test_page_csvs.PageCsvTests.test_viewer_csv_parser_and_page_url_builder
.
----------------------------------------------------------------------
Ran 1 test in 0.091s

OK

$ node --check app.js
[exit 0; no output]
```
