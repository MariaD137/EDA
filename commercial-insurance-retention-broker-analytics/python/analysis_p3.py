"""Project 3 analysis: retention & broker charts, cohorts, customer segmentation (k-means), credibility-weighted broker loss ratios, persistence test,
and an EXPLORATORY renewal model (non-production)."""
import json, os, sqlite3, warnings
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from viz import *
warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); IMG = os.path.join(ROOT, "images"); os.makedirs(IMG, exist_ok=True)
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite")); R = os.path.join(ROOT, "reports", "sql_results", "02_retention_broker_analysis")
q = lambda n: pd.read_csv(os.path.join(R, n + ".csv")); F = {}
pct = PercentFormatter(1, decimals=0); money = FuncFormatter(lambda v, _: f"${v/1e6:,.0f}M")
SHORT = {"Business Owners Policy (BOP)": "BOP", "Commercial Auto": "Comm. Auto", "Commercial Property": "Comm. Property", "General Liability": "Gen. Liability", "Workers' Compensation": "Workers' Comp"}

# 1 renewal trend ----------------------------------------------------------------------------------
a = q("P3_Q01_renewal_rates_by_expiry_year"); a = a[a.expiry_year >= 2021]
fig, ax = plt.subplots(figsize=(8, 4.2)); ax.bar(a.expiry_year, a.renewal_rate, color=BLUE, label="Renewed"); ax.bar(a.expiry_year, a.insured_declined_rate, bottom=a.renewal_rate, color=ORANGE, label="Insured declined")
ax.bar(a.expiry_year, a.carrier_nonrenewal_rate, bottom=a.renewal_rate + a.insured_declined_rate, color=GREY, label="Carrier non-renewed")
for x, v in zip(a.expiry_year, a.renewal_rate): ax.text(x, v / 2, f"{v:.1%}", ha="center", color="white", fontweight="bold")
ax.yaxis.set_major_formatter(pct); ax.set_ylim(0, 1.18); ax.legend(ncol=3, loc="upper center", fontsize=8.5)
finish(fig, f"{IMG}/01_renewal_rate_trend.png", "Retention dipped in 2023 and has partly recovered", "Outcome of decided renewal offers by expiry year (Pending excluded)")
F["renewal_rate_by_year"] = dict(zip(a.expiry_year.astype(int).astype(str), a.renewal_rate.round(4)))
# 2 product ---------------------------------------------------------------------------------------
pp = q("P3_Q02_renewal_by_product_year"); w = pp[pp.expiry_year.between(2022, 2024)].groupby("product_name").apply(lambda g: np.average(g.renewal_rate, weights=g.eligible_terms)).sort_values()
fig, ax = plt.subplots(figsize=(8, 3.8)); ax.barh([SHORT[p] for p in w.index], w.values, color=[RED if v < 0.78 else BLUE for v in w.values])
for i, v in enumerate(w.values): ax.text(v + 0.005, i, f"{v:.1%}", va="center")
ax.xaxis.set_major_formatter(pct); ax.set_xlim(0.5, 1); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/02_renewal_by_product.png", "Commercial Auto and Property retain worst", "Renewal rate by line, expiry 2022-2024"); F["renewal_by_product"] = w.round(4).to_dict()
# 3 price sensitivity ------------------------------------------------------------------------------
pc = q("P3_Q06_price_change_vs_retention"); ps = q("P3_Q07_price_sensitivity_by_product")
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2)); axs[0].bar(pc.premium_change_band.str[3:], pc.renewal_rate, color=[BLUE, BLUE, BLUE, ORANGE, RED])
for i, v in enumerate(pc.renewal_rate): axs[0].text(i, v + 0.01, f"{v:.0%}", ha="center")
axs[0].yaxis.set_major_formatter(pct); axs[0].set_ylim(0, 1.05); axs[0].set_title("Renewal rate by renewal premium change"); axs[0].tick_params(axis="x", labelsize=8)
y = np.arange(len(ps)); axs[1].barh(y + .2, ps.renewal_rate_small_change, .4, color=BLUE, label="change < 5%"); axs[1].barh(y - .2, ps.renewal_rate_large_increase, .4, color=RED, label="increase >= 15%")
axs[1].set_yticks(y, [SHORT[p] for p in ps.product_name]); axs[1].xaxis.set_major_formatter(pct); axs[1].set_xlim(0.5, 1); axs[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=8); axs[1].set_title("Price sensitivity by line"); axs[1].grid(axis="y", visible=False)
finish(fig, f"{IMG}/03_price_sensitivity.png", "A 20%+ increase costs ~14 points of retention", "Renewal rate against renewal quoted premium change (association, not causal proof)")
F["renewal_by_price_band"] = dict(zip(pc.premium_change_band, pc.renewal_rate.round(4)))
# 4 claims x price ---------------------------------------------------------------------------------
ci = q("P3_Q09_prior_claim_and_price_interaction"); pv = ci.pivot(index="claim_flag", columns="price_flag", values="renewal_rate")
fig, ax = plt.subplots(figsize=(7.5, 4)); x = np.arange(2); ax.bar(x - .2, pv["<15% change"], .4, color=BLUE, label="<15% change"); ax.bar(x + .2, pv["15%+ increase"], .4, color=RED, label="15%+ increase")
for i, (a_, b_) in enumerate(zip(pv["<15% change"], pv["15%+ increase"])): ax.text(i - .2, a_ + .01, f"{a_:.0%}", ha="center"); ax.text(i + .2, b_ + .01, f"{b_:.0%}", ha="center")
ax.set_xticks(x, pv.index); ax.yaxis.set_major_formatter(pct); ax.set_ylim(0, 1.05); ax.legend(loc="lower right")
finish(fig, f"{IMG}/04_claims_and_price.png", "Claim + big increase is the highest-attrition combination", "Renewal rate by prior claim on expiring term and renewal increase")
F["claim_price"] = {f"{i}|{c}": float(v) for i, r in pv.iterrows() for c, v in r.items()}
pr = q("P3_Q08_prior_claims_vs_renewal"); F["renewal_no_claim"] = float(pr.iloc[0].renewal_rate); F["renewal_one_claim"] = float(pr.iloc[1].renewal_rate)
# 5 reasons ----------------------------------------------------------------------------------------
nr = q("P3_Q10_nonrenewal_reasons").sort_values("terms"); fig, ax = plt.subplots(figsize=(8.5, 4.4)); ax.barh(nr.non_renewal_reason, nr.share_of_nonrenewals, color=[BLUE if "Insured" in o else GREY for o in nr.renewal_outcome])
for i, v in enumerate(nr.share_of_nonrenewals): ax.text(v + .003, i, f"{v:.0%}", va="center", fontsize=9)
ax.xaxis.set_major_formatter(pct); ax.set_xlim(0, .4); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/05_nonrenewal_reasons.png", "Premium increase and competitor moves drive most departures", "Share of non-renewals by reason (blue = insured declined, grey = carrier action)")
F["premium_increase_share_of_nonrenewals"] = float(nr[nr.non_renewal_reason == "Premium Increase"].share_of_nonrenewals.iloc[0])
# 6 cohort heatmap ---------------------------------------------------------------------------------
co = q("P3_Q15_customer_cohort_retention"); hm = co.pivot(index="cohort_year", columns="years_since_start", values="retention")
fig, ax = plt.subplots(figsize=(7.5, 3.8)); im = ax.imshow(hm.values, cmap="Blues", vmin=0.3, vmax=1, aspect="auto"); ax.grid(False); ax.set_xticks(range(hm.shape[1]), hm.columns); ax.set_yticks(range(hm.shape[0]), hm.index)
for i in range(hm.shape[0]):
    for j in range(hm.shape[1]):
        if not np.isnan(hm.values[i, j]): ax.text(j, i, f"{hm.values[i,j]:.0%}", ha="center", va="center", color="white" if hm.values[i, j] > .65 else "#222")
ax.set_xlabel("years since customer start"); ax.set_ylabel("start-year cohort")
finish(fig, f"{IMG}/06_cohort_retention.png", "Cohort retention: share of each cohort still writing a policy", "Customers with a policy effective in the given year / cohort size")
F["cohort_y1_retention"] = {str(int(k)): round(float(v), 4) for k, v in hm[1].dropna().items()}
# 7 broker concentration / pareto ------------------------------------------------------------------
by = pd.read_sql("SELECT broker_id, SUM(written_premium) gwp FROM mart_p3_broker_year WHERE yr BETWEEN 2022 AND 2024 GROUP BY 1 HAVING SUM(written_premium)>0 ORDER BY 2 DESC", con)
cum = by.gwp.cumsum() / by.gwp.sum(); xs = np.arange(1, len(by) + 1) / len(by)
fig, ax = plt.subplots(figsize=(7, 4.4)); ax.plot(xs, cum, color=BLUE, lw=2.5); ax.plot([0, 1], [0, 1], color="#999", ls="--"); ax.xaxis.set_major_formatter(pct); ax.yaxis.set_major_formatter(pct)
for k in (10, 100, 200): ax.scatter(k / len(by), cum.iloc[k - 1], color=ORANGE, zorder=5); ax.annotate(f"top {k}: {cum.iloc[k-1]:.0%}", (k / len(by), cum.iloc[k - 1]), xytext=(k / len(by) + .05, cum.iloc[k - 1] - .09), fontsize=9)
ax.set_xlabel("share of brokers (ranked by premium)"); ax.set_ylabel("cumulative share of GWP")
finish(fig, f"{IMG}/07_broker_concentration.png", "Broker premium is moderately concentrated", "Cumulative GWP share, 2022-2024 (dashed = perfectly even)")
F["top10_share"], F["top100_share"], F["top200_share"], F["brokers_with_premium"] = float(cum.iloc[9]), float(cum.iloc[99]), float(cum.iloc[199]), int(len(by))
# 8 broker credibility ----------------------------------------------------------------------------
bk = pd.read_sql("""SELECT b.broker_id, br.broker_name, br.broker_type, br.appointment_tier, SUM(b.written_premium) gwp, SUM(b.earned_premium) ep, SUM(b.incurred_loss) inc, SUM(b.commission_amount) comm
                    FROM mart_p3_broker_year b JOIN brokers br ON br.broker_id=b.broker_id WHERE b.yr BETWEEN 2021 AND 2023 GROUP BY 1,2,3,4 HAVING SUM(b.earned_premium)>0""", con)
port = bk.inc.sum() / bk.ep.sum(); K = 1_000_000.0; bk["lr"] = bk.inc / bk.ep; bk["z"] = bk.ep / (bk.ep + K); bk["lr_cred"] = bk.z * bk.lr + (1 - bk.z) * port
bk["prod_rank"] = bk.gwp.rank(ascending=False, method="first"); top = bk[bk.prod_rank <= 200].copy(); top["flag"] = top.lr_cred > port + 0.10
fl = top[top.flag].sort_values("lr_cred", ascending=False); fl.head(25).to_csv(os.path.join(ROOT, "reports", "broker_review_list.csv"), index=False)
# sensitivity to K
sens = {}
for k in (250_000, 1_000_000, 4_000_000):
    z = bk.ep / (bk.ep + k); c = z * bk.lr + (1 - z) * port; t = bk.assign(c=c)[bk.prod_rank <= 200]; sens[str(k)] = int((t.c > port + .10).sum())
F["broker_credibility"] = dict(portfolio_lr=round(float(port), 4), K=K, top200_flagged=int(len(fl)), flagged_premium_share_of_top200=round(float(fl.gwp.sum() / top.gwp.sum()), 4), sensitivity_flagged_by_K=sens,
                               note="Z = EP / (EP + K); credibility-weighted LR = Z x broker LR + (1 - Z) x portfolio LR; K is an assumption (documented), not estimated.")
fig, ax = plt.subplots(figsize=(8.2, 4.8)); ax.scatter(top.gwp, top.lr, s=14, color=GREY, alpha=.6, label="observed LR"); ax.scatter(top.gwp, top.lr_cred, s=18, color=BLUE, label="credibility-weighted LR")
ax.scatter(fl.gwp, fl.lr_cred, s=40, color=RED, label="flagged (cred. LR > portfolio + 10 pts)"); ax.axhline(port, color="#333", ls="--", lw=1); ax.axhline(port + .1, color=RED, ls=":", lw=1)
ax.xaxis.set_major_formatter(money); ax.yaxis.set_major_formatter(pct); ax.set_xlabel("GWP 2021-2023"); ax.set_ylabel("loss ratio"); ax.legend(fontsize=8)
finish(fig, f"{IMG}/08_broker_loss_ratio_vs_production.png", "Top-200 producers: credibility weighting separates signal from noise", f"{len(fl)} of the top 200 brokers stay above portfolio LR ({port:.0%}) + 10 pts after shrinkage")
# persistence test: LR in 2019-2021 vs 2022-2024 among brokers with enough premium in both
pa = pd.read_sql("SELECT broker_id, SUM(incurred_loss)/SUM(earned_premium) lr_a, SUM(earned_premium) ep_a FROM mart_p3_broker_year WHERE yr BETWEEN 2019 AND 2021 GROUP BY 1 HAVING SUM(earned_premium)>=250000", con)
pb = pd.read_sql("SELECT broker_id, SUM(incurred_loss)/SUM(earned_premium) lr_b, SUM(earned_premium) ep_b FROM mart_p3_broker_year WHERE yr BETWEEN 2022 AND 2024 GROUP BY 1 HAVING SUM(earned_premium)>=250000", con)
pers = pa.merge(pb, on="broker_id"); r = float(np.corrcoef(pers.lr_a, pers.lr_b)[0, 1]); rs = float(pers[["lr_a", "lr_b"]].rank().corr().iloc[0, 1])
F["broker_persistence"] = dict(brokers=int(len(pers)), pearson=round(r, 3), spearman=round(rs, 3), note="Correlation of broker loss ratio in 2019-21 vs 2022-24 (brokers with >= $250K earned premium in both). Positive = persistent broker quality differences, not just noise. AY2024 immature.")
# 9 broker type / tier -------------------------------------------------------------------------------
tr = q("P3_Q22_broker_tier_performance").set_index("appointment_tier").loc[["Platinum", "Gold", "Silver", "Bronze"]]; cq = q("P3_Q25_broker_commission_vs_quality")
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4)); axs[0].bar(tr.index, tr.loss_ratio, color=[RED, BLUE, BLUE, BLUE]); axs[0].axhline(port, color="#333", ls="--", lw=1); axs[0].yaxis.set_major_formatter(pct); axs[0].set_ylim(0, .85); axs[0].set_title("Loss ratio by appointment tier")
for i, (v, g) in enumerate(zip(tr.loss_ratio, tr.gwp_per_broker)): axs[0].text(i, v + .01, f"{v:.0%}\n${g/1e6:.1f}M/broker", ha="center", fontsize=8.5)
axs[1].bar(["Q1 (low)", "Q2", "Q3", "Q4 (high)"], cq.premium_weighted_loss_ratio, color=BLUE); axs[1].yaxis.set_major_formatter(pct); axs[1].set_ylim(0, .85); axs[1].set_title("Loss ratio by commission-rate quartile")
for i, (v, c) in enumerate(zip(cq.premium_weighted_loss_ratio, cq.avg_commission_rate)): axs[1].text(i, v + .01, f"{v:.0%}\n(comm {c:.1%})", ha="center", fontsize=8.5)
finish(fig, f"{IMG}/09_broker_tier_and_commission.png", "Appointment tier and commission do not reward quality", "Platinum brokers run the highest loss ratio; higher commission goes with higher loss ratio")
F["tier_loss_ratio"] = tr.loss_ratio.round(4).to_dict(); F["commission_quartile_lr"] = cq.premium_weighted_loss_ratio.round(4).tolist()
# 10 pipeline -----------------------------------------------------------------------------------------
pl = q("P3_Q26_pending_renewal_pipeline_at_risk").sort_values("premium_with_large_increase")
fig, ax = plt.subplots(figsize=(8, 3.8)); ax.barh([SHORT[p] for p in pl.product_name], pl.pending_expiring_premium, color=GREY, label="pending expiring premium"); ax.barh([SHORT[p] for p in pl.product_name], pl.premium_with_large_increase, color=RED, label="of which 15%+ increase")
ax.xaxis.set_major_formatter(money); ax.legend(loc="lower right"); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/10_pending_pipeline_at_risk.png", "Retention outreach list: pending renewals with big increases", "Pending offers at 2024-12-31 (outcome not yet known)")
F["pending_premium"] = float(pl.pending_expiring_premium.sum()); F["pending_large_increase_premium"] = float(pl.premium_with_large_increase.sum())
# 11 customer value / quotes -------------------------------------------------------------------------------
cv = q("P3_Q14_customer_value_deciles"); F["top_decile_premium_share"] = float(cv.share_of_premium.iloc[0]); F["top_two_decile_share"] = float(cv.share_of_premium.iloc[:2].sum())
qb = q("P3_Q20_quote_to_bind_by_product_year"); qm = qb[qb.quote_year.between(2021, 2024)].groupby("product_name").apply(lambda g: g.bound.sum() / (g.quotes.sum())).sort_values()
bs = q("P3_Q19_broker_type_scorecard")
F["quote_to_bind_by_type"] = dict(zip(bs.broker_type, bs.quote_to_bind)); F["customers_total"] = int(pd.read_sql("SELECT COUNT(*) FROM customers", con).iloc[0, 0])

# ---- customer segmentation (k-means) --------------------------------------------------------------------------------------
cf = pd.read_sql("""SELECT customer_id, size_band, cohort_year, policy_terms, products_held, lifetime_premium, max_term_number, claims, incurred_loss, terms_in_force, last_expiration, customer_since
                    FROM mart_p3_customer_fact WHERE policy_terms > 0""", con)
cf["active"] = (cf.terms_in_force > 0).astype(int); cf["tenure_years"] = (pd.to_datetime(cf.last_expiration) - pd.to_datetime(cf.customer_since)).dt.days / 365.25
cf["claims_per_term"] = cf.claims / cf.policy_terms; cf["log_premium"] = np.log10(cf.lifetime_premium.clip(lower=1))
feat = ["log_premium", "tenure_years", "claims_per_term", "products_held"]; X = StandardScaler().fit_transform(cf[feat]); sil = {}
rng = np.random.RandomState(7); idx = rng.choice(len(X), 8000, replace=False)
for k in range(3, 7):
    km = KMeans(k, n_init=5, random_state=7).fit(X); sil[k] = float(silhouette_score(X[idx], km.labels_[idx]))
kbest = max(sil, key=sil.get); km = KMeans(kbest, n_init=10, random_state=7).fit(X); cf["segment"] = km.labels_
prof = cf.groupby("segment").agg(customers=("customer_id", "size"), avg_lifetime_premium=("lifetime_premium", "mean"), tenure_years=("tenure_years", "mean"), claims_per_term=("claims_per_term", "mean"),
                                  products_held=("products_held", "mean"), active_share=("active", "mean"), premium_share=("lifetime_premium", "sum")).reset_index(); prof["premium_share"] /= cf.lifetime_premium.sum()
def label(r):
    v = "High-value" if r.avg_lifetime_premium > cf.lifetime_premium.quantile(.75) else ("Low-value" if r.avg_lifetime_premium < cf.lifetime_premium.median() else "Mid-value")
    t = "long-tenure" if r.tenure_years > cf.tenure_years.median() * 1.3 else ("new" if r.tenure_years < cf.tenure_years.median() * .7 else "established")
    c = "claim-heavy" if r.claims_per_term > cf.claims_per_term.quantile(.75) else "low-claim"
    ml = "multi-line" if r.products_held > 1.5 else "single-line"
    return f"{v}, {t}, {ml}, {c}"
prof["label"] = prof.apply(label, axis=1); prof.round(4).to_csv(os.path.join(ROOT, "reports", "customer_segments.csv"), index=False)
F["segmentation"] = dict(k=kbest, silhouette_by_k={str(k): round(v, 3) for k, v in sil.items()}, segments=prof.round(4).to_dict("records"), note="K-means on standardised [log lifetime premium, tenure, claims per term, lines held]; k chosen by silhouette on an 8,000-customer sample; descriptive, not causal.")
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2)); o = prof.sort_values("avg_lifetime_premium"); axs[0].barh(o.label, o.premium_share, color=BLUE); axs[0].xaxis.set_major_formatter(pct); axs[0].set_title("Share of lifetime premium"); axs[0].grid(axis="y", visible=False); axs[0].tick_params(axis="y", labelsize=8)
axs[1].barh(o.label, o.active_share, color=ORANGE); axs[1].xaxis.set_major_formatter(pct); axs[1].set_xlim(0, 1); axs[1].set_title("Share still active at 2024-12-31"); axs[1].grid(axis="y", visible=False); axs[1].set_yticklabels([])
for i, (s, c) in enumerate(zip(o.active_share, o.customers)): axs[1].text(s + .01, i, f"{s:.0%} (n={c:,})", va="center", fontsize=8)
finish(fig, f"{IMG}/11_customer_segments.png", f"{kbest} customer segments (k-means)", "Segments from value, tenure, claims and lines held; active = holds an in-force policy")

# ---- EXPLORATORY renewal model ---------------------------------------------------------------------------------------------
rf = pd.read_sql("""SELECT renewal_id, expiry_year, is_renewed, renewal_premium_change, expiring_premium, prior_claim_count, prior_incurred_loss, product_name, risk_tier, hazard_group, size_band, broker_type, term_number, region, expiring_rate_change_pct
                    FROM mart_p3_renewal_fact WHERE is_eligible=1 AND renewal_quoted_premium IS NOT NULL""", con)
rf["log_exp_prem"] = np.log10(rf.expiring_premium.clip(lower=1)); rf["log_prior_inc"] = np.log10(rf.prior_incurred_loss.clip(lower=0) + 1); rf["expiring_rate_change_pct"] = rf.expiring_rate_change_pct.fillna(0)
cat = ["product_name", "risk_tier", "hazard_group", "size_band", "broker_type", "region"]; num = ["renewal_premium_change", "log_exp_prem", "prior_claim_count", "log_prior_inc", "term_number", "expiring_rate_change_pct"]
tr_, te_ = rf[rf.expiry_year <= 2022], rf[rf.expiry_year >= 2023]
lr = make_pipeline(ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)]), LogisticRegression(max_iter=1000)).fit(tr_[cat + num], tr_.is_renewed)
gb = make_pipeline(ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat)], remainder="passthrough"), HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06, random_state=2)).fit(tr_[cat + num], tr_.is_renewed)
rate0 = float(tr_.is_renewed.mean()); res = {"baseline (constant)": dict(auc=0.5, brier=round(float(brier_score_loss(te_.is_renewed, np.full(len(te_), rate0))), 4))}
for nm, m in [("logistic regression", lr), ("gradient boosting", gb)]:
    p = m.predict_proba(te_[cat + num])[:, 1]; res[nm] = dict(auc=round(float(roc_auc_score(te_.is_renewed, p)), 4), brier=round(float(brier_score_loss(te_.is_renewed, p)), 4))
price_only = LogisticRegression().fit(tr_[["renewal_premium_change"]], tr_.is_renewed); res["price change only"] = dict(auc=round(float(roc_auc_score(te_.is_renewed, price_only.predict_proba(te_[["renewal_premium_change"]])[:, 1])), 4))
F["renewal_model"] = dict(train_n=int(len(tr_)), test_n=int(len(te_)), results=res, note="EXPLORATORY: features are known at offer time (no leakage); train expiry <= 2022, test expiry 2023-2024; latent broker/customer effects are not observable; association only; not a production scoring model.")
pg = te_.assign(p=gb.predict_proba(te_[cat + num])[:, 1]); pg["decile"] = pd.qcut(pg.p, 10, labels=False, duplicates="drop") + 1; cal = pg.groupby("decile").agg(pred=("p", "mean"), actual=("is_renewed", "mean"))
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4)); axs[0].plot(cal.index, cal.pred, marker="o", color=BLUE, label="predicted"); axs[0].plot(cal.index, cal.actual, marker="s", color=ORANGE, label="actual"); axs[0].yaxis.set_major_formatter(pct); axs[0].legend(); axs[0].set_xlabel("predicted-renewal decile (test years 2023-24)"); axs[0].set_title("Calibration")
coef = pd.Series(lr[-1].coef_[0], index=lr[0].get_feature_names_out()); top_c = coef.reindex(coef.abs().sort_values(ascending=False).index).head(8).sort_values()
axs[1].barh([c.replace("c__", "").replace("n__", "") for c in top_c.index], top_c.values, color=[RED if v < 0 else BLUE for v in top_c.values]); axs[1].set_title("Largest logistic coefficients (standardised numerics)"); axs[1].tick_params(axis="y", labelsize=8)
finish(fig, f"{IMG}/12_renewal_model.png", "EXPLORATORY renewal model", f"Out-of-time AUC: logistic {res['logistic regression']['auc']:.3f}, boosting {res['gradient boosting']['auc']:.3f}; price change alone {res['price change only']['auc']:.3f}")
F["renewal_model"]["top_coefficients"] = {k.replace("c__", "").replace("n__", ""): round(float(v), 3) for k, v in top_c.items()}
json.dump(F, open(os.path.join(ROOT, "reports", "key_findings.json"), "w"), indent=2, default=float)
print(json.dumps({k: v for k, v in F.items() if k not in ("segmentation",)}, indent=1, default=float)[:4500]); print(prof.round(3).to_string())
