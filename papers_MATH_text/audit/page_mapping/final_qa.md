# Maths page mapping final QA

## Not ready

The current review contains **10,703 rows across 18 chapter files**: **10,667 mapped** and **36 null**. The previously reported figures of 9,716 exact excerpts and 987 null limitations do not describe the current file. All 36 current null rows are in Paper 4 and carry a classification-conflict limitation; mapped rows have empty limitations.

### Checks completed

- Review row order and question references agree with all 18 chapter TXT files and the corresponding inventory rows: **10,703/10,703**.
- Inventory provenance agrees with the review for source PDF paths and SHA-256 values: **10,703/10,703**.
- All **250 distinct source PDFs** and **250 page-bounded TXTs** exist. PDF hashes match the recorded hashes, and bounded TXT hashes match the inventory: **250/250 PDFs and 250/250 TXTs**.
- All **10,667 mapped pages** are within the physical page count reported by `pdfinfo` and exist in the corresponding page-bounded TXT. Source filename/variant identities are consistent with the inventory's exact-filename resolution.
- All **4,448 bbox-anchored mapped rows** record the same physical page in the evidence anchor and the `page` field: **4,448/4,448**.
- Null limitations: **36/36** are non-empty and state that the chapter subpart/topic conflicts with the printed paper. Mapped limitations: **10,667/10,667** are empty strings.
- Literal normalized evidence excerpts match their mapped bounded-TXT page for **9,479 mapped rows** (6,202 non-bbox excerpts plus 3,277 bbox-anchored snippets). **1,188 mapped rows** do not produce an exact normalized excerpt match on that page. Of these, **1,171** are bbox-anchored rows whose recorded physical page agrees with `page`, but whose extracted snippet does not match the bounded TXT text; **17** non-bbox excerpts do not match their mapped page.

### Release blocker

The remaining **1,188 excerpt mismatches** prevent independent confirmation that all mapped evidence matches its stated source page. The bbox page anchors support the physical-page assignment for 4,448 rows, but the page text does not independently reproduce every anchor snippet. No row-level page correction is made here because these text mismatches alone do not establish a different physical page. The review is therefore **not ready for publishing Maths page CSVs** until the mismatches are resolved or independently verified against the source PDFs.

No correction was made to `review.json` during this audit.
