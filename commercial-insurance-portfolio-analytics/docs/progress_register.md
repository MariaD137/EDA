# Progress register - Portfolio & Profitability

Last updated 2026-12-05. Status values: DONE (built and verified in this environment), PARTIAL, NOT DONE (with reason).

| Deliverable | Status | Evidence / note |
|---|---|---|
| Shared synthetic data model (19 tables, targets met) | DONE | `tests/test_shared_data_model.py::test_record_counts_match_targets` |
| Raw to cleaned layers, defect log | DONE | `reports/cleaning_log.json`, `reports/data_quality_report.md` |
| SQLite database + analytical marts | DONE | `database/database_setup.py`; foreign_key_check = 0 violations |
| PostgreSQL-compatible SQL | DONE | rendered to `sql/postgres/`; **33 of 33 queries executed on PostgreSQL 16 and matched SQLite** (`reports/postgres_verification.md`) |
| Business SQL (28 named queries) + reconciliations (5) | DONE | `sql/02_*.sql`, `sql/03_*.sql`; results in `reports/sql_results/` |
| Automated data-quality checks | DONE | 97 of 97 checks pass |
| Python analysis, charts, models | DONE | `python/analysis_p1.py`; `images/`; exploratory models labelled non-production where present |
| Excel workbook (formulas, KPI dictionary, question bank, DQ report) | DONE | `P1_Portfolio_Profitability_Analytics.xlsx`; recalculated with LibreOffice and compared with SQL in tests |
| Power BI implementation package (4 pages, DAX, model, wireframes) | DONE | `powerbi/` |
| Power BI `.pbix` file | **NOT DONE** | Power BI Desktop (Windows) is not available here; no fake file was created |
| 10-slide executive presentation | DONE | `presentation/P1_Executive_Presentation.pptx` (rendered and visually checked via LibreOffice for Project 1 deck layout) |
| KPI dictionary, data dictionary, methodology, question bank (50) | DONE | `docs/` |
| Public data source register | DONE (no external data used) | `docs/public_data_sources.md`: hosts were blocked, nothing fabricated |
| Automated tests | DONE | 21 passed, 0 failed (`reports/test_results.txt`) |
| README case study | DONE | `README.md` |
| GitHub publication | see `docs/blocker_register.md` | committed locally (198707c) on branch `claude/sharp-wright-euekc2`; push FAILED with HTTP 403 (Claude GitHub App not authorised for MariaD137/EDA), so it is NOT yet on GitHub |
