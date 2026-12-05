# Commercial Insurance Claims Analytics & Risk Intelligence

> **All data in this project is fictional and synthetic** (fixed seed 20260131). No result describes a real insurer, and no public benchmark was used (`docs/public_data_sources.md`).

**Business question:** *Where do claims dollars come from, how fast are claims reported and closed, how much is still unpaid, and which segments or claims need action?*

## Headline findings (valuation 2024-12-31, case-incurred = paid + case reserve; no IBNR)

| Finding | Evidence |
|---|---|
| 35,000 claims, **$581.7M case-incurred**; **954 large losses (>= $100K, 2.7% of claims) carry 39% of incurred dollars** | `P2_Q09`, chart 06 |
| Averages mislead: Workers' Comp **mean severity is 5.9x its median** ($14.2K vs $2.4K); Property 3.5x, GL 3.5x | `P2_Q02`, chart 02 |
| **General Liability is 48% unpaid**, slowest to report (41 days) and close (225 days mean, p90 435) | `P2_Q03`, `P2_Q06`, `P2_Q07` |
| **$155M of case reserve sits on 5,700 open claims; 894 are older than a year** | `P2_Q26`, chart 09 |
| WC: medical is **60% of paid**; **lost-time claims are 31% of claims but 86% of incurred** | `P2_Q12`, `P2_Q13`, chart 10 |
| Auto liability bodily injury averages **$42K per claim with a 10% large-loss rate** vs 0.6% for physical damage | `P2_Q15` |
| Case-incurred develops **+4% to +8% after the first year-end**, then flattens (case-incurred only, not ultimate) | `P2_Q24`, chart 07 |
| Catastrophe claims are **4.2% of incurred** ($24M) across 10 fictional events; property cat severity is 1.7x non-cat | `P2_Q16`, `P2_Q17` |
| Frequency has **no upward trend** (Auto 1.01 to 0.86, WC 0.63 to 0.61 claims per policy-year; GL edges up 0.24 to 0.29); High Hazard frequency is ~2.4x Preferred | `P2_Q01`, `P2_Q22`, frequency GLM |
| Seasonality is mild (index 0.95 to 1.06; peaks in May and August) | chart 08 |

These patterns are built into the generator on purpose; the value of the project is the method: correct denominators, censoring-aware metrics, reconciled marts and honest caveats.

## Contents

| Area | Contents |
|---|---|
| `sql/` | `00_marts.sql`, `01_p2_marts.sql` (views), `02_claims_analysis.sql` (30 named queries: CTEs, window functions incl. median/p90, RANK, CASE buckets, joins), `03_validation_reconciliation.sql` (6 checks); templates render to SQLite and `sql/postgres/` |
| `python/analysis_p2.py` | 13 charts, **outlier detection** (log-IQR and MAD z-score by line), **severity-tail check** (lognormal vs empirical, Hill index), **time-series decomposition** (trend + seasonal index), two **exploratory models** |
| `excel/` | `P2_Claims_Analytics_Risk_Intelligence.xlsx`: 35,000-row claim data, live COUNTIFS/SUMIFS/AVERAGEIFS analysis with input cells (accident-year window, large-loss threshold, product selector), development triangle with link-ratio formulas, KPI dictionary, 50-question bank, DQ report |
| `powerbi/` | implementation package: 5 page specs, 22 DAX measures, CSV star schema, Power Query, wireframes, theme. **No `.pbix`** |
| `presentation/` | 10-slide executive deck |
| `reports/` | data-quality report, SQL result CSVs, `outlier_summary.csv`, `outlier_claims_top200.csv`, `severity_tail_check.csv`, `key_findings.json`, PostgreSQL verification, test results |
| `docs/` | KPI dictionary, data dictionary, question bank, methodology, public-source register, setup |
| `tests/` | 25 automated tests |

Shared synthetic data model (identical to the sister projects): 40,000 customers, 100,000 policy terms, 100,000 premium transactions, **35,000 claims, 70,000 claim transactions, 272,132 reserve snapshots**, 60,000 locations, 2,000 brokers, 75,000 renewals. See `docs/data_dictionary.md`.

## Method highlights
- **Ledger-based incurred:** paid and case reserve come from a transaction ledger (`INITIAL_RESERVE`, `RESERVE_CHANGE`, `PAYMENT`, `REOPEN_RESERVE`); payments draw down reserves; closed claims end at zero. Ledger incurred ties to the quarter-end snapshot to the cent.
- **Censoring respected:** days-to-close uses closed claims only; AY2023-24 are flagged immature (39% of AY2024 claims are open); the loss-timing-in-term view (`P2_Q29`) notes right-censoring by in-force terms.
- **Frequency uses earned policy-years** (explicit exposure), never counts of written policies.
- **Outliers:** within each line, log-incurred beyond Q3 + 1.5 IQR (and a robust MAD z-score > 3.5) are flagged; Auto has 169 IQR outliers carrying 24% of its incurred.
- **Tail behaviour:** a single lognormal is a poor fit (it overstates P99 by 1.6x to 8x because the body is skewed), while claims above $100K behave Pareto-like (Hill index 1.4 to 1.6) - so large losses should be managed and reported separately.
- **Time series:** exposure-adjusted monthly claim rate with a centred 12-month trend and seasonal index.
- **PostgreSQL verified:** all 36 queries were executed on PostgreSQL 16 and matched SQLite (`reports/postgres_verification.md`).

## Exploratory models (clearly non-production)
| Model | Design | Result |
|---|---|---|
| Severity (log incurred) on **closed claims**, ridge and gradient boosting | train AY2019-22, test AY2023 (out of time) | R2 on log severity: baseline product mean 0.03, ridge 0.18, gradient boosting 0.17. Modest lift: severity is mostly noise given the available attributes |
| Frequency, Poisson GLM, exposure-weighted | train terms effective <= 2022, test 2023+ | Poisson deviance 24% below a constant-rate model; High Hazard ~2.4x Preferred |

Caveats: closed-claim selection bias (large claims close later), no tuning, immature recent years. Use for hypothesis generation, not pricing or reserving.

## Dashboard status
- **Excel: built and verified** (formulas recalculated; total incurred ties to the SQL mart - test `test_excel_formulas_match_sql`).
- **Power BI: `.pbix` NOT created** (Power BI Desktop is Windows-only and unavailable in this environment). `powerbi/` has the complete build kit (CSV star schema, M, 22 DAX measures, 5 pages, wireframes). Wireframes are static drawings, not screenshots of a working report.

## Recommendations
1. **Large losses:** claim-level review above $100K; evaluate per-risk reinsurance or limits for Property and Auto liability.
2. **General Liability:** reserve-adequacy review (48% unpaid; slow to report and close); consider claims-made/late-report monitoring.
3. **Auto:** loss-control and fleet-safety programs aimed at liability bodily injury.
4. **Workers' Comp:** medical management and early return-to-work for lost-time claims.
5. **Operations:** age-based triage of the 894 open claims older than a year; track reopen rate (~3%).

## Limitations
Synthetic data; case-incurred only (no IBNR, trend, reinsurance, salvage or subrogation); AY2023-24 immature; seasonality and development patterns reflect the generator, not real portfolios; models are exploratory.

## Run it
`docs/setup.md` (Windows and macOS). `python -m venv .venv && pip install -r requirements.txt && python python/run_all.py`.

*Portfolio project; not affiliated with any insurance company.*
