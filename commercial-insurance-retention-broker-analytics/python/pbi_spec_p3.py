TITLE = "Commercial Insurance Customer Retention & Broker Performance Analytics"
M_TYPES = {c: "type number" for c in ["expiring_premium", "renewal_quoted_premium", "renewal_premium_change", "written_premium", "earned_premium", "incurred_loss", "commission_amount", "lifetime_premium"]}
M_TYPES.update({c: "Int64.Type" for c in ["expiry_year", "is_eligible", "is_renewed", "is_insured_declined", "is_carrier_nonrenewed", "prior_claim_count", "term_number", "year", "quotes", "quotes_bound", "quotes_declined", "quotes_quoted_not_bound", "broker_id", "customer_id", "product_id"]})
TABLES = {
 "dim_product": "SELECT product_id, product_name, product_code FROM products",
 "dim_state": "SELECT state_code, state_name, region, cat_zone FROM states",
 "dim_broker": "SELECT broker_id, broker_name, broker_type, hq_state, appointment_tier, appointed_date, terminated_date FROM brokers",
 "dim_year": "SELECT DISTINCT year AS year FROM calendar WHERE year BETWEEN 2019 AND 2025",
 "fact_renewals": """SELECT r.renewal_id, r.customer_id, p.product_id, r.state_code, r.broker_id, r.industry_name, r.size_band, r.risk_tier, r.expiry_year, r.term_number, r.renewal_outcome, r.non_renewal_reason,
        r.is_eligible, r.is_renewed, r.is_insured_declined, r.is_carrier_nonrenewed, ROUND(r.expiring_premium,2) AS expiring_premium, ROUND(r.renewal_quoted_premium,2) AS renewal_quoted_premium,
        ROUND(r.renewal_premium_change,4) AS renewal_premium_change, r.prior_claim_count FROM mart_p3_renewal_fact r JOIN products p ON p.product_name=r.product_name""",
 "fact_broker_year": """SELECT broker_id, yr AS year, ROUND(written_premium,2) AS written_premium, ROUND(earned_premium,2) AS earned_premium, ROUND(incurred_loss,2) AS incurred_loss, claim_count, ROUND(commission_amount,2) AS commission_amount,
        policies, quotes, quotes_bound, quotes_declined, quotes_quoted_not_bound FROM mart_p3_broker_year WHERE yr BETWEEN 2019 AND 2024""",
 "fact_customers": "SELECT customer_id, industry_name, state_code, size_band, cohort_year, policy_terms, products_held, ROUND(lifetime_premium,2) AS lifetime_premium, claims, terms_in_force FROM mart_p3_customer_fact",
}
ROLES = {"dim_product": ("Dimension", "1 row per product"), "dim_state": ("Dimension", "1 row per state"), "dim_broker": ("Dimension", "1 row per broker (2,000)"), "dim_year": ("Dimension", "1 row per year"),
         "fact_renewals": ("Fact", "1 row per renewal offer (75,000)"), "fact_broker_year": ("Fact", "broker x year production, loss, commission, quotes"), "fact_customers": ("Fact", "1 row per customer (40,000)")}
RELATIONSHIPS = [("fact_renewals[product_id]", "dim_product[product_id]", ""), ("fact_renewals[state_code]", "dim_state[state_code]", ""), ("fact_renewals[broker_id]", "dim_broker[broker_id]", ""), ("fact_renewals[expiry_year]", "dim_year[year]", ""),
                 ("fact_broker_year[broker_id]", "dim_broker[broker_id]", ""), ("fact_broker_year[year]", "dim_year[year]", ""), ("fact_customers[state_code]", "dim_state[state_code]", "")]
RULES = ["Renewal rate denominator = `is_eligible` = 1 (Pending excluded); never divide by all offers.", "Mid-term cancellations are not in `fact_renewals`; report them separately.",
         "Broker loss ratio uses earned premium; apply a minimum-premium filter (>= $250K) on any broker ranking visual and show the credibility caveat.", "Quote-to-bind excludes underwriting declines from the denominator; decline rate is shown separately.",
         "Customer-level visuals must use `fact_customers`, not `fact_renewals` (would count customers once per term)."]
MEASURES = [
 ("Renewal", "Eligible Renewals", "SUM(fact_renewals[is_eligible])", "#,##0", "Decided expiring terms"),
 ("Renewal", "Renewed", "SUM(fact_renewals[is_renewed])", "#,##0", "Renewed terms"),
 ("Renewal", "Renewal Rate", "DIVIDE([Renewed], [Eligible Renewals])", "0.0%", "Renewed / eligible"),
 ("Renewal", "Insured Declined Rate", "DIVIDE(SUM(fact_renewals[is_insured_declined]), [Eligible Renewals])", "0.0%", "Customer-driven loss"),
 ("Renewal", "Carrier Non-Renewal Rate", "DIVIDE(SUM(fact_renewals[is_carrier_nonrenewed]), [Eligible Renewals])", "0.0%", "Carrier-driven loss"),
 ("Renewal", "Retained Premium %", "DIVIDE(CALCULATE(SUM(fact_renewals[expiring_premium]), fact_renewals[is_renewed] = 1), CALCULATE(SUM(fact_renewals[expiring_premium]), fact_renewals[is_eligible] = 1))", "0.0%", "Dollar-weighted retention"),
 ("Renewal", "Avg Renewal Premium Change", "DIVIDE(SUMX(FILTER(fact_renewals, NOT ISBLANK(fact_renewals[renewal_premium_change])), fact_renewals[renewal_premium_change] * fact_renewals[expiring_premium]), CALCULATE(SUM(fact_renewals[expiring_premium]), NOT ISBLANK(fact_renewals[renewal_premium_change])))", "0.0%", "Premium-weighted"),
 ("Renewal", "Renewal Rate Large Increase", "CALCULATE([Renewal Rate], fact_renewals[renewal_premium_change] >= 0.15)", "0.0%", "Offers with 15%+ increase"),
 ("Renewal", "Renewal Rate Small Change", "CALCULATE([Renewal Rate], fact_renewals[renewal_premium_change] < 0.05)", "0.0%", "Offers with < 5% change"),
 ("Renewal", "Renewal Rate with Prior Claim", "CALCULATE([Renewal Rate], fact_renewals[prior_claim_count] > 0)", "0.0%", "Prior claim on expiring term"),
 ("Renewal", "Pending Premium", "CALCULATE(SUM(fact_renewals[expiring_premium]), fact_renewals[renewal_outcome] = \"Pending\")", "$#,##0", "Outcome unknown at valuation"),
 ("Broker", "Broker GWP", "SUM(fact_broker_year[written_premium])", "$#,##0", "Written premium"),
 ("Broker", "Broker Earned Premium", "SUM(fact_broker_year[earned_premium])", "$#,##0", "Earned premium"),
 ("Broker", "Broker Loss Ratio", "DIVIDE(SUM(fact_broker_year[incurred_loss]), [Broker Earned Premium])", "0.0%", "Incurred / earned"),
 ("Broker", "Broker Commission Rate", "DIVIDE(SUM(fact_broker_year[commission_amount]), [Broker GWP])", "0.0%", "Commission / written"),
 ("Broker", "Broker Margin", "[Broker Earned Premium] - SUM(fact_broker_year[incurred_loss]) - SUM(fact_broker_year[commission_amount])", "$#,##0", "Premium after loss and commission"),
 ("Broker", "Quote-to-Bind", "DIVIDE(SUM(fact_broker_year[quotes_bound]), SUM(fact_broker_year[quotes_bound]) + SUM(fact_broker_year[quotes_quoted_not_bound]))", "0.0%", "Bound / decided quotes"),
 ("Broker", "Decline Rate", "DIVIDE(SUM(fact_broker_year[quotes_declined]), SUM(fact_broker_year[quotes]))", "0.0%", "UW declines / all quotes"),
 ("Broker", "GWP Share", "DIVIDE([Broker GWP], CALCULATE([Broker GWP], ALL(dim_broker)))", "0.00%", "Share of GWP"),
 ("Broker", "Cumulative GWP Share", "VAR cur = [Broker GWP] RETURN DIVIDE(SUMX(FILTER(ALL(dim_broker), CALCULATE([Broker GWP]) >= cur), CALCULATE([Broker GWP])), CALCULATE([Broker GWP], ALL(dim_broker)))", "0.0%", "Pareto cumulative share"),
 ("Customer", "Customers", "DISTINCTCOUNT(fact_customers[customer_id])", "#,##0", "Customer count"),
 ("Customer", "Lifetime Premium", "SUM(fact_customers[lifetime_premium])", "$#,##0", "Total written premium to date"),
 ("Customer", "Active Customers", "CALCULATE(DISTINCTCOUNT(fact_customers[customer_id]), fact_customers[terms_in_force] > 0)", "#,##0", "Hold an in-force policy"),
 ("Customer", "Active Share", "DIVIDE([Active Customers], [Customers])", "0.0%", "Active / all"),
]
PAGES = [
 ("Retention Overview", "Renewal health and the customer- vs carrier-driven split.", ["Expiry year", "Product", "State"], [
   ("Renewal rate", "Card", "[Renewal Rate]"), ("Insured declined", "Card", "[Insured Declined Rate]"), ("Carrier non-renewal", "Card", "[Carrier Non-Renewal Rate]"), ("Retained premium", "Card", "[Retained Premium %]"), ("Pending premium", "Card", "[Pending Premium]"),
   ("Outcome by year", "100% stacked column", "expiry_year; renewed / declined / carrier"), ("Renewal by product", "Bar chart", "[Renewal Rate]"), ("Reasons", "Bar chart", "non_renewal_reason; count")]),
 ("Price & Claims Drivers", "What causes customers to leave.", ["Expiry year", "Product"], [
   ("Renewal by price band", "Column chart", "calculated band on renewal_premium_change; [Renewal Rate]"), ("Price sensitivity by line", "Clustered bar", "[Renewal Rate Small Change], [Renewal Rate Large Increase]"),
   ("Prior claims effect", "Column chart", "prior_claim_count bucket; [Renewal Rate]"), ("Claim x price matrix", "Matrix", "claim flag x price flag; [Renewal Rate]"), ("Tenure curve", "Line chart", "term_number; [Renewal Rate]")]),
 ("Customer Value & Cohorts", "Who the valuable customers are and how cohorts decay.", ["Cohort year", "Size band", "State"], [
   ("Customers", "Card", "[Customers]"), ("Active share", "Card", "[Active Share]"), ("Lifetime premium", "Card", "[Lifetime Premium]"), ("Premium by value decile", "Column chart", "decile calculated column; [Lifetime Premium]"),
   ("Cohort retention", "Matrix", "cohort_year x years since start; active share"), ("Segments", "Table", "segment label; customers; active share (import reports/customer_segments.csv)")]),
 ("Broker Performance", "Production, concentration, profitability and quality.", ["Year", "Broker type", "Appointment tier"], [
   ("Broker GWP", "Card", "[Broker GWP]"), ("Loss ratio", "Card", "[Broker Loss Ratio]"), ("Commission rate", "Card", "[Broker Commission Rate]"), ("Quote-to-bind", "Card", "[Quote-to-Bind]"),
   ("Pareto", "Combo chart", "broker rank; [GWP Share]; [Cumulative GWP Share]"), ("Production vs loss ratio", "Scatter", "x [Broker GWP], y [Broker Loss Ratio], details broker (filter earned premium >= $250K)"), ("Channel scorecard", "Table", "broker_type; GWP, LR, commission, bind, decline")]),
 ("Broker Review & Pipeline", "Action lists: brokers to review and renewals to rescue.", ["Broker type", "Product"], [
   ("Broker review list", "Table", "broker, GWP, [Broker Loss Ratio], [Broker Margin]; import reports/broker_review_list.csv for credibility-weighted LR"), ("Tier vs loss ratio", "Column chart", "appointment_tier; [Broker Loss Ratio]"),
   ("Commission quartile", "Column chart", "commission-rate quartile; [Broker Loss Ratio]"), ("Pending pipeline", "Bar chart", "product; [Pending Premium]"), ("Fastest-growing brokers", "Table", "broker; GWP growth; loss ratio")]),
]
