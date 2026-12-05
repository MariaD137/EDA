import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pptx_helpers as H
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open(os.path.join(ROOT, "reports", "key_findings.json"))); I = lambda n: os.path.join(ROOT, "images", n)
sm, fm = F["severity_model"]["results"], F["frequency_model"]; tr = F["tier_frequency_relativities_vs_mean"]
p = H.new()
H.title_slide(p, "Commercial Insurance Claims Analytics & Risk Intelligence", "Executive readout: frequency, severity, reserves and tail risk", "Synthetic data (seed 20260131) | valuation 2024-12-31 | case-incurred, no IBNR")
H.content_slide(p, 2, f"35,000 claims, ${F['incurred_total']/1e6:,.0f}M case-incurred: cost is driven by a heavy tail and by unpaid General Liability", [
  f"Tail||: {F['large_loss_count']} claims (2.7%) over $100K produce {F['large_loss_share_total']:.0%} of incurred dollars.",
  f"Skew||: Workers' comp mean severity is {F['wc_mean_to_median']:.1f}x its median; averages mislead.",
  f"Unpaid||: ${F['open_reserve']/1e6:,.0f}M of case reserve on {F['open_claims']:,} open claims; GL is {F['gl_reserve_share']:.0%} unpaid.",
  f"Speed||: GL reports in {F['gl_report_lag']:.0f} days and closes in {F['gl_days_to_close']:.0f}; Auto and Property close in ~2-3 months.",
  "Action||: large-loss management, GL reserve review, targeted loss control on Auto liability and WC lost-time."], I("06_large_loss_share.png"))
H.table_slide(p, 3, "Data and method", ["Item", "Treatment"], [
  ["Data", "Synthetic claims ledger: 35,000 claims, 70,000 ledger transactions, 272,132 quarter-end reserve snapshots"],
  ["Incurred", "Paid + outstanding case reserve (case-incurred). No IBNR, no ultimate, gross of reinsurance"],
  ["Maturity", "AY2023-24 immature (39% of AY2024 claims still open); development shown as case-incurred only"],
  ["Frequency", "Claims per earned policy-year, not per written policy"],
  ["Time to close", "Closed claims only; open claims are censored and excluded"],
  ["Models", "Exploratory and labelled non-production; time-split validation"]], col_w=[2.6, 9.5])
H.content_slide(p, 4, "Frequency is stable; Auto and Workers' comp dominate claim counts", [
  "Auto runs ~0.9 claims per policy-year; WC ~0.6; Property ~0.25; GL ~0.27; BOP ~0.19.", "No upward frequency trend: Auto, Property and WC are flat to slightly lower since 2019; GL edges up (0.24 to 0.29).",
  f"Risk tier matters: High Hazard frequency is ~{tr['High Hazard']/tr['Preferred']:.1f}x Preferred (fitted GLM relativity)."], I("01_frequency_by_product.png"))
H.content_slide(p, 5, f"Severity: mean is {F['wc_mean_to_median']:.0f}x the median in Workers' comp", [
  "Medians sit between $2K (WC) and $7K (Auto); means are $9K-$22K.", "Report median and large-loss share beside every average.", "Outliers (log-IQR) are listed per line in reports/outlier_summary.csv. A single lognormal fits poorly (it overstates P99 by 1.6-8x); above $100K the tail is Pareto-like (Hill index ~1.4-1.6), so report tail metrics separately."], I("04_severity_distribution.png"))
H.content_slide(p, 6, f"Workers' comp: medical is ~{F['wc_medical_share_2021_24']:.0%} of paid, lost-time is {F['wc_lost_time_incurred_share']:.0%} of cost", [
  "Lost-time claims are 31% of WC claims but 86% of incurred dollars.", "Medical share of paid is stable around 60% after 2021.", "Return-to-work and medical-network programs target the dominant cost."], I("10_workers_comp.png"))
H.content_slide(p, 7, "Reserves and development", [
  f"Case-incurred rises about 4-8% after the first year-end (links 1.044-1.078), then flattens; see chart.", f"{F['old_open_366']} open claims are older than a year; review files with the largest reserves.",
  "This is case-incurred development only. True ultimate development needs IBNR/triangle methods that are out of scope.", "AY2024 is 39% open: do not benchmark it against older years."], I("07_incurred_development.png"))
H.content_slide(p, 8, "Exploratory models: useful signal, not pricing-grade", [
  f"Severity (closed claims, out-of-time AY2023): R2 on log severity {sm['ridge']['r2_log']:.2f} (ridge) vs {sm['baseline: product mean']['r2_log']:.2f} product-mean baseline.",
  f"Frequency GLM: Poisson deviance {fm['deviance_reduction']:.0%} lower than a constant-rate model on terms effective 2023+.", "Both are exploratory: no tuning, closed-claim selection bias, immature recent years.", "Use to prioritise questions for actuarial review, not to set rates."], I("12_severity_model_calibration.png"))
H.content_slide(p, 9, "Recommendations", [
  "Large losses||: per-claim review above $100K; consider per-risk reinsurance/limits for Property and Auto liability.", "General Liability||: reserve-adequacy review (48% unpaid; slowest to report and close).",
  "Auto||: loss-control on liability bodily injury (severity $42K, 10% large-loss rate).", "WC||: medical management and early return-to-work for lost-time claims.", "Operations||: age-based open-inventory triage; monitor reopen rate (~3%)."])
H.content_slide(p, 10, "Limitations and next steps", [
  "Synthetic data; patterns are by construction and illustrate method only.", "Case-incurred only: no IBNR, trend, reinsurance or subrogation/salvage.", "Time-in-term and late-AY views are right-censored; seasonality is mild (index 0.95-1.06).",
  "Power BI .pbix was not created here; the full implementation package is delivered.", "Next: add triangle-based ultimate estimates and a severity trend study."])
out = os.path.join(ROOT, "presentation", "P2_Executive_Presentation.pptx"); os.makedirs(os.path.dirname(out), exist_ok=True); p.save(out); print(out)
