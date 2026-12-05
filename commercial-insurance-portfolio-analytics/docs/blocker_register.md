# Blocker and limitation register

| # | Item | Impact | Resolution / workaround | Owner |
|---|---|---|---|---|
| 1 | Public data hosts (FEMA, Census, BLS, NOAA, CAS) returned HTTP 403 from the sandbox network proxy | No external data downloaded; no benchmark comparisons | Project is fully synthetic; `docs/public_data_sources.md` lists candidates with "not accessed"; no findings were fabricated | User: re-run with network access if enrichment is wanted |
| 2 | Power BI Desktop is Windows-only and unavailable | **No `.pbix` produced** | `powerbi/` has CSV star schema, Power Query, DAX measures, page specs and wireframes; build steps in `powerbi/README.md` | User: build the report in Power BI Desktop (about an hour) |
| 3 | Separate repositories per project were requested originally; the user created a single repository (EDA) | One repo, three self-contained project folders | Each folder has its own README, requirements, setup and tests | None |
| 4 | Full generated data (about 130 MB CSV, 190 MB SQLite) is too large to commit sensibly | `data/raw`, `data/processed`, `database/*.sqlite` are git-ignored | Deterministic regeneration (`python python/run_all.py`); committed ~1% FK-consistent sample in `data/sample/` | None |
| 5 | Excel recalculation and slide rendering were checked with LibreOffice, not Microsoft Office | Minor rendering differences possible in Office | Only standard functions (SUMIFS, COUNTIFS, AVERAGEIFS, RANK, IFERROR) are used | User: open once in Excel/PowerPoint |
| 6 | PostgreSQL verification used a local PostgreSQL 16 server, not a managed/cloud instance | Dialect compatibility proven for PG16 only | `database/postgres_setup.py` and `python/compare_engines.py` let anyone repeat it | None |
| 7 | Synthetic generator builds in patterns (e.g., Commercial Auto under-priced, price-sensitive renewals) | Findings demonstrate method, not real-world facts | Stated in every README and in `docs/methodology_and_assumptions.md` | None |
| 8 | Case-incurred only: no IBNR, reinsurance, trend | Loss ratios for recent years are understated | AY2024 flagged immature; indicated rates labelled directional | None |

## B-GH-1 — GitHub push rejected (open)
- **What happened:** `git push -u origin claude/sharp-wright-euekc2` returned HTTP 403: the Claude GitHub App is not installed/authorised for `MariaD137/EDA`.
- **Impact:** the work exists only as a local commit; nothing has been published.
- **Resolution:** an owner of the repo installs the Claude GitHub App (https://github.com/apps/claude/installations/select_target) or reconnects GitHub in claude.ai settings, then re-run `git push -u origin claude/sharp-wright-euekc2`. No token needs to be shared in chat.
