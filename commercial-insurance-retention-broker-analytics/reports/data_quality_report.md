# Data Quality Report - Commercial Insurance Customer Retention & Broker Performance Analytics

All data is **synthetic**. Checks run against the SQLite analytical database built from the PROCESSED layer; the RAW layer intentionally contains a few documented source-system defects (below) that the cleaning step corrects or flags.

**Result: 97 of 97 checks passed; 0 failed.**

## 1. Defects detected in the RAW layer (before cleaning)

| Defect | Records |
|---|---:|
| customers.state_code lower-case or padded | 160 |
| customers.annual_revenue missing | 480 |
| customers.employee_count missing | 240 |
| brokers.broker_name trailing whitespace | 30 |
| claims.cause_of_loss blank | 87 |

These were *injected deliberately by the generator* to simulate typical source-system problems; they are reported here rather than hidden.

## 2. How each defect was handled (cleaning step)

| Treatment | Records |
|---|---:|
| customers.state_code standardised (trim + upper-case) | 160 |
| customers.employee_count imputed with industry median (flagged) | 240 |
| customers.annual_revenue imputed = employees x industry median revenue/employee (flagged) | 480 |
| brokers.broker_name trimmed | 30 |
| claims.cause_of_loss blank -> 'Unknown' | 87 |

## 3. Validation results on the cleaned database

| Category | Check | Violations | Status |
|---|---|---:|---|
| Duplicate primary keys | products.product_id unique | 0 | PASS |
| Duplicate primary keys | states.state_code unique | 0 | PASS |
| Duplicate primary keys | industries.industry_id unique | 0 | PASS |
| Duplicate primary keys | brokers.broker_id unique | 0 | PASS |
| Duplicate primary keys | customers.customer_id unique | 0 | PASS |
| Duplicate primary keys | policies.policy_id unique | 0 | PASS |
| Duplicate primary keys | premium_transactions.transaction_id unique | 0 | PASS |
| Duplicate primary keys | commissions.commission_id unique | 0 | PASS |
| Duplicate primary keys | cancellations.cancellation_id unique | 0 | PASS |
| Duplicate primary keys | quotes.quote_id unique | 0 | PASS |
| Duplicate primary keys | renewals.renewal_id unique | 0 | PASS |
| Duplicate primary keys | locations_exposures.location_id unique | 0 | PASS |
| Duplicate primary keys | claims.claim_id unique | 0 | PASS |
| Duplicate primary keys | claims_transactions.transaction_id unique | 0 | PASS |
| Duplicate primary keys | claim_reserve_snapshots.snapshot_id unique | 0 | PASS |
| Duplicate primary keys | expenses.expense_id unique | 0 | PASS |
| Duplicate primary keys | one snapshot per claim per date | 0 | PASS |
| Duplicate primary keys | policy_number + term_number unique | 0 | PASS |
| Missing required fields | customers: required fields populated (customer_name, industry_id, state_code, customer_since, employee_count, annual_revenue, size_band) | 0 | PASS |
| Missing required fields | brokers: required fields populated (broker_name, broker_type, hq_state, appointed_date) | 0 | PASS |
| Missing required fields | policies: required fields populated (policy_number, customer_id, product_id, broker_id, state_code, effective_date, expiration_date, policy_status, written_premium, exposure_units) | 0 | PASS |
| Missing required fields | premium_transactions: required fields populated (policy_id, transaction_date, transaction_type, written_premium) | 0 | PASS |
| Missing required fields | claims: required fields populated (policy_id, loss_date, report_date, claim_status, cause_of_loss, coverage_part) | 0 | PASS |
| Missing required fields | claims_transactions: required fields populated (claim_id, transaction_date, transaction_type, paid_amount, reserve_change) | 0 | PASS |
| Missing required fields | renewals: required fields populated (expiring_policy_id, renewal_offer_date, renewal_outcome, expiring_premium) | 0 | PASS |
| Missing required fields | commissions: required fields populated (policy_id, broker_id, commission_rate, commission_amount) | 0 | PASS |
| Missing required fields | claims.cause_of_loss not blank (cleaned to 'Unknown') | 0 | PASS |
| Orphan foreign keys | policies.customer_id -> customers.customer_id | 0 | PASS |
| Orphan foreign keys | policies.product_id -> products.product_id | 0 | PASS |
| Orphan foreign keys | policies.broker_id -> brokers.broker_id | 0 | PASS |
| Orphan foreign keys | policies.state_code -> states.state_code | 0 | PASS |
| Orphan foreign keys | policies.prior_policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | customers.industry_id -> industries.industry_id | 0 | PASS |
| Orphan foreign keys | customers.state_code -> states.state_code | 0 | PASS |
| Orphan foreign keys | brokers.hq_state -> states.state_code | 0 | PASS |
| Orphan foreign keys | premium_transactions.policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | commissions.transaction_id -> premium_transactions.transaction_id | 0 | PASS |
| Orphan foreign keys | commissions.policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | commissions.broker_id -> brokers.broker_id | 0 | PASS |
| Orphan foreign keys | cancellations.policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | quotes.customer_id -> customers.customer_id | 0 | PASS |
| Orphan foreign keys | quotes.bound_policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | quotes.broker_id -> brokers.broker_id | 0 | PASS |
| Orphan foreign keys | renewals.expiring_policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | renewals.renewed_policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | locations_exposures.policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | claims.policy_id -> policies.policy_id | 0 | PASS |
| Orphan foreign keys | claims.cat_event_code -> cat_events.cat_event_code | 0 | PASS |
| Orphan foreign keys | claims_transactions.claim_id -> claims.claim_id | 0 | PASS |
| Orphan foreign keys | claim_reserve_snapshots.claim_id -> claims.claim_id | 0 | PASS |
| Orphan foreign keys | expenses.product_id -> products.product_id | 0 | PASS |
| Orphan foreign keys | expenses.state_code -> states.state_code | 0 | PASS |
| Orphan foreign keys | earned_premium_monthly.policy_id -> policies.policy_id | 0 | PASS |
| Invalid dates | policy expiration after effective; effective <= as-of | 0 | PASS |
| Invalid dates | cancellation date inside policy term | 0 | PASS |
| Invalid dates | loss_date <= report_date <= as-of | 0 | PASS |
| Invalid dates | loss date inside policy coverage period | 0 | PASS |
| Invalid dates | closed_date >= report_date; status/date consistency | 0 | PASS |
| Invalid dates | claim transactions between report date and as-of | 0 | PASS |
| Invalid dates | quote dates valid | 0 | PASS |
| Invalid dates | renewal offer before expiration and <= as-of | 0 | PASS |
| Invalid dates | broker terminated after appointed | 0 | PASS |
| Invalid dates | premium transaction booked on/before policy effective date | 0 | PASS |
| Negative / impossible amounts | written premium and exposure strictly positive | 0 | PASS |
| Negative / impossible amounts | commission rate in (0, 35%] and amount = rate x premium | 0 | PASS |
| Negative / impossible amounts | payments positive; non-payment rows carry no payment; payment draws reserve down by its amount | 0 | PASS |
| Negative / impossible amounts | outstanding case reserve never negative after any transaction | 0 | PASS |
| Negative / impossible amounts | return premium between 0 and written premium | 0 | PASS |
| Negative / impossible amounts | expenses positive | 0 | PASS |
| Duplicate claims | no claim shares policy + loss date + cause + coverage part | 0 | PASS |
| Invalid statuses | policy_status consistent with dates / cancellation | 0 | PASS |
| Invalid statuses | Closed claims carry no reserve; Open/Reopened carry a positive reserve | 0 | PASS |
| Invalid statuses | every claim has an initial reserve | 0 | PASS |
| Premium reconciliation | policies.written_premium = sum of premium transactions (every policy, to the cent) | 0 | PASS |
| Premium reconciliation | total written premium: policies vs transactions | 0 | PASS |
| Premium reconciliation | earned premium: expired = written; cancelled earned + return = written; in force <= written | 0 | PASS |
| Premium reconciliation | every policy has earned premium rows | 0 | PASS |
| Claims payment reconciliation | latest snapshot paid_to_date = sum of PAYMENT transactions (per claim) | 0 | PASS |
| Claims payment reconciliation | snapshot totals tie to transactions at every quarter-end (paid and reserve) | 0 | PASS |
| Reserve reconciliation | snapshot incurred = paid + case reserve | 0 | PASS |
| Reserve reconciliation | latest snapshot case reserve = sum of reserve movements | 0 | PASS |
| Reserve reconciliation | claims reported on/before a snapshot date appear on it | 0 | PASS |
| Reserve reconciliation | property/BOP location TIV = policy exposure x 100 | 0 | PASS |
| Renewal consistency | Renewed <=> renewed_policy_id present; not renewed => absent | 0 | PASS |
| Renewal consistency | renewed policy points back to expiring policy and starts on its expiration date | 0 | PASS |
| Renewal consistency | every term > 1 is the result of a Renewed record | 0 | PASS |
| Renewal consistency | cancelled policies are not renewal-eligible | 0 | PASS |
| Renewal consistency | renewal expiring_premium = expiring policy written premium | 0 | PASS |
| Renewal consistency | every expired (non-cancelled) policy has a decided renewal record | 0 | PASS |
| Broker relationships | policy effective inside the broker's appointment window | 0 | PASS |
| Broker relationships | commission broker = policy broker | 0 | PASS |
| Broker relationships | bound quote matches bound policy (broker, product, state) | 0 | PASS |
| Broker relationships | bound_policy_id present iff quote_status = Bound | 0 | PASS |
| Product classification | policy_number prefix = product code | 0 | PASS |
| Product classification | all terms of a policy_number share one product | 0 | PASS |
| Product classification | claim coverage_part valid for the product | 0 | PASS |
| Product classification | payment loss_category valid for the product | 0 | PASS |

## 4. Known limitations (not defects)

- Recent accident periods are **immature**: case-incurred losses exclude IBNR and development, so recent loss ratios are understated.
- Reinsurance data does not exist in this model, so **net** written premium and net loss ratios are not calculated.
- Optional customer attributes that were imputed are flagged (`*_imputed_flag`) and should be excluded from precision-sensitive analysis.
- Quote records for prospects who never became customers have a NULL `customer_id` by design (not an orphan).
