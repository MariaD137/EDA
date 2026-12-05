import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pptx_helpers as H
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open(os.path.join(ROOT, "reports", "key_findings.json"))); I = lambda n: os.path.join(ROOT, "images", n)
cb = F["combined_by_product"]; tl = F["tier_lr"]; ir = F["indicated_rate"]; ws = F["worst_states"]
p = H.new()
H.title_slide(p, "Commercial Insurance Portfolio & Profitability Analytics", "Executive readout: where the book earns and loses money", "Synthetic data (seed 20260131) | valuation 2024-12-31 | portfolio-project demonstration")
H.content_slide(p, 2, f"The book is growing fast but earns about break-even: {F['portfolio_cr_21_23']:.1%} combined ratio (AY2021-23)", [
  f"Scale||: 100,000 policy terms, ${F['gwp_total']/1e9:.2f}B cumulative GWP; 2024 GWP ${F['gwp_2024']/1e6:,.0f}M.",
  f"Loss ratio||: {F['portfolio_lr_21_23']:.1%} (AY2021-23, case-incurred) plus ~37.5% expenses = {F['portfolio_cr_21_23']:.1%}.",
  f"Problem line||: Commercial Auto runs a {cb['Commercial Auto']:.0%} combined ratio and loses more than the whole portfolio underwriting deficit.",
  f"Pricing gap||: High Hazard risks run a {tl['High Hazard']:.0%} loss ratio vs {tl['Preferred']:.0%} for Preferred.",
  "Action||: take rate on Auto and GL, tighten High Hazard pricing, review fastest-growing unprofitable states."],
  I("03_combined_ratio_trend.png"), "Lead with the answer: growth is not the issue, margin quality is.")
H.table_slide(p, 3, "Data and method: what the numbers do and do not mean", ["Item", "Treatment"], [
  ["Data", "Fully synthetic; fixed seed; 40k customers, 100k policies, 35k claims, 2k brokers"],
  ["Ratios", "Loss, expense and combined ratios all use EARNED premium (pro-rata, cent exact)"],
  ["Loss basis", "Case-incurred = paid + case reserves at 2024-12-31; no IBNR; gross of reinsurance"],
  ["Maturity", "AY2024 is immature and flattered; decisions rely on AY2021-23"],
  ["Expenses", "Commissions + operating expenses allocated at product x state x month"],
  ["Quality", "97 automated data-quality and reconciliation checks pass"]], col_w=[2.6, 9.5])
H.content_slide(p, 4, f"GWP grew every year; growth is slowing from triple digits to ~35%", [
  f"2024 GWP: ${F['gwp_2024']/1e6:,.0f}M, +35% year over year.", "The synthetic carrier is building a commercial book, so early-year ratios reflect small, young portfolios.",
  "Rate change and exposure growth are separated in SQL Q16 and the workbook.", f"Top-5 states hold {F['top5_state_share']:.0%} of GWP; HHI {F['hhi']:.3f} (moderately diversified)."], I("01_gwp_by_year.png"))
H.content_slide(p, 5, "Commercial Auto drives the underwriting loss", [
  f"Auto combined ratio {cb['Commercial Auto']:.1%}; GL {cb['General Liability']:.1%}.", f"Property {cb['Commercial Property']:.1%}, BOP {cb['Business Owners Policy (BOP)']:.1%}, Workers' Comp {cb[chr(87)+'orkers'+chr(39)+' Compensation']:.1%} are profitable.",
  "Auto expense ratio is also high: commission and operating costs leave little room for loss cost.", "Next: segment Auto by fleet size and territory to see where rate is needed."], I("02_combined_ratio_by_product.png"))
H.content_slide(p, 6, "Auto is above 70% in every developed year; other lines swing year to year", [
  "Commercial Auto: 63% (2019, tiny book), then 72-85% every year since.", "WC, BOP and Property swing 10-25 points between years - single large losses and cat events matter at this book size.",
  "AY2024 is immature: case-incurred only, so the real 2024 result is likely worse than shown."], I("04_loss_ratio_heatmap.png"))
H.content_slide(p, 7, f"Geography: {ws[0]['state_code']}, {ws[1]['state_code']} and {ws[2]['state_code']} are the worst states, and the fastest growing", [
  f"{ws[0]['state_code']} combined ratio {ws[0]['combined_ratio']:.0%}; {ws[1]['state_code']} {ws[1]['combined_ratio']:.0%}; {ws[2]['state_code']} {ws[2]['combined_ratio']:.0%}.",
  f"Growth and loss ratio are positively related across states (correlation {F['corr_growth_lr']:.2f}) - a classic adverse-selection warning.", "CA is the largest state above portfolio loss ratio (Q21)."], I("05_state_combined_ratio.png"))
H.content_slide(p, 8, "Pricing adequacy: risk tiers are not priced steeply enough", [
  f"Loss ratio rises {tl['Preferred']:.0%} -> {tl['Standard']:.0%} -> {tl['Select']:.0%} -> {tl['High Hazard']:.0%} across tiers while premium per policy-year only doubles (loss cost rises about 4x).",
  f"Indicated rate change: Auto {ir['Commercial Auto']:+.0%}, GL {ir['General Liability']:+.0%}, others about flat to negative.", "Directional only: no IBNR, loss trend or credibility."], I("08_indicated_rate_change.png"))
H.content_slide(p, 9, "Recommendations", [
  "Auto||: file a double-digit rate increase and review fleet appetite; target 3% margin.", "General Liability||: moderate rate (+6% indicated) concentrated on high-hazard classes.",
  "High Hazard tier||: widen tier relativities so premium tracks the loss cost.", "Growth discipline||: pause new appetite in unprofitable fast-growth states until combined ratio < 100%.",
  "Monitoring||: refresh AY2024 once more claims have developed; add IBNR before external use."])
H.content_slide(p, 10, "Limitations and next steps", [
  "All data is synthetic; findings illustrate method, not any insurer's results.", "Case-incurred only: ultimate loss and reserve adequacy need actuarial development methods.", "Expense allocation is product x state; no industry- or tier-level expense.",
  "Power BI .pbix was not created in this environment; the implementation package is delivered.", "Next: add reinsurance, loss trend, and a rate-adequacy model with credibility."])
out = os.path.join(ROOT, "presentation", "P1_Executive_Presentation.pptx"); os.makedirs(os.path.dirname(out), exist_ok=True); p.save(out); print(out, len(p.slides.__iter__.__self__._sldIdLst), "slides")
