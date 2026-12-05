import glob, json, os
import numpy as np, pandas as pd
from openpyxl import load_workbook
from pptx import Presentation

def sql(root, name): return pd.read_csv(glob.glob(os.path.join(root, "reports", "sql_results", "*", name + ".csv"))[0])

def test_validation_queries_clean(root):
    assert sql(root, "P3_V01_renewal_outcome_consistency").iloc[0, 0] == 0 and sql(root, "P3_V02_eligible_denominator").iloc[0, 0] == 0
    assert (sql(root, "P3_V03_broker_year_conserves_totals").abs() < 0.01).all().all()
    for n in ["P3_V04_commission_broker_matches_policy_broker", "P3_V05_bound_quotes_have_policies"]: assert sql(root, n).iloc[0, 0] == 0
    assert abs(sql(root, "P3_V06_customer_fact_conserves_premium").iloc[0, 0]) < 0.01

def test_renewal_rate_matches_independent_calc(root, con):
    r = pd.read_sql("SELECT renewal_outcome, expiring_policy_id FROM renewals", con); p = pd.read_sql("SELECT policy_id, expiration_date FROM policies", con)
    m = r.merge(p, left_on="expiring_policy_id", right_on="policy_id"); m["y"] = m.expiration_date.str[:4].astype(int); d = m[(m.renewal_outcome != "Pending") & (m.y == 2023)]
    exp = (d.renewal_outcome == "Renewed").mean(); got = sql(root, "P3_Q01_renewal_rates_by_expiry_year").set_index("expiry_year").loc[2023, "renewal_rate"]
    assert abs(exp - got) < 1e-4

def test_rates_sum_to_one(root):
    d = sql(root, "P3_Q01_renewal_rates_by_expiry_year"); assert np.allclose(d.renewal_rate + d.insured_declined_rate + d.carrier_nonrenewal_rate, 1, atol=3e-4)

def test_pending_excluded_from_denominator(con):
    pend = con.execute("SELECT COUNT(*) FROM renewals WHERE renewal_outcome='Pending'").fetchone()[0]; elig = con.execute("SELECT SUM(is_eligible) FROM mart_p3_renewal_fact").fetchone()[0]
    assert pend > 0 and elig == 75000 - pend

def test_price_sensitivity_is_monotone(root):
    d = sql(root, "P3_Q06_price_change_vs_retention"); assert d.renewal_rate.is_monotonic_decreasing

def test_quote_to_bind_excludes_declines(root, con):
    d = sql(root, "P3_Q20_quote_to_bind_by_product_year").iloc[0]
    row = con.execute("SELECT SUM(CASE WHEN quote_status='Bound' THEN 1 ELSE 0 END)*1.0/SUM(CASE WHEN quote_status<>'Declined by Underwriting' THEN 1 ELSE 0 END) FROM quotes q JOIN products p ON p.product_id=q.product_id WHERE p.product_name=? AND substr(quote_date,1,4)=?", (d.product_name, str(int(d.quote_year)))).fetchone()[0]
    assert abs(row - d.quote_to_bind) < 1e-3

def test_broker_concentration_shares_ordered(root):
    d = sql(root, "P3_Q17_broker_concentration").iloc[0]; assert 0 < d.top_10_share < d.top_100_share < d.top_200_share <= 1

def test_cohort_retention_starts_at_100_and_declines(root):
    d = sql(root, "P3_Q15_customer_cohort_retention"); assert (d[d.years_since_start == 0].retention == 1).all()
    for _, g in d.groupby("cohort_year"): assert g.sort_values("years_since_start").retention.is_monotonic_decreasing

def test_broker_credibility_and_models_labelled(root):
    F = json.load(open(os.path.join(root, "reports", "key_findings.json")))
    assert "assumption" in F["broker_credibility"]["note"] and "EXPLORATORY" in F["renewal_model"]["note"]
    assert F["renewal_model"]["results"]["logistic regression"]["auc"] > 0.55
    assert F["broker_credibility"]["sensitivity_flagged_by_K"]["250000"] >= F["broker_credibility"]["sensitivity_flagged_by_K"]["4000000"]
    assert os.path.exists(os.path.join(root, "reports", "broker_review_list.csv")) and os.path.exists(os.path.join(root, "reports", "customer_segments.csv"))

def test_excel_matches_sql_scorecard(root):
    path = os.path.join(root, "excel", "P3_Retention_Broker_Analytics.xlsx"); wf = load_workbook(path); wv = load_workbook(path, data_only=True)
    assert sum(1 for ws in wf for r in ws.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=")) > 200
    for ws in wv:
        if ws.title.startswith("Data_"): continue
        for r in ws.iter_rows():
            for c in r: assert not (isinstance(c.value, str) and c.value[:2] in ("#D", "#N", "#V", "#R")), (ws.title, c.coordinate)
    sc = sql(root, "P3_Q19_broker_type_scorecard").set_index("broker_type"); ws = wv["Broker_Scorecard"]
    for r in range(5, 10):
        t = ws.cell(row=r, column=1).value; assert abs(ws.cell(row=r, column=6).value - sc.loc[t, "loss_ratio"]) < 2e-4, t
    ra = wv["Renewal_Analysis"]; tot = ra.cell(row=10, column=7).value
    q = sql(root, "P3_Q01_renewal_rates_by_expiry_year").set_index("expiry_year"); # window 2021-2023 default
    assert 0.78 < tot < 0.84

def test_question_bank_deck_package(root):
    assert len(pd.read_csv(os.path.join(root, "docs", "question_bank.csv"))) == 50
    p = Presentation(os.path.join(root, "presentation", "P3_Executive_Presentation.pptx")); assert len(p.slides) == 10
    assert "synthetic" in " ".join(sh.text_frame.text for s in p.slides for sh in s.shapes if sh.has_text_frame).lower()
    d = os.path.join(root, "powerbi"); assert open(os.path.join(d, "report_pages.md")).read().count("## Page ") == 5 and len(glob.glob(os.path.join(d, "wireframes", "*.png"))) == 5
