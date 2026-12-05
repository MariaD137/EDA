-- GENERATED from sql/templates/01_p2_marts.sql by database/render_sql.py (sqlite dialect). Edit the template, not this file.
-- Project 2 marts (claims). Incurred = paid + case reserve (case-incurred, no IBNR). Valuation 2024-12-31.
DROP VIEW IF EXISTS mart_p2_ay_dev;
DROP VIEW IF EXISTS mart_p2_claim_detail;

-- GRAIN: one row per claim, enriched with policy / customer / broker attributes.
CREATE VIEW mart_p2_claim_detail AS
SELECT f.*, d.product_name, d.product_code, d.state_code, d.region, d.cat_zone, d.industry_name, d.hazard_group, d.size_band, d.risk_tier,
       d.broker_type, d.effective_date, d.expiration_date, d.written_premium AS policy_written_premium,
       (strftime('%Y', f.loss_date) || '-Q' || ((CAST(strftime('%m', f.loss_date) AS INTEGER) + 2) / 3)) AS accident_quarter, strftime('%Y-%m', f.loss_date) AS accident_month,
       CASE WHEN f.claim_status = 'Closed' THEN 0 ELSE 1 END AS is_open,
       CAST(julianday(f.loss_date) - julianday(d.effective_date) AS INTEGER) AS days_into_term,
       CAST(julianday('2024-12-31') - julianday(f.report_date) AS INTEGER) AS age_days_at_valuation,
       CASE WHEN f.paid_loss > 0 THEN f.paid_loss / NULLIF(f.incurred_loss, 0) END AS paid_to_incurred
FROM mart_p2_claim_fact f JOIN mart_p2_policy_dim d ON d.policy_id = f.policy_id;

-- GRAIN: accident year x evaluation date (year-end snapshot). Case-incurred development, NOT ultimate development.
CREATE VIEW mart_p2_ay_dev AS
SELECT CAST(strftime('%Y', c.loss_date) AS INTEGER) AS accident_year, CAST(strftime('%Y', s.snapshot_date) AS INTEGER) AS evaluation_year, COUNT(*) AS claims_reported,
       SUM(s.paid_to_date) AS paid, SUM(s.case_reserve) AS case_reserve, SUM(s.incurred_to_date) AS incurred
FROM claim_reserve_snapshots s JOIN claims c ON c.claim_id = s.claim_id
WHERE CAST(strftime('%m', s.snapshot_date) AS INTEGER) = 12
GROUP BY CAST(strftime('%Y', c.loss_date) AS INTEGER), CAST(strftime('%Y', s.snapshot_date) AS INTEGER);
