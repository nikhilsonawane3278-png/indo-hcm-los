# Chapter 2 (Single, Intermediate and Two Lane Interurban Roads): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 2 of Indo-HCM 2017 is used; the follower equation is the chapter's own relation printed as Executive
Summary Eq 5 (p. xi) because Eq 2.23 is misprinted. Settings S2-1 to S2-6 are in
`engine/facilities/two_lane/policy.py`; errata E2-01 to E2-14 in `refdata/ch02_errata.py`. Se equations, Tables
2.4, 2.5 and 2.9 were read from the page images.

| Id | Decision | Basis |
|---|---|---|
| D2-1 | Flow default = Table 2.4 PCU interpolated by each type's share of the two-way volume over the Table 2.5 range (Eq 2.24); two-wheelers decrease, others increase; limiting value outside the range (S2-1, S2-2, E2-05, E2-06) | Example 2.12.1 reproduces Table 2.12 exactly |
| D2-2 | With Se, NMT (and MAT on single-lane roads, which Eq 2.6 lacks) are added with Table 2.4 medians (E2-13) | Sec. 2.8 text for NMT |
| D2-3 | **Factor combination (the open question from the reference doc):** adjusted capacity = base capacity x fw x fps x fds. Roughness (Eq 2.17-2.20) and hill (Eq 2.13/2.14) relations replace the base capacity; fps is not applied to Eq 2.17/2.18, which already distinguish paved shoulders (S2-3, E2-03) | Sec. 2.10 calls them factors "applied on the base capacity"; multiplying independent factors is the only form consistent with all three tables equalling 1.0 at base conditions |
| D2-4 | Factors between table points: linear interpolation (option: lower point); outside the table the run stops, no extrapolation (S2-4, E2-04) | Text calls the split effect linear |
| D2-5 | Capacity basis is an input: operating speed, roughness, VOS from roughness, hill geometry, or a measured base capacity | Five relations in Secs. 2.9-2.10 |
| D2-6 | NFPC uses the adjusted capacity (option: base) (S2-5, E2-08) | Prevailing capacity; equal on base sections as in the example |
| D2-7 | LOS: NFPC for two/intermediate lane (Table 2.9), v/c for single lane (Table 2.10); the Table 2.9 v/c range is shown for information; optional AADT gives the daily service-volume LOS and the 10500 PCU/day upgrade flag | Sec. 2.6, 2.11 |
| D2-8 | Band gaps and the shared 0.15 edge: worse LOS by default (S2-6, E2-07) | Same rule as other chapters |

Validation (tests/facilities/two_lane/test_ch02_examples.py):

| Case | Printed | Software |
|---|---|---|
| Ex 2.12.1 PCUs (9 types) | 1.00 1.29 2.80 0.31 1.18 2.52 3.35 5.22 6.3 | all within 0.01 |
| Ex 2.12.2 Q, NF, NFPC, LOS (Method 1) | 785, 580, 0.19, B | 784.5, 580.0, 0.197, B |
| Ex 2.12.2 Se, Q, NF (Method 2) | 1.486, 903, 661 | 1.4866, 903.8, 661.7 |
| Ex 2.12.3 speeds / capacities (5 sections) | 60.5-47.1 / 1593-1278 | 60.49-47.14 / 1594.6-1279.6 (printed 1-2 PCU/h low, E2-12) |
