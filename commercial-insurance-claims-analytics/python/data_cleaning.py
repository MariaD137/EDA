"""RAW -> PROCESSED layer. Standardises text, flags and (transparently) imputes optional attributes.

Nothing is silently dropped: every correction is counted in reports/cleaning_log.json and surfaced in the
data quality report. Keys, dates and financial amounts are never modified.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def clean(raw_dir=None, out_dir=None, log_path=None):
    raw_dir = raw_dir or os.path.join(ROOT, "data", "raw")
    out_dir = out_dir or os.path.join(ROOT, "data", "processed")
    log_path = log_path or os.path.join(ROOT, "reports", "cleaning_log.json")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    log = {}
    names = [f[:-4] for f in os.listdir(raw_dir) if f.endswith(".csv")]
    tables = {n: pd.read_csv(os.path.join(raw_dir, n + ".csv")) for n in names}

    # ---- customers -----------------------------------------------------------------------------
    c = tables["customers"]
    before = c.state_code.copy()
    c["state_code"] = c.state_code.astype(str).str.strip().str.upper()
    log["customers.state_code standardised (trim + upper-case)"] = int((before != c.state_code).sum())
    ind_med_emp = c.groupby("industry_id").employee_count.transform("median")
    miss_emp = c.employee_count.isna()
    c["employee_imputed_flag"] = miss_emp.astype(int)
    c.loc[miss_emp, "employee_count"] = np.round(ind_med_emp[miss_emp])
    log["customers.employee_count imputed with industry median (flagged)"] = int(miss_emp.sum())
    rev_per_emp = (c.annual_revenue / c.employee_count).groupby(c.industry_id).transform("median")
    miss_rev = c.annual_revenue.isna()
    c["revenue_imputed_flag"] = miss_rev.astype(int)
    c.loc[miss_rev, "annual_revenue"] = np.round(c.loc[miss_rev, "employee_count"] * rev_per_emp[miss_rev], -3)
    log["customers.annual_revenue imputed = employees x industry median revenue/employee (flagged)"] = int(miss_rev.sum())
    c["employee_count"] = c.employee_count.astype(int)
    c["size_band"] = pd.cut(c.employee_count, [-1, 9, 49, 249, 10**9], labels=["Micro", "Small", "Medium", "Large"]).astype(str)
    tables["customers"] = c

    # ---- brokers -------------------------------------------------------------------------------
    b = tables["brokers"]
    before = b.broker_name.copy()
    b["broker_name"] = b.broker_name.str.strip()
    log["brokers.broker_name trimmed"] = int((before != b.broker_name).sum())

    # ---- claims --------------------------------------------------------------------------------
    cl = tables["claims"]
    blank = cl.cause_of_loss.isna() | (cl.cause_of_loss.astype(str).str.strip() == "")
    cl.loc[blank, "cause_of_loss"] = "Unknown"
    log["claims.cause_of_loss blank -> 'Unknown'"] = int(blank.sum())

    for n, df in tables.items():
        df.to_csv(os.path.join(out_dir, n + ".csv"), index=False)
    with open(log_path, "w") as f:
        json.dump(log, f, indent=2)
    return log


if __name__ == "__main__":
    print(json.dumps(clean(), indent=2))
