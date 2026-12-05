# KPI dictionary - Commercial Insurance Customer Retention & Broker Performance Analytics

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
| Non-Renewal Rate | Share of decided expiring terms not renewed (insured declined + carrier action). | Non-renewed / Eligible | Expiring term | Same eligible base as renewal rate |  |
| Insured-Declined Rate | Share of eligible terms where the insured chose to leave. | Insured Declined / Eligible | Expiring term | Eligible | Retention-management lever. |
| Carrier Non-Renewal Rate | Share of eligible terms the carrier chose not to renew. | Carrier Action / Eligible | Expiring term | Eligible | Underwriting-management lever. |
| Mid-Term Cancellation Rate | Cancelled terms over terms closed out (expired + cancelled). | Cancelled / (Expired + Cancelled) | Policy term | Closed-out terms | Separate from renewal. |
| Renewal Premium Change | Renewal quoted premium over expiring premium minus 1. | Quoted / Expiring - 1 | Renewal offer | Offers with a quote | Mix of rate and exposure change. |
| Retained Premium | Expiring premium of renewed terms over expiring premium of eligible terms. | SUM(expiring premium of Renewed) / SUM(expiring premium of Eligible) | Expiring term | Eligible expiring premium | Dollar-weighted retention; differs from count-based. |
| Quote-to-Bind Ratio | Bound quotes over quotes that reached a decision. | Bound / (Bound + Quoted-Not-Bound) | Quote | Quoted (non-declined) submissions | Declined-by-underwriting shown separately as a decline rate. |
| Decline Rate | Quotes declined by underwriting over all submissions. | Declined / All quotes | Quote | All quotes |  |
| Broker Loss Ratio | Incurred over earned premium for a broker's business. | SUM(incurred) / SUM(EP) | Broker | Earned premium | Valuation 2024-12-31; case-incurred only (no IBNR, no reinsurance). |
| Broker Commission Ratio | Commission over written premium transacted. | SUM(commission) / SUM(written premium) | Broker | Written premium |  |
| Broker Concentration | Share of GWP held by the top 10 / 100 brokers; Herfindahl index. | SUM(share of top N); SUM(share^2) | Portfolio | Total GWP | A broker with large premium and a high loss ratio is the priority review case. |
| Customer Lifetime Premium | Total written premium per customer across all terms to date. | SUM(written_premium) per customer | Customer | n/a | Descriptive, not a forecast CLV. |
| Prior Claim Effect on Renewal | Renewal rate for terms with vs without a claim on the expiring term. | Renewal rate by prior_claim_count bucket | Expiring term | Eligible | Association only; claims and price changes are correlated. |