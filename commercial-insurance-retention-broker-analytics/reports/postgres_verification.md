# PostgreSQL verification

Run on 2026-12-05 against a local PostgreSQL 16 server loaded by `database/postgres_setup.py`. Each PostgreSQL-rendered query was executed and compared (rel tol 0.002; columns rounded to whole numbers may differ by 1 at a .5 rounding boundary because SQLite sums doubles while PostgreSQL sums exact numerics) with the SQLite result.

**36 of 36 queries match; 0 differ.**

| Query | SQLite rows | PostgreSQL rows | Result |
|---|---:|---:|---|
| P3_Q01_renewal_rates_by_expiry_year | 5 | 5 | MATCH |
| P3_Q02_renewal_by_product_year | 25 | 25 | MATCH |
| P3_Q03_renewal_by_state_rank | 20 | 20 | MATCH |
| P3_Q04_renewal_by_industry | 18 | 18 | MATCH |
| P3_Q05_renewal_by_size_and_tier | 16 | 16 | MATCH |
| P3_Q06_price_change_vs_retention | 5 | 5 | MATCH |
| P3_Q07_price_sensitivity_by_product | 5 | 5 | MATCH |
| P3_Q08_prior_claims_vs_renewal | 4 | 4 | MATCH |
| P3_Q09_prior_claim_and_price_interaction | 4 | 4 | MATCH |
| P3_Q10_nonrenewal_reasons | 8 | 8 | MATCH |
| P3_Q11_retained_premium_vs_count | 5 | 5 | MATCH |
| P3_Q12_cancellations_by_reason | 25 | 25 | MATCH |
| P3_Q13_retention_by_term_number | 5 | 5 | MATCH |
| P3_Q14_customer_value_deciles | 10 | 10 | MATCH |
| P3_Q15_customer_cohort_retention | 20 | 20 | MATCH |
| P3_Q16_broker_production_ranking | 25 | 25 | MATCH |
| P3_Q17_broker_concentration | 1 | 1 | MATCH |
| P3_Q18_broker_loss_ratio_vs_production | 20 | 20 | MATCH |
| P3_Q19_broker_type_scorecard | 5 | 5 | MATCH |
| P3_Q20_quote_to_bind_by_product_year | 30 | 30 | MATCH |
| P3_Q21_decline_and_lost_reasons | 9 | 9 | MATCH |
| P3_Q22_broker_tier_performance | 4 | 4 | MATCH |
| P3_Q23_broker_renewal_rates | 15 | 15 | MATCH |
| P3_Q24_broker_growth_vs_loss_ratio | 15 | 15 | MATCH |
| P3_Q25_broker_commission_vs_quality | 4 | 4 | MATCH |
| P3_Q26_pending_renewal_pipeline_at_risk | 5 | 5 | MATCH |
| P3_Q27_active_customers_by_year | 6 | 6 | MATCH |
| P3_Q28_multi_product_customers | 3 | 3 | MATCH |
| P3_Q29_rate_change_vs_retention_by_year | 5 | 5 | MATCH |
| P3_Q30_broker_profitability_distribution | 1 | 1 | MATCH |
| P3_V01_renewal_outcome_consistency | 1 | 1 | MATCH |
| P3_V02_eligible_denominator | 1 | 1 | MATCH |
| P3_V03_broker_year_conserves_totals | 1 | 1 | MATCH |
| P3_V04_commission_broker_matches_policy_broker | 1 | 1 | MATCH |
| P3_V05_bound_quotes_have_policies | 1 | 1 | MATCH |
| P3_V06_customer_fact_conserves_premium | 1 | 1 | MATCH |