# Chapter 6 calculation engine (Step B)

Entry point: `indo_hcm.engine.facilities.signalized.analyze(inputs, policy) -> SignalizedResult`.
Pure Python, standard library only. Every manual value is read from `indo_hcm.refdata.registry`;
`tests/architecture/test_engine_rules.py` fails if a calculation module contains a numeric literal
other than 0, 1, 2 or 100, or imports a UI, storage or report library.

| Module | Contents |
|---|---|
| engine/trace.py | `Step`, `TraceInput`, `StepTrace` (inputs, formula, substituted values, result, unit, source, settings, errata, notes) |
| engine/policy.py | `Chapter6Policy`: settings S1-S12 with the approved defaults; each step records the option it used |
| engine/validation.py | `Issue` (E/W), `InputError`, `CalculationError` |
| engine/common/flow.py | PCU conversion, Eq. 6.1, Example-1 convention (E6-01) |
| engine/common/lookup.py | Band lookup respecting printed < and > signs; unsigned edges and gaps resolved by S6/S8 |
| signalized/inputs.py | `Phase`, `MovementGroupInput`, `ApproachInput`, `SignalizedInput`, field help text, `validate()`, `prefill_effective_green()` |
| signalized/movement_groups.py | B1 grouping vs Table 6.4; B5 group volume |
| signalized/calculate.py | B2-B4 volumes, B6-B10 saturation flow, B11-B12 capacity and X, B13-B14 critical v/c, B22-B23 LOS, `analyze()` |
| signalized/delay.py | B15-B19 control delay (Eq. 6.9-6.14), B20-B21 aggregation (Eq. 6.15-6.16) |
| signalized/outputs.py | `GroupResult`, `ApproachResult`, `IntersectionResult`, `SignalizedResult` |

Order of evaluation per movement group: B5 -> B6 -> B7 -> B8 -> g (B11 input) -> B9 -> B10 -> B11 -> B12;
then B13-B14 for the intersection; then B15-B19, B22-B23 per group; B20 per approach; B21-B22 for the intersection.
g is recorded before B9 because the Annexure 6G option and S8 effective_g need it.

Rounding: none inside the engine.
