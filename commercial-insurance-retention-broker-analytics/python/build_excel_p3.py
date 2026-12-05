"""Project 3 workbook: renewal-level and broker-year data with live COUNTIFS/SUMIFS analysis, price-band cutoffs and window as inputs."""
import os, sqlite3, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter as L
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xl_helpers as X, kpi_defs, question_bank, dq_checks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite")); wb = Workbook(); wb.remove(wb.active)
rn = pd.read_sql("""SELECT renewal_id, expiry_year, product_name, state_code, industry_name, size_band, risk_tier, broker_type, renewal_outcome, is_eligible, is_renewed, is_insured_declined, is_carrier_nonrenewed,
    ROUND(expiring_premium,2) AS expiring_premium, ROUND(renewal_quoted_premium,2) AS renewal_quoted_premium, ROUND(renewal_premium_change,4) AS renewal_premium_change, prior_claim_count, term_number
    FROM mart_p3_renewal_fact ORDER BY renewal_id""", con)
bk = pd.read_sql("""SELECT b.broker_id, br.broker_name, br.broker_type, br.appointment_tier, b.yr AS year, ROUND(b.written_premium,2) AS written_premium, ROUND(b.earned_premium,2) AS earned_premium, ROUND(b.incurred_loss,2) AS incurred_loss,
    ROUND(b.commission_amount,2) AS commission_amount, b.quotes, b.quotes_bound, b.quotes_declined, b.quotes_quoted_not_bound FROM mart_p3_broker_year b JOIN brokers br ON br.broker_id=b.broker_id WHERE b.yr BETWEEN 2019 AND 2024 ORDER BY 1,5""", con)
co = pd.read_csv(os.path.join(ROOT, "reports", "sql_results", "02_retention_broker_analysis", "P3_Q15_customer_cohort_retention.csv"))
prods = sorted(rn.product_name.unique()); types = sorted(bk.broker_type.unique()); tiers = ["Platinum", "Gold", "Silver", "Bronze"]
X.text_sheet(wb, "README", "Commercial Insurance Customer Retention & Broker Performance - Excel workbook", [
 ("DATA IS SYNTHETIC", "Fictional customers, brokers and renewals generated with a fixed seed. Nothing here describes a real insurer or broker."),
 ("Sheets", "Inputs | Renewal_Analysis | Price_Sensitivity | Broker_Scorecard | Broker_Top50 | Cohort_Retention | Data_Renewals (75,000 rows) | Data_BrokerYear | KPI_Definitions | Question_Bank | DQ_Report"),
 ("Renewal rate", "Renewed / eligible, where eligible = decided outcomes (Renewed + Insured Declined + Carrier Non-Renewed). Pending offers are excluded from the denominator. Mid-term cancellations are a separate KPI."),
 ("Inputs", "Expiry-year window and the two price-change cutoffs (small change / large increase). Yellow cells recalculate every formula."),
 ("Broker loss ratio", "Incurred / earned premium over the window; small brokers are noisy, so see Python credibility weighting (reports/broker_review_list.csv) before acting on any single broker."),
])
wi = wb.create_sheet("Inputs"); X.title(wi, "Inputs (yellow cells are editable)")
for r, (lab, v, f) in enumerate([("First expiry/year", 2021, "0"), ("Last expiry/year", 2023, "0"), ("Small price change below", 0.05, "0.0%"), ("Large increase at or above", 0.15, "0.0%")], start=4):
    wi.cell(row=r, column=1, value=lab).font = Font(bold=True); c = wi.cell(row=r, column=2, value=v); c.fill = X.INPUT; c.number_format = f
wi.column_dimensions["A"].width = 30; wi.column_dimensions["B"].width = 12; FY, LY, SM, LG = "Inputs!$B$4", "Inputs!$B$5", "Inputs!$B$6", "Inputs!$B$7"
wr = wb.create_sheet("Data_Renewals"); X.write_df(wr, rn, fmts={"expiring_premium": "money", "renewal_quoted_premium": "money", "renewal_premium_change": "pct"}, widths={"industry_name": 28, "product_name": 28, "renewal_outcome": 30})
wbk = wb.create_sheet("Data_BrokerYear"); X.write_df(wbk, bk, fmts={c: "money" for c in ["written_premium", "earned_premium", "incurred_loss", "commission_amount"]}, widths={"broker_name": 34, "broker_type": 24})
n = len(rn) + 1; m = len(bk) + 1
Rn = {k: f"Data_Renewals!${c}$2:${c}${n}" for k, c in dict(yr="B", prod="C", state="D", size="F", tier="G", out="I", elig="J", ren="K", dec="L", car="M", prem="N", chg="P", claims="Q", term="R").items()}
Bk = {k: f"Data_BrokerYear!${c}$2:${c}${m}" for k, c in dict(id="A", type="C", tier="D", yr="E", wp="F", ep="G", inc="H", comm="I", q="J", qb="K", qd="L", qn="M").items()}
wrw = f'{Rn["yr"]},">="&{FY},{Rn["yr"]},"<="&{LY}'; bwin = f'{Bk["yr"]},">="&{FY},{Bk["yr"]},"<="&{LY}'

ws = wb.create_sheet("Renewal_Analysis", 2); X.title(ws, "Renewal analysis by product (live formulas)", "Window set on Inputs. Pending offers excluded.")
X.hdr_row(ws, 4, ["Product", "Offers", "Eligible (decided)", "Renewed", "Insured declined", "Carrier non-renewed", "Renewal rate", "Insured-declined rate", "Carrier rate", "Expiring premium (eligible)", "Retained premium %", "Pending offers"])
for i, p in enumerate(prods, start=5):
    ws[f"A{i}"] = p; ws[f"B{i}"] = f'=COUNTIFS({Rn["prod"]},$A{i},{wrw})'; ws[f"C{i}"] = f'=SUMIFS({Rn["elig"]},{Rn["prod"]},$A{i},{wrw})'; ws[f"D{i}"] = f'=SUMIFS({Rn["ren"]},{Rn["prod"]},$A{i},{wrw})'
    ws[f"E{i}"] = f'=SUMIFS({Rn["dec"]},{Rn["prod"]},$A{i},{wrw})'; ws[f"F{i}"] = f'=SUMIFS({Rn["car"]},{Rn["prod"]},$A{i},{wrw})'; ws[f"G{i}"] = f"=IFERROR(D{i}/C{i},0)"; ws[f"H{i}"] = f"=IFERROR(E{i}/C{i},0)"; ws[f"I{i}"] = f"=IFERROR(F{i}/C{i},0)"
    ws[f"J{i}"] = f'=SUMIFS({Rn["prem"]},{Rn["prod"]},$A{i},{Rn["elig"]},1,{wrw})'; ws[f"K{i}"] = f'=IFERROR(SUMIFS({Rn["prem"]},{Rn["prod"]},$A{i},{Rn["ren"]},1,{wrw})/J{i},0)'; ws[f"L{i}"] = f'=COUNTIFS({Rn["prod"]},$A{i},{Rn["out"]},"Pending",{wrw})'
    for col in "GHIK": ws[f"{col}{i}"].number_format = "0.0%"
    ws[f"J{i}"].number_format = X.FMT["money"]
t = 5 + len(prods); ws[f"A{t}"] = "Total"
for col in "BCDEFJL": ws[f"{col}{t}"] = f"=SUM({col}5:{col}{t-1})"
ws[f"G{t}"] = f"=D{t}/C{t}"; ws[f"H{t}"] = f"=E{t}/C{t}"; ws[f"I{t}"] = f"=F{t}/C{t}"; ws[f"K{t}"] = f'=SUMIFS({Rn["prem"]},{Rn["ren"]},1,{wrw})/J{t}'
for col in "GHIK": ws[f"{col}{t}"].number_format = "0.0%"
ws[f"J{t}"].number_format = X.FMT["money"]
for c in range(1, 13): ws.cell(row=t, column=c).font = Font(bold=True); ws.column_dimensions[L(c)].width = 17
ws.column_dimensions["A"].width = 30; ws.freeze_panes = "B5"; ws.conditional_formatting.add(f"G5:G{t-1}", ColorScaleRule(start_type="min", start_color="F8696B", end_type="max", end_color="63BE7B"))
ch = BarChart(); ch.type = "bar"; ch.title = "Renewal rate by product"; ch.add_data(Reference(ws, min_col=7, min_row=4, max_row=t - 1), titles_from_data=True); ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=t - 1)); ch.legend = None; ch.height = 8; ch.width = 18; ws.add_chart(ch, f"A{t+3}")

wp = wb.create_sheet("Price_Sensitivity", 3); X.title(wp, "Price sensitivity (live formulas)", "Renewal rate by renewal premium change band; cutoffs from Inputs")
X.hdr_row(wp, 4, ["Band", "From (>=)", "To (<)", "Eligible terms", "Renewed", "Renewal rate", "Insured-declined rate"])
bands = [("Decrease", -9, 0), ("0 to small cutoff", 0, SM), ("Small cutoff to large cutoff", SM, LG), ("Large cutoff to 30%", LG, 0.3), ("30%+", 0.3, 9)]
for i, (lab, lo, hi) in enumerate(bands, start=5):
    wp[f"A{i}"] = lab; wp[f"B{i}"] = f"={lo}" if not isinstance(lo, str) else f"={lo}"; wp[f"C{i}"] = f"={hi}" if not isinstance(hi, str) else f"={hi}"
    cr = f'{Rn["chg"]},">="&$B{i},{Rn["chg"]},"<"&$C{i},{Rn["elig"]},1'
    wp[f"D{i}"] = f"=COUNTIFS({cr})"; wp[f"E{i}"] = f'=COUNTIFS({cr},{Rn["ren"]},1)'; wp[f"F{i}"] = f"=IFERROR(E{i}/D{i},0)"; wp[f"G{i}"] = f'=IFERROR(COUNTIFS({cr},{Rn["dec"]},1)/D{i},0)'
    for col in "BCFG": wp[f"{col}{i}"].number_format = "0.0%"
wp["A11"] = "Association only: customers who receive large increases also differ in claims, product and tier. See Python model for multi-factor view."; wp["A11"].font = Font(italic=True)
for c in range(1, 8): wp.column_dimensions[L(c)].width = 22
ch = BarChart(); ch.title = "Renewal rate by price band"; ch.add_data(Reference(wp, min_col=6, min_row=4, max_row=9), titles_from_data=True); ch.set_categories(Reference(wp, min_col=1, min_row=5, max_row=9)); ch.legend = None; ch.height = 8; ch.width = 18; wp.add_chart(ch, "A13")

wsc = wb.create_sheet("Broker_Scorecard", 4); X.title(wsc, "Broker scorecard by channel (live formulas)", "Window from Inputs")
X.hdr_row(wsc, 4, ["Broker type", "Written premium", "Earned premium", "Incurred", "Commission", "Loss ratio", "Commission rate", "Quotes", "Bound", "Quote-to-bind", "Decline rate"])
rows = [(t_, "type") for t_ in types] + [(t_, "tier") for t_ in tiers]
for i, (nm, kind) in enumerate(rows, start=5):
    key = Bk[kind]; wsc[f"A{i}"] = nm
    for col, k in zip("BCDE", ["wp", "ep", "inc", "comm"]): wsc[f"{col}{i}"] = f'=SUMIFS({Bk[k]},{key},$A{i},{bwin})'; wsc[f"{col}{i}"].number_format = X.FMT["money"]
    wsc[f"F{i}"] = f"=IFERROR(D{i}/C{i},0)"; wsc[f"G{i}"] = f"=IFERROR(E{i}/B{i},0)"; wsc[f"H{i}"] = f'=SUMIFS({Bk["q"]},{key},$A{i},{bwin})'; wsc[f"I{i}"] = f'=SUMIFS({Bk["qb"]},{key},$A{i},{bwin})'
    wsc[f"J{i}"] = f'=IFERROR(I{i}/(I{i}+SUMIFS({Bk["qn"]},{key},$A{i},{bwin})),0)'; wsc[f"K{i}"] = f'=IFERROR(SUMIFS({Bk["qd"]},{key},$A{i},{bwin})/H{i},0)'
    for col in "FGJK": wsc[f"{col}{i}"].number_format = "0.0%"
wsc[f"A{5+len(types)-0}"].font = Font(bold=True)
wsc.cell(row=5 + len(types), column=13, value="<- rows above: channel; rows below: appointment tier").font = Font(italic=True)
for c in range(1, 12): wsc.column_dimensions[L(c)].width = 17
wsc.column_dimensions["A"].width = 26; wsc.freeze_panes = "B5"

top = bk.groupby(["broker_id", "broker_name", "broker_type", "appointment_tier"]).written_premium.sum().sort_values(ascending=False).head(50).reset_index()
wt = wb.create_sheet("Broker_Top50", 5); X.title(wt, "Top 50 brokers by lifetime written premium (live metrics over the Inputs window)", "Small-premium loss ratios are noisy: read with the Python credibility-weighted list")
X.hdr_row(wt, 4, ["Broker ID", "Broker", "Type", "Tier", "Written premium (window)", "Earned premium", "Incurred", "Commission", "Loss ratio", "Premium after loss & commission", "Flag (LR > 80%)"])
for i, r in enumerate(top.itertuples(), start=5):
    wt[f"A{i}"], wt[f"B{i}"], wt[f"C{i}"], wt[f"D{i}"] = r.broker_id, r.broker_name, r.broker_type, r.appointment_tier
    for col, k in zip("EFGH", ["wp", "ep", "inc", "comm"]): wt[f"{col}{i}"] = f'=SUMIFS({Bk[k]},{Bk["id"]},$A{i},{bwin})'; wt[f"{col}{i}"].number_format = X.FMT["money"]
    wt[f"I{i}"] = f"=IFERROR(G{i}/F{i},0)"; wt[f"I{i}"].number_format = "0.0%"; wt[f"J{i}"] = f"=F{i}-G{i}-H{i}"; wt[f"J{i}"].number_format = X.FMT["money"]; wt[f"K{i}"] = f'=IF(I{i}>0.8,"Review","")'
for c, w in zip(range(1, 12), [10, 34, 24, 10, 20, 18, 16, 16, 12, 22, 14]): wt.column_dimensions[L(c)].width = w
wt.freeze_panes = "C5"; wt.conditional_formatting.add("I5:I54", ColorScaleRule(start_type="num", start_value=0.4, start_color="63BE7B", mid_type="num", mid_value=0.65, mid_color="FFFFFF", end_type="num", end_value=1.0, end_color="F8696B"))

wc = wb.create_sheet("Cohort_Retention", 6); X.title(wc, "Customer cohort retention", "Customers with a policy effective in year (start year + k) / cohort size. Retention is a formula from counts.")
X.hdr_row(wc, 4, ["Cohort year", "Years since start", "Active customers", "Cohort size", "Retention"])
for i, r in enumerate(co.itertuples(), start=5):
    wc[f"A{i}"], wc[f"B{i}"], wc[f"C{i}"], wc[f"D{i}"] = int(r.cohort_year), int(r.years_since_start), int(r.active_customers), int(r.cohort_size); wc[f"E{i}"] = f"=C{i}/D{i}"; wc[f"E{i}"].number_format = "0.0%"
wc.freeze_panes = "A5"; wc.auto_filter.ref = f"A4:E{4+len(co)}"; wc.conditional_formatting.add(f"E5:E{4+len(co)}", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="2E75B6"))
for c in range(1, 6): wc.column_dimensions[L(c)].width = 18
X.text_sheet(wb, "KPI_Definitions", "KPI definitions", kpi_defs.get("p3"), widths=(30, 60, 40, 22, 30, 60), header=kpi_defs.COLS)
X.text_sheet(wb, "Question_Bank", f"Business question bank ({len(question_bank.P3)} questions)", list(question_bank.P3), widths=(6, 80, 70), header=["#", "Question", "Answered by"])
X.dq_sheet(wb, dq_checks.run_checks(con))
out = os.path.join(ROOT, "excel", "P3_Retention_Broker_Analytics.xlsx"); os.makedirs(os.path.dirname(out), exist_ok=True); wb.save(out); X.recalc(out); print("saved", out, os.path.getsize(out) // 1024, "KB")
