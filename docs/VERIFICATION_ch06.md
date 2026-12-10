# Chapter 6 reference data: verification log

Manual: Indo-HCM 2017 (CSIR-CRRI), file `410431558-Indo-HCM-2017-pdf.pdf`. Chapter 6 = PDF pages 220-262; printed page 6-n = PDF page 219 + n.
Verified: 2026-12-10, from page images rendered at 170 dpi (crops in `docs/evidence/`), cross-checked against the PDF text layer.

Method for every value:
1. Read from the page image (evidence file below).
2. Typed into `src/indo_hcm/refdata/ch06_signalized.py` exactly as printed (text), numeric value derived from that text.
3. Typed again, separately, into `tests/refdata/data/ch06_transcription.csv`; tests compare the two cell by cell.
4. Literal expected values written a third time in `tests/refdata/test_ch06_data.py`.
5. Mutation check: deliberately changing a value (Table 6.5 cell, an LCV PCU, tb) makes 8 tests fail.

| ID | Item | Page | Evidence | Values checked | Result |
|---|---|---|---|---|---|
| R6-01 | Table 6.2 Vehicle types | 6-6 | p6-06_table6.2.png | 9 classes, notation, descriptions | Match |
| R6-02 | Table 6.3 PCU and SD | 6-7 | p6-07_table6.3.png | 9 PCU + 9 SD (incl. "Base", "-**") | Match |
| R6-03 | 15 % validity limit | 6-7 | p6-07_table6.3.png | 15 | Match; wording conflict E6-17 |
| R6-04 | T = 0.25 h | 6-9 | text Sec. 6.5.4.2 | 0.25 | Match |
| R6-05 | Eq. 6.2 USF0 | 6-9 | p6-09_eq6.2.png | 630; 1140 - 60w; 500; breakpoints 7.0 / 10.5 and signs | Match |
| R6-06 | Bus blockage | 6-10 | p6-10_eq6.4.png | 3, 3600, tb 18, nB cap 200, 75 m | Match |
| R6-07 | Table 6G.1 | 6-41 | p6-41_table6G.1.png | 19.44, 13.00, 11.73, 29.08, 16.77 | Match |
| R6-08 | Right-turn blockage | 6-10/11, 6-41 | p6-10_eq6.5.png | wr 2.5; w >= 7; 3 m (6G.3) | Match; E6-10 |
| R6-09 | Table 6.5 | 6-11 | p6-11_table6.5.png | all 40 cells, 8 bands, SR 1.15/1.35 | Match; 35 cells also reproduced from Eq. 6G.5/6G.6 |
| R6-10 | Eq. 6G.1-6G.6 | 6-42/43 | p6-42_*.png, p6-43_*.png | printed forms | Match; E6-16 |
| R6-11 | Table 6.6 rules | 6-12 | p6-12_table6.6_eq6.6.png | factor = 1 conditions, requirements | Match; E6-12 |
| R6-12 | Table 6.4 | 6-8 | p6-08_table6.4.png | 3 combinations, 1/2/3 groups | Match |
| R6-13 | Delay constants | 6-13 | p6-13_*.png | 0.9, 0.50, 900, 4, 1800 | Match |
| R6-14 | Table 6.7 | 6-15 | p6-15_table6.7.png | 6 bands as printed | Match; E6-11 |
| R6-15 | Table 6.8 | 6-15 | p6-15_table6.8.png | 6 bands, footnote | Match; E6-11 |
| R6-16 | Annexure 6D | 6-31/32 | p6-31_eq6D.1.png | 0.9, 1.19, 5 s, 25 cycles | Match; E6-15 |
| Eq. 6.1-6.16 | Equation records | 6-6 to 6-14 | p6-09 .. p6-14 | printed form, legend, constants | Match; E6-13, E6-14 |

## Cross-check: Table 6.5 against Annexure 6G
With TR = 2 s (Figure 6G.1 and its text, p. 6-42) and TU = the upper limit of each green-time band, Eq. 6G.5 (SR = 1 for anticipation only) and Eq. 6G.6 reproduce all 35 cells of rows "< 15" to "90 - 120" to the printed 3 decimals. The "> 120" row is printed as 1.000 throughout. Two cells are exact rounding ties that the manual rounds in opposite directions (90-120 flare-low: 1.0025 printed 1.002; 90-120 both-high: 1.0225 printed 1.023). The printed values are used unchanged.

Observation for setting S8: because each row equals the formula at the band's upper limit, Table 6.5 gives the lowest factor within each band.
