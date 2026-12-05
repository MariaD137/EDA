-- GENERATED from sql/templates/03_validation_reconciliation.sql by database/render_sql.py (sqlite dialect). Edit the template, not this file.
-- name: P3_V01_renewal_outcome_consistency
-- question: V1. Do renewed outcomes have a renewed policy (and others none)?
-- kpi: Data quality
-- action: Must be zero.
SELECT COUNT(*) AS inconsistent FROM renewals WHERE (renewal_outcome = 'Renewed' AND renewed_policy_id IS NULL) OR (renewal_outcome <> 'Renewed' AND renewed_policy_id IS NOT NULL);

-- name: P3_V02_eligible_denominator
-- question: V2. Does eligible = renewed + insured declined + carrier non-renewed (Pending excluded)?
-- kpi: Denominator integrity
-- action: Difference must be zero.
SELECT SUM(is_eligible) - SUM(is_renewed) - SUM(is_insured_declined) - SUM(is_carrier_nonrenewed) AS difference FROM mart_p3_renewal_fact;

-- name: P3_V03_broker_year_conserves_totals
-- question: V3. Does broker_year conserve written premium, incurred, commissions and quotes?
-- kpi: Reconciliation
-- action: All differences must be zero.
SELECT ROUND((SELECT SUM(written_premium) FROM mart_p3_broker_year) - (SELECT SUM(written_premium) FROM policies), 2) AS written_diff,
       ROUND((SELECT SUM(incurred_loss) FROM mart_p3_broker_year) - (SELECT SUM(incurred_loss) FROM mart_p3_claim_fact), 2) AS incurred_diff,
       ROUND((SELECT SUM(commission_amount) FROM mart_p3_broker_year) - (SELECT SUM(commission_amount) FROM commissions), 2) AS commission_diff,
       (SELECT SUM(quotes) FROM mart_p3_broker_year) - (SELECT COUNT(*) FROM quotes) AS quotes_diff;

-- name: P3_V04_commission_broker_matches_policy_broker
-- question: V4. Does every commission broker equal the policy broker?
-- kpi: Broker relationships
-- action: Must be zero.
SELECT COUNT(*) AS mismatches FROM commissions c JOIN policies p ON p.policy_id = c.policy_id WHERE c.broker_id <> p.broker_id;

-- name: P3_V05_bound_quotes_have_policies
-- question: V5. Do bound quotes reference a policy and unbound quotes not?
-- kpi: Data quality
-- action: Must be zero.
SELECT COUNT(*) AS inconsistent FROM quotes WHERE (quote_status = 'Bound' AND bound_policy_id IS NULL) OR (quote_status <> 'Bound' AND bound_policy_id IS NOT NULL);

-- name: P3_V06_customer_fact_conserves_premium
-- question: V6. Does customer lifetime premium sum to total written premium?
-- kpi: Reconciliation
-- action: Must be zero.
SELECT ROUND((SELECT SUM(lifetime_premium) FROM mart_p3_customer_fact) - (SELECT SUM(written_premium) FROM policies), 2) AS difference;
