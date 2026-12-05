-- GENERATED from sql/templates/03_validation_reconciliation.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Reconciliation and validation queries (each returns a difference that must be ~0, or a count that must be 0).
-- name: P1_V01_gwp_policies_vs_transactions
-- question: V1. Does policy written premium equal premium transaction totals?
-- kpi: Reconciliation
-- action: Any non-zero difference is a data defect.
SELECT ROUND((SELECT SUM(written_premium) FROM policies) - (SELECT SUM(written_premium) FROM premium_transactions), 2) AS difference;

-- name: P1_V02_earned_vs_written_per_policy
-- question: V2. Is cumulative earned premium never above written premium per policy?
-- kpi: Reconciliation
-- action: Earned above written would be an earning-pattern defect.
SELECT COUNT(*) AS policies_with_earned_above_written FROM (
  SELECT p.policy_id FROM policies p JOIN earned_premium_monthly e ON e.policy_id = p.policy_id
  GROUP BY p.policy_id, p.written_premium HAVING SUM(e.earned_premium) > p.written_premium + 0.01) x;

-- name: P1_V03_claims_ledger_vs_snapshots
-- question: V3. Do ledger incurred totals equal the 2024-12-31 reserve snapshot?
-- kpi: Reconciliation
-- action: Zero difference confirms paid + case = incurred end to end.
SELECT ROUND((SELECT SUM(incurred_loss) FROM analytics_p1.claim_fact) - (SELECT SUM(incurred_to_date) FROM claim_reserve_snapshots WHERE snapshot_date = DATE '2024-12-31'), 2) AS difference;

-- name: P1_V04_orphan_policies
-- question: V4. Are there policies without a valid customer, product or broker?
-- kpi: Referential integrity
-- action: Must be zero.
SELECT COUNT(*) AS orphan_policies FROM policies p LEFT JOIN customers c ON c.customer_id = p.customer_id LEFT JOIN products pr ON pr.product_id = p.product_id
LEFT JOIN brokers b ON b.broker_id = p.broker_id WHERE c.customer_id IS NULL OR pr.product_id IS NULL OR b.broker_id IS NULL;

-- name: P1_V05_ay_view_vs_base_totals
-- question: V5. Do the accident-year marts conserve premium and loss totals?
-- kpi: Reconciliation
-- action: Confirms the UNION ALL mart has no fan-out.
SELECT ROUND((SELECT SUM(incurred_loss) FROM analytics_p1.ay_product_state) - (SELECT SUM(incurred_loss) FROM analytics_p1.claim_fact), 2) AS incurred_diff,
       ROUND((SELECT SUM(earned_premium) FROM analytics_p1.ay_product_state) - (SELECT SUM(earned_premium) FROM earned_premium_monthly), 2) AS earned_diff,
       ROUND((SELECT SUM(written_premium) FROM analytics_p1.ay_product_state) - (SELECT SUM(written_premium) FROM policies), 2) AS written_diff;
