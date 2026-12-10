# Indo-HCM 2017 LOS Calculator

Engineering calculator for Level of Service following Indo-HCM 2017 (CSIR-CRRI) only.

Status: **Chapter 6 (Signalized Intersections): Step A reference data approved; Steps A-C approved; Step D worked-example validation built, awaiting review.** No UI, storage or reports yet.

## Layout
- `src/indo_hcm/core/sources.py`: `SourceRef` (chapter, section, item, printed page, PDF page).
- `src/indo_hcm/refdata/schema.py`: typed containers (Coefficient, LookupTable, BandTable, PiecewiseLinear, EquationRecord, Rule).
- `src/indo_hcm/refdata/ch06_signalized.py`: every Chapter 6 value, as printed, with its source.
- `src/indo_hcm/refdata/errata.py`: register of manual errors and inconsistencies (E6-01 to E6-17). The data is never corrected silently.
- `src/indo_hcm/refdata/registry.py`: lookup by id (`get("R6-02")`, `get("Eq 6.4")`).
- `src/indo_hcm/engine/`: calculation engine (see `docs/ENGINE_ch06.md`).
- `tests/facilities/signalized/`: engine tests (equations, lookup/LOS, grouping, policy S1-S12, validation, trace, properties) and `test_manual_examples.py` / `manual_examples.py` (Examples 6.10.1 and 6.10.2, every printed value).
- `tests/refdata/`: value, transcription, structure, source, errata and cross-consistency tests.
- `docs/VERIFICATION_ch06.md` and `docs/evidence/`: verification log with page-image crops.

## Run the tests
```
python -m pip install pytest
python -m pytest
python -m pytest --cov=indo_hcm --cov-branch   # needs pytest-cov
```
Standard library only; Python 3.11+.
