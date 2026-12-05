# Data dictionary

Shared synthetic commercial-insurance data model (19 tables). Dates are ISO text in SQLite / DATE in PostgreSQL. Money is NUMERIC(14,2). Full DDL: `database/schema.sql`.

## brokers (2,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| broker_id | INTEGER | NO | PK |
| broker_name | VARCHAR(100) | NO |  |
| broker_type | VARCHAR(30) | NO |  |
| hq_state | CHAR(2) | NO |  -> states.state_code |
| appointment_tier | VARCHAR(10) | NO |  |
| appointed_date | DATE | NO |  |
| terminated_date | DATE | yes |  |

## calendar (2,343 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| calendar_date | DATE | NO | PK |
| year | INTEGER | NO |  |
| quarter | INTEGER | NO |  |
| month | INTEGER | NO |  |
| month_start | DATE | NO |  |
| year_month | VARCHAR(7) | NO |  |
| year_quarter | VARCHAR(7) | NO |  |
| is_month_end | INTEGER | NO |  |

## cancellations (3,260 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| cancellation_id | INTEGER | NO | PK |
| policy_id | INTEGER | NO |  -> policies.policy_id |
| cancellation_date | DATE | NO |  |
| cancellation_reason | VARCHAR(40) | NO |  |
| initiated_by | VARCHAR(10) | NO |  |
| return_premium | NUMERIC(14,2) | NO |  |

## cat_events (10 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| cat_event_code | VARCHAR(20) | NO | PK |
| event_date | DATE | NO |  |
| event_type | VARCHAR(60) | NO |  |
| states_affected | VARCHAR(60) | NO |  |
| note | VARCHAR(120) | yes |  |

## claim_reserve_snapshots (272,132 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| snapshot_id | INTEGER | NO | PK |
| claim_id | INTEGER | NO |  -> claims.claim_id |
| snapshot_date | DATE | NO |  |
| paid_to_date | NUMERIC(14,2) | NO |  |
| case_reserve | NUMERIC(14,2) | NO |  |
| incurred_to_date | NUMERIC(14,2) | NO |  |

## claims (35,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| claim_id | INTEGER | NO | PK |
| claim_number | VARCHAR(20) | NO |  |
| policy_id | INTEGER | NO |  -> policies.policy_id |
| loss_date | DATE | NO |  |
| report_date | DATE | NO |  |
| claim_status | VARCHAR(10) | NO |  |
| closed_date | DATE | yes |  |
| reopen_date | DATE | yes |  |
| reopen_count | INTEGER | NO |  |
| cause_of_loss | VARCHAR(60) | NO |  |
| coverage_part | VARCHAR(40) | NO |  |
| cat_event_code | VARCHAR(20) | yes |  -> cat_events.cat_event_code |

## claims_transactions (70,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| transaction_id | INTEGER | NO | PK |
| claim_id | INTEGER | NO |  -> claims.claim_id |
| transaction_date | DATE | NO |  |
| transaction_type | VARCHAR(20) | NO |  |
| loss_category | VARCHAR(30) | yes |  |
| paid_amount | NUMERIC(14,2) | NO |  |
| reserve_change | NUMERIC(14,2) | NO |  |

## commissions (100,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| commission_id | INTEGER | NO | PK |
| transaction_id | INTEGER | NO |  -> premium_transactions.transaction_id |
| policy_id | INTEGER | NO |  -> policies.policy_id |
| broker_id | INTEGER | NO |  -> brokers.broker_id |
| commission_rate | NUMERIC(7,4) | NO |  |
| commission_amount | NUMERIC(14,2) | NO |  |

## customers (40,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| customer_id | INTEGER | NO | PK |
| customer_name | VARCHAR(120) | NO |  |
| industry_id | INTEGER | NO |  -> industries.industry_id |
| state_code | CHAR(2) | NO |  -> states.state_code |
| employee_count | INTEGER | yes |  |
| annual_revenue | NUMERIC(16,2) | yes |  |
| years_in_business | INTEGER | yes |  |
| legal_entity_type | VARCHAR(40) | yes |  |
| customer_since | DATE | NO |  |
| size_band | VARCHAR(10) | yes |  |
| revenue_imputed_flag | INTEGER | NO |  |
| employee_imputed_flag | INTEGER | NO |  |

## earned_premium_monthly (1,066,468 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| policy_id | INTEGER | NO | PK -> policies.policy_id |
| earned_month | DATE | NO | PK |
| earned_premium | NUMERIC(14,2) | NO |  |

## expenses (35,915 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| expense_id | INTEGER | NO | PK |
| expense_month | DATE | NO |  |
| product_id | INTEGER | NO |  -> products.product_id |
| state_code | CHAR(2) | NO |  -> states.state_code |
| expense_category | VARCHAR(50) | NO |  |
| amount | NUMERIC(14,2) | NO |  |

## industries (18 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| industry_id | INTEGER | NO | PK |
| industry_name | VARCHAR(80) | NO |  |
| naics_sector | VARCHAR(8) | NO |  |
| hazard_group | VARCHAR(10) | NO |  |

## locations_exposures (60,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| location_id | INTEGER | NO | PK |
| policy_id | INTEGER | NO |  -> policies.policy_id |
| location_number | INTEGER | NO |  |
| location_type | VARCHAR(30) | NO |  |
| state_code | CHAR(2) | NO |  -> states.state_code |
| cat_zone | VARCHAR(10) | NO |  |
| construction_type | VARCHAR(30) | yes |  |
| year_built | INTEGER | yes |  |
| stories | INTEGER | yes |  |
| protection_class | INTEGER | yes |  |
| building_value | NUMERIC(16,2) | yes |  |
| contents_value | NUMERIC(16,2) | yes |  |
| business_income_value | NUMERIC(16,2) | yes |  |
| total_insured_value | NUMERIC(16,2) | yes |  |
| employee_count | INTEGER | yes |  |
| vehicle_count | INTEGER | yes |  |

## policies (100,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| policy_id | INTEGER | NO | PK |
| policy_number | VARCHAR(20) | NO |  |
| term_number | INTEGER | NO |  |
| prior_policy_id | INTEGER | yes |  -> policies.policy_id |
| customer_id | INTEGER | NO |  -> customers.customer_id |
| product_id | INTEGER | NO |  -> products.product_id |
| broker_id | INTEGER | NO |  -> brokers.broker_id |
| state_code | CHAR(2) | NO |  -> states.state_code |
| risk_tier | VARCHAR(12) | NO |  |
| effective_date | DATE | NO |  |
| expiration_date | DATE | NO |  |
| policy_status | VARCHAR(10) | NO |  |
| cancellation_date | DATE | yes |  |
| exposure_units | NUMERIC(16,2) | NO |  |
| written_premium | NUMERIC(14,2) | NO |  |
| rate_change_pct | NUMERIC(8,4) | yes |  |
| premium_change_pct | NUMERIC(8,4) | yes |  |
| new_or_renewal | VARCHAR(12) | NO |  |

## premium_transactions (100,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| transaction_id | INTEGER | NO | PK |
| policy_id | INTEGER | NO |  -> policies.policy_id |
| transaction_date | DATE | NO |  |
| transaction_type | VARCHAR(15) | NO |  |
| written_premium | NUMERIC(14,2) | NO |  |

## products (5 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| product_id | INTEGER | NO | PK |
| product_name | VARCHAR(60) | NO |  |
| product_code | VARCHAR(5) | NO |  |
| exposure_basis | VARCHAR(60) | NO |  |

## quotes (161,725 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| quote_id | INTEGER | NO | PK |
| customer_id | INTEGER | yes |  -> customers.customer_id |
| product_id | INTEGER | NO |  -> products.product_id |
| broker_id | INTEGER | NO |  -> brokers.broker_id |
| state_code | CHAR(2) | NO |  -> states.state_code |
| industry_id | INTEGER | NO |  -> industries.industry_id |
| quote_date | DATE | NO |  |
| effective_date_requested | DATE | NO |  |
| quoted_premium | NUMERIC(14,2) | yes |  |
| quote_status | VARCHAR(30) | NO |  |
| bound_policy_id | INTEGER | yes |  -> policies.policy_id |
| decline_reason | VARCHAR(40) | yes |  |
| lost_reason | VARCHAR(40) | yes |  |

## renewals (75,000 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| renewal_id | INTEGER | NO | PK |
| expiring_policy_id | INTEGER | NO |  -> policies.policy_id |
| renewed_policy_id | INTEGER | yes |  -> policies.policy_id |
| renewal_offer_date | DATE | NO |  |
| expiring_premium | NUMERIC(14,2) | NO |  |
| renewal_quoted_premium | NUMERIC(14,2) | yes |  |
| renewal_outcome | VARCHAR(40) | NO |  |
| non_renewal_reason | VARCHAR(40) | yes |  |

## states (20 rows)

| Column | Type | Null? | Key / FK |
|---|---|---|---|
| state_code | CHAR(2) | NO | PK |
| state_name | VARCHAR(40) | NO |  |
| region | VARCHAR(20) | NO |  |
| cat_zone | VARCHAR(10) | NO |  |

## Analytical marts (views)

- `mart_p1_ay_product_state`
- `mart_p1_ay_segment`
- `mart_p1_claim_fact`
- `mart_p1_earned_year`
- `mart_p1_policy_dim`
- `mart_p1_policy_loss`
- `mart_p1_policy_year_fact`
- `mart_p1_renewal_fact`