# Task 3: MATH leaf page corrections

Reviewed all 1,241 listed rows in `papers_MATH_text/audit/page_mapping/review.json` against their referenced source TXT files, using the physical `--- Page N ---` boundaries.

| Result | Rows |
| --- | ---: |
| Exact leaf start established; page and literal evidence recorded, limitation cleared | 254 |
| Of those, page number changed from the parent-question mapping | 209 |
| Of those, page number remained the same, with leaf evidence corrected | 45 |
| Exact leaf start not established; page set to null, existing evidence retained with a concrete limitation | 987 |

Examples of established leaf locations:

- `0580/22/F/M/25 Q11(c)` moved from page 8 to page 9; evidence begins `'(c) In May, the company had sales of $6 million.'`
- `0580/22/F/M/25 Q11(d)` moved from page 8 to page 9; evidence begins `'(d) In 2024, the company had total sales of $52 million.'`
- `0580/22/M/J/09 Q3(a)` remains on page 3; evidence begins `'(a) What was the time when he sold the fish?'`

Examples where the source TXT did not establish the requested exact subpart:

- `0580/21/O/N/19 Q23(c)`: the page text has question 23 and its statements, but no `(c)` start label.
- `0580/23/O/N/19 Q18(b)(i)`: the source page contains `(i)` labels under part (a) before part (b), so it does not establish the requested nested subpart `(b)(i)`.

For unresolved rows, the original evidence and source/provenance fields were retained. The question reference, row order, source hash, and all fields outside `page`, `evidence`, and `limitation` were preserved. Verification confirmed that each non-null assignment's evidence is a literal excerpt on the recorded physical page and begins at the referenced leaf label.
