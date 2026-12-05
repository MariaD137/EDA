# KPI dictionary - Commercial Insurance Portfolio & Profitability Analytics

Every ratio states its grain and denominator. Premium denominators are always **earned** premium; frequency uses explicit earned policy-years; renewal rate uses an explicit eligible base.

| KPI | Definition | Formula | Grain | Denominator / exposure | Caveats |
|---|---|---|---|---|---|
| Gross Written Premium (GWP) | Premium written on policy terms with an effective date in the period, before cancellations/returns. | SUM(policies.written_premium) by effective year | Policy term | n/a | Written basis; ties to premium_transactions (reconciliation V01). |
| Earned Premium (EP) | Portion of written premium whose coverage period has elapsed, pro-rata by month (cent-exact cumulative rounding). | SUM(earned_premium_monthly.earned_premium) in the period | Policy x month | n/a | Earned never exceeds written (validation V02). Cancelled terms earn to the cancellation date. |
| Incurred Loss (case-incurred) | Paid loss plus outstanding case reserves from the claims transaction ledger. | SUM(paid_amount) + SUM(reserve_change) | Claim | n/a | Valuation 2024-12-31; case-incurred only (no IBNR, no reinsurance). Recent accident periods are immature and understated. |
| Paid Loss | Cumulative loss payments. | SUM(claims_transactions.paid_amount) | Claim | n/a | Excludes expense payments; ULAE is in the expense table. |
| Case Reserve | Outstanding reserve on open/reopened claims after payments. | SUM(claims_transactions.reserve_change) | Claim | n/a | Closed claims carry zero reserve (DQ check). |
| Loss Ratio | Incurred loss divided by earned premium for the same accident period. | Incurred Loss / Earned Premium | Year x segment | Earned premium (never written) | Valuation 2024-12-31; case-incurred only (no IBNR, no reinsurance). |
| Commission Ratio | Broker commission dollars over earned premium. | SUM(commission_amount) / EP | Year x product x state | Earned premium | Commissions are on a written (transaction-date) basis while EP is earned; a timing mismatch in a growing book slightly overstates the ratio. |
| Expense Ratio | Commission plus other underwriting and operating expense over earned premium. | (Commissions + Expenses) / EP | Year x product x state | Earned premium | Expenses exist at product x state x month only, so industry/tier/broker views show loss ratio only. |
| Combined Ratio | Loss ratio plus expense ratio. Above 100% = underwriting loss before investment income. | Loss Ratio + Expense Ratio | Year x product x state | Earned premium | Valuation 2024-12-31; case-incurred only (no IBNR, no reinsurance). |
| Underwriting Margin | Earned premium minus incurred loss, commissions and expenses. | EP - Incurred - Commissions - Expenses | Year x product x state | n/a | Valuation 2024-12-31; case-incurred only (no IBNR, no reinsurance). |
| Claim Frequency | Claims per earned policy-year (explicit exposure unit). | Claim count / Earned policy-years | Segment | Earned policy-years = (EP / WP) x term days / 365 | Claim count by accident year; not per written policy. |
| Claim Severity | Average incurred loss per claim. | Incurred Loss / Claim count | Segment | Claim count | Mean is skewed by large losses; report the median and large-loss share alongside. |
| Renewal Rate | Share of decided expiring terms that renewed. | Renewed / (Renewed + Insured Declined + Carrier Non-Renewed) | Expiring term | Eligible = expired, non-cancelled, decision known (Pending excluded) | Cancelled terms are excluded from the renewal denominator and reported separately. |
| Permissible Loss Ratio | Loss ratio that leaves a target underwriting margin after expenses. | 1 - Expense Ratio - Target Margin (3%) | Product | n/a | Target margin is an input assumption. |
| Indicated Rate Change | Rate change needed to move the actual loss ratio to the permissible loss ratio. | Loss Ratio / Permissible LR - 1 | Product | n/a | Directional only: no IBNR, no loss trend, no premium trend, no credibility weighting. |
| Premium per Exposure Unit | Written premium divided by the line's exposure units (payroll, receipts, TIV, vehicles). | SUM(written_premium) / SUM(exposure_units) | Product x year | Exposure units | Compare only within a line; bases differ across lines. |
| State Concentration (HHI) | Sum of squared state shares of GWP; 1/20 = 0.05 if evenly spread over 20 states. | SUM(share^2) | Portfolio | Total GWP | Higher = more concentrated. |
| Cat-Zone TIV Share | Share of total insured value located in High catastrophe-zone states. | TIV(High) / TIV(all) | Location | TIV | Fictional zoning; not a real cat model. |
| New Business Share | New business premium over total written premium. | GWP(New) / GWP | Policy term | GWP |  |