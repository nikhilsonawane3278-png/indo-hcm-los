# Chapter 8 calculation engine (Step B)

Entry point: `indo_hcm.engine.facilities.unsignalized.analyze(inputs, policy) -> UnsignalizedResult`.
Pure Python, standard library only. Every manual value is read from `indo_hcm.refdata.ch08_registry`
(Chapter 8 data only). The no-numeric-literal rule (only 0, 1, 2, 100) is enforced on `calculate.py`
by `tests/facilities/unsignalized/test_ch08_inputs_policy.py`; `tests/architecture/test_chapter_isolation.py`
fails if any Chapter 8 engine file imports Chapter 6 code or names a Chapter 6 id.

| Module | Contents |
|---|---|
| unsignalized/policy.py | `Chapter8Policy`: S8-1 to S8-14 with the approved defaults (incl. S8-2 default large-vehicle set) |
| unsignalized/inputs.py | `UnsignalizedInput` (legs, major configuration, classified volumes per movement, LT 3/6 channelization, Sec. 8.3 base conditions, Annexure 8A/8B overrides), field help, `validate()` |
| unsignalized/calculate.py | C1-C12 and `analyze()` |
| unsignalized/outputs.py | `MovementResult`, `UnsignalizedResult` |
| engine/trace.py, validation.py, common/lookup.py | Shared, chapter-neutral (trace now orders "S8-n" ids as well as "Sn") |

Steps: C1 inputs/base conditions; C2 PCU factors (Table 8.3, TW by movement); C3 movement flow; C4 conflicting flow
(Eq 8.1-8.12 with the approved S8-8 three-case rule); C5 PLV; C6 tc,base and fLV (Tables 8.6, 8.7);
C7 tc (Eq 8.13, or site-specific Annexure 8A value); C8 tf = 60 % tc; C9 a, b (Table 8.8); C10 capacity (Eq 8.14);
C11 v/c; C12 LOS (Table 8.9, S8-12).

S8-8 dispatch (approved 2026-12-10):
* two-lane undivided: Eq 8.3, 8.4, 8.7, 8.8, 8.11, 8.12 as printed;
* four-lane divided, LT channelized/flared (default): Eq 8.1, 8.2, 8.5, 8.6, 8.9, 8.10 as printed;
* four-lane divided, LT 6 not channelized: Vc1 = v5 + v6 (p. 8-9), Vc11 by Eq 8.12 (p. 8-11);
  LT 3 not channelized: Vc4 = v2 + v3, Vc8 by Eq 8.11; rank 3 always as printed.
The C4 step records the equation used (e.g. "Eq 8.1 + v6 (Sec. 8.5.3, p. 8-9)"), R8-27a/R8-27c and E8-26.

Fail-safe cases (no value substituted): Vc = 0 (Eq 8.14 is 0/0), PLV = 0 (ln 0), blank Table 8.6/8.7 cell. For a movement
with demand they stop the analysis with a CalculationError; for a movement with zero demand the movement is reported
"not computed" with a warning.

Rounding: none inside the engine.
