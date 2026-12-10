# Chapter 8 reference data: verification log

Manual: Indo-HCM 2017 (CSIR-CRRI), file `410431558-Indo-HCM-2017-pdf.pdf`. Chapter 8 = PDF pages 310-334; printed page 8-n = PDF page 309 + n.
Verified: 2026-12-10, from page images rendered at 110-170 dpi (crops in `docs/evidence/ch08/`), cross-checked against the PDF text layer.

Method for every value:
1. Read from the page image (evidence file below).
2. Typed into `src/indo_hcm/refdata/ch08_unsignalized.py` exactly as printed (text); the numeric value is derived from that text.
3. Typed again, separately, into `tests/refdata/data/ch08_transcription.csv` (124 values); tests compare the two cell by cell and check the page.
4. Literal expected values written a third time in `tests/refdata/test_ch08_data.py` (Tables 8.2, 8.3, 8.8, 8.9, Eq 8.1-8.12, example-used cells of 8.6/8.7).
5. Cross-checks inside the manual (`tests/refdata/test_ch08_consistency.py`): Table 8.5 against Eq 8.1-8.12 term by term; left-turn terms against the text rules; Eq 8.1-8.10 with the printed example volumes reproduce Tables 8.12 and 8.17; Eq 8.14 with the printed critical gaps reproduces all 8 printed capacities (Tables 8.14, 8.19) within 1 PCU/h.
6. Mutation check: changing one value each in Tables 8.3, 8.7, 8.8 and Eq 8.5 makes 12 tests fail.

Chapter 8 has its own data module, errata register (`ch08_errata.py`) and registry (`ch08_registry.py`, version `ch08-1.0.0`). None of them imports a Chapter 6 module (`tests/architecture/test_chapter_isolation.py`).

| ID | Item | Page | Evidence | Values checked | Result |
|---|---|---|---|---|---|
| R8-01 | Table 8.1 Vehicle types | 8-6 | p8-06_table8.1.png | 12 classes, notation, descriptions, footnote # | Match; E8-20 |
| R8-02 | Table 8.2 ranks + Fig 8.8 numbering | 8-7 | p8-07_fig8.8_table8.2.png | 12 movements, ranks, note on 9/12, 3-leg set {1,2,5,6,7,9} | Match |
| R8-03 | Table 8.3 PCU | 8-8 | p8-08_table8.3.png | 14 values (TW 0.48/0.34) | Match; E8-04, E8-20 |
| R8-04 | Table 8.4 input format | 8-8 | p8-08_table8.3.png | fields | Match |
| R8-05..R8-16 | Eq 8.1-8.12 conflicting flow | 8-9 to 8-11 | p8-09, p8-10, p8-11 | 12 equations, every term and coefficient (1.5, 0.5) | Match; E8-26 |
| R8-26 | Table 8.5 | 8-11 | p8-11_eq8.9-8.12_table8.5.png | 12 expressions | Match; equal to Eq 8.1-8.12 |
| R8-27a-e | Left-turn and lane text rules | 8-9 to 8-11 | p8-09, p8-10, p8-11 | wording | Match; E8-23, E8-26 |
| R8-17 | Table 8.6 base critical gap | 8-12 | p8-12_table8.6_eq8.13_table8.7.png | 42 cells incl. 14 blanks, note | Match; E8-22, E8-24 |
| R8-18 | Eq 8.13 legend (large vehicles) | 8-12 | same | wording | Match; E8-06, E8-25 |
| R8-19 | Table 8.7 fLV | 8-12 | same | 42 cells incl. 14 blanks | Match; E8-05, E8-22 |
| R8-20 | tf = 60 % of tc | 8-5 | p8-05_sec8.5_tf.png | 60 | Match; E8-18 |
| R8-21 | 3600 in Eq 8.14 | 8-13 | p8-13_eq8.14_table8.8_table8.9.png | 3600 | Match |
| R8-22 | Table 8.8 a, b | 8-13 | same | 12 cells, sign of -0.11 | Match |
| R8-23 | Table 8.9 LOS | 8-13 | same | 6 bands as printed | Match; E8-17 |
| R8-24 | Annexure 8A / Eq 8A.1 | 8-23 | p8-23_eq8A.1.png | printed inequality | Match |
| R8-25 | Annexure 8B / Eq "8C.1" | 8-24 | p8-24_eq8C.1.png | printed equation and legend | Match; E8-15 |
| R8-28a-h | Sec 8.3 base conditions | 8-4 | p8-04_sec8.3_base.png | 7 conditions + non-base rule | Match; E8-16, E8-21 |
| R8-29a-d | Scope statements | 8-1, 8-4, 8-5, 8-13 | text layer | wording | Match |
| Eq 8.13, 8.14 | Printed forms | 8-12, 8-13 | as above | symbols, signs | Match; E8-14, E8-25 |

Page corrections against the approved checklist (my errors in the checklist, not the manual): Table 8.3 is on p. 8-8 (checklist said 8-7); Table 8.9 is on p. 8-13 (checklist said 8-14).

Id mapping against the checklist: R8-01..R8-04, R8-05..R8-16 (Eq 8.1-8.12 as structured data), R8-17 (Table 8.6), R8-19 (Table 8.7), R8-20 (tf), R8-22 (Table 8.8), R8-23 (Table 8.9) are as proposed. The checklist's R8-18, R8-21, R8-24, R8-25 pointed at equations; equations keep their printed ids ("Eq 8.13", "Eq 8.14", "Eq 8A.1", "Eq 8C.1") as in Chapter 6, and those R ids now hold the items the equations need (R8-18 large-vehicle definition, R8-21 the 3600 constant, R8-24/R8-25 the annexure methods). New: R8-26 (Table 8.5), R8-27 (left-turn/lane rules), R8-28 (base conditions), R8-29 (scope).

New errata found in this recheck: E8-24 (Table 8.6 note cites Annexure 8C for the critical-gap method, which is Annexure 8A), E8-25 (Eq 8.13 legend symbols missing; x = vehicle type vs movement), E8-26 (the channelized left-turn text applies to the four-lane equations; see Step A report).
