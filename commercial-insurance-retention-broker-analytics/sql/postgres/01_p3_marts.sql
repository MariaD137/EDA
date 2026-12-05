-- GENERATED from sql/templates/01_p3_marts.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Project 3 marts (retention and brokers). Valuation 2024-12-31.
DROP VIEW IF EXISTS analytics_p3.customer_fact;
DROP VIEW IF EXISTS analytics_p3.broker_year;

-- GRAIN: year x broker. Stacked facts (UNION ALL) so quotes, premium, losses and commissions never fan out.
CREATE VIEW analytics_p3.broker_year AS
SELECT yr, broker_id, SUM(written_premium) AS written_premium, SUM(earned_premium) AS earned_premium, SUM(incurred_loss) AS incurred_loss, SUM(claim_count) AS claim_count,
       SUM(commission_amount) AS commission_amount, SUM(policies) AS policies, SUM(quotes) AS quotes, SUM(quotes_bound) AS quotes_bound,
       SUM(quotes_declined) AS quotes_declined, SUM(quotes_quoted_not_bound) AS quotes_quoted_not_bound
FROM (
  SELECT d.effective_year AS yr, d.broker_id, d.written_premium, 0 AS earned_premium, 0 AS incurred_loss, 0 AS claim_count, 0 AS commission_amount, 1 AS policies, 0 AS quotes, 0 AS quotes_bound, 0 AS quotes_declined, 0 AS quotes_quoted_not_bound
  FROM analytics_p3.policy_dim d
  UNION ALL
  SELECT e.calendar_year, d.broker_id, 0, e.earned_premium, 0, 0, 0, 0, 0, 0, 0, 0 FROM analytics_p3.earned_year e JOIN analytics_p3.policy_dim d ON d.policy_id = e.policy_id
  UNION ALL
  SELECT cf.accident_year, d.broker_id, 0, 0, cf.incurred_loss, 1, 0, 0, 0, 0, 0, 0 FROM analytics_p3.claim_fact cf JOIN analytics_p3.policy_dim d ON d.policy_id = cf.policy_id
  UNION ALL
  SELECT CAST(EXTRACT(YEAR FROM (t.transaction_date)::date) AS INTEGER), c.broker_id, 0, 0, 0, 0, c.commission_amount, 0, 0, 0, 0, 0 FROM commissions c JOIN premium_transactions t ON t.transaction_id = c.transaction_id
  UNION ALL
  SELECT CAST(EXTRACT(YEAR FROM (q.quote_date)::date) AS INTEGER), q.broker_id, 0, 0, 0, 0, 0, 0, 1, CASE WHEN q.quote_status = 'Bound' THEN 1 ELSE 0 END,
         CASE WHEN q.quote_status = 'Declined by Underwriting' THEN 1 ELSE 0 END, CASE WHEN q.quote_status = 'Quoted - Not Bound' THEN 1 ELSE 0 END FROM quotes q
) u GROUP BY yr, broker_id;

-- GRAIN: one row per customer. Lifetime value, tenure, claims and renewal behaviour to date.
CREATE VIEW analytics_p3.customer_fact AS
SELECT c.customer_id, c.industry_id, i.industry_name, c.state_code, c.size_band, c.customer_since, CAST(EXTRACT(YEAR FROM (c.customer_since)::date) AS INTEGER) AS cohort_year, c.employee_count, c.annual_revenue,
       COUNT(d.policy_id) AS policy_terms, COUNT(DISTINCT d.product_id) AS products_held, SUM(d.written_premium) AS lifetime_premium, MAX(d.term_number) AS max_term_number,
       MAX(d.expiration_date) AS last_expiration, SUM(CASE WHEN d.policy_status = 'In Force' THEN 1 ELSE 0 END) AS terms_in_force,
       COALESCE(SUM(l.claim_count), 0) AS claims, COALESCE(SUM(l.incurred_loss), 0) AS incurred_loss
FROM customers c JOIN industries i ON i.industry_id = c.industry_id
LEFT JOIN analytics_p3.policy_dim d ON d.customer_id = c.customer_id LEFT JOIN analytics_p3.policy_loss l ON l.policy_id = d.policy_id
GROUP BY c.customer_id, c.industry_id, i.industry_name, c.state_code, c.size_band, c.customer_since, c.employee_count, c.annual_revenue;
