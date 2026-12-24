# Chemistry page mapping final QA

**Status: Ready for publishing Chemistry page CSVs.**

## Scope and counts

- Audited all **10,467** review rows across **48** chapter files, preserving row order and repeated question references.
- Confirmed the question reference sequence in each chapter matches its review rows after excluding the chapter title line.
- **10,308** rows have a mapped physical page; **159** have a null page and retain their concrete source limitation.
- Normalized **9,267** mapped rows whose `limitation` was JSON `null` to the required empty string. All **10,308** mapped rows now have `limitation: ""`.
- Independently checked all **500** unique PDF/source-TXT pairs. The PDF SHA-256 values match the inventory, as do the source-TXT SHA-256 values.
- Checked source page bounds against PDF page counts: **457** labelled-page TXTs match exactly; **43** form-feed TXTs have one trailing empty split after the final physical page. No other page-count or page-bound exceptions were found.
- Checked mapped question starts against their cited source variant and physical page. No page assignment or evidence mismatches were found.

## Correction made

Only `review.json` was corrected. Its mapped-row `limitation` nulls were changed to empty strings; question references, page values, source PDF identities, evidence, hashes, and all 159 null-page limitations were retained.

No CSVs were published, and no chapter TXT or other subject files were changed for this audit.
