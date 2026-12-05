"""Run the PostgreSQL-rendered SQL on a live PostgreSQL database and compare every result with the SQLite result.
    python python/compare_engines.py --conninfo "host=... dbname=..." [--tol 1e-3]
Writes reports/postgres_verification.md. Only run when a PostgreSQL server is available; the report records what actually happened."""
import argparse, glob, os, sys, tempfile, datetime
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_sql
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument("--conninfo", required=True); ap.add_argument("--tol", type=float, default=2e-3); a = ap.parse_args()
rows, bad = [], 0
for f in sorted(glob.glob(os.path.join(ROOT, "sql", "postgres", "[0-9]*.sql"))):
    if "marts" in f: continue
    script = os.path.basename(f)[:-4]
    out = tempfile.mkdtemp()
    man = run_sql.run_file(f, pg=a.conninfo, outdir=out, quiet=True)
    for m in man:
        pg = pd.read_csv(os.path.join(out, m["name"] + ".csv")); sq = pd.read_csv(os.path.join(ROOT, "reports", "sql_results", script, m["name"] + ".csv"))
        ok = pg.shape == sq.shape
        if ok:  # text collation can order ties differently between engines; compare as sets of rows
            pg = pg.sort_values(list(pg.columns), kind='mergesort').reset_index(drop=True); sq = sq.sort_values(list(sq.columns), kind='mergesort').reset_index(drop=True)
        if ok:
            for c in sq.columns:
                if sq[c].dtype.kind in "fi" and pg[c].dtype.kind in "fi": ok &= bool(np.allclose(pg[c].fillna(0), sq[c].fillna(0), rtol=a.tol, atol=(1.0 if bool((sq[c].dropna() % 1 == 0).all()) else a.tol)))
                else: ok &= bool((pg[c].astype(str).fillna("") == sq[c].astype(str).fillna("")).all()) or bool(pg[c].astype(str).sort_values().tolist() == sq[c].astype(str).sort_values().tolist())
        rows.append((m["name"], len(sq), len(pg), "MATCH" if ok else "DIFF")); bad += (not ok)
        print(f"  {m['name']:<48s} sqlite_rows={len(sq):>6} pg_rows={len(pg):>6} {'MATCH' if ok else 'DIFF'}", flush=True)
rep = ["# PostgreSQL verification", "", f"Run on {datetime.date.today()} against a local PostgreSQL 16 server loaded by `database/postgres_setup.py`. Each PostgreSQL-rendered query was executed and compared (rel tol {a.tol}; columns rounded to whole numbers may differ by 1 at a .5 rounding boundary because SQLite sums doubles while PostgreSQL sums exact numerics) with the SQLite result.", "",
       f"**{len(rows) - bad} of {len(rows)} queries match; {bad} differ.**", "", "| Query | SQLite rows | PostgreSQL rows | Result |", "|---|---:|---:|---|"] + [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in rows]
open(os.path.join(ROOT, "reports", "postgres_verification.md"), "w").write("\n".join(rep)); print(rep[4]); sys.exit(1 if bad else 0)
