# ICT 0417 classification basis

The active taxonomy is Cambridge IGCSE Information and Communication Technology 0417, 2026–2028, syllabus version 3 (December 2025). The official document states there are no significant changes affecting teaching relative to the syllabus examined in 2023–2025.

Official source: https://www.cambridgeinternational.org/Images/697139-2026-2028-syllabus.pdf

The downloaded syllabus and its extracted text are retained beside this file. `prepare_ict_classifications.py` contains the 21 official chapter titles. Classification uses the assessed learning objective. Health issues belong to chapter 5, physical safety to chapter 8, conferencing to chapter 4, validation to chapter 7, verification/proofing to chapter 15, and database operations to chapter 18.

## Available source scope

There are 111 local question-paper PDF/TXT pairs from 2009–2026 in `papers/` and `papers_txt/`. These are theory Paper 1 variants, including historical component 01 stored as filename component `1`. Practical Papers 2 and 3 are not present and are not covered by this publication. Theory questions can nevertheless assess the practical-skill chapters 11–21.

Coverage by year: 2009: 2; 2010–2014: 6 each; 2015–2019: 7 each; 2020: 5; 2021–2025: 7 each; 2026: 4. These counts describe locally available sources, not every scheduled examination paper.

Clean `pdftotext -layout` extracts are retained under `papers_ICT_text/source_layout/`. Form-feed boundaries define physical PDF pages. Page numbers must match the actual downloaded PDF; printed folios and remote copies can differ. The source manifest resolves historical filename spellings and ties page links to the reviewed local document.

## Classification and publication

Five disjoint review batches cover 2009–2012, 2013–2016, 2017–2019, 2020–2022, and 2023–2026. Workers read complete source questions and record chapter rationales, literal page evidence, source identities, and outcomes. A homogeneous numbered question can remain a whole-question reference; mixed content is split or explicitly assigned to several applicable chapters. Historical objectives absent from the current syllabus and unresolved source material remain in the audit, outside published chapter lists.

The central publisher validates all 111 source identities, reference syntax, chapter assignments, evidence, and physical page positions before generating `papers_ICT_text/paper1/CLASSIFIED/chapterN.txt` and matching `question,page` CSV sidecars. Chapter lists contain openable references in newest-first order. Detailed rationales and coverage are retained under `papers_ICT_text/audit/`. Verify the independent ICT manifest with:

```sh
python verify_page_csvs.py --manifest papers_ICT_text/audit/page_csv_manifest.json
```

Publication is complete only when that manifest and chapter files exist and verification passes. Staging reports identify unfinished batches.

## Chapter 4 correction and study grouping

The earlier publication incorrectly treated biometrics/authentication and anti-malware as chapter-8-only topics. The retained syllabus, printed page 15, explicitly lists passwords, zero login, biometric methods, magnetic stripes, smart cards, physical/electronic tokens, and anti-malware under **4.2 Network issues and communication**. Network privacy and confidentiality also belong here. Chapter 8 has overlapping security objectives; preserve useful cross-classifications rather than deleting those questions there.

`study_grouping.json` records 120 reviewed chapter 4 additions, with source chapter/reference, exact target question/subpart, literal evidence where narrowed, and reasons. The source wording was checked in the local layout extracts; this includes biometric registration questions previously classified under input devices or applications. Mixed questions about physical safety, personal-data legislation, double-entry verification or database processing are narrowed to the actual authentication part, or left in their existing chapter when biometrics is only incidental context. The five original batch files remain the baseline. `ict_study_grouping.py` applies the overlay centrally before publication validation, and `audit/reviewed_records.json` records original assignment provenance for additions and changes.

The official chapter 4.1 also lists internet/intranet/extranet. **The user's study preference** is to keep standalone questions on those environments under chapter 10 (Communication). The overlay relocates 26 existing chapter-4 entries and splits `0417/11/O/N/25 Q8`: cloud computing (a) stays in chapter 4, internet characteristics (b) goes to chapter 10. Router operation, LAN/WAN/WLAN, Wi-Fi/Bluetooth and cloud/conferencing questions stay in chapter 4 even when their context mentions the internet. No source question is discarded. Final chapter counts for chapters 1–4 are **263, 332, 117, 300** (1,012 entries, 984 distinct references).

Rebuild canonical files and then the static website:

```sh
python -B prepare_ict_classifications.py \
  --batch papers_ICT_research/staging/2009_2012/records.json \
  --batch papers_ICT_research/staging/2013_2016/records.json \
  --batch papers_ICT_research/staging/2017_2019/records.json \
  --batch papers_ICT_research/staging/2020_2022/records.json \
  --batch papers_ICT_research/staging/2023_2026/records.json --publish
python -B sync_omar_ict_site.py
python -B sync_omar_ict_site.py --check
python -B verify_page_csvs.py --manifest papers_ICT_text/audit/page_csv_manifest.json
```

The publisher also replaces only the ICT portion of the combined root `page_csv_manifest.json`. Other subjects are preserved. Existing chapter edits still cause publication to stop rather than overwrite them.

## Omar's website tags and PDF links

`papers_ICT_research/study_tags.json` stores explicit question-level tag assignments reviewed against the extracted source questions. `ict_study_tags.py` defines the permitted chapter categories and requires complete coverage for chapters 1, 2 and 4 before rendering; chapter 3 has no tags. Chapter 1 uses Hardware, Software, Types of computer, GUIs, and Emerging technology (Robots / AI / VR / AR). The GUIs group includes comparisons with other user interfaces; analogue/digital conversion and internal memory use Hardware. Chapter 2 distinguishes Non-DDE inputs, DDE inputs, and Output devices. DDE includes readers, OCR/OMR, biometric capture and sensors; ordinary keyboards, pointing devices, cameras, microphones and scanners use Non-DDE inputs. Chapter 4 uses Network devices, Types of network, Conferencing, Wi-Fi and Bluetooth, Anti-malware, Passwords, Biometrics, and Tokens (physical and digital). Questions assessing cloud storage, encryption or firewalls alone remain available without a tag rather than receiving an unrelated category. Questions can have several tags when they assess several objectives; distractors and incidental context do not determine tags.

`sync_omar_ict_site.py` renders clickable tag buttons and a short description before each question heading. The tag dropdown works with chapter, year and search; selecting chapter 3 disables tags, switching chapters clears incompatible tag selections, and Clear filters resets all four controls. `omars_studies/question-filters.js` preserves consecutive numbering and closes inline PDF previews when their question is hidden. Headings retain exact canonical references so completion identity and duplicates continue to work. `audit/study_topics.json` captures descriptions and tag IDs; the Markdown download includes the same tags. The generator preserves the surrounding page shell and the AI script; iframe markup stays inside inactive templates.

`papers_ICT_text/audit/mark_scheme_pages.json` is the generator's authoritative MS physical-page mapping. It retains existing mappings and adds **115 mappings** reviewed against extracted mark-scheme answer labels and text. Whole questions link to their first relevant answer page and may continue on later pages. Two old copies of `0417/11/O/N/24 Q3(b)` incorrectly opened MS page 13; both now use the mapping's correct page 6. QP and MS pages are independent. Website verification metadata reports its actual scope rather than carrying forward the old exhaustive PASS claim.

Validation covers source-question coverage, exact site/canonical reference and page agreement, new MS label evidence, tag membership, robotics overlaps, and deterministic regeneration in `tests/test_omar_ict_site.py`. Browser checks in `tests/check_omar_loading.cjs` cover desktop/mobile loading, every tag's result count, combined tag/year/search filtering, clickable tags, chapter 3's disabled tag filter, reset, consecutive numbering, preview lifecycle, modal behavior, completion and reload. `tests/check_omar_ai.cjs` protects complete-document text mode and LiteLLM request/error handling.

