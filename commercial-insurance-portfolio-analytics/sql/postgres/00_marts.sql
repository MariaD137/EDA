-- GENERATED from sql/templates/00_marts.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Analytical marts (views) shared by all three projects. Grain is stated for every view.
-- Valuation date 2024-12-31. Incurred = paid + outstanding case reserve (NOT ultimate, no IBNR, gross of reinsurance).
CREATE SCHEMA IF NOT EXISTS analytics_p1;

DROP VIEW IF EXISTS analytics_p1.renewal_fact;
DROP VIEW IF EXISTS analytics_p1.policy_year_fact;
DROP VIEW IF EXISTS analytics_p1.policy_loss;
DROP VIEW IF EXISTS analytics_p1.claim_fact;
DROP VIEW IF EXISTS analytics_p1.earned_year;
DROP VIEW IF EXISTS analytics_p1.policy_dim;

-- GRAIN: one row per policy term. Conformed dimension used by every fact view.
CREATE VIEW analytics_p1.policy_dim AS
SELECT p.policy_id, p.policy_number, p.term_number, p.customer_id, p.product_id, pr.product_name, pr.product_code,
       p.broker_id, b.broker_name, b.broker_type, b.appointment_tier,
       p.state_code, s.state_name, s.region, s.cat_zone,
       c.industry_id, i.industry_name, i.hazard_group, c.size_band,
       p.risk_tier, p.effective_date, p.expiration_date, CAST(EXTRACT(YEAR FROM (p.effective_date)::date) AS INTEGER) AS effective_year,
       p.policy_status, p.cancellation_date, p.exposure_units, p.written_premium,
       p.rate_change_pct, p.premium_change_pct, p.new_or_renewal
FROM policies p
JOIN products pr ON pr.product_id = p.product_id
JOIN brokers b ON b.broker_id = p.broker_id
JOIN states s ON s.state_code = p.state_code
JOIN customers c ON c.customer_id = p.customer_id
JOIN industries i ON i.industry_id = c.industry_id;

-- GRAIN: policy x calendar year. Earned premium (pro-rata, cent exact) and earned policy-years.
CREATE VIEW analytics_p1.earned_year AS
SELECT e.policy_id, CAST(EXTRACT(YEAR FROM (e.earned_month)::date) AS INTEGER) AS calendar_year,
       SUM(e.earned_premium) AS earned_premium,
       SUM(e.earned_premium) / NULLIF(p.written_premium, 0) * (((p.expiration_date)::date - (p.effective_date)::date) / 365.0) AS earned_policy_years
FROM earned_premium_monthly e
JOIN policies p ON p.policy_id = e.policy_id
GROUP BY e.policy_id, CAST(EXTRACT(YEAR FROM (e.earned_month)::date) AS INTEGER), p.written_premium, p.expiration_date, p.effective_date;

-- GRAIN: one row per claim. Paid / case reserve / incurred derived from claims_transactions (ledger).
CREATE VIEW analytics_p1.claim_fact AS
SELECT c.claim_id, c.claim_number, c.policy_id, c.loss_date, CAST(EXTRACT(YEAR FROM (c.loss_date)::date) AS INTEGER) AS accident_year,
       c.report_date, c.claim_status, c.closed_date, c.reopen_date, c.reopen_count, c.cause_of_loss, c.coverage_part, c.cat_event_code,
       CASE WHEN c.cat_event_code IS NULL THEN 0 ELSE 1 END AS is_cat,
       t.paid_loss, t.case_reserve, t.paid_loss + t.case_reserve AS incurred_loss,
       t.medical_paid, t.indemnity_paid, t.bodily_injury_paid, t.property_damage_paid, t.physical_damage_paid, t.other_paid,
       ((c.report_date)::date - (c.loss_date)::date) AS report_lag_days,
       CASE WHEN c.claim_status = 'Closed' THEN ((c.closed_date)::date - (c.report_date)::date) END AS days_to_close,
       CASE WHEN t.paid_loss + t.case_reserve >= 100000 THEN 1 ELSE 0 END AS is_large_loss
FROM claims c
JOIN (SELECT claim_id,
             SUM(paid_amount) AS paid_loss, SUM(reserve_change) AS case_reserve,
             SUM(CASE WHEN loss_category = 'MEDICAL' THEN paid_amount ELSE 0 END) AS medical_paid,
             SUM(CASE WHEN loss_category = 'INDEMNITY' THEN paid_amount ELSE 0 END) AS indemnity_paid,
             SUM(CASE WHEN loss_category = 'BODILY_INJURY' THEN paid_amount ELSE 0 END) AS bodily_injury_paid,
             SUM(CASE WHEN loss_category = 'PROPERTY_DAMAGE' THEN paid_amount ELSE 0 END) AS property_damage_paid,
             SUM(CASE WHEN loss_category = 'PHYSICAL_DAMAGE' THEN paid_amount ELSE 0 END) AS physical_damage_paid,
             SUM(CASE WHEN loss_category IN ('BUSINESS_INCOME','PERSONAL_ADVERTISING_INJURY') THEN paid_amount ELSE 0 END) AS other_paid
      FROM claims_transactions GROUP BY claim_id) t ON t.claim_id = c.claim_id;

-- GRAIN: one row per policy term (claims arising on that term).
CREATE VIEW analytics_p1.policy_loss AS
SELECT policy_id, COUNT(*) AS claim_count, SUM(paid_loss) AS paid_loss, SUM(case_reserve) AS case_reserve, SUM(incurred_loss) AS incurred_loss
FROM analytics_p1.claim_fact GROUP BY policy_id;

-- GRAIN: one row per policy term with lifetime-to-valuation earned premium and incurred loss attached.
CREATE VIEW analytics_p1.policy_year_fact AS
SELECT d.*, COALESCE(e.ep, 0) AS earned_premium_to_date, COALESCE(e.epy, 0) AS earned_policy_years_to_date,
       COALESCE(l.claim_count, 0) AS claim_count, COALESCE(l.paid_loss, 0) AS paid_loss,
       COALESCE(l.case_reserve, 0) AS case_reserve, COALESCE(l.incurred_loss, 0) AS incurred_loss
FROM analytics_p1.policy_dim d
LEFT JOIN (SELECT policy_id, SUM(earned_premium) AS ep, SUM(earned_policy_years) AS epy FROM analytics_p1.earned_year GROUP BY policy_id) e ON e.policy_id = d.policy_id
LEFT JOIN analytics_p1.policy_loss l ON l.policy_id = d.policy_id;

-- GRAIN: one row per renewal offer (expiring policy term). Eligible = outcome decided (Pending excluded).
CREATE VIEW analytics_p1.renewal_fact AS
SELECT r.renewal_id, r.expiring_policy_id, r.renewed_policy_id, r.renewal_offer_date, r.expiring_premium, r.renewal_quoted_premium,
       r.renewal_outcome, r.non_renewal_reason,
       CASE WHEN r.renewal_outcome <> 'Pending' THEN 1 ELSE 0 END AS is_eligible,
       CASE WHEN r.renewal_outcome = 'Renewed' THEN 1 ELSE 0 END AS is_renewed,
       CASE WHEN r.renewal_outcome = 'Non-Renewed - Insured Declined' THEN 1 ELSE 0 END AS is_insured_declined,
       CASE WHEN r.renewal_outcome = 'Non-Renewed - Carrier Action' THEN 1 ELSE 0 END AS is_carrier_nonrenewed,
       (r.renewal_quoted_premium - r.expiring_premium) / NULLIF(r.expiring_premium, 0) AS renewal_premium_change,
       d.customer_id, d.product_name, d.broker_id, d.broker_name, d.broker_type, d.state_code, d.region, d.industry_name, d.hazard_group,
       d.size_band, d.risk_tier, d.effective_date AS expiring_effective_date, d.expiration_date AS expiring_expiration_date,
       CAST(EXTRACT(YEAR FROM (d.expiration_date)::date) AS INTEGER) AS expiry_year, d.term_number, d.rate_change_pct AS expiring_rate_change_pct,
       COALESCE(l.claim_count, 0) AS prior_claim_count, COALESCE(l.incurred_loss, 0) AS prior_incurred_loss
FROM renewals r
JOIN analytics_p1.policy_dim d ON d.policy_id = r.expiring_policy_id
LEFT JOIN analytics_p1.policy_loss l ON l.policy_id = r.expiring_policy_id;
