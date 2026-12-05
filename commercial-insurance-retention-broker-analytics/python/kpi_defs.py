"""KPI dictionary (single source of truth for docs, Excel and Power BI). Columns:
KPI | Definition | Formula | Grain | Denominator / exposure | Caveats"""
COLS = ["KPI", "Definition", "Formula", "Grain", "Denominator / exposure", "Caveats"]
VAL = "Valuation 2024-12-31; case-incurred only (no IBNR, no reinsurance)."
COMMON = [
 ["Gross Written Premium (GWP)", "Premium written on policy terms with an effective date in the period, before cancellations/returns.", "SUM(policies.written_premium) by effective year", "Policy term", "n/a", "Written basis; ties to premium_transactions (reconciliation V01)."],
 ["Earned Premium (EP)", "Portion of written premium whose coverage period has elapsed, pro-rata by month (cent-exact cumulative rounding).", "SUM(earned_premium_monthly.earned_premium) in the period", "Policy x month", "n/a", "Earned never exceeds written (validation V02). Cancelled terms earn to the cancellation date."],
 ["Incurred Loss (case-incurred)", "Paid loss plus outstanding case reserves from the claims transaction ledger.", "SUM(paid_amount) + SUM(reserve_change)", "Claim", "n/a", VAL + " Recent accident periods are immature and understated."],
 ["Paid Loss", "Cumulative loss payments.", "SUM(claims_transactions.paid_amount)", "Claim", "n/a", "Excludes expense payments; ULAE is in the expense table."],
 ["Case Reserve", "Outstanding reserve on open/reopened claims after payments.", "SUM(claims_transactions.reserve_change)", "Claim", "n/a", "Closed claims carry zero reserve (DQ check)."],
 ["Loss Ratio", "Incurred loss divided by earned premium for the same accident period.", "Incurred Loss / Earned Premium", "Year x segment", "Earned premium (never written)", VAL],
 ["Commission Ratio", "Broker commission dollars over earned premium.", "SUM(commission_amount) / EP", "Year x product x state", "Earned premium", "Commissions are on a written (transaction-date) basis while EP is earned; a timing mismatch in a growing book slightly overstates the ratio."],
 ["Expense Ratio", "Commission plus other underwriting and operating expense over earned premium.", "(Commissions + Expenses) / EP", "Year x product x state", "Earned premium", "Expenses exist at product x state x month only, so industry/tier/broker views show loss ratio only."],
 ["Combined Ratio", "Loss ratio plus expense ratio. Above 100% = underwriting loss before investment income.", "Loss Ratio + Expense Ratio", "Year x product x state", "Earned premium", VAL],
 ["Underwriting Margin", "Earned premium minus incurred loss, commissions and expenses.", "EP - Incurred - Commissions - Expenses", "Year x product x state", "n/a", VAL],
 ["Claim Frequency", "Claims per earned policy-year (explicit exposure unit).", "Claim count / Earned policy-years", "Segment", "Earned policy-years = (EP / WP) x term days / 365", "Claim count by accident year; not per written policy."],
 ["Claim Severity", "Average incurred loss per claim.", "Incurred Loss / Claim count", "Segment", "Claim count", "Mean is skewed by large losses; report the median and large-loss share alongside."],
 ["Renewal Rate", "Share of decided expiring terms that renewed.", "Renewed / (Renewed + Insured Declined + Carrier Non-Renewed)", "Expiring term", "Eligible = expired, non-cancelled, decision known (Pending excluded)", "Cancelled terms are excluded from the renewal denominator and reported separately."],
]
P1 = [
 ["Permissible Loss Ratio", "Loss ratio that leaves a target underwriting margin after expenses.", "1 - Expense Ratio - Target Margin (3%)", "Product", "n/a", "Target margin is an input assumption."],
 ["Indicated Rate Change", "Rate change needed to move the actual loss ratio to the permissible loss ratio.", "Loss Ratio / Permissible LR - 1", "Product", "n/a", "Directional only: no IBNR, no loss trend, no premium trend, no credibility weighting."],
 ["Premium per Exposure Unit", "Written premium divided by the line's exposure units (payroll, receipts, TIV, vehicles).", "SUM(written_premium) / SUM(exposure_units)", "Product x year", "Exposure units", "Compare only within a line; bases differ across lines."],
 ["State Concentration (HHI)", "Sum of squared state shares of GWP; 1/20 = 0.05 if evenly spread over 20 states.", "SUM(share^2)", "Portfolio", "Total GWP", "Higher = more concentrated."],
 ["Cat-Zone TIV Share", "Share of total insured value located in High catastrophe-zone states.", "TIV(High) / TIV(all)", "Location", "TIV", "Fictional zoning; not a real cat model."],
 ["New Business Share", "New business premium over total written premium.", "GWP(New) / GWP", "Policy term", "GWP", ""],
]
P2 = [
 ["Report Lag", "Days from loss date to report date.", "report_date - loss_date", "Claim", "n/a", "Capped at 540 days in generation; late-reported claims are real exposure."],
 ["Days to Close", "Days from report date to closed date on closed claims.", "closed_date - report_date", "Closed claim", "Closed claims only", "Open claims are right-censored; never average open claim age as time-to-close."],
 ["Open Claim Rate", "Share of reported claims not closed.", "(Open + Reopened) / All claims", "Claim", "Claims reported", "Depends strongly on accident-year maturity."],
 ["Reopen Rate", "Share of claims ever reopened.", "Claims with reopen_count > 0 / Closed-or-reopened claims", "Claim", "Claims that were closed at some point", ""],
 ["Large Loss", "Claim with incurred of at least $100,000 (analysis threshold).", "incurred_loss >= 100,000", "Claim", "n/a", "Threshold is an analysis choice (documented), not a regulatory definition."],
 ["Large Loss Share", "Share of incurred dollars from large losses.", "SUM(incurred of large) / SUM(incurred)", "Segment", "Total incurred", ""],
 ["Medical vs Indemnity Mix (WC)", "Share of workers' compensation paid loss that is medical.", "Medical paid / (Medical + Indemnity paid)", "WC claims", "WC paid", "Paid-basis only."],
 ["BI vs PD Mix (GL/Auto)", "Bodily-injury share of paid liability loss.", "BI paid / (BI + PD paid)", "Liability claims", "Liability paid", ""],
 ["Cat Loss", "Incurred on claims tagged to a (fictional) catastrophe event.", "SUM(incurred) WHERE cat_event_code IS NOT NULL", "Claim", "n/a", "Events are fictional and not calibrated to real events."],
 ["Reserve Development", "Change in snapshot incurred between two valuation dates for the same claims.", "Incurred(t2) - Incurred(t1)", "Claim x snapshot", "Claims open at t1", "Case-incurred development only; true ultimate development needs IBNR/triangle methods."],
 ["Severity Outlier (IQR / z-score)", "Claims beyond Q3 + 1.5 x IQR of log-incurred within product.", "log(incurred) > Q3 + 1.5 IQR", "Claim", "Within product", "Statistical flag, not proof of error."],
]
P3 = [
 ["Non-Renewal Rate", "Share of decided expiring terms not renewed (insured declined + carrier action).", "Non-renewed / Eligible", "Expiring term", "Same eligible base as renewal rate", ""],
 ["Insured-Declined Rate", "Share of eligible terms where the insured chose to leave.", "Insured Declined / Eligible", "Expiring term", "Eligible", "Retention-management lever."],
 ["Carrier Non-Renewal Rate", "Share of eligible terms the carrier chose not to renew.", "Carrier Action / Eligible", "Expiring term", "Eligible", "Underwriting-management lever."],
 ["Mid-Term Cancellation Rate", "Cancelled terms over terms closed out (expired + cancelled).", "Cancelled / (Expired + Cancelled)", "Policy term", "Closed-out terms", "Separate from renewal."],
 ["Renewal Premium Change", "Renewal quoted premium over expiring premium minus 1.", "Quoted / Expiring - 1", "Renewal offer", "Offers with a quote", "Mix of rate and exposure change."],
 ["Retained Premium", "Expiring premium of renewed terms over expiring premium of eligible terms.", "SUM(expiring premium of Renewed) / SUM(expiring premium of Eligible)", "Expiring term", "Eligible expiring premium", "Dollar-weighted retention; differs from count-based."],
 ["Quote-to-Bind Ratio", "Bound quotes over quotes that reached a decision.", "Bound / (Bound + Quoted-Not-Bound)", "Quote", "Quoted (non-declined) submissions", "Declined-by-underwriting shown separately as a decline rate."],
 ["Decline Rate", "Quotes declined by underwriting over all submissions.", "Declined / All quotes", "Quote", "All quotes", ""],
 ["Broker Loss Ratio", "Incurred over earned premium for a broker's business.", "SUM(incurred) / SUM(EP)", "Broker", "Earned premium", VAL],
 ["Broker Commission Ratio", "Commission over written premium transacted.", "SUM(commission) / SUM(written premium)", "Broker", "Written premium", ""],
 ["Broker Concentration", "Share of GWP held by the top 10 / 100 brokers; Herfindahl index.", "SUM(share of top N); SUM(share^2)", "Portfolio", "Total GWP", "A broker with large premium and a high loss ratio is the priority review case."],
 ["Customer Lifetime Premium", "Total written premium per customer across all terms to date.", "SUM(written_premium) per customer", "Customer", "n/a", "Descriptive, not a forecast CLV."],
 ["Prior Claim Effect on Renewal", "Renewal rate for terms with vs without a claim on the expiring term.", "Renewal rate by prior_claim_count bucket", "Expiring term", "Eligible", "Association only; claims and price changes are correlated."],
]
def get(project):
    return COMMON + {"p1": P1, "p2": P2, "p3": P3}[project]
