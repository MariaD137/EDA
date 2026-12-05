import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pptx_helpers as H
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open(os.path.join(ROOT, "reports", "key_findings.json"))); I = lambda n: os.path.join(ROOT, "images", n)
rb = F["renewal_by_product"]; bc = F["broker_credibility"]; bp = F["broker_persistence"]; rm = F["renewal_model"]["results"]; seg = {s["label"]: s for s in F["segmentation"]["segments"]}
ch = F["claim_price"]; pb = F["renewal_by_price_band"]
p = H.new()
H.title_slide(p, "Customer Retention & Broker Performance Analytics", "Executive readout: who stays, why they leave, and which brokers deserve attention", "Synthetic data (seed 20260131) | valuation 2024-12-31 | portfolio-project demonstration")
H.content_slide(p, 2, f"About 81% of decided renewals renew; price increases and claims are the controllable reasons customers leave", [
  f"Retention||: {F['renewal_rate_by_year']['2024']:.1%} in 2024 (79.7% low in 2023); insured-declined 15%, carrier non-renewal 4%.",
  f"Price||: renewal falls from {pb['2. 0 to 5%']:.0%} (0-5% change) to {pb['5. 20%+']:.0%} (20%+).", f"Claims||: customers with a claim and a 15%+ increase renew at {ch['Had claim|15%+ increase']:.0%} vs {ch['No claim|<15% change']:.0%} for no-claim, small-change customers.",
  f"Lines||: Commercial Auto {rb['Commercial Auto']:.0%} and Property {rb['Commercial Property']:.0%} retain worst.", f"Brokers||: {bc['top200_flagged']} of the top-200 producers stay above portfolio loss ratio +10 pts after credibility weighting."], I("03_price_sensitivity.png"))
H.table_slide(p, 3, "Data and method", ["Item", "Treatment"], [
  ["Data", "Synthetic: 40,000 customers, 75,000 renewal offers, 2,000 brokers, 161,725 quotes"],
  ["Renewal rate", "Renewed / decided terms; Pending offers excluded; mid-term cancellations separate"],
  ["Broker loss ratio", "Incurred / earned over 2021-2023; credibility-weighted (Z = EP/(EP+$1M)) before flagging"],
  ["Quote-to-bind", "Bound / (bound + quoted-not-bound); underwriting declines reported separately"],
  ["Segments & model", "K-means segments (descriptive); renewal model is exploratory, out-of-time, non-production"],
  ["Latent effects", "True broker quality and customer price sensitivity are NOT stored; findings are associations"]], col_w=[2.6, 9.5])
H.content_slide(p, 4, "Retention by line: Auto and Property are the problem", [
  f"Auto {rb['Commercial Auto']:.0%}, Property {rb['Commercial Property']:.0%} vs BOP {rb['Business Owners Policy (BOP)']:.0%}, WC {rb[chr(87)+'orkers'+chr(39)+' Compensation']:.0%}.", "These are also the lines receiving the largest rate actions, so retention cost is part of the rate decision.", "Retention improves with tenure: 80% at first renewal to 87% at 5+ terms."], I("02_renewal_by_product.png"))
H.content_slide(p, 5, "Why customers leave: price and competitors lead", [
  f"Premium increase is {F['premium_increase_share_of_nonrenewals']:.0%} of non-renewals; moving to another carrier a further 24%.", "Carrier-driven non-renewals (adverse loss experience, appetite) are about a fifth of the total.", "Business closure and no-longer-needed coverage are not addressable."], I("05_nonrenewal_reasons.png"))
H.content_slide(p, 6, "Customer segments: value is concentrated and claim-heavy accounts lapse", [
  f"Top decile of customers holds {F['top_decile_premium_share']:.0%} of lifetime premium; top two deciles {F['top_two_decile_share']:.0%}.", "Claim-heavy, high-value accounts are only ~51% active vs 80-85% for low-claim, long-tenure segments.", "Multi-line customers do NOT renew better per term (81% vs 81%); the multi-line segment looks stickier only because it is long-tenure. Cross-sell is not supported as a retention lever here.", "Segments are descriptive; use to prioritise service, not to infer causes."], I("11_customer_segments.png"))
H.content_slide(p, 7, "Brokers: concentration is moderate, quality is uneven", [
  f"Top 10 brokers = {F['top10_share']:.0%} of GWP; top 100 = {F['top100_share']:.0%}; top 200 = {F['top200_share']:.0%} (1,899 brokers with premium).", f"{bc['top200_flagged']} top-200 brokers exceed portfolio LR ({bc['portfolio_lr']:.0%}) + 10 pts after shrinkage (23 to 53 depending on the credibility constant).",
  f"Broker loss ratios persist modestly across periods (Spearman {bp['spearman']:.2f} on {bp['brokers']} brokers): real quality differences exist but are noisy."], I("08_broker_loss_ratio_vs_production.png"))
H.content_slide(p, 8, "Appointment tier and commission do not reward quality", [
  f"Platinum brokers run the worst loss ratio ({F['tier_loss_ratio']['Platinum']:.0%}); Gold the best ({F['tier_loss_ratio']['Gold']:.0%}).", f"Highest-commission quartile has the highest loss ratio ({F['commission_quartile_lr'][3]:.0%}) vs {F['commission_quartile_lr'][1]:.0%} in the second quartile.",
  "Quote-to-bind is similar across channels (30-35%); decline rates ~8%.", "Redesign tiering to include loss ratio and retention, not volume alone."], I("09_broker_tier_and_commission.png"))
H.content_slide(p, 9, "Recommendations", [
  "Price actions||: cap single-year increases for accounts with a recent claim; stage 15%+ increases on Auto/Property.", f"Rescue list||: ${F['pending_large_increase_premium']/1e6:,.0f}M of pending premium carries 15%+ increases - prioritise outreach.",
  "Segments||: protect long-tenure, low-claim accounts; treat claim-heavy high-value accounts (51% active) with proactive service after a claim.", "Brokers||: review the credibility-flagged list; tie tier and commission to loss ratio and retention.", "Measurement||: monitor renewal rate by price band monthly."])
H.content_slide(p, 10, "Limitations and next steps", [
  "Synthetic data; patterns are built in and illustrate method only.", f"Renewal model is exploratory (out-of-time AUC {rm['logistic regression']['auc']:.2f}); it is not a production score and cannot separate price from unobserved account quality.",
  "Broker flags depend on an assumed credibility constant and immature recent years.", "Power BI .pbix was not created here; the implementation package is delivered.", "Next: causal price-elasticity test design (holdout offers) and broker-level mixed-effects model."])
out = os.path.join(ROOT, "presentation", "P3_Executive_Presentation.pptx"); os.makedirs(os.path.dirname(out), exist_ok=True); p.save(out); print(out)
