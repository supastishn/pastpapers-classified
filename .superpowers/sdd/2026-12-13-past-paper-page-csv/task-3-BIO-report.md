# BIO page mapping report

- Inventory rows: 7,934 across 63 chapters; exact question order and duplicate occurrences preserved.
- Mapped: 7934; null page: 0.
- All excerpts validated as literal substrings of the mapped TXT page: True.
- All source PDF SHA256 values match inventory: True.
- Every output row has exactly the six publisher schema fields.

## Hard cases

None. Every parent question start was found in the extracted page text.
- Schema correction: all 7,934 mapped rows now use an empty string for `limitation` (publisher string requirement); all other JSON bytes and values, row order, and duplicates were preserved.
