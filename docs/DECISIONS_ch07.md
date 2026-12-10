# Chapter 7 (Roundabouts): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 7 of Indo-HCM 2017 is used (Eq 7.1-7.3 are printed in Chapter 7; the chapter notes their form was
adopted from HCM 2010, and all parameters are the chapter's own). Settings S7-1 to S7-3 are in
`engine/facilities/roundabout/policy.py`; errata E7-01 to E7-08 in `refdata/ch07_errata.py`. Table 7.4 was read
from the page image.

| Id | Decision | Basis |
|---|---|---|
| D7-1 | Scope: four arms, 20 < D <= 70 m; diameter outside stops the run; approaches other than two lanes give a warning | Sec. 7.3.5 |
| D7-2 | Entry capacity default = Table 7.6 A and B as printed; options: Eq 7.1-7.3 with Table 7.6 or Table 7.5 Tc/Tf; a field critical gap (Tf = 0.75 Tc) overrides (S7-1, E7-01, E7-02) | Example 7.8.1 Table 7.11 uses the printed model |
| D7-3 | Arm i entry conflicts with circulating section i (as Table 7.2 and the examples) | Examples 7.8.1/7.8.2 |
| D7-4 | Entry v/c = Qe/C per arm; any arm above 1.0 gives LOS F (S7-2, E7-05) | Sec. 7.7 |
| D7-5 | Delay from total entry flow in veh/h (Eq 7.4), one roundabout-level LOS (E7-04) | Eq 7.4 definition |
| D7-6 | Table 7.7 gaps: worse LOS (S7-3); strict printed signs are respected (E7-03) | Same rule as other chapters |

Validation (tests/facilities/roundabout/test_ch07_examples.py):

| Case | Printed | Software |
|---|---|---|
| Ex 7.8.1 Qe (PCU/h) | 1517, 383, 1459, 776 | 1518, 383, 1459, 777 |
| Ex 7.8.1 C (Table 7.11) | 2426, 1868, 2676, 2089 | 2427, 1868, 2678, 2089 |
| Ex 7.8.1 Cr, delay, LOS | 5620, 66.28 s, F | 5622, 66.28 s, F |
| Ex 7.8.2 Qe | 1077, 512, 895, 472 | 1077, 512, 895, 472 |
| Ex 7.8.2 C (Table 7.17, unrounded model) | 2543, 2144, 2733, 2258 | 2542, 2119, 2730, 2260 (C2 printed with Qc 1043, E7-02) |
| Ex 7.8.2 Cr, delay, LOS | 4663, 18.67 s, C | 4788 (E7-08 sum error), 18.67 s, C |
