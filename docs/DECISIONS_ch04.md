# Chapter 4 (Interurban and Urban Expressways): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 4 of Indo-HCM 2017 is used. Settings S4-1 to S4-7 are in
`engine/facilities/expressway/policy.py`; errata E4-01 to E4-14 in `refdata/ch04_errata.py`.

| Id | Decision | Basis |
|---|---|---|
| D4-1 | Flow conversion default = stream equivalency factor Se (Eq 4.8-4.11); Table 4.4 PCU values as option S4-1 | Method 1 of Example 4.9.1 |
| D4-2 | PCU value default = Table 4.4 median; the Sec. 4.5.3.1 v/c rule is an option applied in one pass from the median-based v/c; above v/c 0.9 the median is kept with an erratum note (S4-2, E4-06) | The rule is circular and stops at 0.9 |
| D4-3 | Grade: Table 4.6 capacities for six-lane interurban; other carriageways use the text percentages (30 % up, 3 % down) with a warning (S4-3, E4-03, E4-14) | Table 4.6 was measured on six-lane sections only |
| D4-4 | Carriageways not in Tables 4.7-4.9: capacity = lane capacity x lanes (Sec. 4.5.2.1); LOS by v/c using Table 4.8 (interurban) or Table 4.9 (urban) (S4-6, E4-07) | Sec. 4.7 says use v/c for other widths but gives no table |
| D4-5 | LOS F = above the printed E row (density) or v/c above 1.00 (S4-7, E4-02) | Annexure 4F definition of breakdown |
| D4-6 | LOS from density when space mean speed is given and the carriageway has a density table; v/c LOS always shown (S4-5) | Sec. 4.7 |
| D4-7 | Band gaps (0.70/0.71 etc.): worse LOS by default (S4-4, E4-01) | Same rule as Chapters 3, 6 and 8 |
| D4-8 | Urban expressways use Eq 4.11 on any grade (no urban grade equations) with a warning | Only one urban Se equation is printed |
| D4-9 | Design: lanes = smallest number whose LOS service volume (upper v/c of the target LOS x capacity) carries the design flow; the manual's quick ratio (V/(v/c) / lane capacity, rounded up) is reported alongside | Problems 4.9.2 and 4.9.3 |
| D4-10 | Design AADT is taken in PCU/day, as Problem 4.9.3 | Problem 4.9.3 |

Validation (tests/facilities/expressway/test_ch04_examples.py):

| Case | Printed | Software | Note |
|---|---|---|---|
| Ex 4.9.1 Se | 1.84 | 1.805 | E4-08: printed Eq 4.8 with the printed composition gives 1.805 |
| Ex 4.9.1 Q, density | 3545, 44.3 | 3545.1, 44.31 | |
| Ex 4.9.1 v/c | 0.72 (LOS C) | 0.709 (LOS D, gap -> worse) | E4-09: printed v/c LOS inconsistent with Table 4.7 |
| Ex 4.9.1 LOS (density) | C | C | |
| Ex 4.9.1 Method 2 Q | 3499 | 3498.7 | E4-11: LCV 3.15 is outside Table 4.4 medians, entered as site PCU |
| Problem 4.9.2 | 3 lanes, 6467 | 3 lanes, 6466.7 | |
| Problem 4.9.3 (4 cases) | 3, 3, 3, 4 lanes | 3, 3, 3, 4 lanes | E4-12 typos |
