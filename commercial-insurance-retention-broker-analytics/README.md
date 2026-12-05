# Commercial Insurance Customer Retention & Broker Performance Analytics

> **All data in this project is fictional and synthetic** (fixed seed 20260131). No result describes a real insurer or broker, and no public benchmark was used (`docs/public_data_sources.md`).

**Business question:** *Which customers renew and why do others leave, how sensitive is retention to price and claims, and which brokers drive profitable production?*

## Headline findings

| Finding | Evidence |
|---|---|
| **81% of decided renewals renew** (2021 82.0%, 2022 82.1%, 2023 79.7%, 2024 81.5%); 15% of customers decline, 4% are non-renewed by the carrier | `P3_Q01`, chart 01 |
| **Commercial Auto (71%) and Property (76%) retain worst**; BOP/WC about 87%, GL 85% (expiry 2022-24) | `P3_Q02`, chart 02 |
| **Price matters:** renewal falls from 91% (0-5% change) to **76% (20%+)**; a prior claim plus a 15%+ increase renews at **73%** vs **89%** with no claim and a small change | `P3_Q06`, `P3_Q09`, charts 03-04 |
| **Premium increase is 32% of all non-renewals**, moving carrier 24%; carrier action is about a fifth | `P3_Q10`, chart 05 |
| Dollar retention (75.9% in 2024) is **lower than count retention** (81.5%): larger accounts leave disproportionately | `P3_Q11` |
| Retention **rises with tenure** (79.6% at first renewal to 86.7% at 5+ terms); cohorts keep 80-84% in year 1 | `P3_Q13`, `P3_Q15`, chart 06 |
| Value is concentrated: the **top customer decile holds 57% of lifetime premium**; claim-heavy high-value accounts are only **51% active** vs 80-85% for low-claim segments | `P3_Q14`, chart 11 |
| Multi-line customers do **not** renew better per term (81% vs 81%), so cross-sell is not supported as a retention lever by this data | `P3_Q28` |
| **Broker premium:** top 10 = 9.9% of GWP, top 100 = 37.8%, top 200 = 53.0% (1,899 brokers with premium) | `P3_Q17`, chart 07 |
| **Platinum brokers have the worst loss ratio (71%)**, Gold the best (59%); the top commission quartile has the highest loss ratio (67% vs 56% in Q2) - tiers and commission do not reward quality | `P3_Q22`, `P3_Q25`, chart 09 |
| After credibility weighting, **45 of the top-200 producers** remain 10+ points above the portfolio loss ratio (23 to 53 depending on the credibility constant); 24% of brokers with >= $250K earned premium lose money after loss and commission | `broker_review_list.csv`, `P3_Q30` |
| **$128M of pending renewal premium; $41M carries a 15%+ increase** (outreach list) | `P3_Q26`, chart 10 |

The generator builds these effects in on purpose (price-sensitive renewal, latent broker quality, mis-aligned tiering). The project's value is the method: correct renewal denominators, credibility-weighted broker metrics, honest persistence testing, and clearly labelled exploratory modelling.

## Contents

| Area | Contents |
|---|---|
| `sql/` | `00_marts.sql`, `01_p3_marts.sql` (broker-year and customer facts, stacked UNION ALL so nothing fans out), `02_retention_broker_analysis.sql` (30 named queries: windows, NTILE, RANK, cohort self-joins, CTEs), `03_validation_reconciliation.sql` (6 checks); render to SQLite and `sql/postgres/` |
| `python/analysis_p3.py` | 12 charts; **customer segmentation** (k-means, k by silhouette); **cohort retention**; **credibility-weighted broker loss ratios** (+ sensitivity to the credibility constant); **broker persistence test**; **exploratory renewal model** |
| `excel/` | `P3_Retention_Broker_Analytics.xlsx`: 75,000 renewal rows and broker-year data, live COUNTIFS/SUMIFS (window and price cutoffs as inputs), scorecards, top-50 brokers, cohort sheet, KPI dictionary, 50-question bank, DQ report |
| `powerbi/` | implementation package: 5 page specs, 24 DAX measures, CSV star schema, Power Query, wireframes, theme. **No `.pbix`** |
| `presentation/` | 10-slide executive deck |
| `reports/` | data-quality report, SQL results, `customer_segments.csv`, `broker_review_list.csv`, `key_findings.json`, PostgreSQL verification, test results |
| `docs/` | KPI dictionary, data dictionary, question bank, methodology, public-source register, setup |
| `tests/` | 24 automated tests |

Shared synthetic data model (identical to the sister projects): 40,000 customers, 100,000 policy terms, 100,000 premium transactions, 35,000 claims, 70,000 claim transactions, 60,000 locations, 2,000 brokers, 75,000 renewals, 161,725 quotes.

## Method highlights
- **Renewal denominator:** *eligible* = decided outcomes (Renewed + Insured Declined + Carrier Non-Renewed). Pending offers are excluded (10,672 offers expiring in 2025); mid-term cancellations are a separate KPI. A test recomputes the rate independently in pandas.
- **Credibility weighting:** broker loss ratio is shrunk toward the portfolio, `Z = EP / (EP + K)` with K = $1M (an **assumption**); the flag count is reported for K = $0.25M / $1M / $4M (53 / 45 / 23).
- **Persistence test:** broker loss ratios in 2019-21 vs 2022-24 correlate modestly (Spearman 0.30, Pearson 0.15 on 149 brokers) - evidence of real but noisy quality differences, so single-year broker rankings should not be over-read.
- **Cohorts:** a customer is active in a year if a policy term is effective in it; retention = active / cohort size.
- **Segmentation:** k-means on standardised log lifetime premium, tenure, claims per term and lines held; k = 4 by silhouette. Descriptive only.
- **PostgreSQL verified:** all 36 queries were executed on PostgreSQL 16 and matched SQLite (`reports/postgres_verification.md`).

## Exploratory renewal model (non-production)
Features known at offer time (price change, expiring premium, prior claims, term number, product, tier, hazard, size band, broker type, region); train on expiries <= 2022, test on 2023-24.

| Model | Out-of-time AUC | Brier |
|---|---:|---:|
| Constant rate | 0.50 | 0.135 |
| Price change only | 0.62 | - |
| Logistic regression | **0.66** | 0.129 |
| Gradient boosting | 0.64 | 0.131 |

Interpretation: price carries most of the signal; other observables add a little. True account quality and broker effects are not observable, so this supports prioritising outreach, **not** pricing or underwriting decisions.

## Dashboard status
- **Excel: built and verified** (recalculated; broker-type loss ratios match SQL to 4 dp - test `test_excel_matches_sql_scorecard`).
- **Power BI: `.pbix` NOT created** (Power BI Desktop is Windows-only and unavailable in this environment). `powerbi/` contains the complete build kit. Wireframes are static drawings, not screenshots of a working report.

## Recommendations
1. **Price actions:** stage 15%+ increases on Auto and Property and cap single-year increases for accounts with a recent claim.
2. **Retention outreach:** work the $41M pending-with-large-increase list, highest premium first.
3. **Broker program:** review the credibility-flagged list; redesign appointment tiers and commission to include loss ratio and retention, not volume alone.
4. **Service model:** proactive service after a claim for high-value accounts (51% active in the claim-heavy segment).
5. **Measurement:** monitor renewal rate by price band monthly and run a holdout test on offers before relying on elasticity estimates.

## Limitations
Synthetic data; associations only (price, claims and account quality are confounded); broker flags depend on an assumed credibility constant and immature AY2024 losses; the renewal model is exploratory; expenses and reinsurance are out of scope.

## Run it
`docs/setup.md` (Windows and macOS). `python -m venv .venv && pip install -r requirements.txt && python python/run_all.py`.

*Portfolio project; not affiliated with any insurance company.*
