# Chapter 10 (Travel Time Reliability): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 10 of Indo-HCM 2017 is used. The chapter has no predictive model, so the module takes field
travel-time data (samples per period, or summary statistics). Settings S10-1 to S10-6 are in
`engine/facilities/reliability/policy.py`; errata E10-01 to E10-10 in `refdata/ch10_errata.py`. Tables 10.1-10.7
were checked against the page images (the underlined '<' of Tables 10.3 and 10.5 is read as '≤').

| Id | Decision | Basis |
|---|---|---|
| D10-1 | Six LOS tables offered: 10.1 (private, travel time), 10.2 + 10.3 (private, reliability), 10.4 BRTS, 10.5 buses, 10.6 two-wheelers, 10.7 cars on four-lane divided roads | Sec. 10.10-10.16 |
| D10-2 | PT by table (S10-1): T95/km for Table 10.2 (fits Sec. 10.3 and the Sec. 10.9 ranges: PT ≈ Table 10.1 time + BT); T90 - T10 per km for Tables 10.5-10.7 (their PT/km is below the average time/km, impossible for T95) (E10-01) | Printed values |
| D10-3 | PTI = T95 / free-flow time on the same basis (Eq 10.5); the Example 10.17.2 ratio is an option (S10-2, E10-02) | Eq 10.5 |
| D10-4 | BT = T95 - mean; BTI = BT / mean (Eq 10.4); CV = SD / mean as a ratio (E10-03); BTI x 100 for Tables 10.5/10.6 (E10-04) | Sec. 10.3 |
| D10-5 | Percentiles: linear interpolation at (n - 1)p (reproduces Example 10.17.2 exactly); SD with n - 1 (S10-3, S10-4, E10-09) | Example 10.17.2 |
| D10-6 | LOS = worse of the governing measures: PT and PTI for private vehicles (Sec. 10.11 recommendation and Example 10.17.2); all measures for the other tables (S10-5, E10-10) | Sec. 10.11 |
| D10-7 | Several periods: each gets its own LOS; the result LOS is the worst period, named in the headline | Engineering choice |
| D10-8 | Shared edges/overlaps: worse LOS (S10-6); strict printed signs are kept (Table 10.6 PT gap 1.0-1.5 takes B) | Same rule as other chapters |
| D10-9 | No LOS F (the chapter defines A-E) | Tables 10.1-10.7 |

Validation (tests/facilities/reliability/test_ch10_examples.py):

| Case | Printed | Software |
|---|---|---|
| Ex 10.17.1 | PT = 1 x 2.00 = 2 min/km; BT = 2 x 0.80 = 1.6 min/km | same |
| Ex 10.17.2 percentiles (6 hours) | e.g. 9-10 AM T10 3.84, T90 8.36, T95 8.99 | all 18 within 0.01 |
| Ex 10.17.2 with the example's conventions | PT 2.26/0.93/0.17/1.81/0.80/0.54; PTI 1.87/1.41/1.34/1.71/1.43/1.55; LOS B A A B A A | same (PT within 0.01 of the rounded print) |
| Ex 10.17.2 with the Sec. 10.3 / Eq 10.5 defaults | (not printed) | LOS D C C D C C (PT = T95/km, PTI = T95/FF) |
