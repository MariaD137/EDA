"""Tests shared by all three projects: data volume targets, integrity, DQ suite, reconciliation, SQL files, public-source honesty."""
import glob, json, os, re
import pandas as pd
import dq_checks, render_sql, run_sql

TARGETS = {"customers": 40000, "policies": 100000, "premium_transactions": 100000, "claims": 35000, "claims_transactions": 70000, "locations_exposures": 60000, "brokers": 2000, "renewals": 75000}

def test_record_counts_match_targets(con):
    for t, n in TARGETS.items():
        assert con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == n, t

def test_foreign_key_check_clean(con):
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []

def test_all_dq_checks_pass(con):
    df = dq_checks.run_checks(con)
    assert len(df) >= 90
    assert df[df.status == "FAIL"].empty, df[df.status == "FAIL"].to_string()

def test_incurred_equals_paid_plus_reserve_and_snapshot(con):
    led = con.execute("SELECT SUM(paid_amount)+SUM(reserve_change) FROM claims_transactions").fetchone()[0]
    snap = con.execute("SELECT SUM(incurred_to_date) FROM claim_reserve_snapshots WHERE snapshot_date='2024-12-31'").fetchone()[0]
    assert abs(led - snap) < 0.05

def test_earned_never_exceeds_written(con):
    n = con.execute("SELECT COUNT(*) FROM (SELECT p.policy_id FROM policies p JOIN earned_premium_monthly e ON e.policy_id=p.policy_id GROUP BY p.policy_id, p.written_premium HAVING SUM(e.earned_premium) > p.written_premium+0.011)").fetchone()[0]
    assert n == 0

def test_no_negative_reserve_on_closed_claims(con):
    assert con.execute("""SELECT COUNT(*) FROM claims c JOIN (SELECT claim_id, SUM(reserve_change) r FROM claims_transactions GROUP BY claim_id) t ON t.claim_id=c.claim_id
                          WHERE (c.claim_status='Closed' AND ABS(t.r)>0.005) OR t.r < -0.005""").fetchone()[0] == 0

def test_renewal_denominator_excludes_pending_and_cancelled(con, cfg):
    s = cfg["schema"]
    r = con.execute(f"SELECT SUM(is_eligible), SUM(CASE WHEN renewal_outcome='Pending' THEN 1 ELSE 0 END), SUM(CASE WHEN is_eligible=1 AND renewal_outcome='Pending' THEN 1 ELSE 0 END) FROM mart_{s}_renewal_fact").fetchone()
    assert r[0] > 0 and r[1] > 0 and r[2] == 0

def test_templates_render_with_no_leftover_macros(root, cfg):
    render_sql.main()
    for f in glob.glob(os.path.join(root, "sql", "**", "*.sql"), recursive=True):
        if "templates" in f: continue
        assert "{{" not in open(f).read(), f
    assert glob.glob(os.path.join(root, "sql", "postgres", "*.sql"))

def test_every_named_sql_block_executes_and_returns_rows(root, con):
    files = [f for f in sorted(glob.glob(os.path.join(root, "sql", "[0-9]*.sql"))) if "marts" not in f]
    assert files
    n = 0
    for f in files:
        for b in run_sql.parse_blocks(open(f).read()):
            df = pd.read_sql_query(b["sql"], con); assert len(df) >= 1, b["name"]; n += 1
    assert n >= 25

def test_postgres_files_have_no_sqlite_only_functions(root):
    for f in glob.glob(os.path.join(root, "sql", "postgres", "*.sql")):
        t = open(f).read()
        assert "strftime" not in t and "julianday" not in t, f

def test_public_sources_register_does_not_claim_access(root):
    t = open(os.path.join(root, "docs", "public_data_sources.md")).read()
    assert "no external dataset was downloaded" in t.lower() and "not accessed" in t

def test_no_pbix_and_package_is_honest(root):
    assert not glob.glob(os.path.join(root, "**", "*.pbix"), recursive=True)
    assert "was NOT created" in open(os.path.join(root, "powerbi", "README.md")).read()

def test_no_secrets_committed(root):
    pat = re.compile(r"(ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|BEGIN (RSA|OPENSSH) PRIVATE KEY|password\s*=\s*['\"][^'\"]+)")
    for f in glob.glob(os.path.join(root, "**", "*"), recursive=True):
        if os.path.isfile(f) and f.endswith((".py", ".sql", ".md", ".json", ".m", ".dax", ".txt")):
            assert not pat.search(open(f, errors="ignore").read()), f
