# PostgreSQL verification

Run on 2026-12-05 against a local PostgreSQL 16 server loaded by `database/postgres_setup.py`. Each PostgreSQL-rendered query was executed and compared (rel tol 0.002; columns rounded to whole numbers may differ by 1 at a .5 rounding boundary because SQLite sums doubles while PostgreSQL sums exact numerics) with the SQLite result.

**36 of 36 queries match; 0 differ.**

| Query | SQLite rows | PostgreSQL rows | Result |
|---|---:|---:|---|
| P2_Q01_claim_frequency_by_product_year | 30 | 30 | MATCH |
| P2_Q02_severity_mean_median_by_product | 5 | 5 | MATCH |
| P2_Q03_paid_reserve_incurred_by_product | 5 | 5 | MATCH |
| P2_Q04_status_mix_by_accident_year | 6 | 6 | MATCH |
| P2_Q05_open_rate_by_product | 5 | 5 | MATCH |
| P2_Q06_report_lag_distribution | 25 | 25 | MATCH |
| P2_Q07_days_to_close_by_product | 5 | 5 | MATCH |
| P2_Q08_settlement_by_coverage | 12 | 12 | MATCH |
| P2_Q09_large_loss_by_product | 5 | 5 | MATCH |
| P2_Q10_top_20_claims | 20 | 20 | MATCH |
| P2_Q11_top_causes_by_product | 15 | 15 | MATCH |
| P2_Q12_wc_medical_vs_indemnity | 6 | 6 | MATCH |
| P2_Q13_wc_lost_time_vs_medical_only | 2 | 2 | MATCH |
| P2_Q14_gl_bodily_injury_vs_property_damage | 3 | 3 | MATCH |
| P2_Q15_auto_liability_vs_physical_damage | 3 | 3 | MATCH |
| P2_Q16_property_cat_vs_noncat | 2 | 2 | MATCH |
| P2_Q17_cat_event_summary | 10 | 10 | MATCH |
| P2_Q18_monthly_claims_rolling | 72 | 72 | MATCH |
| P2_Q19_seasonality_by_product | 60 | 60 | MATCH |
| P2_Q20_state_frequency_severity | 20 | 20 | MATCH |
| P2_Q21_industry_frequency_severity | 18 | 18 | MATCH |
| P2_Q22_risk_tier_frequency_severity | 4 | 4 | MATCH |
| P2_Q23_reopen_analysis | 5 | 5 | MATCH |
| P2_Q24_incurred_development_triangle | 21 | 21 | MATCH |
| P2_Q25_reserve_movements | 5 | 5 | MATCH |
| P2_Q26_open_inventory_aging | 4 | 4 | MATCH |
| P2_Q27_paid_to_incurred_by_age | 4 | 4 | MATCH |
| P2_Q28_size_band_loss_cost | 4 | 4 | MATCH |
| P2_Q29_loss_timing_in_policy_term | 4 | 4 | MATCH |
| P2_Q30_broker_type_claim_experience | 5 | 5 | MATCH |
| P2_V01_claim_ledger_vs_mart | 1 | 1 | MATCH |
| P2_V02_snapshot_reconciliation | 1 | 1 | MATCH |
| P2_V03_closed_claims_with_reserve | 1 | 1 | MATCH |
| P2_V04_duplicate_claims | 1 | 1 | MATCH |
| P2_V05_loss_before_policy_or_report_before_loss | 1 | 1 | MATCH |
| P2_V06_status_consistency | 1 | 1 | MATCH |