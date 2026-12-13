# BUS leaf page mapping corrections

Reviewed all 15 rows listed in `task-3-BUS-leaf-corrections.json` against their source TXT files, using the `--- Page N ---` physical page boundaries.

- **4 rows assigned a page** after locating the referenced subpart's start in the page text.
- **11 rows set to `null`** because the extracted TXT does not establish the exact start of the referenced subpart. Their original evidence and source hashes remain in place, and each has a concrete limitation explaining why no page was assigned.

Examples verified against the literal text on the cited physical pages:

- `0450/02/O/N/03 Q2(b)(ii)` — page 5, “Advise Sharon on how to decide who to ask.”
- `0450/21/M/J/18 Q3(b)(iii)` — page 3, “Build customer relationships:”.
- `0450/23/O/N/17 Q3(b)(ii)` — page 3, “Internet research of competitors’ websites:”.
- `0450/02/O/N/03 Q3(b)(ii)` — page 7, “Use your graph to calculate the break even number of units.”

Verification re-read each assigned page marker and confirmed the evidence string occurs in that page's source text. All 15 question references and source hashes match the task input. No inventory, chapter text, or other subject files were included in the correction.
