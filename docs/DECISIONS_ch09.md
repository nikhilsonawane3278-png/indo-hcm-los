# Chapter 9 (Pedestrian Facilities): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 9 of Indo-HCM 2017 is used. Settings S9-1 to S9-4 are in `engine/facilities/pedestrian/policy.py`;
errata E9-01 to E9-10 in `refdata/ch09_errata.py`. Tables 9.7 and 9.10-9.14 and 9E.5 were read from the page text and
checked line by line against the printed tables.

| Id | Decision | Basis |
|---|---|---|
| D9-1 | One facility page with four types: footpath (PLOS, design width, Walkability Index), crosswalk, stairway, FOB | Sec. 9.7 |
| D9-2 | Effective width = width minus Table 9.7 shy distances of each edge (middle value by default, S9-1) plus any other obstruction entered | Sec. 9.6.1 |
| D9-3 | Flow tables: F ("Variable" / "-") = above the E upper limit, labelled as the software reading (E9-02) | Tables 9.10, 9.12, 9.13 |
| D9-4 | Overlaps, shared edges and gaps (commercial D/E 41-47, crosswalk 5 s and 10-11 s gaps, FOB space 4.89/4.9): worse LOS (S9-2) | Same rule as other chapters |
| D9-5 | Design width: target LOS (A-C; D/E warn, Sec. 9.7.1); design unit flow given, else the upper limit of the target band (E9-08) | Example Problem 2 |
| D9-6 | Crosswalk: field-data entry only (list of observed delays or their average) (E9-01) | Sec. 9.7.2.2 |
| D9-7 | Stairway/FOB: flow governs by default; with observed speed, space S = Vp/Qp (Eq 9.2) and optional worse-of rule (S9-3, E9-09) | Figures 9.15, 9.16 |
| D9-8 | Walkability Index weights follow the land use, with an override so Example 3 (commercial weights on a residential path) reproduces (E9-06) | Table 9E.5 |
| D9-9 | Growth: count x (1 + r)^n (S9-4, E9-10) | Example Problem 1 |

Observation: with the terminal weights (sum 22.27) the Walkability Index cannot exceed 111.35, so QOS A is unreachable
for terminal footpaths. This follows from the printed tables and is not changed.

Validation (tests/facilities/pedestrian/test_ch09_examples.py):

| Case | Printed | Software |
|---|---|---|
| Ex 9.9.1 | We 1.5 m, Qp 44.44, LOS D; 1030 -> 45.78, LOS D | same |
| Ex 9.9.2 | We 1.0 m, Qp 120, LOS F; We 4 m, width 5 m, widening 3.0 m | same |
| Ex 9.9.3 | WI 98.71, QOS C (commercial weights; expanded sum lists nine terms) | 98.71, C (residential weights would give 85.0, C) |
| Ex 9.9.4 | We 2.4 m, Qp 30.56, LOS C; WI 32.42, QOS E (2.18 x 2 printed as 1.36) | same |
