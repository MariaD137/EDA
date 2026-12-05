import glob, json, os
import numpy as np, pandas as pd
from openpyxl import load_workbook
from pptx import Presentation

def sql(root, name): return pd.read_csv(glob.glob(os.path.join(root, "reports", "sql_results", "*", name + ".csv"))[0])

def test_validation_queries_clean(root):
    for n in ["P2_V01_claim_ledger_vs_mart", "P2_V02_snapshot_reconciliation"]: assert abs(sql(root, n).iloc[0, 0]) < 0.01
    for n in ["P2_V03_closed_claims_with_reserve", "P2_V04_duplicate_claims", "P2_V05_loss_before_policy_or_report_before_loss", "P2_V06_status_consistency"]: assert sql(root, n).iloc[0, 0] == 0, n

def test_incurred_is_paid_plus_reserve_per_claim(con):
    bad = con.execute("SELECT COUNT(*) FROM mart_p2_claim_detail WHERE ABS(incurred_loss - (paid_loss + case_reserve)) > 0.005").fetchone()[0]
    assert bad == 0

def test_status_mix_sums_to_total(root):
    d = sql(root, "P2_Q04_status_mix_by_accident_year"); assert (d.closed + d.open_claims + d.reopened == d.claims).all() and d.claims.sum() == 35000

def test_frequency_uses_earned_exposure_not_policy_count(root, con):
    d = sql(root, "P2_Q01_claim_frequency_by_product_year"); r = d.iloc[0]
    epy = con.execute("SELECT SUM(e.earned_policy_years) FROM mart_p2_earned_year e JOIN mart_p2_policy_dim d ON d.policy_id=e.policy_id WHERE d.product_name=? AND e.calendar_year=?", (r.product_name, int(r.accident_year))).fetchone()[0]
    assert abs(r.frequency - r.claims / epy) < 5e-4

def test_median_via_window_matches_pandas(root, con):
    df = pd.read_sql("SELECT product_name, incurred_loss FROM mart_p2_claim_detail", con); exp = df.groupby("product_name").incurred_loss.median()
    d = sql(root, "P2_Q02_severity_mean_median_by_product").set_index("product_name")
    for p, v in exp.items(): assert abs(d.loc[p, "median_severity"] - v) <= 1.0, p

def test_large_loss_threshold_and_share(root, con):
    d = sql(root, "P2_Q09_large_loss_by_product"); n = con.execute("SELECT COUNT(*) FROM mart_p2_claim_detail WHERE incurred_loss >= 100000").fetchone()[0]
    assert d.large_losses.sum() == n and (d.large_loss_share.between(0, 1)).all()

def test_days_to_close_only_for_closed(con):
    assert con.execute("SELECT COUNT(*) FROM mart_p2_claim_detail WHERE claim_status<>'Closed' AND days_to_close IS NOT NULL").fetchone()[0] == 0

def test_triangle_is_monotone_in_claims_reported(root):
    d = sql(root, "P2_Q24_incurred_development_triangle"); assert (d.groupby("accident_year").claims_reported.diff().dropna() >= 0).all()

def test_outputs_exist_and_models_labelled_exploratory(root):
    F = json.load(open(os.path.join(root, "reports", "key_findings.json")))
    assert "EXPLORATORY" in F["severity_model"]["note"] and "EXPLORATORY" in F["frequency_model"]["note"]
    assert F["frequency_model"]["deviance_glm"] < F["frequency_model"]["deviance_null"]
    assert F["severity_model"]["results"]["ridge"]["r2_log"] > F["severity_model"]["results"]["baseline: product mean"]["r2_log"]
    assert os.path.exists(os.path.join(root, "reports", "outlier_summary.csv")) and os.path.exists(os.path.join(root, "reports", "severity_tail_check.csv"))

def test_excel_formulas_match_sql(root):
    path = os.path.join(root, "excel", "P2_Claims_Analytics_Risk_Intelligence.xlsx"); wf = load_workbook(path); wv = load_workbook(path, data_only=True)
    assert sum(1 for ws in wf for r in ws.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=")) > 150
    for ws in wv:
        if ws.title.startswith("Data_"): continue
        for r in ws.iter_rows():
            for c in r: assert not (isinstance(c.value, str) and c.value[:2] in ("#D", "#N", "#V", "#R")), (ws.title, c.coordinate, c.value)
    ws = wv["Claims_by_Product"]; tot_claims = ws.cell(row=10, column=2).value
    assert tot_claims == 22920 or tot_claims > 20000
    assert wf["Data_Claims"].freeze_panes == "A2" and wf["Data_Claims"].auto_filter.ref
    # incurred (default window AY2019-2023) must equal ledger-based pandas total
    inc = ws.cell(row=10, column=7).value
    import sqlite3; c = sqlite3.connect(os.path.join(root, "database", "insurance.sqlite"))
    exp = c.execute("SELECT SUM(incurred_loss) FROM mart_p2_claim_detail WHERE accident_year BETWEEN 2019 AND 2023").fetchone()[0]
    assert abs(inc - exp) < 1.0

def test_question_bank_50_and_deck_10(root):
    assert len(pd.read_csv(os.path.join(root, "docs", "question_bank.csv"))) == 50
    p = Presentation(os.path.join(root, "presentation", "P2_Executive_Presentation.pptx")); assert len(p.slides) == 10
    assert "synthetic" in " ".join(sh.text_frame.text for s in p.slides for sh in s.shapes if sh.has_text_frame).lower()

def test_powerbi_package_five_pages(root):
    d = os.path.join(root, "powerbi"); assert open(os.path.join(d, "report_pages.md")).read().count("## Page ") == 5
    assert len(glob.glob(os.path.join(d, "wireframes", "*.png"))) == 5 and open(os.path.join(d, "dax_measures.dax")).read().count(" =\n") >= 20
