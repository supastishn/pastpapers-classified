# Paper 1 textbook chapter audit

## Status: Ready

Authority: `audit/textbook_chapters.md`, using the user's textbook contents sequence 1–8 exactly. This audit applies the independent review findings in `staging/textbook_paper1_independent_review.md` and rechecked analogous Paper 1 items against their source question text and PDF pages. Only `chapters` and `rationale` were corrected in the staging records. All source identity, provenance, question, evidence, page, hash, status, and prescribed identity fields remain unchanged.

## Coverage and final counts

- Output records: **759**; represented Paper 1 source files: **54**.
- Status: **758 classified**, **1 unresolved**.
- Chapter assignments (each record counted once per assigned chapter): **Chapter 1: 367; Chapter 2: 61; Chapter 3: 204; Chapter 4: 127; Chapters 5–8: 0**.
- Records whose chapter assignment changed from the current staging file: **64**. Their rationales were updated to state the applicable textbook chapter boundary.
- Duplicate references: **0**; missing Paper 1 source inventory records: **0**; invalid chapter values: **0**.
- Every staged record matches `audit/reviewed_records.json` outside the intentionally corrected `chapters` and `rationale` fields.

## Source and page verification

- Source TXT files absent: **0**; SHA-256 mismatches: **0**; empty evidence: **0**.
- Evidence matched the recorded source TXT page after whitespace normalization: **759/759**. Page marker disagreements: **0**.
- Source PDFs: **54/54** downloaded to a temporary validation directory and matched the SHA-256 values in `acquisition.json`.
- PDF text/layout inspection covered **307 distinct recorded PDF-page pairs**. Stored evidence matched normalized PDF text directly for **283** pairs. The remaining **24** were extraction/layout-sensitive; the printed reference and assessed wording were checked on the page against the corresponding TXT page.
- For the **64 changed records**, all **46 distinct PDF-page pairs** were inspected. Normalized stored evidence matched directly for **62/64** records. The other two are `0493/11/O/N/13 Q2(a)` and `0493/13/O/N/13 Q2(a)`: PDF layout extraction clips/interleaves the passage excerpt, while the printed question about the experiences of two Qur’anic prophets is visible on each recorded page and agrees with the source TXT.
- The source files themselves were not modified. No identity, reference, question, evidence, `source_page`, source hash, status, or `prescribed_id` value changed.

## Chapter boundary decisions

- **1 — Major Themes of the Holy Quran:** all prescribed Qur’an passage theme and importance questions about Allah in Himself, Allah’s relationship with creation, and Allah’s messengers. This includes the 25 C1 records listed in the independent review and analogous evaluations tied to prescribed passages, including messenger trials and environment responsibilities.
- **2 — The History and Importance of the Holy Quran:** compilation, preservation, oral and written form, access and recitation, revelation transmission format, and Quranic legal authority or methods. All nine I1 records in the independent review were corrected, along with analogous Quran access, recitation, and written/oral form questions.
- **3 — The Life and Importance of the Prophet Muhammad:** first revelation, the Prophet’s early biography and mission, Quraysh opposition and persecution of the Prophet, his migration to Madinah, and events and qualities centered on his life.
- **4 — The First Islamic Community:** companions’ and family members’ lives and relationships, persecution of early Muslims as a community, and migration to Abyssinia and related community questions where the assessed wording is about the community. Both parts of the two reviewed Abyssinia migration questions now consistently map to chapter 4.
- **5–8:** no Paper 1 question directly assesses these chapters under the user's contents sequence. Prescribed Qur’an passage theme questions remain in chapter 1 even when their subject touches belief topics.

## Preserved unresolved source issue

- **0493/11/O/N/22 Q2(a)(ii)** remains assigned to chapter 1 with status `unresolved` and `prescribed_id: null`. The TXT and PDF print “Sura 114 (Ikhlas)”; the source does not establish which printed element was intended. This is the single unresolved prescribed identity and does not change the passage-theme chapter assignment.

## Validation summary

The independent review’s listed C1, I1, I2, I3, and I4 findings have been corrected. The two Abyssinia questions now have consistent chapter 4 assignments. An additional full Paper 1 boundary scan found and corrected analogous passage-theme, Quran history/access, and early-community items. Record coverage, source identity, evidence, page markers, source hashes, chapter values, and the unresolved exception were revalidated after correction.
