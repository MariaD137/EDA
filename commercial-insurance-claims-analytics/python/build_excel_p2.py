"""Project 2 workbook: claim-level data + live COUNTIFS/SUMIFS analysis driven by input cells (large-loss threshold, accident-year window, product selector)."""
import os, sqlite3, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xl_helpers as X, kpi_defs, question_bank, dq_checks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite")); wb = Workbook(); wb.remove(wb.active)
cl = pd.read_sql("""SELECT claim_number, product_name, state_code, industry_name, coverage_part, cause_of_loss, accident_year, claim_status, loss_date, report_date, closed_date,
    report_lag_days, days_to_close, ROUND(paid_loss,2) AS paid_loss, ROUND(case_reserve,2) AS case_reserve, ROUND(incurred_loss,2) AS incurred_loss, is_cat, risk_tier, size_band
    FROM mart_p2_claim_detail ORDER BY claim_number""", con)
ex = pd.read_sql("""SELECT d.product_name, e.calendar_year AS year, ROUND(SUM(e.earned_policy_years),2) AS earned_policy_years, ROUND(SUM(e.earned_premium),2) AS earned_premium
    FROM mart_p2_earned_year e JOIN mart_p2_policy_dim d ON d.policy_id=e.policy_id WHERE e.calendar_year BETWEEN 2019 AND 2024 GROUP BY 1,2 ORDER BY 1,2""", con)
dv = pd.read_sql("SELECT accident_year, evaluation_year, ROUND(incurred,2) AS incurred, ROUND(paid,2) AS paid, claims_reported FROM mart_p2_ay_dev ORDER BY 1,2", con)
prods = sorted(cl.product_name.unique()); causes = sorted(cl.cause_of_loss.unique())

X.text_sheet(wb, "README", "Commercial Insurance Claims Analytics & Risk Intelligence - Excel workbook", [
 ("DATA IS SYNTHETIC", "Fictional claims generated with a fixed seed. Nothing here describes a real insurer."),
 ("Sheets", "Inputs | Claims_by_Product | Cause_Analysis | Development | Data_Claims (35,000 rows) | Data_Exposure | Data_Development | KPI_Definitions | Question_Bank | DQ_Report"),
 ("Interactive inputs", "Inputs: accident-year window, large-loss threshold (default $100,000) and the product shown in Cause_Analysis. Change them and all formulas recalculate."),
 ("Basis", "Incurred = paid + case reserve at 2024-12-31 (case-incurred; no IBNR; gross of reinsurance). AY2023-24 are immature; claims reported after the valuation date do not exist in the data."),
 ("Frequency", "Claims per earned policy-year (Data_Exposure), never per written policy."),
 ("Pivot tables", "Insert > PivotTable on Data_Claims (frozen header and filters are set)."),
])
wi = wb.create_sheet("Inputs"); X.title(wi, "Inputs (yellow cells are editable)")
for r, (lab, v, f) in enumerate([("First accident year", 2019, "0"), ("Last accident year", 2023, "0"), ("Large-loss threshold ($)", 100000, "$#,##0"), ("Product for Cause_Analysis", prods[0], "@")], start=4):
    wi.cell(row=r, column=1, value=lab).font = Font(bold=True); c = wi.cell(row=r, column=2, value=v); c.fill = X.INPUT; c.number_format = f
dvv = DataValidation(type="list", formula1='"' + ",".join(prods) + '"', allow_blank=False); wi.add_data_validation(dvv); dvv.add("B7")
wi.column_dimensions["A"].width = 32; wi.column_dimensions["B"].width = 32
FY, LY, THR, SEL = "Inputs!$B$4", "Inputs!$B$5", "Inputs!$B$6", "Inputs!$B$7"

wc = wb.create_sheet("Data_Claims"); X.write_df(wc, cl, fmts={c: "money" for c in ["paid_loss", "case_reserve", "incurred_loss"]}, widths={"industry_name": 28, "cause_of_loss": 26, "coverage_part": 28, "product_name": 28})
we = wb.create_sheet("Data_Exposure"); X.write_df(we, ex, fmts={"earned_premium": "money", "earned_policy_years": "dec"}, widths={"product_name": 28})
wd = wb.create_sheet("Data_Development"); X.write_df(wd, dv, fmts={"incurred": "money", "paid": "money"})
n = len(cl) + 1; C = {k: f"Data_Claims!${c}$2:${c}${n}" for k, c in dict(prod="B", state="C", cov="E", cause="F", ay="G", status="H", lag="L", close="M", paid="N", res="O", inc="P", cat="Q").items()}
E = {k: f"Data_Exposure!${c}$2:${c}${len(ex)+1}" for k, c in dict(prod="A", yr="B", epy="C").items()}
win = f'{C["ay"]},">="&{FY},{C["ay"]},"<="&{LY}'

ws = wb.create_sheet("Claims_by_Product", 2); X.title(ws, "Claims by product (live formulas)", "Window and large-loss threshold set on Inputs")
H = ["Product", "Claims", "Earned policy-years", "Frequency", "Paid", "Case reserve", "Incurred", "Reserve share", "Mean severity", "Large losses", "Large-loss share of $", "Open claims", "Open rate", "Avg report lag (d)", "Avg days to close", "Cat incurred", "Cat share"]
X.hdr_row(ws, 4, H)
for i, p in enumerate(prods, start=5):
    ws[f"A{i}"] = p; ws[f"B{i}"] = f'=COUNTIFS({C["prod"]},$A{i},{win})'
    ws[f"C{i}"] = f'=SUMIFS({E["epy"]},{E["prod"]},$A{i},{E["yr"]},">="&{FY},{E["yr"]},"<="&{LY})'; ws[f"D{i}"] = f"=IFERROR(B{i}/C{i},0)"
    ws[f"E{i}"] = f'=SUMIFS({C["paid"]},{C["prod"]},$A{i},{win})'; ws[f"F{i}"] = f'=SUMIFS({C["res"]},{C["prod"]},$A{i},{win})'; ws[f"G{i}"] = f"=E{i}+F{i}"; ws[f"H{i}"] = f"=IFERROR(F{i}/G{i},0)"; ws[f"I{i}"] = f"=IFERROR(G{i}/B{i},0)"
    ws[f"J{i}"] = f'=COUNTIFS({C["prod"]},$A{i},{win},{C["inc"]},">="&{THR})'; ws[f"K{i}"] = f'=IFERROR(SUMIFS({C["inc"]},{C["prod"]},$A{i},{win},{C["inc"]},">="&{THR})/G{i},0)'
    ws[f"L{i}"] = f'=COUNTIFS({C["prod"]},$A{i},{win},{C["status"]},"<>Closed")'; ws[f"M{i}"] = f"=IFERROR(L{i}/B{i},0)"
    ws[f"N{i}"] = f'=IFERROR(AVERAGEIFS({C["lag"]},{C["prod"]},$A{i},{win}),0)'; ws[f"O{i}"] = f'=IFERROR(AVERAGEIFS({C["close"]},{C["prod"]},$A{i},{win},{C["status"]},"Closed"),0)'
    ws[f"P{i}"] = f'=SUMIFS({C["inc"]},{C["prod"]},$A{i},{win},{C["cat"]},1)'; ws[f"Q{i}"] = f"=IFERROR(P{i}/G{i},0)"
    for col in "EFGIP": ws[f"{col}{i}"].number_format = X.FMT["money"]
    for col in "HKMQ": ws[f"{col}{i}"].number_format = "0.0%"
    ws[f"D{i}"].number_format = "0.000"; ws[f"C{i}"].number_format = "#,##0"; ws[f"N{i}"].number_format = "0.0"; ws[f"O{i}"].number_format = "0"
t = 5 + len(prods); ws[f"A{t}"] = "Total"
for col in "BCEFGJLP": ws[f"{col}{t}"] = f"=SUM({col}5:{col}{t-1})"
ws[f"D{t}"] = f"=B{t}/C{t}"; ws[f"H{t}"] = f"=F{t}/G{t}"; ws[f"I{t}"] = f"=G{t}/B{t}"; ws[f"M{t}"] = f"=L{t}/B{t}"; ws[f"Q{t}"] = f"=P{t}/G{t}"
ws[f"K{t}"] = f'=SUMIFS({C["inc"]},{win},{C["inc"]},">="&{THR})/G{t}'
for col in "EFGIP": ws[f"{col}{t}"].number_format = X.FMT["money"]
for col in "HKMQ": ws[f"{col}{t}"].number_format = "0.0%"
ws[f"D{t}"].number_format = "0.000"
for c in range(1, 18): ws.cell(row=t, column=c).font = Font(bold=True); ws.column_dimensions[L(c)].width = 15
ws.column_dimensions["A"].width = 30; ws.freeze_panes = "B5"
ws.conditional_formatting.add(f"K5:K{t-1}", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="F8696B"))
ch = BarChart(); ch.type = "bar"; ch.title = "Large-loss share of incurred"; ch.add_data(Reference(ws, min_col=11, min_row=4, max_row=t - 1), titles_from_data=True); ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=t - 1)); ch.legend = None; ch.height = 8; ch.width = 18; ws.add_chart(ch, f"A{t+3}")

wca = wb.create_sheet("Cause_Analysis", 3); X.title(wca, "Cause of loss for the product selected on Inputs", "Counts, severity and share of incurred; window and threshold from Inputs"); wca["A3"] = "Product:"; wca["B3"] = f"={SEL}"; wca["B3"].font = Font(bold=True)
X.hdr_row(wca, 5, ["Cause of loss", "Claims", "Incurred", "Mean severity", "Share of incurred", "Large losses"])
for i, c in enumerate(causes, start=6):
    wca[f"A{i}"] = c; wca[f"B{i}"] = f'=COUNTIFS({C["prod"]},{SEL},{C["cause"]},$A{i},{win})'; wca[f"C{i}"] = f'=SUMIFS({C["inc"]},{C["prod"]},{SEL},{C["cause"]},$A{i},{win})'
    wca[f"D{i}"] = f"=IFERROR(C{i}/B{i},0)"; wca[f"E{i}"] = f"=IFERROR(C{i}/SUM($C$6:$C${5+len(causes)}),0)"; wca[f"F{i}"] = f'=COUNTIFS({C["prod"]},{SEL},{C["cause"]},$A{i},{win},{C["inc"]},">="&{THR})'
    for col in "CD": wca[f"{col}{i}"].number_format = X.FMT["money"]
    wca[f"E{i}"].number_format = "0.0%"
wca.conditional_formatting.add(f"E6:E{5+len(causes)}", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="5B9BD5"))
for c in range(1, 7): wca.column_dimensions[L(c)].width = 22
wca.column_dimensions["A"].width = 30; wca.freeze_panes = "B6"

wv = wb.create_sheet("Development", 4); X.title(wv, "Case-incurred development triangle (NOT ultimate)", "Rows = accident year; columns = year-end evaluation; link ratios are successive incurred ratios")
evs = list(range(2019, 2025)); X.hdr_row(wv, 4, ["Accident year"] + [f"Incurred @ {y}" for y in evs])
dr = lambda col: f"Data_Development!${col}$2:${col}${len(dv)+1}"
for i, ay in enumerate(range(2019, 2025), start=5):
    wv[f"A{i}"] = ay
    for j, ev in enumerate(evs, start=2):
        wv.cell(row=i, column=j, value=f'=IF({ev}<$A{i},"",SUMIFS({dr("C")},{dr("A")},$A{i},{dr("B")},{ev}))').number_format = X.FMT["money"]
X.hdr_row(wv, 13, ["Accident year"] + [f"Link {evs[j]}->{evs[j+1]}" for j in range(len(evs) - 1)])
for i, ay in enumerate(range(2019, 2025), start=14):
    wv[f"A{i}"] = ay
    for j in range(len(evs) - 1):
        a, b = L(2 + j), L(3 + j); wv.cell(row=i, column=2 + j, value=f'=IF(OR({b}{i-9}="",{a}{i-9}="",{a}{i-9}=0),"",{b}{i-9}/{a}{i-9})').number_format = "0.000"
wv["A21"] = "Reading: ratios above 1.000 mean case reserves plus payments grew after the first evaluation. Case-incurred development excludes IBNR; it is a diagnostic, not an ultimate-loss projection."; wv["A21"].font = Font(italic=True)
for c in range(1, 8): wv.column_dimensions[L(c)].width = 18

X.text_sheet(wb, "KPI_Definitions", "KPI definitions", kpi_defs.get("p2"), widths=(30, 60, 40, 22, 30, 60), header=kpi_defs.COLS)
X.text_sheet(wb, "Question_Bank", f"Business question bank ({len(question_bank.P2)} questions)", list(question_bank.P2), widths=(6, 80, 70), header=["#", "Question", "Answered by"])
X.dq_sheet(wb, dq_checks.run_checks(con))
out = os.path.join(ROOT, "excel", "P2_Claims_Analytics_Risk_Intelligence.xlsx"); os.makedirs(os.path.dirname(out), exist_ok=True); wb.save(out); X.recalc(out); print("saved", out, os.path.getsize(out) // 1024, "KB")
