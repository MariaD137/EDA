TITLE = "Commercial Insurance Claims Analytics & Risk Intelligence"
M_TYPES = {c: "type number" for c in ["medical_paid", "indemnity_paid", "paid_loss", "case_reserve", "incurred_loss", "earned_policy_years", "earned_premium", "paid", "incurred"]}
M_TYPES.update({c: "Int64.Type" for c in ["accident_year", "is_cat", "is_large_loss", "is_open", "report_lag_days", "days_to_close", "year", "evaluation_year", "claims_reported", "reopen_count"]})
M_TYPES.update({c: "type date" for c in ["loss_date", "report_date", "closed_date"]})
TABLES = {
 "dim_product": "SELECT product_id, product_name, product_code FROM products",
 "dim_state": "SELECT state_code, state_name, region, cat_zone FROM states",
 "dim_industry": "SELECT industry_id, industry_name, hazard_group FROM industries",
 "dim_year": "SELECT DISTINCT year AS year FROM calendar WHERE year BETWEEN 2019 AND 2024",
 "fact_claims": """SELECT d.claim_number, p.product_id, d.state_code, i.industry_id, d.accident_year, d.loss_date, d.report_date, d.closed_date, d.claim_status, d.reopen_count, d.coverage_part, d.cause_of_loss,
        d.risk_tier, d.size_band, d.cat_event_code, d.is_cat, d.is_large_loss, d.is_open, ROUND(d.paid_loss,2) AS paid_loss, ROUND(d.case_reserve,2) AS case_reserve, ROUND(d.incurred_loss,2) AS incurred_loss,
        d.report_lag_days, d.days_to_close, d.medical_paid, d.indemnity_paid
        FROM mart_p2_claim_detail d JOIN products p ON p.product_name=d.product_name JOIN industries i ON i.industry_name=d.industry_name""",
 "fact_exposure": """SELECT e.calendar_year AS year, d.product_id, d.state_code, ROUND(SUM(e.earned_policy_years),3) AS earned_policy_years, ROUND(SUM(e.earned_premium),2) AS earned_premium
        FROM mart_p2_earned_year e JOIN mart_p2_policy_dim d ON d.policy_id=e.policy_id WHERE e.calendar_year BETWEEN 2019 AND 2024 GROUP BY 1,2,3""",
 "fact_development": "SELECT accident_year, evaluation_year, claims_reported, ROUND(paid,2) AS paid, ROUND(case_reserve,2) AS case_reserve, ROUND(incurred,2) AS incurred FROM mart_p2_ay_dev",
}
ROLES = {"dim_product": ("Dimension", "1 row per product"), "dim_state": ("Dimension", "1 row per state"), "dim_industry": ("Dimension", "1 row per industry"), "dim_year": ("Dimension", "1 row per year"),
         "fact_claims": ("Fact", "1 row per claim (35,000)"), "fact_exposure": ("Fact", "year x product x state exposure (earned policy-years)"), "fact_development": ("Fact", "accident year x year-end evaluation")}
RELATIONSHIPS = [("fact_claims[product_id]", "dim_product[product_id]", ""), ("fact_claims[state_code]", "dim_state[state_code]", ""), ("fact_claims[industry_id]", "dim_industry[industry_id]", ""),
                 ("fact_claims[accident_year]", "dim_year[year]", "accident year"), ("fact_exposure[product_id]", "dim_product[product_id]", ""), ("fact_exposure[state_code]", "dim_state[state_code]", ""),
                 ("fact_exposure[year]", "dim_year[year]", "inactive/active as needed; frequency measure aligns years explicitly")]
RULES = ["Frequency = claim count / earned policy-years from `fact_exposure`; never divide by written policies.", "Incurred = paid + case reserve (case-incurred). Do not call it ultimate; there is no IBNR.",
         "Accident years 2023-2024 are immature: add a visual-level note and default the slicer to 2019-2023 for frequency.", "Days to close is defined for closed claims only (open claims are censored); the measure filters status.",
         "Median severity needs a PERCENTILE measure over `fact_claims[incurred_loss]` (see [Median Severity])."]
MEASURES = [
 ("Counts", "Claim Count", "COUNTROWS(fact_claims)", "#,##0", "Number of claims"),
 ("Counts", "Open Claims", "CALCULATE(COUNTROWS(fact_claims), fact_claims[claim_status] <> \"Closed\")", "#,##0", "Open + reopened"),
 ("Counts", "Open Rate", "DIVIDE([Open Claims], [Claim Count])", "0.0%", "Open share"),
 ("Counts", "Reopen Rate", "DIVIDE(CALCULATE(COUNTROWS(fact_claims), fact_claims[reopen_count] > 0), CALCULATE(COUNTROWS(fact_claims), fact_claims[claim_status] <> \"Open\"))", "0.0%", "Ever-reopened share of closed/reopened claims"),
 ("Dollars", "Paid Loss", "SUM(fact_claims[paid_loss])", "$#,##0", "Cumulative payments"),
 ("Dollars", "Case Reserve", "SUM(fact_claims[case_reserve])", "$#,##0", "Outstanding case reserve"),
 ("Dollars", "Incurred Loss", "[Paid Loss] + [Case Reserve]", "$#,##0", "Case-incurred"),
 ("Dollars", "Reserve Share", "DIVIDE([Case Reserve], [Incurred Loss])", "0.0%", "Unpaid share of incurred"),
 ("Severity", "Mean Severity", "DIVIDE([Incurred Loss], [Claim Count])", "$#,##0", "Average incurred per claim"),
 ("Severity", "Median Severity", "MEDIANX(fact_claims, fact_claims[incurred_loss])", "$#,##0", "Median incurred"),
 ("Severity", "Mean to Median", "DIVIDE([Mean Severity], [Median Severity])", "0.00", "Tail heaviness"),
 ("Frequency", "Earned Policy-Years", "SUM(fact_exposure[earned_policy_years])", "#,##0", "Exposure"),
 ("Frequency", "Claim Frequency", "DIVIDE(CALCULATE(COUNTROWS(fact_claims)), [Earned Policy-Years])", "0.000", "Claims per earned policy-year"),
 ("Frequency", "Loss Cost per Policy-Year", "DIVIDE([Incurred Loss], [Earned Policy-Years])", "$#,##0", "Frequency x severity"),
 ("Large Loss", "Large Losses", "CALCULATE(COUNTROWS(fact_claims), fact_claims[is_large_loss] = 1)", "#,##0", "Claims >= $100K incurred"),
 ("Large Loss", "Large Loss Share", "DIVIDE(CALCULATE([Incurred Loss], fact_claims[is_large_loss] = 1), [Incurred Loss])", "0.0%", "Dollar share"),
 ("Large Loss", "Cat Incurred", "CALCULATE([Incurred Loss], fact_claims[is_cat] = 1)", "$#,##0", "Catastrophe-tagged"),
 ("Timing", "Avg Report Lag", "AVERAGE(fact_claims[report_lag_days])", "0.0", "Days from loss to report"),
 ("Timing", "Avg Days to Close", "CALCULATE(AVERAGE(fact_claims[days_to_close]), fact_claims[claim_status] = \"Closed\")", "0", "Closed claims only"),
 ("Line Mix", "WC Medical Share", "VAR m = SUM(fact_claims[medical_paid]) VAR i = SUM(fact_claims[indemnity_paid]) RETURN DIVIDE(m, m + i)", "0.0%", "Use with product = WC"),
 ("Development", "Development Incurred", "SUM(fact_development[incurred])", "$#,##0", "Case-incurred at evaluation date"),
 ("Development", "Link Ratio", "VAR ev = MAX(fact_development[evaluation_year]) VAR cur = [Development Incurred] VAR prev = CALCULATE([Development Incurred], fact_development[evaluation_year] = ev - 1) RETURN DIVIDE(cur, prev)", "0.000", "Successive incurred ratio"),
]
PAGES = [
 ("Claims Overview", "Volume, cost and status in one screen.", ["Accident year", "Product", "State"], [
   ("Claims", "Card", "[Claim Count]"), ("Incurred", "Card", "[Incurred Loss]"), ("Mean severity", "Card", "[Mean Severity]"), ("Open rate", "Card", "[Open Rate]"), ("Large-loss share", "Card", "[Large Loss Share]"),
   ("Incurred by accident year", "Stacked column", "year; [Paid Loss], [Case Reserve]"), ("Claims by product", "Donut", "product; [Claim Count]"), ("Status mix", "100% stacked bar", "claim_status by accident year")]),
 ("Frequency & Severity", "Where claims are frequent vs expensive.", ["Accident year", "Risk tier", "Size band"], [
   ("Frequency by product and year", "Line chart", "[Claim Frequency]"), ("Mean vs median severity", "Clustered bar", "[Mean Severity], [Median Severity] by product"), ("Loss cost by state", "Filled map", "[Loss Cost per Policy-Year]"),
   ("Risk-tier table", "Table", "tier; frequency, severity, loss cost"), ("Industry loss cost", "Bar chart", "industry; [Loss Cost per Policy-Year]")]),
 ("Reserves & Open Inventory", "How much is unpaid, how old, how it develops.", ["Product", "Accident year"], [
   ("Case reserve", "Card", "[Case Reserve]"), ("Reserve share", "Card", "[Reserve Share]"), ("Reserve by product", "Stacked bar", "[Paid Loss], [Case Reserve]"), ("Open-claim age", "Column chart", "age bucket calculated column; [Case Reserve]"),
   ("Development triangle", "Matrix", "accident_year x evaluation_year; [Development Incurred]"), ("Link ratios", "Matrix", "[Link Ratio]")]),
 ("Large Loss & Catastrophe", "Tail risk and event concentration.", ["Accident year", "Product", "State"], [
   ("Large losses", "Card", "[Large Losses]"), ("Large-loss share by product", "Bar chart", "[Large Loss Share]"), ("Top 20 claims", "Table", "claim_number, product, state, cause, [Incurred Loss] (Top N filter)"),
   ("Cat events", "Bar chart", "cat_event_code; [Cat Incurred]"), ("Severity scatter", "Scatter", "x report_lag_days, y incurred (log axis), legend product")]),
 ("Line Deep Dive", "Workers' comp, GL, Auto and Property specifics (field-parameter or bookmark per line).", ["Product (bookmarks)", "Accident year"], [
   ("WC medical vs indemnity", "Stacked column", "year; medical_paid, indemnity_paid; [WC Medical Share]"), ("Lost time vs medical only", "Donut", "coverage_part; [Incurred Loss]"), ("GL BI vs PD", "Clustered bar", "coverage_part; [Mean Severity], [Claim Count]"),
   ("Auto liability vs physical damage", "Bar chart", "coverage_part; [Incurred Loss]"), ("Top causes", "Bar chart", "cause_of_loss; [Incurred Loss] (Top 5)"), ("Days to close", "Column chart", "coverage_part; [Avg Days to Close]")]),
]
