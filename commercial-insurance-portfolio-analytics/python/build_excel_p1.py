"""Build the Project 1 Excel workbook: live formulas (SUMIFS over flat data sheets), inputs, KPI/DQ/question sheets, charts."""
import os, sqlite3, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xl_helpers as X, kpi_defs, question_bank, dq_checks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite"))
wb = Workbook(); wb.remove(wb.active)

ps = pd.read_sql("""SELECT a.yr AS year, p.product_name, a.state_code, a.written_premium, a.earned_premium, a.incurred_loss, a.paid_loss, a.claim_count,
                    a.commissions, a.other_expenses FROM mart_p1_ay_product_state a JOIN products p ON p.product_id=a.product_id
                    WHERE a.yr BETWEEN 2019 AND 2024 ORDER BY 1,2,3""", con)
seg = pd.read_sql("""SELECT yr AS year, product_name, state_code, industry_name, hazard_group, risk_tier, SUM(written_premium) AS written_premium,
                     SUM(earned_premium) AS earned_premium, SUM(incurred_loss) AS incurred_loss, SUM(claim_count) AS claim_count, SUM(earned_policy_years) AS earned_policy_years
                     FROM mart_p1_ay_segment WHERE yr BETWEEN 2019 AND 2024 GROUP BY 1,2,3,4,5,6 ORDER BY 1,2,3,4,6""", con)
for d in (ps, seg):
    for c in d.columns:
        if d[c].dtype.kind == "f": d[c] = d[c].round(2)

# ---- README -----------------------------------------------------------------------------------------
ws = X.text_sheet(wb, "README", "Commercial Insurance Portfolio & Profitability Analytics - Excel workbook", [
 ("Purpose", "Portfolio profitability model for a fictional commercial P&C carrier. Change the yellow input cells on 'Inputs' and every analysis sheet recalculates."),
 ("DATA IS SYNTHETIC", "All names, premiums, claims and results are fictional, generated with a fixed seed. Nothing here is real insurance data or company performance."),
 ("Sheets", "Inputs | Product_Profitability | Year_Trend | State_Profitability | Industry_Loss_Ratio | Tier_Pricing | Data_ProductState | Data_Segment | KPI_Definitions | Question_Bank | DQ_Report"),
 ("How formulas work", "Analysis sheets use SUMIFS over the flat Data_ sheets (pivot-friendly: one row per year x product x state [x industry x tier]). Ratios divide by EARNED premium."),
 ("Valuation", "2024-12-31. Incurred = paid + case reserves (no IBNR, gross of reinsurance). Accident year 2024 is immature; the default window is AY2021-2023."),
 ("Pivot tables", "Insert > PivotTable on Data_Segment or Data_ProductState (frozen headers, filters on). Create ratios as calculated fields (Incurred/Earned)."),
])
wi = wb.create_sheet("Inputs"); X.title(wi, "Inputs (yellow cells are editable)", "Analysis window and pricing assumptions")
for r, (lab, val, fmt) in enumerate([("First accident year", 2021, "0"), ("Last accident year", 2023, "0"), ("Target underwriting margin", 0.03, "0.0%"), ("Loss-ratio guide (flag above)", 0.65, "0.0%"), ("Combined-ratio break-even", 1.0, "0.0%")], start=4):
    wi.cell(row=r, column=1, value=lab).font = Font(bold=True); c = wi.cell(row=r, column=2, value=val); c.fill = X.INPUT; c.number_format = fmt
wi.column_dimensions["A"].width = 34; wi.column_dimensions["B"].width = 14
FY, LY, TM, LRG = "Inputs!$B$4", "Inputs!$B$5", "Inputs!$B$6", "Inputs!$B$7"

# ---- data sheets -------------------------------------------------------------------------------------
wps = wb.create_sheet("Data_ProductState"); X.write_df(wps, ps, fmts={c: "money" for c in ["written_premium", "earned_premium", "incurred_loss", "paid_loss", "commissions", "other_expenses"]} | {"claim_count": "int"})
wsg = wb.create_sheet("Data_Segment"); X.write_df(wsg, seg, fmts={c: "money" for c in ["written_premium", "earned_premium", "incurred_loss"]} | {"claim_count": "int", "earned_policy_years": "dec"}, widths={"industry_name": 30})
nps, nsg = len(ps) + 1, len(seg) + 1
def rng(sheet, col, n): return f"{sheet}!${col}$2:${col}${n}"
PS = {k: rng("Data_ProductState", c, nps) for k, c in dict(year="A", product="B", state="C", wp="D", ep="E", inc="F", paid="G", cc="H", comm="I", exp="J").items()}
SG = {k: rng("Data_Segment", c, nsg) for k, c in dict(year="A", product="B", state="C", ind="D", haz="E", tier="F", wp="G", ep="H", inc="I", cc="J", epy="K").items()}
win = lambda S: f'{S["year"]},">="&{FY},{S["year"]},"<="&{LY}'

# ---- Product_Profitability ---------------------------------------------------------------------------
ws = wb.create_sheet("Product_Profitability", 2); X.title(ws, "Product profitability (live formulas)", "Window set on Inputs. Ratios use earned premium.")
prods = sorted(ps.product_name.unique())
H = ["Product", "Earned premium", "Incurred loss", "Commissions", "Other expenses", "Loss ratio", "Commission ratio", "Other expense ratio", "Expense ratio", "Combined ratio",
     "Underwriting margin", "UW margin % of EP", "Permissible loss ratio", "Indicated rate change", "Flag"]
X.hdr_row(ws, 4, H)
for i, p in enumerate(prods, start=5):
    ws.cell(row=i, column=1, value=p)
    for col, key in zip("BCDE", ["ep", "inc", "comm", "exp"]):
        ws[f"{col}{i}"] = f'=SUMIFS({PS[key]},{PS["product"]},$A{i},{win(PS)})'; ws[f"{col}{i}"].number_format = X.FMT["money"]
    ws[f"F{i}"] = f"=IFERROR(C{i}/B{i},0)"; ws[f"G{i}"] = f"=IFERROR(D{i}/B{i},0)"; ws[f"H{i}"] = f"=IFERROR(E{i}/B{i},0)"
    ws[f"I{i}"] = f"=G{i}+H{i}"; ws[f"J{i}"] = f"=F{i}+I{i}"; ws[f"K{i}"] = f"=B{i}-C{i}-D{i}-E{i}"; ws[f"K{i}"].number_format = X.FMT["money"]
    ws[f"L{i}"] = f"=IFERROR(K{i}/B{i},0)"; ws[f"M{i}"] = f"=1-I{i}-{TM}"; ws[f"N{i}"] = f"=IFERROR(F{i}/M{i}-1,0)"
    ws[f"O{i}"] = f'=IF(J{i}>Inputs!$B$8,"Underwriting loss",IF(F{i}>{LRG},"High loss ratio","OK"))'
    for col in "FGHIJLMN": ws[f"{col}{i}"].number_format = "0.0%"
t = 5 + len(prods); ws.cell(row=t, column=1, value="Total portfolio").font = Font(bold=True)
for col in "BCDE": ws[f"{col}{t}"] = f"=SUM({col}5:{col}{t-1})"; ws[f"{col}{t}"].number_format = X.FMT["money"]
ws[f"F{t}"] = f"=C{t}/B{t}"; ws[f"G{t}"] = f"=D{t}/B{t}"; ws[f"H{t}"] = f"=E{t}/B{t}"; ws[f"I{t}"] = f"=G{t}+H{t}"; ws[f"J{t}"] = f"=F{t}+I{t}"; ws[f"K{t}"] = f"=B{t}-C{t}-D{t}-E{t}"
ws[f"K{t}"].number_format = X.FMT["money"]
for col in "FGHIJ": ws[f"{col}{t}"].number_format = "0.0%"
for c in range(1, 16): ws.cell(row=t, column=c).font = Font(bold=True)
ws.conditional_formatting.add(f"J5:J{t}", CellIsRule(operator="greaterThan", formula=["Inputs!$B$8"], fill=PatternFill("solid", bgColor="FFC7CE", fgColor="FFC7CE")))
ws.column_dimensions["A"].width = 30
for c in range(2, 16): ws.column_dimensions[L(c)].width = 16
ws.freeze_panes = "B5"
ch = BarChart(); ch.type = "bar"; ch.title = "Combined ratio by line"; ch.add_data(Reference(ws, min_col=10, min_row=4, max_row=t - 1), titles_from_data=True)
ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=t - 1)); ch.height = 8; ch.width = 18; ch.legend = None; ws.add_chart(ch, f"A{t+3}")

# ---- Year_Trend ---------------------------------------------------------------------------------------
wy = wb.create_sheet("Year_Trend", 3); X.title(wy, "Portfolio trend by year (all lines)", "AY2024 is immature: case-incurred only")
X.hdr_row(wy, 4, ["Year", "GWP", "YoY GWP growth", "Earned premium", "Incurred loss", "Commissions", "Other expenses", "Loss ratio", "Expense ratio", "Combined ratio", "Maturity"])
for i, y in enumerate(range(2019, 2025), start=5):
    wy[f"A{i}"] = y
    for col, key in zip("BDEFG", ["wp", "ep", "inc", "comm", "exp"]):
        wy[f"{col}{i}"] = f'=SUMIFS({PS[key]},{PS["year"]},$A{i})'; wy[f"{col}{i}"].number_format = X.FMT["money"]
    wy[f"C{i}"] = "" if i == 5 else f"=B{i}/B{i-1}-1"; wy[f"H{i}"] = f"=E{i}/D{i}"; wy[f"I{i}"] = f"=(F{i}+G{i})/D{i}"; wy[f"J{i}"] = f"=H{i}+I{i}"
    wy[f"K{i}"] = "immature" if y == 2024 else "developed"
    for col in "CHIJ": wy[f"{col}{i}"].number_format = "0.0%"
for c in range(1, 12): wy.column_dimensions[L(c)].width = 16
lc = LineChart(); lc.title = "Loss, expense and combined ratio"; lc.height = 8; lc.width = 18
lc.add_data(Reference(wy, min_col=8, max_col=10, min_row=4, max_row=10), titles_from_data=True); lc.set_categories(Reference(wy, min_col=1, min_row=5, max_row=10)); wy.add_chart(lc, "A13")

# ---- State_Profitability -----------------------------------------------------------------------------
wst = wb.create_sheet("State_Profitability", 4); X.title(wst, "State profitability (live formulas)", "Window set on Inputs")
X.hdr_row(wst, 4, ["State", "GWP (last year)", "Share of GWP", "Earned premium", "Incurred loss", "Commissions", "Other expenses", "Loss ratio", "Combined ratio", "UW margin", "Rank (1 = worst CR)"])
states = sorted(ps.state_code.unique()); n0 = 5; n1 = n0 + len(states) - 1
for i, s in enumerate(states, start=n0):
    wst[f"A{i}"] = s
    wst[f"B{i}"] = f'=SUMIFS({PS["wp"]},{PS["state"]},$A{i},{PS["year"]},{LY})'
    wst[f"C{i}"] = f"=B{i}/SUM($B${n0}:$B${n1})"
    for col, key in zip("DEFG", ["ep", "inc", "comm", "exp"]): wst[f"{col}{i}"] = f'=SUMIFS({PS[key]},{PS["state"]},$A{i},{win(PS)})'
    wst[f"H{i}"] = f"=IFERROR(E{i}/D{i},0)"; wst[f"I{i}"] = f"=IFERROR((E{i}+F{i}+G{i})/D{i},0)"; wst[f"J{i}"] = f"=D{i}-E{i}-F{i}-G{i}"
    wst[f"K{i}"] = f"=RANK(I{i},$I${n0}:$I${n1},0)"
    for col in "BDEFGJ": wst[f"{col}{i}"].number_format = X.FMT["money"]
    for col in "CHI": wst[f"{col}{i}"].number_format = "0.0%"
wst.conditional_formatting.add(f"I{n0}:I{n1}", ColorScaleRule(start_type="min", start_color="63BE7B", mid_type="num", mid_value=1, mid_color="FFFFFF", end_type="max", end_color="F8696B"))
for c in range(1, 12): wst.column_dimensions[L(c)].width = 16
wst.freeze_panes = "B5"

# ---- Industry_Loss_Ratio ----------------------------------------------------------------------------
wi2 = wb.create_sheet("Industry_Loss_Ratio", 5); X.title(wi2, "Industry loss ratio (live formulas)", "Window set on Inputs; case-incurred")
X.hdr_row(wi2, 4, ["Industry", "Hazard group", "Earned premium", "Incurred loss", "Claims", "Loss ratio", "vs portfolio (pts)", "Flag"])
inds = seg.drop_duplicates("industry_name")[["industry_name", "hazard_group"]].sort_values("industry_name").values.tolist(); m0 = 5; m1 = m0 + len(inds) - 1
for i, (ind, hz) in enumerate(inds, start=m0):
    wi2[f"A{i}"] = ind; wi2[f"B{i}"] = hz
    wi2[f"C{i}"] = f'=SUMIFS({SG["ep"]},{SG["ind"]},$A{i},{win(SG)})'; wi2[f"D{i}"] = f'=SUMIFS({SG["inc"]},{SG["ind"]},$A{i},{win(SG)})'
    wi2[f"E{i}"] = f'=SUMIFS({SG["cc"]},{SG["ind"]},$A{i},{win(SG)})'; wi2[f"F{i}"] = f"=IFERROR(D{i}/C{i},0)"; wi2[f"G{i}"] = f"=F{i}-SUM($D${m0}:$D${m1})/SUM($C${m0}:$C${m1})"
    wi2[f"H{i}"] = f'=IF(F{i}>{LRG},"Above guide","")'
    for col in "CD": wi2[f"{col}{i}"].number_format = X.FMT["money"]
    for col in "FG": wi2[f"{col}{i}"].number_format = "0.0%"
wi2.conditional_formatting.add(f"F{m0}:F{m1}", ColorScaleRule(start_type="min", start_color="63BE7B", end_type="max", end_color="F8696B"))
wi2.column_dimensions["A"].width = 34
for c in range(2, 9): wi2.column_dimensions[L(c)].width = 16
wi2.freeze_panes = "C5"

# ---- Tier_Pricing -----------------------------------------------------------------------------------
wt = wb.create_sheet("Tier_Pricing", 6); X.title(wt, "Pricing adequacy by risk tier (live formulas)", "Does premium rise with risk? Compare loss ratio and premium per policy-year across tiers")
X.hdr_row(wt, 4, ["Risk tier", "Earned premium", "Incurred loss", "Earned policy-years", "Claims", "Loss ratio", "Avg premium / policy-year", "Claim frequency", "Severity", "Premium relativity vs Preferred", "Loss-cost relativity vs Preferred"])
for i, tr in enumerate(["Preferred", "Standard", "Select", "High Hazard"], start=5):
    wt[f"A{i}"] = tr
    for col, key in zip("BCDE", ["ep", "inc", "epy", "cc"]): wt[f"{col}{i}"] = f'=SUMIFS({SG[key]},{SG["tier"]},$A{i},{win(SG)})'
    wt[f"F{i}"] = f"=C{i}/B{i}"; wt[f"G{i}"] = f"=B{i}/D{i}"; wt[f"H{i}"] = f"=E{i}/D{i}"; wt[f"I{i}"] = f"=C{i}/E{i}"; wt[f"J{i}"] = f"=G{i}/$G$5"; wt[f"K{i}"] = f"=(C{i}/D{i})/($C$5/$D$5)"
    for col in "BCGI": wt[f"{col}{i}"].number_format = X.FMT["money"]
    wt[f"D{i}"].number_format = "#,##0"; wt[f"F{i}"].number_format = "0.0%"; wt[f"H{i}"].number_format = "0.000"
    for col in "JK": wt[f"{col}{i}"].number_format = '0.00"x"'
wt["A10"] = "Reading: if loss-cost relativity (K) exceeds premium relativity (J), the tier is under-priced relative to Preferred."; wt["A10"].font = Font(italic=True)
for c in range(1, 12): wt.column_dimensions[L(c)].width = 18

X.text_sheet(wb, "KPI_Definitions", "KPI definitions", kpi_defs.get("p1"), widths=(30, 60, 40, 22, 30, 60), header=kpi_defs.COLS)
X.text_sheet(wb, "Question_Bank", "Business question bank (50 questions)", [(a, b, c) for a, b, c in question_bank.P1], widths=(6, 80, 70), header=["#", "Question", "Answered by"])
dq = dq_checks.run_checks(con); X.dq_sheet(wb, dq)
out = os.path.join(ROOT, "excel", "P1_Portfolio_Profitability_Analytics.xlsx"); os.makedirs(os.path.dirname(out), exist_ok=True)
wb.save(out); X.recalc(out); print("saved", out, os.path.getsize(out) // 1024, "KB")
