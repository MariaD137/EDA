-- GENERATED from sql/templates/03_validation_reconciliation.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- name: P2_V01_claim_ledger_vs_mart
-- question: V1. Does the claim mart paid + reserve equal the ledger?
-- kpi: Reconciliation
-- action: Must be zero.
SELECT ROUND((SELECT SUM(incurred_loss) FROM analytics_p2.claim_detail) - (SELECT SUM(paid_amount) + SUM(reserve_change) FROM claims_transactions), 2) AS difference;

-- name: P2_V02_snapshot_reconciliation
-- question: V2. Does the 2024-12-31 snapshot equal ledger incurred?
-- kpi: Reconciliation
-- action: Must be zero.
SELECT ROUND((SELECT SUM(incurred_loss) FROM analytics_p2.claim_detail) - (SELECT SUM(incurred_to_date) FROM claim_reserve_snapshots WHERE snapshot_date = DATE '2024-12-31'), 2) AS difference;

-- name: P2_V03_closed_claims_with_reserve
-- question: V3. Are there closed claims with a non-zero case reserve?
-- kpi: Data quality
-- action: Must be zero.
SELECT COUNT(*) AS closed_with_reserve FROM analytics_p2.claim_detail WHERE claim_status = 'Closed' AND ABS(case_reserve) > 0.005;

-- name: P2_V04_duplicate_claims
-- question: V4. Are there duplicate claims (same policy, loss date, cause, coverage)?
-- kpi: Data quality
-- action: Must be zero.
SELECT COUNT(*) AS duplicate_groups FROM (SELECT policy_id, loss_date, cause_of_loss, coverage_part FROM claims GROUP BY 1, 2, 3, 4 HAVING COUNT(*) > 1) x;

-- name: P2_V05_loss_before_policy_or_report_before_loss
-- question: V5. Are there losses outside the policy period or reports before the loss?
-- kpi: Data quality
-- action: Must be zero.
SELECT COUNT(*) AS invalid_dates FROM claims c JOIN policies p ON p.policy_id = c.policy_id WHERE c.loss_date < p.effective_date OR c.loss_date > p.expiration_date OR c.report_date < c.loss_date;

-- name: P2_V06_status_consistency
-- question: V6. Do status, closed date and reserve agree?
-- kpi: Data quality
-- action: Must be zero.
SELECT COUNT(*) AS inconsistent FROM claims WHERE (claim_status = 'Closed' AND closed_date IS NULL) OR (claim_status IN ('Open', 'Reopened') AND closed_date IS NOT NULL AND claim_status = 'Open');
