"""Load the PROCESSED layer into PostgreSQL (13+) using only the psql client, then create indexes and the analytical marts.

    python database/postgres_setup.py --conninfo "host=localhost port=5432 dbname=insurance user=postgres"
Prereqs: an empty database, psql on PATH, SQLite DB already built (earned_premium_monthly and calendar are exported from it).
"""
import argparse, glob, json, os, sqlite3, subprocess, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "database"))
from database_setup import LOAD_ORDER  # noqa: E402
import render_sql  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--conninfo", required=True); a = ap.parse_args()

def psql(*args):
    r = subprocess.run(["psql", a.conninfo, "-v", "ON_ERROR_STOP=1", *args], capture_output=True, text=True)
    if r.returncode: sys.exit(f"psql failed: {r.stderr.strip()}")
    return r.stdout

psql("-f", os.path.join(ROOT, "database", "schema.sql"))
tmp = os.path.join(ROOT, "data", "processed")
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite"))
for t in ("earned_premium_monthly", "calendar"):
    pd.read_sql(f"SELECT * FROM {t}", con).to_csv(os.path.join(tmp, t + ".csv"), index=False)
for t in LOAD_ORDER + ["earned_premium_monthly", "calendar"]:
    f = os.path.join(tmp, t + ".csv")
    # pandas writes nullable integers as floats ("12.0"); read the header, load into text staging, cast on insert
    cols = pd.read_csv(f, nrows=0).columns.tolist()
    types = {r[0]: r[1] for r in [x.split("|") for x in psql("-At", "-F", "|", "-c", f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name='{t}' AND table_schema='public'").splitlines()]}
    stg = f"stg_{t}"
    psql("-c", f"DROP TABLE IF EXISTS {stg}; CREATE TABLE {stg} (" + ", ".join(f'"{c}" TEXT' for c in cols) + ")")
    psql("-c", f"\\copy {stg} FROM '{f}' WITH (FORMAT csv, HEADER true)")
    sel = ", ".join((f'NULLIF("{c}", \'\')::numeric::integer' if types[c] in ("integer", "bigint", "smallint") else f'NULLIF("{c}", \'\')::{ "date" if types[c]=="date" else "numeric" if types[c]=="numeric" else "text"}') if types[c] != "character" and types[c] != "character varying" else f'NULLIF("{c}", \'\')' for c in cols)
    psql("-c", f'INSERT INTO {t} ({", ".join(chr(34)+c+chr(34) for c in cols)}) SELECT {sel} FROM {stg}; DROP TABLE {stg};')
    print("loaded", t, flush=True)
psql("-f", os.path.join(ROOT, "database", "indexes.sql"))
render_sql.main()
for f in sorted(glob.glob(os.path.join(ROOT, "sql", "postgres", "*marts*.sql"))): psql("-f", f)
print("PostgreSQL load complete")
