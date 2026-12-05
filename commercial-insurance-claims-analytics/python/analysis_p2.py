"""Project 2 analysis: charts, outlier detection, severity-tail checks, time-series decomposition and two EXPLORATORY models (non-production)."""
import json, os, sqlite3, warnings
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor, Ridge
from sklearn.metrics import mean_absolute_error, mean_poisson_deviance, r2_score
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from viz import *
warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); IMG = os.path.join(ROOT, "images"); os.makedirs(IMG, exist_ok=True)
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite"))
R = os.path.join(ROOT, "reports", "sql_results", "02_claims_analysis")
q = lambda n: pd.read_csv(os.path.join(R, n + ".csv"))
cl = pd.read_sql("SELECT * FROM mart_p2_claim_detail", con)
F = {"claims": int(len(cl)), "incurred_total": float(cl.incurred_loss.sum())}
money = FuncFormatter(lambda v, _: f"${v/1e6:,.0f}M")
SHORT = {"Business Owners Policy (BOP)": "BOP", "Commercial Auto": "Comm. Auto", "Commercial Property": "Comm. Property", "General Liability": "Gen. Liability", "Workers' Compensation": "Workers' Comp"}
COL = {SHORT[k]: v for k, v in PRODUCT_COLORS.items()}

# 1 frequency ------------------------------------------------------------------------------------
fq = q("P2_Q01_claim_frequency_by_product_year"); fq = fq[fq.accident_year <= 2023]
fig, ax = plt.subplots(figsize=(8, 4.2))
for p, g in fq.groupby("product_name"): ax.plot(g.accident_year, g.frequency, marker="o", color=PRODUCT_COLORS[p], label=SHORT[p], lw=2)
ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1)); ax.set_ylabel("claims per earned policy-year"); ax.set_xticks(range(2019, 2024))
finish(fig, f"{IMG}/01_frequency_by_product.png", "Claim frequency by line", "Claims per earned policy-year, accident years 2019-2023 (2024 excluded: still being reported)")
# 2 severity mean vs median ----------------------------------------------------------------------
sv = q("P2_Q02_severity_mean_median_by_product").sort_values("mean_severity"); y = np.arange(len(sv))
fig, ax = plt.subplots(figsize=(8, 4.2)); ax.barh(y + 0.2, sv.mean_severity, 0.4, color=BLUE, label="Mean"); ax.barh(y - 0.2, sv.median_severity, 0.4, color=ORANGE, label="Median")
ax.set_yticks(y, [SHORT[p] for p in sv.product_name]); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1e3:,.0f}K")); ax.legend(loc="lower right"); ax.grid(axis="y", visible=False)
for i, (m, d, r) in enumerate(zip(sv.mean_severity, sv.median_severity, sv.mean_to_median)): ax.text(m + 300, i + 0.2, f"{r:.1f}x median", va="center", fontsize=8.5)
finish(fig, f"{IMG}/02_severity_mean_vs_median.png", "Averages hide a heavy tail", "Mean vs median incurred severity per claim; WC mean is ~6x its median")
F["wc_mean_to_median"] = float(sv.set_index("product_name").loc["Workers' Compensation", "mean_to_median"])
# 3 paid vs reserve ------------------------------------------------------------------------------
pr = q("P2_Q03_paid_reserve_incurred_by_product").sort_values("incurred")
fig, ax = plt.subplots(figsize=(8, 4.2)); ax.barh([SHORT[p] for p in pr.product_name], pr.paid, color=BLUE, label="Paid"); ax.barh([SHORT[p] for p in pr.product_name], pr.case_reserve, left=pr.paid, color=ORANGE, label="Case reserve")
for i, s in enumerate(pr.reserve_share_of_incurred): ax.text(pr.incurred.iloc[i] + 3e6, i, f"{s:.0%} reserve", va="center", fontsize=9)
ax.xaxis.set_major_formatter(money); ax.legend(loc="lower right"); ax.grid(axis="y", visible=False); ax.set_xlim(0, pr.incurred.max() * 1.25)
finish(fig, f"{IMG}/03_paid_vs_reserve.png", "General Liability carries the most unpaid exposure", "Incurred = paid + case reserve at 2024-12-31 (case-incurred; no IBNR)")
F["gl_reserve_share"] = float(pr.set_index("product_name").loc["General Liability", "reserve_share_of_incurred"])
# 4 severity distribution (log) ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 4.4)); order = ["Business Owners Policy (BOP)", "Workers' Compensation", "General Liability", "Commercial Auto", "Commercial Property"]
ax.boxplot([np.log10(cl[cl.product_name == p].incurred_loss.clip(lower=1)) for p in order], tick_labels=[SHORT[p] for p in order], showfliers=True, flierprops=dict(marker=".", markersize=2, alpha=.3), medianprops=dict(color=ORANGE, lw=2))
ax.set_yticks([2, 3, 4, 5, 6], ["$100", "$1K", "$10K", "$100K", "$1M"]); ax.axhline(5, color=RED, ls="--", lw=1); ax.text(0.55, 5.05, "$100K large-loss threshold", color=RED, fontsize=8.5)
finish(fig, f"{IMG}/04_severity_distribution.png", "Severity distribution (log scale)", "Incurred per claim by line; points above the box are statistical outliers")
# 5 lag & close -----------------------------------------------------------------------------------
dc = q("P2_Q07_days_to_close_by_product").sort_values("mean_days"); lg = cl.groupby("product_name").report_lag_days.mean()
fig, axs = plt.subplots(1, 2, figsize=(10, 4)); axs[0].barh([SHORT[p] for p in dc.product_name], dc.mean_days, color=BLUE); axs[0].set_title("Mean days to close (closed claims)"); axs[0].grid(axis="y", visible=False)
for i, v in enumerate(dc.mean_days): axs[0].text(v + 3, i, f"{v:.0f}", va="center", fontsize=9)
lgs = lg.loc[dc.product_name]; axs[1].barh([SHORT[p] for p in lgs.index], lgs.values, color=ORANGE); axs[1].set_title("Mean report lag (days)"); axs[1].grid(axis="y", visible=False)
for i, v in enumerate(lgs.values): axs[1].text(v + 0.5, i, f"{v:.0f}", va="center", fontsize=9)
finish(fig, f"{IMG}/05_lag_and_closure.png", "GL is slow to report and slow to close", "Report lag and time-to-close by line")
F["gl_days_to_close"] = float(dc.set_index("product_name").loc["General Liability", "mean_days"]); F["gl_report_lag"] = float(lg["General Liability"])
# 6 large loss ------------------------------------------------------------------------------------
ll = q("P2_Q09_large_loss_by_product").sort_values("large_loss_share")
fig, ax = plt.subplots(figsize=(8, 4)); ax.barh([SHORT[p] for p in ll.product_name], ll.large_loss_share, color=RED)
for i, (s, n, f_) in enumerate(zip(ll.large_loss_share, ll.large_losses, ll.large_loss_frequency)): ax.text(s + 0.005, i, f"{s:.0%} of dollars from {n} claims ({f_:.1%} of claims)", va="center", fontsize=8.5)
ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0)); ax.set_xlim(0, 0.85); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/06_large_loss_share.png", "A few claims carry ~40% of incurred dollars", "Share of incurred from claims >= $100,000")
F["large_loss_share_total"] = float(cl[cl.is_large_loss == 1].incurred_loss.sum() / cl.incurred_loss.sum()); F["large_loss_count"] = int(cl.is_large_loss.sum())
# 7 development ----------------------------------------------------------------------------------
dv = q("P2_Q24_incurred_development_triangle")
fig, ax = plt.subplots(figsize=(8, 4.2))
for ay, g in dv.groupby("accident_year"):
    base = g.incurred.iloc[0]; ax.plot(g.evaluation_year - ay + 1, g.incurred / base, marker="o", label=f"AY{ay}", lw=2)
ax.axhline(1, color="#888", lw=1); ax.set_xlabel("evaluation age (years since start of accident year)"); ax.set_ylabel("case-incurred / first-year-end"); ax.legend(ncol=3, fontsize=8)
finish(fig, f"{IMG}/07_incurred_development.png", "Case-incurred rises 4-8% after the first year-end", "Development of case-incurred by accident year (NOT ultimate: no IBNR)")
d12 = dv.groupby("accident_year").apply(lambda g: g.incurred.iloc[1] / g.incurred.iloc[0] if len(g) > 1 else np.nan).dropna(); F["dev_12_24"] = d12.round(4).to_dict(); F["dev_12_24"] = {str(int(k)): v for k, v in F["dev_12_24"].items()}
# 8 monthly claims + decomposition ----------------------------------------------------------------
m = pd.read_sql("""SELECT accident_month ym, COUNT(*) claims FROM mart_p2_claim_detail GROUP BY 1""", con)
ep = pd.read_sql("SELECT substr(earned_month,1,7) ym, SUM(earned_premium) ep FROM earned_premium_monthly GROUP BY 1", con)
pol = pd.read_sql("SELECT substr(earned_month,1,7) ym, COUNT(*) n_policy_months FROM earned_premium_monthly GROUP BY 1", con)
ts = m.merge(pol, on="ym"); ts = ts[(ts.ym >= "2020-01") & (ts.ym <= "2024-06")].copy(); ts["rate"] = ts.claims / ts.n_policy_months * 1000
ts["trend"] = ts.rate.rolling(12, center=True).mean(); ts["resid"] = ts.rate / ts.trend; ts["moy"] = ts.ym.str[5:].astype(int)
seas = ts.dropna().groupby("moy").resid.mean(); seas = seas / seas.mean()
fig, axs = plt.subplots(1, 2, figsize=(11, 4)); axs[0].plot(pd.to_datetime(ts.ym), ts.rate, color=GREY, lw=1.5, label="monthly"); axs[0].plot(pd.to_datetime(ts.ym), ts.trend, color=BLUE, lw=2.5, label="12-month centred trend")
axs[0].set_title("Claims per 1,000 policy-months"); axs[0].legend()
axs[1].bar(seas.index, seas.values, color=[ORANGE if v > 1.03 else BLUE for v in seas.values]); axs[1].axhline(1, color="#555", lw=1); axs[1].set_xticks(range(1, 13)); axs[1].set_ylim(0.85, 1.12); axs[1].set_title("Seasonal index by calendar month")
finish(fig, f"{IMG}/08_monthly_trend_seasonality.png", "Exposure-adjusted claim rate: trend and seasonality", "Classical decomposition: centred 12-month moving average trend; seasonal index = mean ratio to trend")
F["seasonal_peak_month"] = int(seas.idxmax()); F["seasonal_peak_index"] = float(seas.max()); F["seasonal_low_month"] = int(seas.idxmin()); F["seasonal_low_index"] = float(seas.min())
# 9 open inventory --------------------------------------------------------------------------------
oi = q("P2_Q26_open_inventory_aging")
fig, ax = plt.subplots(figsize=(8, 4)); ax.bar(oi.age_bucket, oi.case_reserve, color=BLUE); ax.yaxis.set_major_formatter(money)
for i, (n, r) in enumerate(zip(oi.open_claims, oi.case_reserve)): ax.text(i, r, f"{n:,} claims", ha="center", va="bottom", fontsize=9)
ax.grid(axis="x", visible=False); finish(fig, f"{IMG}/09_open_inventory_aging.png", "Open inventory: where the case reserve sits", "Outstanding case reserve by claim age at 2024-12-31")
F["open_claims"] = int(oi.open_claims.sum()); F["open_reserve"] = float(oi.case_reserve.sum()); F["old_open_366"] = int(oi[oi.age_bucket == "366+ days"].open_claims.iloc[0])
# 10 WC medical/indemnity + causes ---------------------------------------------------------------
wc = q("P2_Q12_wc_medical_vs_indemnity"); lt = q("P2_Q13_wc_lost_time_vs_medical_only")
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4)); axs[0].bar(wc.accident_year, wc.medical_paid, color=BLUE, label="Medical"); axs[0].bar(wc.accident_year, wc.indemnity_paid, bottom=wc.medical_paid, color=ORANGE, label="Indemnity")
axs[0].yaxis.set_major_formatter(money); axs[0].legend(); axs[0].set_title("WC paid loss: medical vs indemnity")
for x, s, t in zip(wc.accident_year, wc.medical_share, wc.medical_paid + wc.indemnity_paid): axs[0].text(x, t, f"{s:.0%}", ha="center", va="bottom", fontsize=8.5)
axs[1].bar(lt.coverage_part, lt.incurred_share, color=[RED, TEAL]); axs[1].yaxis.set_major_formatter(PercentFormatter(1, decimals=0)); axs[1].set_title("Share of WC incurred")
for i, (s, c) in enumerate(zip(lt.incurred_share, lt.claim_share)): axs[1].text(i, s, f"{s:.0%} of $\n({c:.0%} of claims)", ha="center", va="bottom", fontsize=9)
axs[1].set_ylim(0, 1.05); finish(fig, f"{IMG}/10_workers_comp.png", "Workers' comp: medical drives paid loss, lost-time drives total cost", "Medical share ~60% of paid; lost-time claims are 31% of claims but 86% of incurred")
F["wc_medical_share_2021_24"] = float(wc[wc.accident_year >= 2021].medical_paid.sum() / (wc[wc.accident_year >= 2021].medical_paid.sum() + wc[wc.accident_year >= 2021].indemnity_paid.sum()))
F["wc_lost_time_incurred_share"] = float(lt[lt.coverage_part == "Lost Time"].incurred_share.iloc[0])
# 11 cat -------------------------------------------------------------------------------------------
ce = q("P2_Q17_cat_event_summary").sort_values("incurred")
fig, ax = plt.subplots(figsize=(8, 4.4)); ax.barh(ce.cat_event_code.str.replace("SYN-CAT-", ""), ce.incurred, color=ORANGE)
for i, (n, e) in enumerate(zip(ce.claims, ce.event_type)): ax.text(ce.incurred.iloc[i] + 1e5, i, f"{n} claims - {e}", va="center", fontsize=8)
ax.xaxis.set_major_formatter(money); ax.set_xlim(0, ce.incurred.max() * 1.7); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/11_cat_events.png", "Fictional catastrophe events by incurred", "Synthetic events; not calibrated to real storms")
F["cat_incurred"] = float(ce.incurred.sum()); F["cat_share_of_total"] = float(ce.incurred.sum() / cl.incurred_loss.sum())

# ---- outliers (log-IQR within product + MAD z-score) -------------------------------------------------------------------------
out_rows, flagged = [], []
for p, g in cl.groupby("product_name"):
    lx = np.log(g.incurred_loss.clip(lower=1)); q1, q3 = lx.quantile([.25, .75]); iqr = q3 - q1; hi = q3 + 1.5 * iqr
    med = lx.median(); mad = (lx - med).abs().median() * 1.4826; z = (lx - med) / mad
    f_iqr = lx > hi; f_z = z > 3.5
    out_rows.append(dict(product=p, claims=len(g), iqr_threshold_dollars=round(float(np.exp(hi))), iqr_flagged=int(f_iqr.sum()), iqr_flagged_share_of_incurred=round(float(g[f_iqr].incurred_loss.sum() / g.incurred_loss.sum()), 4),
                         mad_z_flagged=int(f_z.sum()), both=int((f_iqr & f_z).sum()), large_loss_ge_100k=int(g.is_large_loss.sum())))
    flagged.append(g[f_iqr][["claim_number", "product_name", "coverage_part", "cause_of_loss", "state_code", "incurred_loss", "claim_status"]])
out = pd.DataFrame(out_rows); out.to_csv(os.path.join(ROOT, "reports", "outlier_summary.csv"), index=False)
pd.concat(flagged).sort_values("incurred_loss", ascending=False).head(200).to_csv(os.path.join(ROOT, "reports", "outlier_claims_top200.csv"), index=False)
F["outliers"] = out.to_dict("records")
# tail check: lognormal-implied P99 vs empirical, Hill tail index above $100K
tail = []
for p, g in cl.groupby("product_name"):
    lx = np.log(g.incurred_loss.clip(lower=1)); mu, sd = lx.mean(), lx.std(); emp = g.incurred_loss.quantile(.99); imp = float(np.exp(mu + 2.326 * sd))
    big = np.sort(g.incurred_loss[g.incurred_loss >= 100000].values); hill = float(len(big) / np.log(big / 100000).sum()) if len(big) > 10 else np.nan
    tail.append(dict(product=p, empirical_p99=round(float(emp)), lognormal_implied_p99=round(imp), ratio=round(float(emp) / imp, 2), hill_tail_index_100k=round(hill, 2) if hill == hill else None))
pd.DataFrame(tail).to_csv(os.path.join(ROOT, "reports", "severity_tail_check.csv"), index=False); F["tail_check"] = tail

# ---- EXPLORATORY MODEL A: severity (closed claims; time split) -----------------------------------------------------------
closed = cl[cl.claim_status == "Closed"].copy(); closed["y"] = np.log(closed.incurred_loss.clip(lower=1)); closed["loss_month"] = closed.loss_date.str[5:7]
cat_f = ["product_name", "coverage_part", "cause_of_loss", "state_code", "hazard_group", "risk_tier", "size_band", "loss_month"]; num_f = ["report_lag_days", "days_into_term", "is_cat"]
tr, te = closed[closed.accident_year <= 2022], closed[closed.accident_year == 2023]
pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat_f)], remainder="passthrough")
base = tr.groupby("product_name").y.mean(); base_pred = te.product_name.map(base)
ridge = make_pipeline(pre, Ridge(alpha=3.0)).fit(tr[cat_f + num_f], tr.y)
gb = make_pipeline(ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_f)], remainder="passthrough"), HistGradientBoostingRegressor(max_iter=250, learning_rate=0.06, random_state=1)).fit(tr[cat_f + num_f], tr.y)
res = {}
for nm, pred in [("baseline: product mean", base_pred), ("ridge", ridge.predict(te[cat_f + num_f])), ("gradient boosting", gb.predict(te[cat_f + num_f]))]:
    res[nm] = dict(r2_log=round(float(r2_score(te.y, pred)), 4), mae_log=round(float(mean_absolute_error(te.y, pred)), 4))
F["severity_model"] = dict(train_n=int(len(tr)), test_n=int(len(te)), results=res, note="EXPLORATORY: closed claims only (selection bias toward smaller claims in recent years); no hyper-parameter tuning; not for pricing or reserving.")
pt = te.assign(pred=gb.predict(te[cat_f + num_f])); pt["decile"] = pd.qcut(pt.pred, 10, labels=False, duplicates="drop") + 1
cal = pt.groupby("decile").agg(pred=("pred", "mean"), actual=("y", "mean"))
fig, ax = plt.subplots(figsize=(6.5, 4.4)); ax.plot(cal.index, np.exp(cal.pred), marker="o", color=BLUE, label="predicted (geometric mean)"); ax.plot(cal.index, np.exp(cal.actual), marker="s", color=ORANGE, label="actual (geometric mean)")
ax.set_yscale("log"); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}")); ax.set_xlabel("predicted-severity decile (AY2023 closed claims, out of time)"); ax.legend()
finish(fig, f"{IMG}/12_severity_model_calibration.png", "EXPLORATORY severity model: out-of-time calibration", f"Gradient boosting R2 on log severity = {res['gradient boosting']['r2_log']:.2f} vs product-mean baseline {res['baseline: product mean']['r2_log']:.2f}")
# ---- EXPLORATORY MODEL B: frequency (Poisson GLM, exposure weighted) ----------------------------------------------------
pf = pd.read_sql("SELECT product_name, risk_tier, hazard_group, size_band, cat_zone, region, effective_year, earned_policy_years_to_date AS epy, claim_count FROM mart_p2_policy_year_fact WHERE earned_policy_years_to_date > 0.05", con)
pf["y"] = pf.claim_count / pf.epy; trn, tst = pf[pf.effective_year <= 2022], pf[pf.effective_year >= 2023]
fcat = ["product_name", "risk_tier", "hazard_group", "size_band", "cat_zone", "region"]
glm = make_pipeline(ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), fcat)]), PoissonRegressor(alpha=1e-4, max_iter=500)).fit(trn[fcat], trn.y, poissonregressor__sample_weight=trn.epy)
null_rate = np.average(trn.y, weights=trn.epy)
d_null = mean_poisson_deviance(tst.y, np.full(len(tst), null_rate), sample_weight=tst.epy); d_glm = mean_poisson_deviance(tst.y, glm.predict(tst[fcat]).clip(1e-6), sample_weight=tst.epy)
F["frequency_model"] = dict(train_terms=int(len(trn)), test_terms=int(len(tst)), deviance_null=round(float(d_null), 4), deviance_glm=round(float(d_glm), 4), deviance_reduction=round(float(1 - d_glm / d_null), 4),
                            note="EXPLORATORY: Poisson GLM on policy-term frequency with exposure weights; holdout = terms effective 2023+ (claims immature for 2024); not a rating plan.")
names = glm[0].get_feature_names_out(); coef = pd.Series(glm[1].coef_, index=names)
rel = np.exp(coef.filter(like="risk_tier")); rel.index = [i.replace("c__risk_tier_", "") for i in rel.index]; F["tier_frequency_relativities_vs_mean"] = {k: round(float(v), 3) for k, v in rel.items()}
rel_p = np.exp(coef.filter(like="product_name")); rel_p.index = [SHORT.get(i.replace("c__product_name_", ""), i) for i in rel_p.index]
fig, ax = plt.subplots(figsize=(7, 3.6)); ax.barh(rel.index, rel.values / rel.min(), color=BLUE); ax.set_title("Frequency relativity by risk tier (lowest tier = 1.0)")
for i, v in enumerate(rel.values / rel.min()): ax.text(v + 0.02, i, f"{v:.2f}x", va="center"); 
ax.grid(axis="y", visible=False); finish(fig, f"{IMG}/13_frequency_model_tiers.png", "EXPLORATORY frequency model: tier relativities", f"Out-of-time Poisson deviance reduced {F['frequency_model']['deviance_reduction']:.1%} vs a constant-rate model")
json.dump(F, open(os.path.join(ROOT, "reports", "key_findings.json"), "w"), indent=2, default=float)
print(json.dumps({k: v for k, v in F.items() if k not in ("outliers", "tail_check")}, indent=1, default=float))
