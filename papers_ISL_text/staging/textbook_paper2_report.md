# Paper 2 textbook chapter audit

Authority: `audit/textbook_chapters.md` and the user-supplied contents photos. The canonical chapter numbers follow the textbook order exactly: chapters 1–8; no IGCSE ordering was applied.

## Scope and source checks

- Audited all 872 Paper 2 records from `audit/reviewed_records.json`, preserving one record per original reference.
- Covered 54 source papers; the four options and both parts of every Question 1 were checked independently, including records with uncertain provisional ordering.
- Rechecked every record’s source filename, exact source-page evidence, source SHA-256, page marker, reference uniqueness, paper identity, prescribed ID, and source page. All checks passed.
- Existing context, source references, source hashes, prescribed IDs, source pages, and identity/provenance fields are preserved. Chapter values and rationales are corrected; all 432 Q1 evidence snippets were checked against the printed option and normalized to that option’s identifying English wording where the prior snippet spilled across options or was incomplete.
- Chapter assignment changes: 854 of 872 records. No records were split or dropped.
- Unresolved classifications: 0.

## Coverage by canonical textbook chapter

| Chapter | Textbook title | Records |
|---:|---|---:|
| 1 | Major Themes of the Holy Quran | 0 |
| 2 | The History and Importance of the Holy Quran | 35 |
| 3 | The Life and Importance of the Prophet Muhammad | 1 |
| 4 | The First Islamic Community | 0 |
| 5 | Major Teachings in the Hadiths of the Holy Prophet | 452 |
| 6 | The History and Importance of the Hadiths | 71 |
| 7 | The Period of Rule of the Rightly Guided Caliphs and their Importance as Leaders | 137 |
| 8 | The Articles of Faith and the Pillars of Islam | 185 |

## Classification decisions and concrete corrections

- Every Q1 offered Hadith option (i–iv), for both (a) teachings and (b) practical importance, is chapter 5. The printed passage and the prescribed Hadith identity were checked independently; repeated source text surrounding the option did not change the option assignment.
- Questions using prescribed Hadith teachings and their conduct/community effects are chapter 5. Hadith transmission, compilation, preservation, isnad/matn, authenticity, classification, compilers, and collections are chapter 6. General Sunnah/Hadith authority in Islamic law is chapter 6; questions directly comparing Quran and Hadith legal roles receive chapters 2 and 6. Quran legal thinking, ijma, qiyas, and the Quran’s legal authority are chapter 2.
- Caliph selection, caliphate rule, administration, battles, campaigns, martyrdom during rule, and achievements are chapter 7. Chapter 4 covers first-community groups and relationships such as the Mothers of the Faithful, descendants of the Prophet, Twelve Shi’a Imams, and Ten Blessed Companions. Quran compilation/preservation is chapter 2 even when a caliph performed it; a source question that also assesses a separate caliphate event or rule is assigned both chapters 2 and 7.
- Tawhid, shirk, the six articles of faith, prophets, angels, revealed books, decree, resurrection, jihad, shahadah, and the Pillars and worship practices are chapter 8.
- Chapter 1 covers Quran themes and had no Paper 2 records. Chapter 3 covers the Prophet’s life and importance; one Paper 2 question asks about the Prophet as an example for Muslims today.

### Changed assignment totals

| New chapter assignment | Records changed to this assignment |
|---|---:|
| 2 | 9 |
| 2, 6 | 5 |
| 2, 7 | 3 |
| 3, 5 | 1 |
| 5 | 451 |
| 6 | 66 |
| 7 | 134 |
| 8 | 185 |

### Representative source-backed corrections

- `0493/02/M/J/13 Q1(a)(i)`: [1] → [5]; source page 3 reads “sees an evil action, let him change it with his hand, and if he is not able to do so then with his tongue, and if he is not able to do so then with his heart, and that is the weakest of f...” — The source presents a prescribed Hadith option and asks about its teaching or application; prescribed Hadiths 1–20 are chapter 5.
- `0493/21/M/J/18 Q2(a)`: [2] → [2, 6]; source page 5 reads “Outline the relationship between the Hadith and the Qur’an as sources of Islamic law. Give examples to support your answer. [10]” — The assessed legal relationship combines the Quran and its legal reasoning with Hadith/Sunnah as a source of Shariah; these strands belong to chapters 2 and 6.
- `0493/22/M/J/14 Q5(a)(i)`: [6] → [8]; source page 14 reads “The Prophet’s teachings about armed warfare (jihad ).” — The assessed content is an article of faith, a Pillar of Islam, worship practice, or jihad; these topics are chapter 8.
- `0493/21/M/J/14 Q3(a)`: [3] → [7]; source page 8 reads “Write a detailed account of the four false prophets, and how the caliph Abu Bakr defeated them. [10]” — The source assesses a caliph, caliphate event, selection, leadership, or action in the period of rule; material about the Rightly Guided Caliphs as leaders and their rule belongs to chapter 7.
- `0493/22/M/J/16 Q3(a)`: [3] → [2, 7]; source page 8 reads “Write a detailed account of the battle of Yamama, and of the compilation of the Qur’an during the caliphate of Abu Bakr. [10]” — The assessed question explicitly combines Quran history or Islamic law (chapter 2) with a caliphate event or rule (chapter 7); both content strands are retained.
- `0493/21/M/J/20 Q3(a)`: [3] → [2]; source page 8 reads “Write about the compilation of the Qur’an in the caliphates of both Abu Bakr and ‘Uthman. [10]” — The assessed content is Quran preservation, compilation, its importance, or Islamic legal thinking, all assigned to chapter 2.
- `0493/21/M/J/21 Q4(a)`: [5] → [8]; source page 11 reads “Fasting in Ramadan benefits Muslims in many ways. Write about the major benefits of fasting in Ramadan. [10]” — The assessed content is an article of faith, a Pillar of Islam, worship practice, or jihad; these topics are chapter 8.
- `0493/21/O/N/21 Q4(b)`: [2, 4] → [2]; source page 11 reads “In your opinion, why is the Qur’an the most important source of Islamic law? Give reasons to support your answer. [4]” — The assessed content is Quran preservation, compilation, its importance, or Islamic legal thinking, all assigned to chapter 2.
- `0493/21/O/N/25 Q4(a)`: [3] → [2]; source page 11 reads “Write about the compilation and standardisation of the Qur’an, first under Abu Bakr and then under ʿUthman.” — The assessed content is Quran preservation, compilation, its importance, or Islamic legal thinking, all assigned to chapter 2.
- `0493/21/O/N/25 Q3(a)`: [3] → [7]; source page 8 reads “Write an account of ʿUthman’s selection as caliph and how he governed the caliphate.” — The source assesses a caliph, caliphate event, selection, leadership, or action in the period of rule; material about the Rightly Guided Caliphs as leaders and their rule belongs to chapter 7.

## Unresolved items and limitations

- None. Every Paper 2 record matched a chapter based on the assessed source wording.

## Verification commands run

- `python papers_ISL_text/staging/_generate_textbook_paper2.py` regenerated the staging JSON and report, and checked all 872 source hashes, exact page evidence, page markers, identities, uniqueness, and one-to-one coverage.
- An inline Python assertion pass compared the complete staging list with the baseline and checked field preservation, valid chapter values, all 432 Q1 option/page evidence snippets, and their chapter 5 assignments.

The generated JSON contains the complete 872-record Paper 2 list and retains every original record field. It is staged only; source audit data and shared artifacts were not modified.
