# ICT classification and page CSV implementation plan

> **For agentic workers:** Use executing-plans or subagent-driven-development to implement each task. The user has explicitly authorized immediate execution and OpenMinds GPT-6.1 Sol classification workers.

**Goal:** Publish document-reviewed ICT 0417 theory chapter lists and matching physical-page CSVs; provide the requested closable embedded PDF reader.

**Architecture:** Five disjoint classification batches inspect the available 2009–2026 question papers. A central publisher validates staged references, source identity, physical-page evidence and coverage before writing standard `papers_ICT_text/paper1/CLASSIFIED/chapterN.txt` and `question,page` CSVs. ICT gets its own provenance manifest so unfinished six-subject publication is unaffected.

**Tech Stack:** Python standard library, Poppler text extraction, existing browser JavaScript and HTML.

**Spec:** User requests preserved in this plan: standard ICT classification from documents, page CSVs, OpenMinds Sol workers, closable in-page PDF reader.

## Global constraints

- Preserve all existing subject files and user changes.
- Classification workers write only disjoint staging directories, with no nested delegation; at most five active workers.
- Classify actual question text; retain source qualification, component, variant, session and subpart identity.
- Current taxonomy: Cambridge IGCSE ICT 0417 2026–2028 syllabus chapters 1–21; historical retired or unclear material stays in audit.
- Existing sources cover theory Paper 1 only: do not imply practical-paper coverage.
- CSV references must match chapter text exactly and be ordered newest first. Physical pages are 1-based; unknown starts need specific limitations.
- Reader retains page fragments and provides close controls and a direct external PDF link.

## Review focus

- Printed folios differ from PDF positions: validate against physical form-feed boundaries.
- Multiple chapters may assess the same source question; reject duplicate assignments within one chapter.
- Source filename and canonical reference must describe the same paper.
- Missing papers or unresolved subparts must be visible in coverage rather than invented.
- Reader must be closed initially, release its iframe on close, and preserve focus/page links.

### Task 1: Review ICT source documents

- [x] Verify available source coverage and syllabus chapter titles. All 111 covers/components and extracted physical-page counts match local PDFs.
- [ ] Classify five disjoint year batches; include source coverage, exact question/part starts and content-specific rationales.
- [ ] Inspect staged outcomes and resolve ambiguous records before publication.

### Task 2: Publish auditable standard chapter files

Files: `prepare_ict_classifications.py`, `tests/test_ict_classifications.py`, `papers_ICT_text/`, `papers_ICT_research/RESEARCH.md`.

- [x] Test valid physical pages, wrong-source/evidence rejection, newest-first order, coverage gaps, and matching TXT/CSV output.
- [x] Implement `publish_ict(root, batch_paths, write=False)` using shared CSV schema and an ICT-specific manifest accepted by `verify_page_csvs.py`.
- [ ] Validate all inputs before writes; run full unit suite and the published-manifest verifier.
- [x] Add ICT discovery to `app.js` and `index.html`; preserve all other subject behavior.

### Task 3: Complete the embedded reader

Files: `app.js`, `index.html`, `styles.css`, `tests/test_pdf_reader.py`.

- [ ] Test open/close lifecycle, exact resolved page URL, and both paper-open entry points.
- [x] Use a native dialog with a visible close button and external link; unload iframe and restore focus on close.
- [ ] Run JavaScript syntax checks, unit suite, and inspect final markup/style behavior. Report browser limitations honestly if no browser is available.
