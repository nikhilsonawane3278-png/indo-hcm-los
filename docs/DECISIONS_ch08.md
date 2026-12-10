# Chapter 8: engineering decisions after delegation (2026-12-10)

On 2026-12-10 at 11:01 UTC Nikhil delegated the remaining Chapter 8 decisions ("from now u can take the
decisions as senior traffic engineer"). Each decision below stays within Indo-HCM 2017 Chapter 8; none
introduces a value from another manual or chapter.

| Id | Decision | Basis | Where |
|---|---|---|---|
| D8-1 | Keep the Step B fail-safes: PLV = 0 or Vc = 0 stops a movement with demand (error, no substitute); a movement with no demand is "not computed" with a warning; counts must be whole vehicles; unconfirmed base conditions give a warning; a movement absent from a four-leg count is taken as 0 with a warning; under S8-12 "better", v/c 0.15-0.16 is LOS B (Table 8.9 prints A as "< 0.15"). | Eq 8.13 needs PLV > 0 (log term); Eq 8.14 needs Vc > 0; "never silently invent missing values". | engine/facilities/unsignalized/calculate.py, inputs.py |
| D8-2 | S8-9 default changed from unweighted to **weighted** PLV (Vc coefficients). | Example 8.6.2 (the general four-leg case) weights PLV for movements 7 and 10; Example 8.6.1 does not (E8-27). The weighted form follows the conflicting-flow definition. Unweighted stays selectable. | policy.py, E8-27 |
| D8-3 | The examples' "All Heavy Vehicles" are entered as 2/3-axle HCV with the example's PCU 2.34 as an Annexure 8B site value, in presets and validation tests only. | Table 8.3 has no "all heavy vehicles" class (E8-04); Annexure 8B allows site PCUs. | services/examples_ch08.py |
| D8-4 | No intersection-wide LOS is reported. The result card shows the highest movement v/c and that movement's Table 8.9 LOS, labelled as such. | Sec. 8.5.6 gives LOS per movement only. | services/unsignalized.py |
| D8-5 | Ex 8.6.1 and 8.6.2 presets load with base conditions "not stated" (warning shown), because the examples do not state them. | "Never silently invent missing values." | services/examples_ch08.py |

Errata found while validating: E8-27 (PLV weighting differs between the two examples) and E8-28 (Example
8.6.1 Table 8.11 LCV/HV cells use about 2.36; v2 cells sum to 3292 against printed 3227).
