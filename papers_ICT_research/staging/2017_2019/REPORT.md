# ICT0417 classification batch: 2017–2019

## Scope and method

Reviewed all 21 locally available Paper 1 theory sources: three variants for each May/June and October/November series in 2017, 2018 and 2019, plus February/March variant 12 in each year. Cover metadata was read from each paper. Content, printed part identities, page starts and excerpts were checked against `papers_ICT_text/source_layout/<stem>.txt`, whose form feeds delimit physical PDF pages. Classifications use `papers_ICT_research/0417-2026-2028-syllabus.txt`.

All sources group under `paper1`; canonical references preserve actual components 11, 12 and 13. Numbered-question outcome lists retain every Q1–Qmax identity. The printed mixed parts identified in independent review lines 26–34 now use individual part references and literal evidence from the physical page where each part starts, including Q6(b)(i) and Q6(b)(ii) in 0417/12/M/J/19. Genuinely unlettered mixed tables retain whole-question references with content-specific rationales.

## Coverage and review corrections

`records.json` contains 21 source entries, 329 numbered-question outcomes and **453 chapter-assignment records**, up from 424 (+29). Source counts and numbered-question coverage are unchanged. Every record has the required question, chapter, PDF/TXT source, physical page, literal excerpt, limitation and rationale fields. Source assignment totals and `question_outcomes` have been rebuilt from the corrected records.

There are **30 audit dispositions**, up from 24 (+6): 16 retired outcomes, six retired MICR details (previously unresolved), six unresolved MICR details (previously one), and two other retired details. The later review reclassifies the six unlettered MICR details because section 2.2 of the current syllabus lists OMR, OCR, barcodes, QR and RFID but omits MICR; current-device content stays classified. See `papers_ICT_research/outcome_disposition_review.md` for all current disposition counts and the sole question that remains genuinely unresolved because its prompt was removed.

No practical components exist in this local batch. Every included cover identifies Paper 1 Theory.

## MICR consistency

The current syllabus omits MICR. Only MICR-specific content is excluded; current OMR/OCR, barcode, RFID, chip/PIN and other input/output content remains classified.

- Isolated printed parts 0417/12/F/M/17 Q1(c) and 0417/12/O/N/18 Q2(b) have `retired_detail` outcomes. Their current sibling parts retain individual chapter 2 records.
- Unlettered mixed questions retain current records and mark only the MICR detail as `retired_detail`: 0417/12/F/M/18 Q2, 0417/13/M/J/18 Q3, 0417/11/M/J/19 Q1, 0417/12/M/J/19 Q3, 0417/11/O/N/17 Q3 and 0417/13/O/N/17 Q16. Q16's current OMR content remains a chapter 2 record; no invented MICR or OMR letter parts are used.
- 0417/13/M/J/19 Q3 remains retired because its entire requested comparison concerns MICR-specific cheque recognition.

Other existing retirement decisions remain: historical employment patterns, explicit fax, holographic imaging, quantum cryptography, vision enhancement, mail merge and computerised timetabling. Their canonical identities and source-specific reasons remain in source coverage.

## Validation

Validated the exact record and audit-object schemas, canonical whole/letter/nested-part reference syntax, all 453 physical-page excerpts, complete consecutive numbered-question coverage, source identity and assignment totals. No duplicate `(question, chapter)` records remain. All mapped records have positive physical pages and empty mapping limitations. Printed part starts were read directly, including later-page continuations; no parent-page inference was used for split references.

Only this batch's `records.json` and `REPORT.md` were changed in response to `papers_ICT_research/review_2013_2016_2017_2019.md`. No other batch, published classification, publisher or site file was edited; nothing was published or committed.
