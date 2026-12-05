-- Project 2 marts (claims). Incurred = paid + case reserve (case-incurred, no IBNR). Valuation 2024-12-31.
DROP VIEW IF EXISTS {{M(ay_dev)}};
DROP VIEW IF EXISTS {{M(claim_detail)}};

-- GRAIN: one row per claim, enriched with policy / customer / broker attributes.
CREATE VIEW {{M(claim_detail)}} AS
SELECT f.*, d.product_name, d.product_code, d.state_code, d.region, d.cat_zone, d.industry_name, d.hazard_group, d.size_band, d.risk_tier,
       d.broker_type, d.effective_date, d.expiration_date, d.written_premium AS policy_written_premium,
       {{YQ(f.loss_date)}} AS accident_quarter, {{YM(f.loss_date)}} AS accident_month,
       CASE WHEN f.claim_status = 'Closed' THEN 0 ELSE 1 END AS is_open,
       {{DAYS(f.loss_date, d.effective_date)}} AS days_into_term,
       {{DAYS({{D(2024-12-31)}}, f.report_date)}} AS age_days_at_valuation,
       CASE WHEN f.paid_loss > 0 THEN f.paid_loss / NULLIF(f.incurred_loss, 0) END AS paid_to_incurred
FROM {{M(claim_fact)}} f JOIN {{M(policy_dim)}} d ON d.policy_id = f.policy_id;

-- GRAIN: accident year x evaluation date (year-end snapshot). Case-incurred development, NOT ultimate development.
CREATE VIEW {{M(ay_dev)}} AS
SELECT {{YEAR(c.loss_date)}} AS accident_year, {{YEAR(s.snapshot_date)}} AS evaluation_year, COUNT(*) AS claims_reported,
       SUM(s.paid_to_date) AS paid, SUM(s.case_reserve) AS case_reserve, SUM(s.incurred_to_date) AS incurred
FROM claim_reserve_snapshots s JOIN claims c ON c.claim_id = s.claim_id
WHERE {{MONTH(s.snapshot_date)}} = 12
GROUP BY {{YEAR(c.loss_date)}}, {{YEAR(s.snapshot_date)}};
