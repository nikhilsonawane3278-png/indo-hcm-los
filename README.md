# Indo-HCM 2017 LOS Calculator

Engineering calculator for Level of Service following Indo-HCM 2017 (CSIR-CRRI) only.

Status: **Chapter 6 (Signalized Intersections): Steps A-F approved; Step G (PDF and Excel reports) built, awaiting the final Chapter 6 review.** No other chapter is started.

## Layout
- `src/indo_hcm/core/sources.py`: `SourceRef` (chapter, section, item, printed page, PDF page).
- `src/indo_hcm/refdata/schema.py`: typed containers (Coefficient, LookupTable, BandTable, PiecewiseLinear, EquationRecord, Rule).
- `src/indo_hcm/refdata/ch06_signalized.py`: every Chapter 6 value, as printed, with its source.
- `src/indo_hcm/refdata/errata.py`: register of manual errors and inconsistencies (E6-01 to E6-17). The data is never corrected silently.
- `src/indo_hcm/refdata/registry.py`: lookup by id (`get("R6-02")`, `get("Eq 6.4")`).
- `src/indo_hcm/engine/`: calculation engine (see `docs/ENGINE_ch06.md`). No Streamlit or SQLite imports.
- `src/indo_hcm/storage/`: SQLite (`db.py` connection, foreign keys, WAL, migrations; `migrations/001_initial.sql`; `repository.py`, the only code that writes SQL).
- `src/indo_hcm/services/`: what the app calls. `signalized_form.py` (form values <-> engine input), `analysis_service.py` (check, calculate, save), `history_service.py` (list, open, delete), `settings_service.py` (S1-S12 panel data, named policies), `examples.py` (worked-example presets = the Step D validated inputs), `trace_service.py` (stored trace grouped by scope, source parts, setting and erratum text, chart data), `catalog.py`.
- `src/indo_hcm/reports/`: `model.py` (format-neutral ReportDocument), `pdf_report.py` (ReportLab), `excel_report.py` (OpenPyXL: Summary, Inputs, Steps, Warnings & Errata, References), `charts.py` (Plotly figures shared with the app; PNG export via kaleido). Built only from the stored analysis by `services/report_service.py`, which also logs each export in `report_exports` and writes a copy to `exports/` next to the database.
- `src/indo_hcm/app/`: Streamlit. `Home.py`, `pages/06_Signalized_Intersections.py`, `components/signalized_form.py`, `components/result_card.py`, `components/step_view.py` (expandable trace), `components/charts.py` (Plotly). Imports services only.
- `tests/facilities/signalized/`: engine tests (equations, lookup/LOS, grouping, policy S1-S12, validation, trace, properties) and `test_manual_examples.py` / `manual_examples.py` (Examples 6.10.1 and 6.10.2, every printed value).
- `tests/storage/`, `tests/services/`: SQLite repository and service tests (temporary database per test).
- `tests/reports/`: PDF/Excel generation, content and Example 6.10.1 reproduction from the workbook.
- `tests/app/`: Streamlit AppTest smoke tests; `tests/architecture/test_layers.py`: app -> services only, no Streamlit/SQLite in engine or refdata.
- `tests/refdata/`: value, transcription, structure, source, errata and cross-consistency tests.
- `docs/VERIFICATION_ch06.md` and `docs/evidence/`: verification log with page-image crops.

## Run the app
```
python -m pip install -e ".[app]"        # Streamlit, Plotly, ReportLab, OpenPyXL, kaleido
streamlit run src/indo_hcm/app/Home.py
```
Then open http://localhost:8501 and choose "Chapter 6: Signalized Intersections". Saved analyses go to
`data/indo_hcm.db` under the folder you start from; set `INDO_HCM_DB=/path/file.db` to use another file.

## Run the tests
```
python -m pip install -e ".[dev]"
python -m pytest
python -m pytest --cov=indo_hcm --cov-branch   # needs pytest-cov
```
Engine, reference data and storage use the standard library only; the app and reports need Streamlit, Plotly, ReportLab, OpenPyXL and kaleido. Chart images in the PDF need kaleido plus a Chrome/Chromium browser (kaleido can fetch one: `python -c "import kaleido; kaleido.get_chrome_sync()"`); without them the PDF says so and keeps the tables. Python 3.11+.
