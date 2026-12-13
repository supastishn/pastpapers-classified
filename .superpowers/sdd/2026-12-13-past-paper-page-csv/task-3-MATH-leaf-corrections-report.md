# Task 3: MATH leaf page corrections

Reviewed all 10,703 rows in `papers_MATH_text/audit/page_mapping/review.json` against their referenced source TXT files, using the physical `--- Page N ---` boundaries.

| Result | Rows |
| --- | ---: |
| Exact leaf start established; page and literal evidence recorded, limitation cleared | 254 |
| Of those, page number changed from the parent-question mapping | 209 |
| Of those, page number remained the same, with leaf evidence corrected | 45 |
| Exact leaf start not established; page set to null, existing evidence retained with a row-specific limitation | 987 |

All 987 null-page rows were rechecked against their matching source TXT and physical `--- Page N ---` boundaries. Their limitations now state the specific source-text obstacle:

| Null-page reason | Rows |
| --- | ---: |
| Requested leaf start label is absent from the extracted question text | 973 |
| `(i)` appears under `(a)`, while the requested `(b)(i)` start is absent | 1 |
| Extraction does not expose a standalone question heading to anchor the requested subpart | 13 |

The 9,716 mapped rows retain their page/evidence assignments; every `limitation` is now a string, with empty strings for mapped rows. All 10,703 records were checked against inventory order, source PDF names and hashes, and source TXT hashes. Question strings, row order, source fields, and unrelated files were preserved.

Examples of established leaf locations:

- `0580/22/F/M/25 Q11(c)` moved from page 8 to page 9; evidence begins `'(c) In May, the company had sales of $6 million.'`
- `0580/22/F/M/25 Q11(d)` moved from page 8 to page 9; evidence begins `'(d) In 2024, the company had total sales of $52 million.'`
- `0580/22/M/J/09 Q3(a)` remains on page 3; evidence begins `'(a) What was the time when he sold the fish?'`

Examples where the source TXT did not establish the requested exact subpart:

- `0580/21/O/N/19 Q23(c)`: the page text has question 23 and its statements, but no `(c)` start label.
- `0580/23/O/N/19 Q18(b)(i)`: the source TXT shows `(i)` under part (a); it does not show a start for the requested `(b)(i)`.

For unresolved rows, the original evidence and source/provenance fields were retained. The question reference, row order, source hash, and all fields outside `page`, `evidence`, and `limitation` were preserved. The review and inventory retain identical row order and matching question/source PDF/source SHA256 values; all source TXT hashes match the inventory. Revalidation confirmed literal evidence (after whitespace normalization) on the recorded physical page for all 9,716 mapped rows, and confirmed mapped limitations are strings.
