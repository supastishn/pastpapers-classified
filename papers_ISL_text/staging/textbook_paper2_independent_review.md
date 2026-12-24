# Independent review: Paper 2 textbook chapter staging

## Verdict: Ready

Reviewed `staging/textbook_paper2.json` and `staging/textbook_paper2_report.md` against the eight-chapter authority in `audit/textbook_chapters.md`, the 54 corresponding local Paper 2 TXT source papers, and the source-page evidence. The assignments follow the supplied textbook contents order (chapters 1–8), rather than the IGCSE question order. No blocking classification, identity, coverage, or evidence defect was found.

## Critical findings

None.

## Important findings

None.

## Minor findings

None requiring a staging or report correction.

## Evidence and checks

- **Coverage and identities:** 872 staged rows cover 54 distinct Paper 2 source TXT files. The staged reference set exactly matches the 872 Paper 2 references in `audit/reviewed_records.json`; no duplicate reference, omitted reference, or extra reference was found. Every row has `paper: 2`, and every source path exists.
- **Source integrity and page evidence:** Independently recomputed SHA-256 for each referenced TXT file and compared it with every row’s `source_sha256`; all matched. Split each cited TXT at its `--- Page n ---` markers and confirmed every row’s evidence occurs on its cited page; all 872 matched. Source pages and evidence are therefore internally consistent with the local page text.
- **Question 1:** Each of the 54 papers has exactly `Q1(a)(i–iv)` and `Q1(b)(i–iv)`, giving all 432 option/part rows with no missing or duplicate option key. Each is assigned chapter 5. The stated prescribed Hadith IDs match the identifying option text on the cited page; in particular, adjacent options are kept distinct (for example, `0493/02/M/J/13 Q1(a)(i–iv)` maps to Hadiths 6, 11, 16, and 1 respectively). The 64 rows carrying `option_identity_uncertain: false` preserve their provisional-reference and layout-source metadata; no uncertainty was converted into a positive unresolved classification.
- **Chapter fit:** The sampled and targeted source-wording review supports the distinctions required by the chapter guide. Hadith transmission, collection, authenticity, categories, and general law authority are chapter 6; prescribed Hadith teachings and their application are chapter 5. Caliph elections, actions, rule, and events are chapter 7. The mixed `0493/22/M/J/16 Q3(a)` retains Quran compilation (2) and the Battle of Yamama/caliphate context (7); `0493/21/M/J/20 Q3(b)` retains both Quran compilation (2) and evaluation of the caliphs’ achievement (7). The split parts of `0493/21/O/N/16 Q3(a)` are separately chapter 7 (Uthman’s election) and chapter 2 (Quran compilation). The Prophet-example question `0493/21/O/N/21 Q2(b)` is preserved as chapters 3 and 5 to reflect its explicit Prophet-example and linked set-Hadith application strands. Faith, pillars, worship, and jihad examples are assigned chapter 8. No paper question reviewed requires chapter 1 or 4; their zero counts are consistent with the question set and the defined chapter scope.
- **Preserved fields and unresolved semantics:** Compared staged rows with the corresponding audited baseline rows. The only changed values are `chapters`, `rationale`, and (for 404 rows) `evidence`; source identity, reference, source page/hash, prescribed ID, and other original fields are unchanged. The staging has no duplicate references and no status other than `classified`. The report’s coverage counts sum to 872 and agree with the staged chapter assignments: ch. 1: 0; 2: 35; 3: 1; 4: 0; 5: 452; 6: 71; 7: 137; 8: 185.

## Scope note

The integrity/evidence checks above are against the local TXT files that contain the extracted printed-page text and page markers. This review did not independently recompute binary PDF hashes; the JSON’s source hashes identify the TXT source files. The cited printed-page wording and page markers agree with the staging evidence.
