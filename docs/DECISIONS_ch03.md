# Chapter 3 (Multilane Divided Interurban Highways): decisions and validation

Built 2026-12-10 under the authority Nikhil delegated ("take the decisions as senior traffic engineer").
Only Chapter 3 of Indo-HCM 2017 is used. Settings S3-1 to S3-8 are in
`engine/facilities/multilane/policy.py`; errata E3-01 to E3-15 in `refdata/ch03_errata.py`.

| Id | Decision | Basis |
|---|---|---|
| D3-1 | Flow conversion default = stream equivalency factor Se (Eq 3.7/3.8); Table 3.4 medians as option S3-1 | Method 1 of both operational examples; Se is the chapter's recommended concept (Sec. 3.7) |
| D3-2 | Tractors (no Se coefficient): below 2 % they stay in N; at 2 % or more Se is applied without them and they are added with the Table 3.4 PCU (S3-7, E3-08) | Sec. 3.7 text; no combination rule is printed |
| D3-3 | Roughness: no term at IRI <= 2.7; above it the full IRI (S3-3, E3-02) | Legend note plus Example 3.12.1 (4.7 x 3.6) |
| D3-4 | Eq 3.13-3.15 applied only when shoulders/median differ from base (S3-8, E3-01) | Examples 3.12.2 and 3.12.3 use C unadjusted on base sections; Eq 3.13 would add 74 at base |
| D3-5 | Shoulder/median not given = base condition, with a warning | Planning example gives no cross-section |
| D3-6 | LOS from density (Table 3.8/3.9), v/c LOS shown; without SMS, v/c LOS with a warning (S3-6) | Sec. 3.10 "recommended" measure |
| D3-7 | Band gaps (integer densities, 0.20/0.21): worse LOS by default (S3-5, E3-07) | Same rule as Chapters 6 and 8 |
| D3-8 | Operating speed outside 70-100 km/h: equation extrapolated with a warning (S3-4) | Sec. 3.8 range; Annexure 3B sections down to 63.5 km/h |
| D3-9 | N in Se = hourly directional volume (E3-03) | All four examples |
| D3-10 | Planning: report demand, target service volume, the printed ratio and v/c LOS; no lane count inferred (E3-06) | Ratio rule is not explained |

Validation (tests/facilities/multilane/test_ch03_examples.py): all four examples reproduce every printed
value within the rounding the print uses (proportions rounded to whole percent, E3-14; VOS rounded to 77),
and every printed LOS. Differences traced to the manual: E3-04, E3-05, E3-06, E3-11, E3-14, E3-15.
