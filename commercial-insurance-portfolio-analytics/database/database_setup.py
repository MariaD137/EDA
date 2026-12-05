"""Build the SQLite analytical database from the PROCESSED layer.

    python database/database_setup.py                 # -> database/insurance.sqlite
    python database/database_setup.py --db other.db

Steps: schema -> load tables in dependency order (foreign keys ON) -> calendar + earned premium -> indexes ->
analytical marts (sql/00_marts.sql, SQLite dialect) -> PRAGMA foreign_key_check -> ANALYZE.
"""
import argparse
import os
import sqlite3
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))
from data_generation import earned_premium_monthly  # noqa: E402

LOAD_ORDER = ["products", "states", "industries", "cat_events", "brokers", "customers", "policies", "premium_transactions",
              "commissions", "cancellations", "quotes", "renewals", "locations_exposures", "claims", "claims_transactions",
              "claim_reserve_snapshots", "expenses"]


def build_calendar(start="2018-11-01", end="2025-03-31"):
    d = pd.date_range(start, end, freq="D")
    return pd.DataFrame({
        "calendar_date": d.strftime("%Y-%m-%d"), "year": d.year, "quarter": d.quarter, "month": d.month,
        "month_start": d.to_period("M").to_timestamp().strftime("%Y-%m-%d"), "year_month": d.strftime("%Y-%m"),
        "year_quarter": [f"{y}-Q{q}" for y, q in zip(d.year, d.quarter)], "is_month_end": d.is_month_end.astype(int)})


def read_sql_file(name):
    with open(os.path.join(ROOT, "database", name)) as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "database", "insurance.sqlite"))
    ap.add_argument("--source", default=os.path.join(ROOT, "data", "processed"))
    a = ap.parse_args()
    t0 = time.time()
    if os.path.exists(a.db):
        os.remove(a.db)
    con = sqlite3.connect(a.db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(read_sql_file("schema.sql"))
    counts = {}
    for t in LOAD_ORDER:
        df = pd.read_csv(os.path.join(a.source, t + ".csv"))
        df.to_sql(t, con, if_exists="append", index=False, chunksize=50_000)
        counts[t] = len(df)
    pol = pd.read_csv(os.path.join(a.source, "policies.csv"))
    epm = earned_premium_monthly(pol)
    epm["earned_month"] = pd.to_datetime(epm.earned_month).dt.strftime("%Y-%m-%d")
    epm.to_sql("earned_premium_monthly", con, if_exists="append", index=False, chunksize=100_000)
    counts["earned_premium_monthly"] = len(epm)
    cal = build_calendar()
    cal.to_sql("calendar", con, if_exists="append", index=False)
    counts["calendar"] = len(cal)
    con.executescript(read_sql_file("indexes.sql"))
    sys.path.insert(0, os.path.join(ROOT, "database"))
    import render_sql  # noqa: E402
    render_sql.main()
    import glob
    for marts in sorted(glob.glob(os.path.join(ROOT, "sql", "*marts*.sql"))):
        con.executescript(open(marts).read())
    con.commit()
    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    con.execute("ANALYZE")
    con.close()
    print(f"built {a.db} in {time.time() - t0:.1f}s")
    for k, v in counts.items():
        print(f"  {k:28s}{v:>10,}")
    print(f"foreign_key_check violations: {len(fk)}")
    if fk:
        sys.exit(1)


if __name__ == "__main__":
    main()
