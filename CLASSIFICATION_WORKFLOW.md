# Classification workflow

The main agent coordinates, researches qualification and syllabus history, acquires publicly available question papers, and extracts text programmatically. At most five review subagents run concurrently, with no nested delegation. Review agents classify extracted `.txt` files in disjoint batches of up to ten exam years, preserving completed records from earlier batches. Each batch writes separate records and coverage data; the main agent merges reviewed records into chapter lists. Missing or unreadable sources and retired questions remain in the subject audit, not in the published lists.

| Subject folder | Qualification | Included route |
| --- | --- | --- |
| CHEM | Cambridge IGCSE 0620 | Historical Extended route and shared practical papers |
| PHYS | Edexcel International GCSE 4PH1 | Both untiered papers, including regional variants |
| BUS | Cambridge IGCSE Business Studies 0450 | Both untiered papers |
| ISL | Cambridge IGCSE Islamiyat 0493 | Both untiered papers |
| MATH | Cambridge IGCSE Mathematics 0580 | Extended Papers 2 and 4 |
| ICT | Cambridge IGCSE ICT 0417 | Available theory Paper 1 variants; practical Papers 2/3 are not present locally |

See [CLASSIFICATION_RULES.md](CLASSIFICATION_RULES.md) for research sources and historical component rules. Subject research contracts provide more detailed learning-objective checks.

The viewer discovers `papers_SUBJECT_text/paperN/CLASSIFIED/chapterN.txt`, matching Biology's folder casing, chapter filenames, and question/subpart reference syntax. Match Biology's Paper 4 `Chapter N: <title>` first line for the corresponding theory files; other components contain reference lines directly. The viewer omits chapter headers from clickable questions. Provenance and review notes belong outside `CLASSIFIED`. Historical component numbers remain in references even when the component is grouped under its modern equivalent.

Serve this directory over HTTP to use local paper links and chapter discovery. Physics uses `papers_PHYS_text/paper_sources.json` to map references such as `4PH1/1PR/M/J/23` to actual downloaded PDFs. Without a matching local source, the viewer opens the corresponding Edexcel archive page. Mark schemes open the archive page unless a separate supported mapping is supplied.

Run `python audit_classifications.py` after coordinator merges. This checks reference identity, tier eligibility, historical component grouping and within-chapter duplicates. It does not establish content accuracy, completeness of downloads, or review coverage; consult each subject's audit for those. Cross-topic references are counted separately because a mixed question can legitimately assess more than one chapter.

For ICT, `prepare_ict_classifications.py` applies the reviewed `papers_ICT_research/study_grouping.json` overlay before publishing. This restores chapter 4 authentication/biometrics/anti-malware overlap and keeps standalone internet/intranet study questions in chapter 10 as requested. After publication, run `python -B sync_omar_ict_site.py` and `python -B sync_omar_ict_site.py --check` to synchronize Omar's embedded cards, topic descriptions, downloads and counts. See `papers_ICT_research/RESEARCH.md` for exact rebuild and validation commands.

For Maths, the original exam's calculator policy and the question's instruction are separate metadata. A pre-2025 question explicitly requiring work without a calculator can be used for non-calculator practice while its source remains an older calculator-permitted paper.
