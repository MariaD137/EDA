-- GENERATED from sql/templates/01_p1_marts.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Project 1 marts. Accident-year basis: earned premium of calendar year Y vs losses with loss_date in Y.
-- Incurred = paid + case reserves at 2024-12-31 (AY2024 is immature; no IBNR). Expenses & commissions are calendar-year.
DROP VIEW IF EXISTS analytics_p1.ay_segment;
DROP VIEW IF EXISTS analytics_p1.ay_product_state;

-- GRAIN: calendar/accident year x product x state. Source facts are stacked with UNION ALL then summed, so no join fan-out.
CREATE VIEW analytics_p1.ay_product_state AS
SELECT yr, product_id, state_code,
       SUM(earned_premium) AS earned_premium, SUM(written_premium) AS written_premium,
       SUM(incurred_loss) AS incurred_loss, SUM(paid_loss) AS paid_loss, SUM(claim_count) AS claim_count,
       SUM(expenses) AS other_expenses, SUM(commissions) AS commissions
FROM (
  SELECT e.calendar_year AS yr, p.product_id, p.state_code, e.earned_premium, 0 AS written_premium, 0 AS incurred_loss, 0 AS paid_loss, 0 AS claim_count, 0 AS expenses, 0 AS commissions
  FROM analytics_p1.earned_year e JOIN policies p ON p.policy_id = e.policy_id
  UNION ALL
  SELECT CAST(EXTRACT(YEAR FROM (p.effective_date)::date) AS INTEGER), p.product_id, p.state_code, 0, p.written_premium, 0, 0, 0, 0, 0 FROM policies p
  UNION ALL
  SELECT cf.accident_year, p.product_id, p.state_code, 0, 0, cf.incurred_loss, cf.paid_loss, 1, 0, 0
  FROM analytics_p1.claim_fact cf JOIN policies p ON p.policy_id = cf.policy_id
  UNION ALL
  SELECT CAST(EXTRACT(YEAR FROM (x.expense_month)::date) AS INTEGER), x.product_id, x.state_code, 0, 0, 0, 0, 0, x.amount, 0 FROM expenses x
  UNION ALL
  SELECT CAST(EXTRACT(YEAR FROM (t.transaction_date)::date) AS INTEGER), p.product_id, p.state_code, 0, 0, 0, 0, 0, 0, c.commission_amount
  FROM commissions c JOIN premium_transactions t ON t.transaction_id = c.transaction_id JOIN policies p ON p.policy_id = c.policy_id
) u
GROUP BY yr, product_id, state_code;

-- GRAIN: year x product x state x industry x risk tier x broker type x size band (premium and loss only; expenses exist at product x state).
CREATE VIEW analytics_p1.ay_segment AS
SELECT yr, product_name, state_code, region, cat_zone, industry_name, hazard_group, risk_tier, broker_type, size_band,
       SUM(earned_premium) AS earned_premium, SUM(written_premium) AS written_premium, SUM(incurred_loss) AS incurred_loss,
       SUM(paid_loss) AS paid_loss, SUM(claim_count) AS claim_count, SUM(earned_policy_years) AS earned_policy_years
FROM (
  SELECT e.calendar_year AS yr, d.product_name, d.state_code, d.region, d.cat_zone, d.industry_name, d.hazard_group, d.risk_tier, d.broker_type, d.size_band,
         e.earned_premium, 0 AS written_premium, 0 AS incurred_loss, 0 AS paid_loss, 0 AS claim_count, e.earned_policy_years
  FROM analytics_p1.earned_year e JOIN analytics_p1.policy_dim d ON d.policy_id = e.policy_id
  UNION ALL
  SELECT d.effective_year, d.product_name, d.state_code, d.region, d.cat_zone, d.industry_name, d.hazard_group, d.risk_tier, d.broker_type, d.size_band,
         0, d.written_premium, 0, 0, 0, 0 FROM analytics_p1.policy_dim d
  UNION ALL
  SELECT cf.accident_year, d.product_name, d.state_code, d.region, d.cat_zone, d.industry_name, d.hazard_group, d.risk_tier, d.broker_type, d.size_band,
         0, 0, cf.incurred_loss, cf.paid_loss, 1, 0
  FROM analytics_p1.claim_fact cf JOIN analytics_p1.policy_dim d ON d.policy_id = cf.policy_id
) u
GROUP BY yr, product_name, state_code, region, cat_zone, industry_name, hazard_group, risk_tier, broker_type, size_band;
