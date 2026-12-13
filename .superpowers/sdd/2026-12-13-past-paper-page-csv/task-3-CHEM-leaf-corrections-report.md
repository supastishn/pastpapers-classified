# CHEM leaf page mapping corrections

Corrected the 1,200 specified entries in `papers_CHEM_text/audit/page_mapping/review.json`. Each task row retained its question, source PDF, source hash, row position, and all source/evidence provenance fields. Physical pagination was read from `--- Page N ---` markers or form-feed boundaries. No printed folio values were used.

## Results

- Rows processed: 1200
- Rows with a source-supported subpart page and literal evidence: 1041
- Rows set to null because the exact subpart label could not be established: 159
- Tasks whose TXT used explicit page markers: 926
- Tasks whose TXT used form-feed page boundaries: 274
- Verification: every non-null edited row’s page number exists in its source TXT and its evidence, including the leaf label, occurs literally on that physical page after whitespace normalization. All non-target rows and target row identity/provenance fields were checked unchanged.

## Examples

- `0620/41/M/J/22 Q6(a)(iv)`: page 6 → page 10; evidence `(iv) Explain why the zinc forms a gas in step 2 inside the furnace. . [1]`
- `0620/41/M/J/22 Q6(a)(v)`: page 6 → page 10; evidence `(v) State the name of the physical change occurring when zinc gas is converted into molten zinc. .`
- `0620/42/F/M/22 Q1(e)`: page 1 → page 2; evidence `(e) is the gas with the slowest rate of diffusion at room temperature`
- `0620/43/M/J/21 Q6(b)(ii)`: page 6 → page 11; evidence `(ii) When zinc is extracted, it is formed as a gas. The gaseous zinc is then converted into molten`
- `0620/43/O/N/20 Q4(b)(iii)`: page 4 → page 7; evidence `(iii) Zinc has a melting point of 420 °C and a boiling point of 907 °C. The temperature inside the`
- `0620/43/O/N/20 Q4(b)(iv)`: page 4 → page 7; evidence `(iv) The gaseous zinc is converted to molten zinc. Name this change of state. . [1] © UCLES 2020 0`
- `0620/42/O/N/17 Q1(b)`: page 1 → page 2; evidence `(b) When chlorine gas, Cl 2, is put into a gas jar, it spreads out to fill the gas jar. When bromi`
- `0620/43/O/N/17 Q7(a)`: page 7 → page 11; evidence `(a) Carbon and silicon are elements in Group IV of the Periodic Table. Carbon dioxide from the air`
