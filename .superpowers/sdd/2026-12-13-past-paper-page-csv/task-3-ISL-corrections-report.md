# ISL false null-page corrections

Corrected all 18 null-page rows in `papers_ISL_text/audit/page_mapping/review.json`. Question-part rows that share a printed question heading now map to the physical TXT page containing that heading. Every corrected row has an evidence excerpt from its mapped page and an empty `limitation` string. Source PDF paths, SHA-256 values, row ordering, and all other review rows were retained.

| Source TXT | Question rows | Correct physical page | TXT evidence |
| --- | --- | ---: | --- |
| `0493_s26_qp_11.txt` | 0493/11/M/J/26 Q1(a)(i), Q1(b)(i), Q1(a)(ii), Q1(a)(iii), Q1(b)(ii), Q1(b)(iii) | 2 | Page 2 begins with the instruction to answer Question 1; the standalone printed `1` precedes the Qur’an passage prompt and its parts. |
| `0493_w17_qp_21.txt` | 0493/21/O/N/17 Q1(a)(i), Q1(a)(ii), Q1(a)(iii), Q1(a)(iv), Q1(b)(i), Q1(b)(ii), Q1(b)(iii), Q1(b)(iv) | 2 | Within the `--- Page 2 ---` boundary, the printed Question 1 prompt asks candidates to choose Hadiths and answer parts (a) and (b). The OCR is interleaved, but includes the standalone `1` with that prompt. |
| `0493_s26_qp_22.txt` | 0493/22/M/J/26 Q3(a), Q3(b) | 8 | Page 8 has the standalone `3`, followed by the prompt about the martyrdom of the Rightly Guided Caliphs and both parts. |
| `0493_w25_qp_22.txt` | 0493/22/O/N/25 Q5(a), Q5(b) | 14 | Page 14 has the standalone `5`, followed by the prompt about elements of Hajj and the importance of Qurbani. |

The audit’s cited physical pages for the latter two sources did not match their question headings. Direct boundary checks show the June 2026 Q3 heading on physical TXT page 8, not page 3. In the 2025 source, physical page 5 carries printed Question 2; printed Question 5 is on physical page 14. Here, physical page index means the `--- Page N ---` section.
