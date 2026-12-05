"""Project 1 analysis: charts + key findings from the SQL result files (reports/sql_results)."""
import json, os, sqlite3
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter
from viz import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "reports", "sql_results")
IMG = os.path.join(ROOT, "images")
os.makedirs(IMG, exist_ok=True)
def q(script, name): return pd.read_csv(os.path.join(R, script, name + ".csv"))
BA = "02_business_analysis"
money = FuncFormatter(lambda v, _: f"${v/1e6:,.0f}M")
F = {}

# 1 GWP & growth ------------------------------------------------------------------------
g = q(BA, "P1_Q01_gwp_by_year")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.bar(g.year, g.gwp, color=BLUE)
for x, v, y in zip(g.year, g.gwp, g.yoy_growth):
    ax.text(x, v, f"${v/1e6:,.0f}M" + ("" if pd.isna(y) else f"\n+{y:.0%}"), ha="center", va="bottom", fontsize=8.5)
ax.yaxis.set_major_formatter(money); ax.set_ylim(0, g.gwp.max() * 1.2)
finish(fig, f"{IMG}/01_gwp_by_year.png", "Gross written premium is still ramping up", "Annual GWP and year-over-year growth (the synthetic carrier is building its commercial book from 2019)")
F["gwp_2024"], F["gwp_total"] = float(g.gwp.iloc[-1]), float(g.gwp.sum())

# 2 combined ratio by product ------------------------------------------------------------
c = q(BA, "P1_Q07_combined_ratio_by_product").sort_values("combined_ratio")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.barh(c.product_name, c.loss_ratio, color=BLUE, label="Loss ratio")
ax.barh(c.product_name, c.expense_ratio, left=c.loss_ratio, color=ORANGE, label="Expense ratio (commission + other)")
ax.axvline(1, color="#333", lw=1, ls="--")
for i, (cr, nm) in enumerate(zip(c.combined_ratio, c.product_name)):
    ax.text(cr + 0.01, i, f"{cr:.1%}", va="center", fontweight="bold", fontsize=9)
ax.set_xlim(0, 1.3); ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/02_combined_ratio_by_product.png", "Commercial Auto drives the underwriting loss", "Combined ratio by line, accident years 2019-2023 (dashed line = 100% break-even)")
F["combined_by_product"] = dict(zip(c.product_name, c.combined_ratio.round(4)))

# 3 combined ratio trend -----------------------------------------------------------------
t = q(BA, "P1_Q08_combined_ratio_trend")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(t.year, t.combined_ratio, marker="o", color=BLUE, lw=2.2, label="Combined")
ax.plot(t.year, t.loss_ratio, marker="o", color=ORANGE, lw=1.6, label="Loss")
ax.plot(t.year, t.expense_ratio, marker="o", color=TEAL, lw=1.6, label="Expense")
ax.axhline(1, color="#333", lw=1, ls="--"); ax.yaxis.set_major_formatter(PercentFormatter(1))
ax.annotate("AY2024 immature:\ncase-incurred only, no IBNR", (2024, t.combined_ratio.iloc[-1]), xytext=(2022.2, 0.8), arrowprops=dict(arrowstyle="->", color="#777"), fontsize=8.5)
ax.legend(loc="center left"); finish(fig, f"{IMG}/03_combined_ratio_trend.png", "Portfolio combined ratio has improved toward break-even", "Combined, loss and expense ratios by calendar/accident year")
F["combined_by_year"] = dict(zip(t.year.astype(int).astype(str), t.combined_ratio.round(4)))

# 4 loss ratio heatmap -------------------------------------------------------------------
l = q(BA, "P1_Q05_loss_ratio_by_product_year").pivot(index="product_name", columns="accident_year", values="loss_ratio")
fig, ax = plt.subplots(figsize=(8, 3.8))
im = ax.imshow(l.values, cmap="RdYlBu_r", vmin=0.4, vmax=0.95, aspect="auto"); ax.grid(False)
ax.set_xticks(range(len(l.columns)), l.columns); ax.set_yticks(range(len(l.index)), l.index)
for i in range(l.shape[0]):
    for j in range(l.shape[1]): ax.text(j, i, f"{l.values[i,j]:.0%}", ha="center", va="center", fontsize=9)
finish(fig, f"{IMG}/04_loss_ratio_heatmap.png", "Loss ratio by line and accident year", "Case-incurred loss ratio; 2024 is immature and 2019 reflects a very small first-year book")

# 5 state profitability ------------------------------------------------------------------
s = q(BA, "P1_Q09_state_profitability_rank").sort_values("combined_ratio")
fig, ax = plt.subplots(figsize=(8, 5.4))
cols = [RED if v > 1.05 else (ORANGE if v > 1 else BLUE) for v in s.combined_ratio]
ax.barh(s.state_code, s.combined_ratio, color=cols); ax.axvline(1, color="#333", lw=1, ls="--"); ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.set_xlim(0.7, 1.4)
ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/05_state_combined_ratio.png", "A few states sit well above break-even", "Combined ratio by state, accident years 2021-2023 (red > 105%, orange 100-105%)")
F["worst_states"] = s.sort_values("combined_ratio", ascending=False).head(3)[["state_code", "combined_ratio"]].to_dict("records")

# 6 pricing adequacy ---------------------------------------------------------------------
p = q(BA, "P1_Q11_pricing_adequacy_by_tier").set_index("risk_tier").loc[["Preferred", "Standard", "Select", "High Hazard"]].reset_index()
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.bar(p.risk_tier, p.loss_ratio, color=[BLUE, BLUE, ORANGE, RED])
for i, (v, pr) in enumerate(zip(p.loss_ratio, p.avg_earned_premium_per_policy_year)): ax.text(i, v + 0.01, f"{v:.0%}\n${pr:,.0f}/policy-yr", ha="center", fontsize=8.5)
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_ylim(0, 1.15); ax.grid(axis="x", visible=False)
finish(fig, f"{IMG}/06_pricing_adequacy_by_tier.png", "Tier pricing does not differentiate risk enough", "Loss ratio vs average earned premium per policy-year, AY2021-2023")
F["tier_lr"] = dict(zip(p.risk_tier, p.loss_ratio.round(4)))

# 7 concentration ------------------------------------------------------------------------
cn = q(BA, "P1_Q13_geographic_concentration")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.bar(cn.state_code, cn.share, color=BLUE); ax2 = ax.twinx(); ax2.plot(cn.state_code, cn.cumulative_share, color=ORANGE, marker="o"); ax2.grid(False)
ax.yaxis.set_major_formatter(PercentFormatter(1)); ax2.yaxis.set_major_formatter(PercentFormatter(1)); ax2.set_ylim(0, 1.05); ax2.spines["right"].set_visible(True)
finish(fig, f"{IMG}/07_state_concentration.png", f"Geographic concentration: HHI {cn.portfolio_hhi.iloc[0]:.3f}", "2024 GWP share by state (bars) and cumulative share (line)")
F["top5_state_share"] = float(cn.share.head(5).sum()); F["hhi"] = float(cn.portfolio_hhi.iloc[0])

# 8 indicated rate change ----------------------------------------------------------------
r = q(BA, "P1_Q12_indicated_rate_change").sort_values("indicated_rate_change")
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.barh(r.product_name, r.indicated_rate_change, color=[RED if v > 0.05 else (ORANGE if v > 0 else BLUE) for v in r.indicated_rate_change])
for i, v in enumerate(r.indicated_rate_change): ax.text(v + (0.005 if v >= 0 else -0.005), i, f"{v:+.1%}", va="center", ha="left" if v >= 0 else "right", fontsize=9)
ax.axvline(0, color="#333", lw=1); ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0)); ax.set_xlim(-0.12, 0.38); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/08_indicated_rate_change.png", "Indicated rate change to reach a 3% margin", "Permissible-loss-ratio method, AY2021-2023, case-incurred (no IBNR, no trend) - directional only")
F["indicated_rate"] = dict(zip(r.product_name, r.indicated_rate_change.round(4)))

# 9 growth vs profitability --------------------------------------------------------------
gq = q(BA, "P1_Q28_growth_vs_profitability_by_state")
fig, ax = plt.subplots(figsize=(8, 4.8))
ax.scatter(gq.growth_2022_to_2024, gq.loss_ratio, s=gq.gwp_2024 / 1.5e5, color=BLUE, alpha=.65)
for _, row in gq.iterrows(): ax.annotate(row.state_code, (row.growth_2022_to_2024, row.loss_ratio), fontsize=8, ha="center", va="center", color="white" if row.gwp_2024 > 1.5e7 else "#222")
ax.axhline(0.65, color="#777", ls="--", lw=1); ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0)); ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
ax.set_xlabel("GWP growth 2022 to 2024"); ax.set_ylabel("Loss ratio AY2021-2023")
finish(fig, f"{IMG}/09_growth_vs_loss_ratio.png", "Growth vs profitability by state", "Bubble size = 2024 GWP; dashed line = 65% loss-ratio guide")
F["corr_growth_lr"] = float(np.corrcoef(gq.growth_2022_to_2024, gq.loss_ratio)[0, 1])

# 10 trailing 12m EP ---------------------------------------------------------------------
tm = q(BA, "P1_Q19_rolling_12m_earned_premium")
fig, ax = plt.subplots(figsize=(8, 3.8)); ax.plot(pd.to_datetime(tm.ym), tm.trailing_12m_ep, color=BLUE, lw=2.2); ax.yaxis.set_major_formatter(money)
finish(fig, f"{IMG}/10_trailing_12m_earned_premium.png", "Trailing 12-month earned premium", "Window-function view of earned premium (2019-2024)")
F["ttm_ep_2024"] = float(tm.trailing_12m_ep.iloc[-1])

# 11 cat zone / broker types -------------------------------------------------------------
bt = q(BA, "P1_Q15_broker_channel_mix")
fig, ax = plt.subplots(figsize=(8, 3.8)); ax.barh(bt.broker_type, bt.share_of_gwp, color=BLUE)
for i, (sh, lr) in enumerate(zip(bt.share_of_gwp, bt.loss_ratio)): ax.text(sh + 0.005, i, f"{sh:.0%} of GWP | LR {lr:.0%}", va="center", fontsize=9)
ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0)); ax.set_xlim(0, 0.7); ax.grid(axis="y", visible=False)
finish(fig, f"{IMG}/11_broker_channel_mix.png", "Broker channel mix and loss ratio", "Share of GWP (AY2021-2023) and loss ratio by broker type")

F["portfolio_lr_21_23"] = float(q(BA, "P1_Q12_indicated_rate_change").pipe(lambda d: np.nan))
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite"))
F["counts"] = {t: int(con.execute(f"select count(*) from {t}").fetchone()[0]) for t in ["customers", "policies", "premium_transactions", "claims", "claims_transactions", "locations_exposures", "brokers", "renewals", "quotes"]}
ay = pd.read_sql("select sum(incurred_loss)/sum(earned_premium) lr, (sum(incurred_loss)+sum(commissions)+sum(other_expenses))/sum(earned_premium) cr from mart_p1_ay_product_state where yr between 2021 and 2023", con).iloc[0]
F["portfolio_lr_21_23"], F["portfolio_cr_21_23"] = float(ay.lr), float(ay.cr)
json.dump(F, open(os.path.join(ROOT, "reports", "key_findings.json"), "w"), indent=2, default=float)
print(json.dumps(F, indent=2, default=float))
