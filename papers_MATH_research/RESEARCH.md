# Cambridge IGCSE Mathematics 0580 research

Official PDFs downloaded and converted to text before classification, 2026-12-13.

Sources:
- https://www.cambridgeinternational.org/Images/662466-2025-2027-syllabus.pdf (version 3; local `0580_2025_2027.txt`)
- https://www.cambridgeinternational.org/Images/414416-2020-2022-syllabus.pdf (local `0580_2020_2022.txt`)

Current official topic numbering: 1 Number; 2 Algebra and graphs; 3 Coordinate geometry; 4 Geometry; 5 Mensuration; 6 Trigonometry; 7 Transformations and vectors; 8 Probability; 9 Statistics. Extended includes the Core content.

2025 changes (official syllabus pp68–70): removed proper subsets, linear programming, triangle congruence criteria (congruence itself remains), data collection as assessed content, box-and-whisker plots. Added recall of certain squares/cubes/roots, surds, powers -1/2 and 1/2 in function graphs, domain and range, exact trigonometric values. Ordinary inequalities, cumulative frequency, quartiles and interquartile range remain; do not confuse these with removed linear optimisation or box plots. Vector arithmetic remains in Extended although removed from Core.

2020 changes (official syllabus p41): matrices, some construction and loci removed. Added differentiation E2.13, congruence C4.5/E4.5 (triangle criteria subsequently removed in 2025), trigonometric graphs/equations E6.3, combined/conditional probability C8.5/E8.6 and number-line inequalities C1.2. Correction verified against current E4.2: constructions of perpendicular bisectors and angle bisectors are not required. Scale drawings remain; equations of perpendicular bisectors and other specified geometrical properties remain. Retire removed construction demands, matrices, shear/stretch represented by matrices, and loci requirements; scrutinise mixed historical parts separately.

From 2025, Extended P2 is non-calculator and P4 calculator, each 2h/100 marks. Before 2025 P2 and P4 permit calculators; a particular older question explicitly saying “without using a calculator” is still valid non-calculator practice. Preserve both paper rules and question instructions in audit metadata. Never relabel the historical exam itself.

Classification evidence must be extracted `.txt` content only. PDF retrieval and programmatic extraction are permitted. Use the actual question and its parent context to establish the chapter; missing diagrams, symbols or numerical details do not prevent classification when the chapter and current syllabus eligibility are clear. Preserve those source limitations separately. Keep an outcome unresolved only when its chapter or current-versus-retired eligibility cannot be established; do not invent a solution or a specific missing method. Source text covers, not filename alone, establish qualification/component/tier.

Archive discovery uses every advertised annual-session page at PapaCambridge, keeps page URLs and hashes, and downloads only exact 0580 question-paper components 2/4, including historical single-digit components. Other qualifications, core components, mark schemes and specimens are excluded. Discovery is an available-archive census, not proof every examination ever produced is publicly available. 2026 November is not advertised at the time checked. Missing covers/poor extraction require alternate acquisition or explicit unresolved outcomes.

Batch review records schema: JSON array; each record has `file` (text basename), `question` (e.g. `1`, `1(a)`, `1(a)(i)`), `topics` (array 1–9; empty if unresolved/retired), `status` (`classified`, `retired`, `unresolved`), `reason` (brief content-specific justification), `non_calculator_instruction` (boolean). Review every question and separable subpart; retain parent context. Every paper also needs a `paper_audit` record with `file`, `status: paper_audit`, `question_count`, `reviewed_questions` (array of top-level numbers), and any limitations. Only classified records enter chapter files. Never infer topics by keyword-only automation.
