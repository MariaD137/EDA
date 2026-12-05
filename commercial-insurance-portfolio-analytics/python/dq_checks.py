"""Automated data-quality, integrity and reconciliation checks (portable SQL; every check must return 0 violations).

    python python/dq_checks.py                  # print results, exit 1 on any failure
    python python/dq_checks.py --report PATH    # also write a markdown report

Checks run against the SQLite database (database/insurance.sqlite). The SQL itself is ANSI/PostgreSQL-compatible.
The RAW-layer profile (defects detected BEFORE cleaning) is read from reports/cleaning_log.json and
data/raw/_generation_log.json.
"""
import argparse
import json
import os
import sqlite3
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reference_data as R  # noqa: E402

ASOF = "2024-12-31"
TOL = 0.011

PKS = {"products": "product_id", "states": "state_code", "industries": "industry_id", "brokers": "broker_id",
       "customers": "customer_id", "policies": "policy_id", "premium_transactions": "transaction_id",
       "commissions": "commission_id", "cancellations": "cancellation_id", "quotes": "quote_id", "renewals": "renewal_id",
       "locations_exposures": "location_id", "claims": "claim_id", "claims_transactions": "transaction_id",
       "claim_reserve_snapshots": "snapshot_id", "expenses": "expense_id"}
REQUIRED = {
    "customers": ["customer_name", "industry_id", "state_code", "customer_since", "employee_count", "annual_revenue", "size_band"],
    "brokers": ["broker_name", "broker_type", "hq_state", "appointed_date"],
    "policies": ["policy_number", "customer_id", "product_id", "broker_id", "state_code", "effective_date", "expiration_date",
                 "policy_status", "written_premium", "exposure_units"],
    "premium_transactions": ["policy_id", "transaction_date", "transaction_type", "written_premium"],
    "claims": ["policy_id", "loss_date", "report_date", "claim_status", "cause_of_loss", "coverage_part"],
    "claims_transactions": ["claim_id", "transaction_date", "transaction_type", "paid_amount", "reserve_change"],
    "renewals": ["expiring_policy_id", "renewal_offer_date", "renewal_outcome", "expiring_premium"],
    "commissions": ["policy_id", "broker_id", "commission_rate", "commission_amount"],
}
FKS = [("policies", "customer_id", "customers", "customer_id"), ("policies", "product_id", "products", "product_id"),
       ("policies", "broker_id", "brokers", "broker_id"), ("policies", "state_code", "states", "state_code"),
       ("policies", "prior_policy_id", "policies", "policy_id"), ("customers", "industry_id", "industries", "industry_id"),
       ("customers", "state_code", "states", "state_code"), ("brokers", "hq_state", "states", "state_code"),
       ("premium_transactions", "policy_id", "policies", "policy_id"), ("commissions", "transaction_id", "premium_transactions", "transaction_id"),
       ("commissions", "policy_id", "policies", "policy_id"), ("commissions", "broker_id", "brokers", "broker_id"),
       ("cancellations", "policy_id", "policies", "policy_id"), ("quotes", "customer_id", "customers", "customer_id"),
       ("quotes", "bound_policy_id", "policies", "policy_id"), ("quotes", "broker_id", "brokers", "broker_id"),
       ("renewals", "expiring_policy_id", "policies", "policy_id"), ("renewals", "renewed_policy_id", "policies", "policy_id"),
       ("locations_exposures", "policy_id", "policies", "policy_id"), ("claims", "policy_id", "policies", "policy_id"),
       ("claims", "cat_event_code", "cat_events", "cat_event_code"), ("claims_transactions", "claim_id", "claims", "claim_id"),
       ("claim_reserve_snapshots", "claim_id", "claims", "claim_id"), ("expenses", "product_id", "products", "product_id"),
       ("expenses", "state_code", "states", "state_code"), ("earned_premium_monthly", "policy_id", "policies", "policy_id")]


def _cov_parts_sql():
    parts = []
    for pid, d in R.COVERAGE_PARTS.items():
        lst = ", ".join(f"'{k}'" for k in d)
        parts.append(f"(p.product_id = {pid} AND c.coverage_part NOT IN ({lst}))")
    return " OR ".join(parts)


def _loss_cat_sql():
    parts = []
    for pid, d in R.COVERAGE_PARTS.items():
        cats = sorted({v[2] for v in d.values()} | ({"INDEMNITY"} if pid == 3 else set()))
        lst = ", ".join(f"'{k}'" for k in cats)
        parts.append(f"(p.product_id = {pid} AND t.loss_category NOT IN ({lst}))")
    return " OR ".join(parts)


def build_checks():
    C = []   # (category, id, description, sql)

    def add(cat, cid, desc, sql):
        C.append((cat, cid, desc, " ".join(sql.split())))

    for t, pk in PKS.items():
        add("Duplicate primary keys", f"PK-{t}", f"{t}.{pk} unique", f"SELECT COUNT(*) - COUNT(DISTINCT {pk}) FROM {t}")
    add("Duplicate primary keys", "PK-snapshots-natural", "one snapshot per claim per date",
        "SELECT COUNT(*) FROM (SELECT claim_id, snapshot_date FROM claim_reserve_snapshots GROUP BY claim_id, snapshot_date HAVING COUNT(*) > 1) x")
    add("Duplicate primary keys", "PK-policy-term", "policy_number + term_number unique",
        "SELECT COUNT(*) FROM (SELECT policy_number, term_number FROM policies GROUP BY policy_number, term_number HAVING COUNT(*) > 1) x")
    for t, cols in REQUIRED.items():
        cond = " + ".join(f"SUM(CASE WHEN {c} IS NULL THEN 1 ELSE 0 END)" for c in cols)
        add("Missing required fields", f"REQ-{t}", f"{t}: required fields populated ({', '.join(cols)})", f"SELECT {cond} FROM {t}")
    add("Missing required fields", "REQ-blank-cause", "claims.cause_of_loss not blank (cleaned to 'Unknown')",
        "SELECT COUNT(*) FROM claims WHERE TRIM(cause_of_loss) = ''")
    for ch, col, par, pcol in FKS:
        add("Orphan foreign keys", f"FK-{ch}.{col}", f"{ch}.{col} -> {par}.{pcol}",
            f"SELECT COUNT(*) FROM {ch} c LEFT JOIN {par} p ON c.{col} = p.{pcol} WHERE c.{col} IS NOT NULL AND p.{pcol} IS NULL")
    # --- invalid dates
    add("Invalid dates", "DT-policy-term", "policy expiration after effective; effective <= as-of", f"SELECT COUNT(*) FROM policies WHERE expiration_date <= effective_date OR effective_date > '{ASOF}'")
    add("Invalid dates", "DT-cancel", "cancellation date inside policy term",
        "SELECT COUNT(*) FROM cancellations c JOIN policies p ON p.policy_id = c.policy_id WHERE c.cancellation_date <= p.effective_date OR c.cancellation_date >= p.expiration_date")
    add("Invalid dates", "DT-claim", "loss_date <= report_date <= as-of", f"SELECT COUNT(*) FROM claims WHERE report_date < loss_date OR report_date > '{ASOF}'")
    add("Invalid dates", "DT-claim-coverage", "loss date inside policy coverage period",
        "SELECT COUNT(*) FROM claims c JOIN policies p ON p.policy_id = c.policy_id WHERE c.loss_date < p.effective_date OR c.loss_date >= p.expiration_date OR (p.cancellation_date IS NOT NULL AND c.loss_date >= p.cancellation_date)")
    add("Invalid dates", "DT-claim-close", "closed_date >= report_date; status/date consistency",
        "SELECT COUNT(*) FROM claims WHERE (closed_date IS NOT NULL AND closed_date < report_date) OR (claim_status = 'Closed' AND closed_date IS NULL) OR (claim_status IN ('Open','Reopened') AND closed_date IS NOT NULL) OR (claim_status = 'Reopened' AND reopen_date IS NULL) OR (reopen_date IS NOT NULL AND reopen_date < report_date)")
    add("Invalid dates", "DT-claim-txn", "claim transactions between report date and as-of",
        f"SELECT COUNT(*) FROM claims_transactions t JOIN claims c ON c.claim_id = t.claim_id WHERE t.transaction_date < c.report_date OR t.transaction_date > '{ASOF}'")
    add("Invalid dates", "DT-quote", "quote dates valid", f"SELECT COUNT(*) FROM quotes WHERE effective_date_requested < quote_date OR quote_date > '{ASOF}'")
    add("Invalid dates", "DT-renewal", "renewal offer before expiration and <= as-of",
        f"SELECT COUNT(*) FROM renewals r JOIN policies p ON p.policy_id = r.expiring_policy_id WHERE r.renewal_offer_date >= p.expiration_date OR r.renewal_offer_date > '{ASOF}'")
    add("Invalid dates", "DT-broker", "broker terminated after appointed", "SELECT COUNT(*) FROM brokers WHERE terminated_date IS NOT NULL AND terminated_date < appointed_date")
    add("Invalid dates", "DT-prem-txn", "premium transaction booked on/before policy effective date",
        "SELECT COUNT(*) FROM premium_transactions t JOIN policies p ON p.policy_id = t.policy_id WHERE t.transaction_date > p.effective_date")
    # --- financial
    add("Negative / impossible amounts", "FIN-premium", "written premium and exposure strictly positive", "SELECT COUNT(*) FROM policies WHERE written_premium <= 0 OR exposure_units <= 0")
    add("Negative / impossible amounts", "FIN-commission", "commission rate in (0, 35%] and amount = rate x premium",
        "SELECT COUNT(*) FROM commissions c JOIN premium_transactions t ON t.transaction_id = c.transaction_id WHERE c.commission_rate <= 0 OR c.commission_rate > 0.35 OR ABS(c.commission_amount - c.commission_rate * t.written_premium) > 0.02")
    add("Negative / impossible amounts", "FIN-claim-paid", "payments positive; non-payment rows carry no payment; payment draws reserve down by its amount",
        "SELECT COUNT(*) FROM claims_transactions WHERE (transaction_type = 'PAYMENT' AND (paid_amount <= 0 OR ABS(reserve_change + paid_amount) > 0.005)) OR (transaction_type <> 'PAYMENT' AND paid_amount <> 0)")
    add("Negative / impossible amounts", "FIN-running-reserve", "outstanding case reserve never negative after any transaction",
        "SELECT COUNT(*) FROM (SELECT SUM(reserve_change) OVER (PARTITION BY claim_id ORDER BY transaction_id) AS r FROM claims_transactions) x WHERE r < -0.005")
    add("Negative / impossible amounts", "FIN-return-premium", "return premium between 0 and written premium",
        "SELECT COUNT(*) FROM cancellations c JOIN policies p ON p.policy_id = c.policy_id WHERE c.return_premium < 0 OR c.return_premium > p.written_premium")
    add("Negative / impossible amounts", "FIN-expense", "expenses positive", "SELECT COUNT(*) FROM expenses WHERE amount <= 0")
    # --- duplicates / statuses
    add("Duplicate claims", "DUP-claim", "no claim shares policy + loss date + cause + coverage part",
        "SELECT COUNT(*) FROM (SELECT 1 FROM claims GROUP BY policy_id, loss_date, cause_of_loss, coverage_part HAVING COUNT(*) > 1) x")
    add("Invalid statuses", "ST-policy", "policy_status consistent with dates / cancellation",
        f"SELECT COUNT(*) FROM policies WHERE (policy_status = 'Cancelled' AND cancellation_date IS NULL) OR (policy_status <> 'Cancelled' AND cancellation_date IS NOT NULL) OR (policy_status = 'In Force' AND (expiration_date <= '{ASOF}' OR effective_date > '{ASOF}')) OR (policy_status = 'Expired' AND expiration_date > '{ASOF}')")
    add("Invalid statuses", "ST-claim", "Closed claims carry no reserve; Open/Reopened carry a positive reserve",
        "SELECT COUNT(*) FROM claims c JOIN (SELECT claim_id, SUM(reserve_change) AS r FROM claims_transactions GROUP BY claim_id) t ON t.claim_id = c.claim_id WHERE (c.claim_status = 'Closed' AND ABS(t.r) > 0.005) OR (c.claim_status IN ('Open','Reopened') AND t.r <= 0.005)")
    add("Invalid statuses", "ST-claim-has-txn", "every claim has an initial reserve", "SELECT COUNT(*) FROM claims c LEFT JOIN claims_transactions t ON t.claim_id = c.claim_id AND t.transaction_type = 'INITIAL_RESERVE' WHERE t.claim_id IS NULL")
    # --- reconciliations
    add("Premium reconciliation", "REC-prem-policy", "policies.written_premium = sum of premium transactions (every policy, to the cent)",
        "SELECT COUNT(*) FROM policies p LEFT JOIN (SELECT policy_id, SUM(written_premium) AS s FROM premium_transactions GROUP BY policy_id) t ON t.policy_id = p.policy_id WHERE t.policy_id IS NULL OR ABS(p.written_premium - t.s) > 0.005")
    add("Premium reconciliation", "REC-prem-total", "total written premium: policies vs transactions",
        "SELECT CASE WHEN ABS((SELECT SUM(written_premium) FROM policies) - (SELECT SUM(written_premium) FROM premium_transactions)) < 0.5 THEN 0 ELSE 1 END")
    add("Premium reconciliation", "REC-earned", "earned premium: expired = written; cancelled earned + return = written; in force <= written",
        f"SELECT COUNT(*) FROM policies p LEFT JOIN cancellations c ON c.policy_id = p.policy_id JOIN (SELECT policy_id, SUM(earned_premium) AS ep FROM earned_premium_monthly GROUP BY policy_id) e ON e.policy_id = p.policy_id WHERE (p.policy_status = 'Expired' AND ABS(e.ep - p.written_premium) > {TOL}) OR (p.policy_status = 'Cancelled' AND ABS(e.ep + c.return_premium - p.written_premium) > {TOL}) OR (p.policy_status = 'In Force' AND (e.ep > p.written_premium + {TOL} OR e.ep <= 0))")
    add("Premium reconciliation", "REC-earned-coverage", "every policy has earned premium rows", "SELECT COUNT(*) FROM policies p LEFT JOIN (SELECT DISTINCT policy_id FROM earned_premium_monthly) e ON e.policy_id = p.policy_id WHERE e.policy_id IS NULL")
    add("Claims payment reconciliation", "REC-snap-latest-paid", "latest snapshot paid_to_date = sum of PAYMENT transactions (per claim)",
        f"SELECT COUNT(*) FROM claim_reserve_snapshots s JOIN (SELECT claim_id, SUM(paid_amount) AS p FROM claims_transactions GROUP BY claim_id) t ON t.claim_id = s.claim_id WHERE s.snapshot_date = '{ASOF}' AND ABS(s.paid_to_date - t.p) > 0.005")
    add("Claims payment reconciliation", "REC-snap-every-qtr", "snapshot totals tie to transactions at every quarter-end (paid and reserve)",
        "SELECT COUNT(*) FROM (SELECT snapshot_date, SUM(paid_to_date) AS sp, SUM(case_reserve) AS sr FROM claim_reserve_snapshots GROUP BY snapshot_date) a JOIN (SELECT d.snapshot_date, SUM(t.paid_amount) AS tp, SUM(t.reserve_change) AS tr FROM (SELECT DISTINCT snapshot_date FROM claim_reserve_snapshots) d JOIN claims_transactions t ON t.transaction_date <= d.snapshot_date GROUP BY d.snapshot_date) b ON a.snapshot_date = b.snapshot_date WHERE ABS(a.sp - b.tp) > 0.5 OR ABS(a.sr - b.tr) > 0.5")
    add("Reserve reconciliation", "REC-snap-incurred", "snapshot incurred = paid + case reserve", "SELECT COUNT(*) FROM claim_reserve_snapshots WHERE ABS(incurred_to_date - (paid_to_date + case_reserve)) > 0.005")
    add("Reserve reconciliation", "REC-snap-latest-reserve", "latest snapshot case reserve = sum of reserve movements",
        f"SELECT COUNT(*) FROM claim_reserve_snapshots s JOIN (SELECT claim_id, SUM(reserve_change) AS r FROM claims_transactions GROUP BY claim_id) t ON t.claim_id = s.claim_id WHERE s.snapshot_date = '{ASOF}' AND ABS(s.case_reserve - t.r) > 0.005")
    add("Reserve reconciliation", "REC-snap-coverage", "claims reported on/before a snapshot date appear on it",
        "SELECT COUNT(*) FROM (SELECT d.snapshot_date, c.claim_id FROM (SELECT DISTINCT snapshot_date FROM claim_reserve_snapshots) d JOIN claims c ON c.report_date <= d.snapshot_date) x LEFT JOIN claim_reserve_snapshots s ON s.claim_id = x.claim_id AND s.snapshot_date = x.snapshot_date WHERE s.claim_id IS NULL")
    add("Reserve reconciliation", "REC-tiv", "property/BOP location TIV = policy exposure x 100",
        "SELECT COUNT(*) FROM locations_exposures l JOIN policies p ON p.policy_id = l.policy_id WHERE p.product_id IN (1,5) AND (l.total_insured_value IS NULL OR ABS(l.total_insured_value - p.exposure_units * 100) > 1)")
    # --- renewals
    add("Renewal consistency", "REN-linkage", "Renewed <=> renewed_policy_id present; not renewed => absent",
        "SELECT COUNT(*) FROM renewals WHERE (renewal_outcome = 'Renewed' AND renewed_policy_id IS NULL) OR (renewal_outcome <> 'Renewed' AND renewed_policy_id IS NOT NULL)")
    add("Renewal consistency", "REN-prior-link", "renewed policy points back to expiring policy and starts on its expiration date",
        "SELECT COUNT(*) FROM renewals r JOIN policies n ON n.policy_id = r.renewed_policy_id JOIN policies o ON o.policy_id = r.expiring_policy_id WHERE n.prior_policy_id <> o.policy_id OR n.effective_date <> o.expiration_date OR n.term_number <> o.term_number + 1 OR n.policy_number <> o.policy_number")
    add("Renewal consistency", "REN-orphan-terms", "every term > 1 is the result of a Renewed record",
        "SELECT COUNT(*) FROM policies p LEFT JOIN renewals r ON r.renewed_policy_id = p.policy_id WHERE p.term_number > 1 AND r.renewal_id IS NULL")
    add("Renewal consistency", "REN-cancelled", "cancelled policies are not renewal-eligible", "SELECT COUNT(*) FROM renewals r JOIN policies p ON p.policy_id = r.expiring_policy_id WHERE p.policy_status = 'Cancelled'")
    add("Renewal consistency", "REN-expiring-premium", "renewal expiring_premium = expiring policy written premium",
        "SELECT COUNT(*) FROM renewals r JOIN policies p ON p.policy_id = r.expiring_policy_id WHERE ABS(r.expiring_premium - p.written_premium) > 0.005")
    add("Renewal consistency", "REN-eligible-coverage", "every expired (non-cancelled) policy has a decided renewal record",
        "SELECT COUNT(*) FROM policies p LEFT JOIN renewals r ON r.expiring_policy_id = p.policy_id WHERE p.policy_status = 'Expired' AND (r.renewal_id IS NULL OR r.renewal_outcome = 'Pending')")
    # --- brokers
    add("Broker relationships", "BRK-appointment", "policy effective inside the broker's appointment window",
        "SELECT COUNT(*) FROM policies p JOIN brokers b ON b.broker_id = p.broker_id WHERE b.appointed_date > p.effective_date OR (b.terminated_date IS NOT NULL AND b.terminated_date <= p.effective_date)")
    add("Broker relationships", "BRK-commission", "commission broker = policy broker", "SELECT COUNT(*) FROM commissions c JOIN policies p ON p.policy_id = c.policy_id WHERE c.broker_id <> p.broker_id")
    add("Broker relationships", "BRK-quote-bound", "bound quote matches bound policy (broker, product, state)",
        "SELECT COUNT(*) FROM quotes q JOIN policies p ON p.policy_id = q.bound_policy_id WHERE q.broker_id <> p.broker_id OR q.product_id <> p.product_id OR q.state_code <> p.state_code")
    add("Broker relationships", "BRK-quote-status", "bound_policy_id present iff quote_status = Bound",
        "SELECT COUNT(*) FROM quotes WHERE (quote_status = 'Bound' AND bound_policy_id IS NULL) OR (quote_status <> 'Bound' AND bound_policy_id IS NOT NULL)")
    # --- product classification
    add("Product classification", "PRD-policy-prefix", "policy_number prefix = product code", "SELECT COUNT(*) FROM policies p JOIN products d ON d.product_id = p.product_id WHERE p.policy_number NOT LIKE d.product_code || '-%'")
    add("Product classification", "PRD-chain-product", "all terms of a policy_number share one product",
        "SELECT COUNT(*) FROM (SELECT policy_number FROM policies GROUP BY policy_number HAVING COUNT(DISTINCT product_id) > 1) x")
    add("Product classification", "PRD-coverage-part", "claim coverage_part valid for the product", f"SELECT COUNT(*) FROM claims c JOIN policies p ON p.policy_id = c.policy_id WHERE {_cov_parts_sql()}")
    add("Product classification", "PRD-loss-category", "payment loss_category valid for the product",
        f"SELECT COUNT(*) FROM claims_transactions t JOIN claims c ON c.claim_id = t.claim_id JOIN policies p ON p.policy_id = c.policy_id WHERE t.transaction_type = 'PAYMENT' AND (t.loss_category IS NULL OR {_loss_cat_sql()})")
    return C


def run_checks(con):
    rows = []
    for cat, cid, desc, sql in build_checks():
        v = con.execute(sql).fetchone()[0] or 0
        rows.append(dict(category=cat, check_id=cid, description=desc, violations=int(v), status="PASS" if int(v) == 0 else "FAIL"))
    return pd.DataFrame(rows)


def write_report(df, path, project_title, raw_log=None, clean_log=None):
    lines = [f"# Data Quality Report - {project_title}", "",
             "All data is **synthetic**. Checks run against the SQLite analytical database built from the PROCESSED layer; "
             "the RAW layer intentionally contains a few documented source-system defects (below) that the cleaning step corrects or flags.", ""]
    n_fail = int((df.status == "FAIL").sum())
    lines += [f"**Result: {len(df) - n_fail} of {len(df)} checks passed; {n_fail} failed.**", ""]
    if raw_log:
        lines += ["## 1. Defects detected in the RAW layer (before cleaning)", "", "| Defect | Records |", "|---|---:|"]
        lines += [f"| {k} | {v:,} |" for k, v in raw_log.get("injected_defects", {}).items()]
        lines += ["", "These were *injected deliberately by the generator* to simulate typical source-system problems; "
                  "they are reported here rather than hidden.", ""]
    if clean_log:
        lines += ["## 2. How each defect was handled (cleaning step)", "", "| Treatment | Records |", "|---|---:|"]
        lines += [f"| {k} | {v:,} |" for k, v in clean_log.items()]
        lines += [""]
    lines += ["## 3. Validation results on the cleaned database", "", "| Category | Check | Violations | Status |", "|---|---|---:|---|"]
    for r in df.itertuples():
        lines.append(f"| {r.category} | {r.description} | {r.violations:,} | {r.status} |")
    lines += ["", "## 4. Known limitations (not defects)", "",
              "- Recent accident periods are **immature**: case-incurred losses exclude IBNR and development, so recent loss ratios are understated.",
              "- Reinsurance data does not exist in this model, so **net** written premium and net loss ratios are not calculated.",
              "- Optional customer attributes that were imputed are flagged (`*_imputed_flag`) and should be excluded from precision-sensitive analysis.",
              "- Quote records for prospects who never became customers have a NULL `customer_id` by design (not an orphan).", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "database", "insurance.sqlite"))
    ap.add_argument("--report", default=None)
    ap.add_argument("--title", default="Commercial Insurance Analytics")
    a = ap.parse_args()
    con = sqlite3.connect(a.db)
    df = run_checks(con)
    con.close()
    pd.set_option("display.width", 200, "display.max_colwidth", 90)
    print(df[["category", "check_id", "violations", "status"]].to_string(index=False))
    print(f"\n{(df.status == 'PASS').sum()}/{len(df)} checks passed")
    if a.report:
        raw_log = clean_log = None
        p1 = os.path.join(ROOT, "data", "raw", "_generation_log.json"); p2 = os.path.join(ROOT, "reports", "cleaning_log.json")
        if os.path.exists(p1):
            raw_log = json.load(open(p1))
        if os.path.exists(p2):
            clean_log = json.load(open(p2))
        write_report(df, a.report, a.title, raw_log, clean_log)
    sys.exit(0 if (df.status == "PASS").all() else 1)


if __name__ == "__main__":
    main()
