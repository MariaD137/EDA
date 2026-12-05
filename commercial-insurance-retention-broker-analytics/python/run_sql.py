"""Execute a SQL script made of named query blocks and save every result.

Block format (see sql/*.sql):
    -- name: P1_Q01_gwp_by_line
    -- question: 1. What is the total written premium by commercial line?
    -- kpi: Gross Written Premium
    -- action: ...
    SELECT ...;

    python python/run_sql.py sql/02_business_analysis.sql            # SQLite
    python python/run_sql.py sql/postgres/02_business_analysis.sql --postgres "dbname=insurance"   # psql

Results are written to reports/sql_results/<script>/<name>.csv and a manifest JSON used by the report builders/tests.
"""
import argparse
import csv
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import time

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_blocks(text):
    blocks, cur = [], None
    for line in text.splitlines():
        m = re.match(r"--\s*(name|question|kpi|action|note):\s*(.*)", line)
        if m:
            key, val = m.groups()
            if key == "name":
                cur = {"name": val.strip(), "sql": []}
                blocks.append(cur)
            elif cur is not None and not cur["sql"]:
                cur[key] = val.strip()
            continue
        if cur is not None and not line.strip().startswith("--"):
            cur["sql"].append(line)
    for b in blocks:
        b["sql"] = "\n".join(b["sql"]).strip().rstrip(";").strip()
    return [b for b in blocks if b["sql"]]


def run_sqlite(con, sql):
    return pd.read_sql_query(sql, con)


def run_psql(conn_str, sql):
    p = subprocess.run(["psql", conn_str, "-v", "ON_ERROR_STOP=1", "--csv", "-c", sql], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip())
    return pd.read_csv(io.StringIO(p.stdout))


def run_file(path, db=None, pg=None, outdir=None, quiet=False):
    text = open(path).read()
    blocks = parse_blocks(text)
    script = os.path.splitext(os.path.basename(path))[0]
    outdir = outdir or os.path.join(ROOT, "reports", "sql_results", script)
    os.makedirs(outdir, exist_ok=True)
    con = sqlite3.connect(db or os.path.join(ROOT, "database", "insurance.sqlite")) if not pg else None
    manifest = []
    for b in blocks:
        t0 = time.time()
        df = run_psql(pg, b["sql"]) if pg else run_sqlite(con, b["sql"])
        df.to_csv(os.path.join(outdir, b["name"] + ".csv"), index=False)
        manifest.append({"name": b["name"], "question": b.get("question", ""), "kpi": b.get("kpi", ""), "action": b.get("action", ""),
                         "rows": len(df), "columns": list(df.columns), "seconds": round(time.time() - t0, 2)})
        if not quiet:
            print(f"  {b['name']:<48s} rows={len(df):>6,}  {time.time() - t0:5.1f}s")
    if con:
        con.close()
    with open(os.path.join(outdir, "_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--db", default=None)
    ap.add_argument("--postgres", default=None, help="psql connection string, e.g. 'dbname=insurance'")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    for f in a.files:
        print(f"== {f}")
        run_file(f, db=a.db, pg=a.postgres, outdir=a.out)


if __name__ == "__main__":
    main()
