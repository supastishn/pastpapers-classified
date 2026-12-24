# Past-paper question page CSVs

## Intent

Help learners jump from a classified question reference to the page where that question begins in its past-paper PDF. Cover all six published subjects: Biology, Business, Chemistry, Islamiyat, Maths, and Physics.

## Goals

- Add one CSV sidecar for every published chapter list, with the exact same question references and their PDF page numbers.
- Let the website open a question at its recorded page.
- Preserve the existing chapter `.txt` lists, classification audits, source references, and newest-first ordering.
- Keep rows usable when a page cannot be established: leave that page cell blank and retain the existing question-search behavior.
- Verify that each CSV reference sequence matches its paired chapter list and that page values point inside the corresponding local PDF when available.

## Non-goals

- Reclassifying questions or changing chapter assignment, question labels, paper variants, or calculator metadata.
- Replacing existing `.txt` chapter lists or changing the audited classification format.
- Claiming complete page coverage for a paper whose source PDF is unavailable or unreadable.

## Approaches considered

1. Replace chapter text lists with CSV. This makes the page data the primary format, but disrupts current audit and publishing tools.
2. Add CSV sidecars beside the existing text lists (selected). This keeps audited classifications intact, allows independent comparison, and supports gradual viewer adoption.
3. Store a separate central page database. This adds indirection and makes it harder to keep each chapter’s references and page map together.

## Format and page semantics

- Each `chapterN.csv` sits beside `chapterN.txt` in the same `CLASSIFIED` directory.
- CSV columns are `question,page`.
- `question` is the exact full reference from the chapter text, including variant/component identifiers where present.
- `page` is a positive, 1-based physical PDF page index: the first page on which the question appears. It is not the printed page number, which can differ from PDF page indexing.
- Leave `page` empty only when the available source does not establish the question’s starting page. Keep every reference row in chapter order, including newest-first order.
- CSV generation must not edit the chapter `.txt` files. Back up any existing target CSV files before replacement and record source/hash provenance for the page mapping work.

## Website behavior

- Discover and parse the chapter CSV sidecar when available; continue supporting a text-only chapter list.
- Display the question reference as before.
- For a row with a valid page, open the resolved PDF with a `#page=N` fragment. For a blank or invalid page, use the existing question-search URL.
- Use the existing subject-specific source resolution for bundled variants and local PDFs. A page map must not cause a question to open a different paper variant.

## Verification

- Confirm every CSV’s question column exactly matches its `.txt` reference sequence, including duplicates and order.
- Confirm every nonblank page is a positive integer within the resolved PDF’s physical page count.
- Spot-check first-page mappings against the source PDF/TXT page boundaries, and report unmappable rows without inventing page numbers.
- Check viewer behavior for both page links and blank-page fallback, across local and archive-resolved sources.
- Confirm the original `.txt` files are byte-for-byte unchanged and existing subject audit results remain unaffected.

## Builder decisions

- Use CSV quoting rules so commas or quotes in references cannot corrupt rows.
- Store page maps as UTF-8 with a header row and LF line endings.
- Choose an efficient mapping workflow from existing PDFs and extracted text, with visual PDF inspection for uncertain boundaries.
- Keep a machine-readable audit report listing mapped, blank, and unresolved rows by source paper.
