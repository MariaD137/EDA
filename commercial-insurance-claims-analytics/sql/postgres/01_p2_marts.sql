-- GENERATED from sql/templates/01_p2_marts.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Project 2 marts (claims). Incurred = paid + case reserve (case-incurred, no IBNR). Valuation 2024-12-31.
DROP VIEW IF EXISTS analytics_p2.ay_dev;
DROP VIEW IF EXISTS analytics_p2.claim_detail;

-- GRAIN: one row per claim, enriched with policy / customer / broker attributes.
CREATE VIEW analytics_p2.claim_detail AS
SELECT f.*, d.product_name, d.product_code, d.state_code, d.region, d.cat_zone, d.industry_name, d.hazard_group, d.size_band, d.risk_tier,
       d.broker_type, d.effective_date, d.expiration_date, d.written_premium AS policy_written_premium,
       (to_char((f.loss_date)::date, 'YYYY') || '-Q' || to_char((f.loss_date)::date, 'Q')) AS accident_quarter, to_char((f.loss_date)::date, 'YYYY-MM') AS accident_month,
       CASE WHEN f.claim_status = 'Closed' THEN 0 ELSE 1 END AS is_open,
       ((f.loss_date)::date - (d.effective_date)::date) AS days_into_term,
       ((DATE '2024-12-31')::date - (f.report_date)::date) AS age_days_at_valuation,
       CASE WHEN f.paid_loss > 0 THEN f.paid_loss / NULLIF(f.incurred_loss, 0) END AS paid_to_incurred
FROM analytics_p2.claim_fact f JOIN analytics_p2.policy_dim d ON d.policy_id = f.policy_id;

-- GRAIN: accident year x evaluation date (year-end snapshot). Case-incurred development, NOT ultimate development.
CREATE VIEW analytics_p2.ay_dev AS
SELECT CAST(EXTRACT(YEAR FROM (c.loss_date)::date) AS INTEGER) AS accident_year, CAST(EXTRACT(YEAR FROM (s.snapshot_date)::date) AS INTEGER) AS evaluation_year, COUNT(*) AS claims_reported,
       SUM(s.paid_to_date) AS paid, SUM(s.case_reserve) AS case_reserve, SUM(s.incurred_to_date) AS incurred
FROM claim_reserve_snapshots s JOIN claims c ON c.claim_id = s.claim_id
WHERE CAST(EXTRACT(MONTH FROM (s.snapshot_date)::date) AS INTEGER) = 12
GROUP BY CAST(EXTRACT(YEAR FROM (c.loss_date)::date) AS INTEGER), CAST(EXTRACT(YEAR FROM (s.snapshot_date)::date) AS INTEGER);
