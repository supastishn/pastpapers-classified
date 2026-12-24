# Physics page mapping final QA

**Status: Ready** for Physics page CSV publication.

## Coverage

- Reviewed all **1,999 rows** across **16 chapter TXT files**. Each review row matches its chapter row and page-mapping inventory row in order.
- Final page assignments: **1,999 mapped; 0 null**. This includes all **358** rows that were null in the earlier QA pass.
- All **1,999** question identifiers resolve to the matching exam date, component, and variant in the Physics source manifest (`source_resolution: Physics manifest`).
- All **48** referenced local PDFs and corresponding form-feed-delimited source TXTs are present. Every source TXT's non-empty form-feed page count agrees with its PDF page count.
- All **1,999** recorded PDF SHA-256 values match the local PDF files, and every mapped physical page is within its PDF's page bounds.
- Evidence is present for every row. The quoted excerpt matches the assigned source TXT page after whitespace normalization for all **1,999** rows, including the visually checked scan excerpt. No row has a null-page limitation or a non-empty limitation attached to a mapped page.

## Evidence and remaining constraints

- **1,622** rows cite literal excerpts from the form-feed source TXT. **349** rows use PDF layout and bounding-box evidence, and **28** rows use visually verified PDF scan evidence. Those 28 rows refer to the June 2019 4PH1/1P scan; its OCR TXT preserves the relevant physical pages, while the original PDF was used to establish the question starts and pages.
- No unresolved page assignments or source-resolution, hash, page-bound, inventory, or chapter-row discrepancies remain. The scan-based evidence is documented above and does not block publication.

CSV publication was not performed as part of this QA.
