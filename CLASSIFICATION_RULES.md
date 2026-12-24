# Past-paper classification rules

Research checked 2026-12-12. Keep board, qualification code, exam year, session, component, variant and question/subquestion identity. Read actual paper covers; filenames alone are insufficient. Never substitute a neighbouring qualification. Existing Biology chapter files are the output-format reference, not a subject taxonomy.

## Chemistry — Cambridge IGCSE 0620

Extended includes Core + Supplement content. Do not discard shared Core questions from an eligible Extended paper.

Through 2015: Paper 1 is shared multiple choice; Paper 2 is Core theory (exclude); Paper 3 is Extended theory; Papers 5/6 are shared practical/alternative to practical. Old Paper 4 was coursework, not Extended theory. From 2016: include Papers 2/4 Extended and shared Papers 5/6; exclude Core-only Papers 1/3. Preserve actual historical component references even when grouping older shared MCQ under paper2 and older Extended theory under paper4, as Biology does.

2023 reorganised content into 12 topics. Removed content includes Brownian motion, carbon cycle, carbohydrates, hydrolysis of carbohydrates/proteins, radioactive isotopes as energy sources, soil acidity, sulfur sources/uses of sulfur dioxide, silver salts in photography, zinc extraction and simple-cell electrical energy production. Added content includes environmental chemistry, cooling curves, hydrogen–oxygen fuel cells, oxidation numbers, plastics and thymolphthalein. Check learning objectives, not just keywords, for mixed questions. Keep retired/uncertain content in an audit outside CLASSIFIED. 2026–2028 has no substantial teaching changes relative to 2023.

Sources:
- https://www.cambridgeinternational.org/images/128340-2015-syllabus.pdf
- https://www.cambridgeinternational.org/images/178538-igcse-sciences-syllabus-outline.pdf
- https://www.cambridgeinternational.org/Images/595428-2023-2025-syllabus.pdf
- https://www.cambridgeinternational.org/Images/630208-2023-2025-syllabus-update.pdf
- https://www.cambridgeinternational.org/Images/697205-2026-2028-syllabus.pdf

## Physics — Pearson Edexcel International GCSE 4PH1

Untiered: include both 1P and 2P, including regional 1PR/2PR. Paper 1 core/non-bold content is compulsory; it is not a Core tier. First assessment June 2019. Historical 4PH0/4420 must remain separately identified and not silently merge into 4PH1; exclude GCSE 1PH0, Double Award-only papers, modular 4WPH1/4WPH2, other sciences, mark schemes and specimens from active question lists. Check covers before trusting archive labels. Identify unavailable/locked papers honestly.

Sources:
- https://qualifications.pearson.com/content/dam/pdf/International%20GCSE/Physics/2017/specification-and-sample-assessments/international-gcse-physics-2017-specification.pdf
- https://qualifications.pearson.com/content/dam/pdf/International%20GCSE/Physics/2017/teaching-and-learning-materials/gstt-int-gcse-physics.pdf

## Mathematics — Cambridge IGCSE 0580

Include Extended Papers 2/4 only; exclude Core Papers 1/3 and other qualifications (0607, 0980, 4024, 9709). From 2025 Paper 2 is non-calculator and Paper 4 calculator, both 2h/100 marks. Earlier Paper 2 was calculator permitted; do not label historical questions as non-calculator exams. Verify current learning objectives for retired historical material (including linear programming and box-and-whisker plots); audit outside published chapter files.

Source: https://www.cambridgeinternational.org/Images/662466-2025-2027-syllabus.pdf

## Business — Cambridge IGCSE Business Studies 0450

Untiered: include Papers 1/2, preserve variants and case-study context. Do not mix O Level 7115, 9–1 0986 or Business 0264 (replacement from 2027) into 0450. No significant content changes for 2026 relative to the syllabus taught from 2020. Research earlier syllabus changes before publishing older content.

Source: https://www.cambridgeinternational.org/Images/697146-2026-syllabus.pdf

## Islamiyat — Cambridge IGCSE 0493

Untiered: include Papers 1/2. Do not mix O Level 2058, Islamic Studies 2068, or Religious Studies. Preserve prescribed Qur'an passage and Hadith identity and distinguish paper-specific themes. 2026–2027 has no significant changes affecting teaching; verify historical prescribed texts and assessment structure.

Source: https://www.cambridgeinternational.org/Images/697174-2026-2027-syllabus.pdf

## Publication and audit

ICT 0417 uses the 21 chapters in the official 2026–2028 syllabus: https://www.cambridgeinternational.org/Images/697139-2026-2028-syllabus.pdf. Available local sources are theory Paper 1 only, including historical component 01 whose filename component is `1`; preserve the cover identity and resolve the exact local PDF through `papers_ICT_text/paper_sources.json`. Do not imply practical-paper coverage. Theory questions may assess practical-skill chapters. Chapter 4.2 explicitly includes passwords, biometrics and other authentication methods, anti-malware, and privacy/confidentiality during data transfer; retain overlapping chapter 8 coverage where appropriate. The reviewed overlay `papers_ICT_research/study_grouping.json` restores those chapter 4 assignments. At the user's request, standalone internet/intranet/extranet questions are grouped under chapter 10 instead of chapter 4, although the official syllabus lists network environments in both contexts. Apply the overlay on every publication; do not silently restore the earlier incomplete chapter 4 list. Omar's latest study taxonomy also includes reviewed robotics, AI and VR/AR overlaps in chapter 1; preserve original chapter assignments, exclude expert-system mechanisms and retired LOGO/turtle drawing, and narrow mixed questions to actual printed subparts where possible. `papers_ICT_research/study_tags.json` holds reviewed multi-tag assignments for chapters 1, 2 and 4; chapter 3 has no tags. Use only the requested categories in `ict_study_tags.py`, based on assessed content rather than distractors or incidental context; leave unmatched chapter 4 topics untagged. Classify by current learning objectives; retain retired or uncertain historical content in audit. See `papers_ICT_research/RESEARCH.md` for scope and provenance.

Scraping follows the user's existing cloudscraper + PapaCambridge method: discover advertised subject/session pages using the scraper session and fetch PDFs through PapaCambridge's `download_file.php?files=...` endpoint. Reuse existing downloads. Edexcel sources retain their actual qualification identities.

User requirement (latest): the main agent coordinates and researches. Subagents perform bounded classification tasks only, with no nested delegation. At most five subagents may be active in total. Assign disjoint batches of up to ten exam years, preserving completed work from earlier batches. Classify from extracted `.txt` contents, not PDFs loaded into agent context. Downloading and extracting PDFs programmatically is allowed. Write separate batch staging outputs and merge centrally. All available eligible questions need an explicit outcome. For historical Mathematics, detect explicit “without a calculator” instructions at question level and retain them as non-calculator practice metadata without changing the original paper's calculator-permitted status.

Use papers_SUBJECT_text/paperN/CLASSIFIED/chapterN.txt, preserving Biology's exact folder casing, filenames and reference syntax. Biology Paper 4 begins with `Chapter N: <title>`; match that header convention for Chemistry theory Paper 4. Other Biology components use one openable question reference per line. Preserve subparts and ranges, with no explanatory annotations in question lines. Keep research, provenance, coverage, exclusions and unresolved questions outside CLASSIFIED. Inspect source question content before topic assignment. Do not claim keyword-only guesses or unsplit papers are reviewed question classifications. Every eligible source question must have a classified or explicit unresolved/retired outcome. Subagents classify only their assigned staging outputs; the main agent researches, acquires, merges and publishes. Do not discard pre-existing user edits.
