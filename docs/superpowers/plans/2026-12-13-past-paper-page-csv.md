# Past-Paper Page CSV Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add page-index CSV sidecars for every classified chapter across Biology, Business, Chemistry, Islamiyat, Maths, and Physics, and let the website jump to a question’s PDF page.

**Architecture:** Preserve each audited `chapterN.txt`; generate a matching `chapterN.csv` with the same ordered references and a physical PDF page index. Independent subject agents create review mappings in staging; a central publisher checks and writes sidecars. Update the existing viewer to prefer a valid CSV sidecar while retaining text-only fallback and subject-specific PDF resolution.

**Tech Stack:** Existing browser JavaScript in `app.js`, Python standard library for CSV generation/validation, existing local past-paper PDFs and extracted TXT, and PDF viewer URL fragments.

**Spec:** `docs/superpowers/specs/2026-12-13-past-paper-page-csv-design.md`

## Global Constraints

- Cover all six published subjects: Biology, Business, Chemistry, Islamiyat, Maths, and Physics.
- `question` is the exact full reference from the chapter text, including variant/component identifiers where present.
- `page` is a positive, 1-based physical PDF page index: the first page on which the question appears.
- Leave `page` empty only when the available source does not establish the question’s starting page.
- Keep every reference row in chapter order, including newest-first order.
- CSV generation must not edit the chapter `.txt` files.
- Back up any existing target CSV files before replacement and record source/hash provenance for the page mapping work.
- A page-mapped question must not open a different paper variant.

## Review Focus

- Bundled or regional variants can share printed question labels; source resolution must keep each row attached to its exact paper PDF.
- PDF page index can differ from printed page labels; the CSV must store physical page index only.
- Multipart questions can continue across pages; the mapped page is where the question first appears.
- Some archive entries or scans may lack a usable local PDF/TXT; keep the row with a blank page and record the source limitation.
- CSV loading errors or legacy chapters without sidecars must preserve the existing `.txt` and question-search behavior.

---

## File Structure

- Modify `app.js`: parse and load chapter CSVs, retain text fallback, and add `#page=N` to the resolved PDF URL when a valid page is present.
- Add `build_page_csvs.py`: validate subject mapping review files against chapter references, then write CSV sidecars and an audit manifest.
- Add `verify_page_csvs.py`: independently check sidecar/reference equality, row order, page ranges against available PDFs, source hashes, and unchanged `.txt` files.
- Add `tests/test_page_csvs.py`: standard-library tests for CSV parsing, row-preserving publication, blank-page behavior, and page validation.
- Add review outputs under `papers_<SUBJECT>_text/audit/page_mapping/`: one staged JSON file per subject, then the final audit manifest. Do not place staging evidence inside `CLASSIFIED`.
- Add `papers_<SUBJECT>_text/paperN/CLASSIFIED/chapterN.csv`: one sidecar for each existing chapter text file.

## Interfaces

- Mapping review row: `{"question": "<exact chapter reference>", "page": <positive integer or null>, "source_pdf": "<path or source identifier>", "evidence": "<short page-identifying evidence>", "source_sha256": "<PDF hash when available>", "limitation": "<reason page is null, otherwise empty>"}`.
- Publisher input: one review JSON file per subject and the existing chapter text files.
- Published CSV: UTF-8, header `question,page`, LF line endings, blank page cell for `null`.
- Viewer chapter row: `{ reference: string, page: number | null }`.
- Viewer PDF fragment: `#page=<physicalPage>` when page is a valid positive integer; otherwise retain current `#search=<question>` behavior.

## Task 1: CSV Format and Publication Verifier

**Files:** `build_page_csvs.py`, `verify_page_csvs.py`, `tests/test_page_csvs.py`.

- [ ] Add failing standard-library tests for exact reference sequence preservation, quoted CSV fields, blank pages, duplicate refs, and rejection of a page outside the known PDF page count.
- [ ] Run `python -m unittest tests.test_page_csvs -v` and confirm the new tests fail because the publisher/verifier functions do not exist.
- [ ] Implement shared CSV read/write and validation functions in `build_page_csvs.py`; write sidecars only after all six subject review inputs validate.
- [ ] Add a publication backup step that copies existing CSV targets to a timestamped directory and writes hashes before replacement.
- [ ] Implement `verify_page_csvs.py` to compare CSV references and order with `.txt`, ensure page values are positive and within available PDF page counts, verify source hashes, and confirm chapter `.txt` hashes are unchanged.
- [ ] Run `python -m unittest tests.test_page_csvs -v`; all format and publisher tests must pass.

## Task 2: Website CSV Support

**Files:** `app.js`, `tests/test_page_csvs.py` (or a focused browser-independent fixture if the existing project has no JS test runner).

- [ ] Add a parser fixture covering a quoted reference, a positive page, a blank page, malformed page data, and a legacy `.txt` list.
- [ ] Implement CSV loading for the chapter sidecar discovered beside each `chapterN.txt`; retain the text parser when no sidecar exists.
- [ ] Require the CSV question sequence to match its text chapter before preferring it; if it does not match, use the text chapter and report the sidecar error to the console.
- [ ] Pass the row’s page to the existing question-opening handler; valid page rows use `#page=N`, and blank-page rows retain current `#search=Qn` behavior.
- [ ] Preserve existing Physics source-manifest and Chemistry alias resolution when adding PDF fragments.
- [ ] Verify the UI URL builder with local Maths, bundled Chemistry, and manifest-mapped Physics examples; verify blank-page and no-CSV fallback behavior.

## Task 3: Page Mapping Reviews — Five Subjects in Parallel

**Files:** five disjoint review outputs under `papers_<SUBJECT>_text/audit/page_mapping/` for BIO, BUS, CHEM, ISL, and MATH.

- [ ] Create a reference inventory for each subject from the current `CLASSIFIED/chapter*.txt` files, preserving chapter path, row index, exact reference, and expected paper/variant source.
- [ ] Dispatch five independent page-mapping agents (BIO, BUS, CHEM, ISL, MATH) with no nested delegation; use the user-requested `openminds/gpt-6.1-sol` model. Each agent reads only its subject inventory and source PDF/TXT files and writes only its subject’s review JSON.
- [ ] For each reference, identify the physical PDF page where the question first appears. Keep printed page labels separate from physical PDF page indices. Use extracted page-bounded TXT to locate candidates and inspect the PDF visually when page mapping remains uncertain.
- [ ] Preserve one review row per chapter reference, including repeated references. Use `page:null` plus a concrete limitation when the source does not establish the page; do not guess.
- [ ] Check each subject output for complete inventory coverage, exact question-string agreement, valid page integers or documented nulls, and source-hash consistency.

## Task 4: Page Mapping Review — Physics

**Files:** `papers_PHYS_text/audit/page_mapping/physics.json`.

- [ ] Use the same inventory, evidence, and validation rules as Task 3, including the Edexcel source manifest and date/variant identity.
- [ ] Dispatch the Physics page-mapping agent after one of the first five agents completes, so no more than five workers are active. Use `openminds/gpt-6.1-sol` and prohibit nested delegation.
- [ ] Verify local/source PDF mapping for each reference, including rows resolved by `paper_sources.json`; leave a documented blank when an exact source/page cannot be established.
- [ ] Check exact reference coverage, page bounds, source hashes, and variant identity.

## Task 5: Publish and Verify All Six Subjects

**Files:** six sets of `chapterN.csv`; `papers_*_text/audit/page_mapping/manifest.json`.

- [ ] Run `python -B build_page_csvs.py --validate-only` for all six subjects; require each CSV’s complete reference sequence, including duplicates, to equal its paired text chapter exactly.
- [ ] Run `python -B build_page_csvs.py --publish` after validation; write all CSV sidecars without modifying `.txt` files.
- [ ] Run `python -B verify_page_csvs.py --all-subjects`; require reference/order equality, positive in-range page indices for mapped rows, documented limitations for blank rows, source-hash matches, and unchanged chapter text hashes.
- [ ] Run `python -B audit_classifications.py --subject BUS`, then repeat for CHEM, ISL, MATH, and PHYS; compare results with the pre-change baseline. Biology’s chapter files must be checked by the page CSV verifier because this audit does not support BIO.
- [ ] Check viewer navigation for page-mapped rows, blank-page rows, and chapters without CSV; confirm all six subject source resolvers still select the correct paper.
- [ ] Summarize mapped, blank, and unresolved page counts by subject and source year; report any papers unavailable for mapping.
