# PostgreSQL verification

Run on 2026-12-05 against a local PostgreSQL 16 server loaded by `database/postgres_setup.py`. Each PostgreSQL-rendered query was executed and compared (rel tol 0.002; columns rounded to whole numbers may differ by 1 at a .5 rounding boundary because SQLite sums doubles while PostgreSQL sums exact numerics) with the SQLite result.

**33 of 33 queries match; 0 differ.**

| Query | SQLite rows | PostgreSQL rows | Result |
|---|---:|---:|---|
| P1_Q01_gwp_by_year | 6 | 6 | MATCH |
| P1_Q02_gwp_by_product_year | 30 | 30 | MATCH |
| P1_Q03_new_vs_renewal_premium | 11 | 11 | MATCH |
| P1_Q04_earned_premium_by_product_year | 30 | 30 | MATCH |
| P1_Q05_loss_ratio_by_product_year | 30 | 30 | MATCH |
| P1_Q06_paid_vs_incurred_loss_ratio | 30 | 30 | MATCH |
| P1_Q07_combined_ratio_by_product | 5 | 5 | MATCH |
| P1_Q08_combined_ratio_trend | 6 | 6 | MATCH |
| P1_Q09_state_profitability_rank | 20 | 20 | MATCH |
| P1_Q10_industry_loss_ratio | 18 | 18 | MATCH |
| P1_Q11_pricing_adequacy_by_tier | 4 | 4 | MATCH |
| P1_Q12_indicated_rate_change | 5 | 5 | MATCH |
| P1_Q13_geographic_concentration | 20 | 20 | MATCH |
| P1_Q14_cat_zone_exposure | 3 | 3 | MATCH |
| P1_Q15_broker_channel_mix | 5 | 5 | MATCH |
| P1_Q16_rate_change_vs_premium_change | 25 | 25 | MATCH |
| P1_Q17_inforce_snapshot | 5 | 5 | MATCH |
| P1_Q18_cancellation_rate | 5 | 5 | MATCH |
| P1_Q19_rolling_12m_earned_premium | 72 | 72 | MATCH |
| P1_Q20_three_year_rolling_loss_ratio | 30 | 30 | MATCH |
| P1_Q21_states_worse_than_portfolio | 2 | 2 | MATCH |
| P1_Q22_customer_premium_pareto | 4 | 4 | MATCH |
| P1_Q23_size_band_profitability | 4 | 4 | MATCH |
| P1_Q24_industry_state_hotspots | 15 | 15 | MATCH |
| P1_Q25_premium_per_exposure | 30 | 30 | MATCH |
| P1_Q26_cat_event_losses | 10 | 10 | MATCH |
| P1_Q27_commission_rate_by_product | 5 | 5 | MATCH |
| P1_Q28_growth_vs_profitability_by_state | 20 | 20 | MATCH |
| P1_V01_gwp_policies_vs_transactions | 1 | 1 | MATCH |
| P1_V02_earned_vs_written_per_policy | 1 | 1 | MATCH |
| P1_V03_claims_ledger_vs_snapshots | 1 | 1 | MATCH |
| P1_V04_orphan_policies | 1 | 1 | MATCH |
| P1_V05_ay_view_vs_base_totals | 1 | 1 | MATCH |