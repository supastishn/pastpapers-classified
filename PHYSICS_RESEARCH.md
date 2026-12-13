# Physics acquisition and classification

Official research checked 2026-12-12: Pearson International GCSE Physics 4PH1,
2017 specification, Issue 4 September 2024. First examination June 2019.
https://qualifications.pearson.com/content/dam/pdf/International%20GCSE/Physics/2017/specification-and-sample-assessments/international-gcse-physics-2017-specification.pdf

The official specification was downloaded and extracted programmatically to
`/tmp/opencode/physics-spec.txt`; only extracted text is used for review.
Pages 8–9 confirm both papers assess all eight topic areas. Paper 1 tests
non-bold content; Paper 2 includes bold P objectives. These are components of
one untiered qualification. Regional R variants are eligible. A joint cover
4PH1/1P and 4SD0/1P is eligible because it explicitly assesses 4PH1 too.
Double Award-only, GCSE 1PH0, Cambridge and modular papers are excluded.

Current taxonomy:
1. Forces and motion
2. Electricity
3. Waves
4. Energy resources and energy transfers
5. Solids, liquids and gases
6. Magnetism and electromagnetism
7. Radioactivity and particles
8. Astrophysics

Classification uses actual extracted question/subquestion text and current
learning objectives. Mixed questions should be split at subquestion level;
diagram-dependent or uncertain material stays in an unresolved audit.
Historical 4PH0 and 4420 are kept separately, with no automatic assertion
that historical questions belong to the current syllabus.

Reference format is `4PH1/1P/M/J/23 Q2(b)`; January uses `F/M`, November `O/N`.
`papers_PHYS_text/paper_sources.json` maps paper references to objects with
`pdf`, `text`, and `sha256` keys. Paths are workspace-relative. Only verified
cover identities enter this map. Cover chronology is used when printed;
filenames supply a fallback for redacted covers and this remains an audit limit.
