# Chapter 5 (Urban Roads): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 5 of Indo-HCM 2017 is used. Settings S5-1 to S5-5 are in `engine/facilities/urban/policy.py`;
errata E5-01 to E5-13 in `refdata/ch05_errata.py`. Table 5.3 was checked cell by cell against the page image.

| Id | Decision | Basis |
|---|---|---|
| D5-1 | Flow default = median PCU values (Method 1); Se (Eq 5.2/5.3) as option S5-1 | Sec. 5.4.2; Method 1 in all four examples |
| D5-2 | Existing roads use Table 5.3 for the road width; design uses Table 5.2 divided (S5-2) | Sec. 5.4.2 text; Example 5.5.3 |
| D5-3 | A '-' PCU cell takes the Table 5.2 median of the same road group, with a warning; if none exists the run stops and asks for a site PCU (S5-3, E5-06, E5-07) | Never invent a value; Table 5.2 is the same chapter's broader table |
| D5-4 | LOS from v/c (Tables 5.6/5.7) by default; % of FFS and worse-of as options (S5-5, E5-13) | All examples use v/c; how the two columns combine is not stated |
| D5-5 | Volumes: one direction for divided roads, both directions for the two-lane undivided road | Table 5.4 capacities (2400 total vs bracketed per-direction values) |
| D5-6 | DSV (LOS C) = Table 5.4 DSV/C share (0.70) x the capacity in use, so friction and Eq 5.4 capacities scale it; spare flow = DSV - Q (E5-02) | Example 5.5.4 |
| D5-7 | Design: smallest divided road whose Table 5.4 DSV per direction carries the projected flow Q(1+r)^n | Example 5.5.3 |
| D5-8 | Capacity from operating speed (Eq 5.4) is an input choice for divided roads, 40-80 km/h; warning outside the 55-75 km/h of Table 5.5 (E5-04) | Sec. 5.4.5 |
| D5-9 | Side friction: Eq 5.5 product of Tables 5.9/5.10 (parking: long term by length, short term by manoeuvres), 5.11 and 5.12; absent friction = 1 | Sec. 5.4.7, E5-05 |
| D5-10 | Band gaps: worse LOS by default (S5-4, E5-03) | Same rule as other chapters |

Validation (tests/facilities/urban/test_ch05_examples.py):

| Case | Printed | Software | Note |
|---|---|---|---|
| Ex 5.5.1 Se / Q (Method 2) | 0.755 / 3023 | 0.756 / 3027.0 | |
| Ex 5.5.1 A v/c, LOS | 0.72, C | 0.721, C | Se flow, as the example |
| Ex 5.5.1 B capacity, LOS | 2520, F | 2520, F | kerbside >30 buses/h = 0.60 |
| Ex 5.5.1 Method 1 Q | 3153 | 3205.6 | E5-08 arithmetic; v/c 0.763 = LOS D if Method 1 is used |
| Ex 5.5.2 Q, v/c, LOS | 5228, 0.77, D | 4582.1, 0.674, C | E5-10: 12 x 5.90 printed 710; manual error changes the LOS |
| Ex 5.5.3 Q, projected, road | 1971, 2638, six-lane | 1971.0, 2637.6, six-lane | |
| Ex 5.5.4 Q, spare | 1459, 433 | 1453.7, 436.3 | E5-12: MB 2.29 / LCV 2.28 not in Table 5.3 |
