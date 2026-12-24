# ICT 0417 classification review: 2009–2012

## Scope and source review

Reviewed all 20 available theory question papers from 2009–2012: May/June and October/November 2009 Paper 1 component 01; May/June and October/November 2010–2012 components 11, 12 and 13. Covers were read to confirm qualification, paper, component, session and year. The original source text paths and PDF filenames are preserved in `records.json`.

Question content and page evidence were taken from `papers_ICT_text/source_layout/<stem>.txt`, extracted using `pdftotext -layout` with formfeed physical-page boundaries. References use historical component identity: 0417/1 for 2009 and 0417/11, /12 or /13 for later papers. Every examined top-level question has at least one chapter assignment or an explicit retired outcome.

## Results

- 20 source papers, 378 top-level question numbers reviewed.
- 478 chapter-assignment records (463 distinct question references; mixed questions may have multiple chapter records).
- 65 audit outcomes for wholly retired questions or retired details within mixed questions.
- Current syllabus checks used the official 2026–2028 text at `papers_ICT_research/0417-2026-2028-syllabus.txt`.

## Syllabus decisions

- Floor-turtle command/shape programming and questions solely identifying bus, ring or star topology are retired because they are absent from the current objectives.
- Fax/bulletin-board comparison is audited as retired. Email content remains classified only where the source question makes that content independently assessable.
- The 2009 network-device question is split by leaf: hub, switch and bridge functions (including the bridge's usual two ports) are assigned to chapter 4; the proxy-server/firewall association is audited as retired detail.
- Sensor questions retain current device identification and analogue/digital conversion content where the task tests those objectives. Historical, stand-alone medical, washing-machine, burglar-alarm and greenhouse feedback algorithms are audited where the question requires obsolete control-process learning. Current home-device effects, robotics/manufacture, weather modelling, and banking/retail applications remain classified.
- Health consequences and prevention are assigned to chapter 5; physical electrical, fire, cable and equipment hazards to chapter 8. Electronic conferencing is chapter 4.2. Data verification/proofing is chapter 15; database validation and lifecycle validation design are chapter 7; substantive database structures, sorting, search and reports are chapter 18.

## Verification

Automated final checks confirmed all 20 expected TXT/PDF pairs exist; cover identities match the source metadata; the listed question outcomes cover all 378 top-level question numbers; every one of the 478 records has a valid chapter, canonical reference, original TXT/PDF path, positive physical page and literal whitespace-normalised evidence from that physical layout page; extracted page counts match `pdfinfo`; and there are no duplicate question/chapter assignments. The bridge question `0417/1/M/J/09 Q7(c)(iv)` is present under chapter 4.

No published `CLASSIFIED` directories, shared publisher/site files, other subjects, or later ICT batches were modified. No commit was made.
