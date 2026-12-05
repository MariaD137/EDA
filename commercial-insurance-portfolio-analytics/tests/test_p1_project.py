import glob, json, os
import numpy as np, pandas as pd
from openpyxl import load_workbook
from pptx import Presentation

def sql(root, name):
    return pd.read_csv(glob.glob(os.path.join(root, "reports", "sql_results", "*", name + ".csv"))[0])

def test_validation_queries_are_zero(root):
    for n in ["P1_V01_gwp_policies_vs_transactions", "P1_V03_claims_ledger_vs_snapshots"]:
        assert abs(sql(root, n).iloc[0, 0]) < 0.01, n
    assert sql(root, "P1_V02_earned_vs_written_per_policy").iloc[0, 0] == 0
    assert sql(root, "P1_V04_orphan_policies").iloc[0, 0] == 0
    assert (sql(root, "P1_V05_ay_view_vs_base_totals").abs() < 0.05).all().all()

def test_mart_loss_ratio_matches_independent_pandas_calc(root, con):
    """Recompute 2021-2023 loss ratio from base tables with pandas, independent of the SQL marts."""
    claims = pd.read_sql("SELECT claim_id, loss_date FROM claims", con); tx = pd.read_sql("SELECT claim_id, paid_amount, reserve_change FROM claims_transactions", con)
    inc = tx.groupby("claim_id").agg(p=("paid_amount", "sum"), r=("reserve_change", "sum")).sum(axis=1).rename("inc").reset_index()
    cl = claims.merge(inc, on="claim_id"); cl["ay"] = cl.loss_date.str[:4].astype(int)
    ep = pd.read_sql("SELECT earned_month, earned_premium FROM earned_premium_monthly", con); ep["y"] = ep.earned_month.str[:4].astype(int)
    lr_pd = cl[cl.ay.between(2021, 2023)].inc.sum() / ep[ep.y.between(2021, 2023)].earned_premium.sum()
    lr_sql = pd.read_sql("SELECT SUM(incurred_loss)/SUM(earned_premium) FROM mart_p1_ay_product_state WHERE yr BETWEEN 2021 AND 2023", con).iloc[0, 0]
    assert abs(lr_pd - lr_sql) < 1e-9

def test_combined_ratio_is_loss_plus_expense(root):
    d = sql(root, "P1_Q07_combined_ratio_by_product")
    assert np.allclose(d.combined_ratio, d.loss_ratio + d.expense_ratio, atol=2e-4)
    assert np.allclose(d.expense_ratio, d.commission_ratio + d.other_expense_ratio, atol=2e-4)

def test_commercial_auto_is_least_profitable(root):
    d = sql(root, "P1_Q07_combined_ratio_by_product"); assert d.sort_values("combined_ratio").product_name.iloc[-1] == "Commercial Auto"

def test_excel_workbook_formulas_and_values(root):
    path = os.path.join(root, "excel", "P1_Portfolio_Profitability_Analytics.xlsx")
    wf = load_workbook(path); wv = load_workbook(path, data_only=True)
    n_form = sum(1 for ws in wf for r in ws.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("="))
    assert n_form > 300
    for ws in wv:
        if ws.title.startswith("Data_"): continue
        for r in ws.iter_rows():
            for c in r:
                assert not (isinstance(c.value, str) and c.value.startswith("#") and len(c.value) > 1 and c.value[1].isupper()), (ws.title, c.coordinate, c.value)
    assert wf["Data_Segment"].freeze_panes == "A2" and wf["Data_Segment"].auto_filter.ref
    ws = wv["Product_Profitability"]; got = {ws.cell(row=r, column=1).value: ws.cell(row=r, column=14).value for r in range(5, 10)}
    q = sql(root, "P1_Q12_indicated_rate_change").set_index("product_name").indicated_rate_change
    for p, v in q.items(): assert abs(got[p] - v) < 5e-4, p
    assert {"README", "KPI_Definitions", "Question_Bank", "DQ_Report", "Inputs"} <= set(wv.sheetnames)

def test_question_bank_has_50_and_kpi_dictionary(root):
    assert len(pd.read_csv(os.path.join(root, "docs", "question_bank.csv"))) == 50
    assert len(pd.read_csv(os.path.join(root, "docs", "kpi_dictionary.csv"))) >= 15

def test_deck_has_10_slides_and_disclaimer(root):
    p = Presentation(os.path.join(root, "presentation", "P1_Executive_Presentation.pptx")); assert len(p.slides) == 10
    txt = " ".join(sh.text_frame.text for s in p.slides for sh in s.shapes if sh.has_text_frame).lower()
    assert "synthetic" in txt and "fictional" in txt

def test_powerbi_package_contents(root):
    d = os.path.join(root, "powerbi")
    for f in ["dax_measures.dax", "data_model.md", "report_pages.md", "power_query.m", "theme.json", "README.md"]: assert os.path.exists(os.path.join(d, f)), f
    assert open(os.path.join(d, "report_pages.md")).read().count("## Page ") == 4
    assert open(os.path.join(d, "dax_measures.dax")).read().count(" =\n") >= 20
    assert len(glob.glob(os.path.join(d, "wireframes", "*.png"))) == 4
