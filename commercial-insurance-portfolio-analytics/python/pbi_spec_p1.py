TITLE = "Commercial Insurance Portfolio & Profitability Analytics"
M_TYPES = {}
for c in ["year", "claim_count", "policy_count"]: M_TYPES[c] = "Int64.Type"
for c in ["written_premium", "earned_premium", "incurred_loss", "paid_loss", "commissions", "other_expenses", "earned_policy_years", "total_insured_value"]: M_TYPES[c] = "type number"
TABLES = {
 "dim_product": "SELECT product_id, product_name, product_code, exposure_basis FROM products",
 "dim_state": "SELECT state_code, state_name, region, cat_zone FROM states",
 "dim_industry": "SELECT industry_id, industry_name, hazard_group FROM industries",
 "dim_year": "SELECT DISTINCT year AS year FROM calendar WHERE year BETWEEN 2019 AND 2024",
 "dim_risk_tier": "SELECT 'Preferred' AS risk_tier, 1 AS tier_sort UNION ALL SELECT 'Standard',2 UNION ALL SELECT 'Select',3 UNION ALL SELECT 'High Hazard',4",
 "fact_product_state": """SELECT a.yr AS year, a.product_id, a.state_code, ROUND(a.written_premium,2) AS written_premium, ROUND(a.earned_premium,2) AS earned_premium,
        ROUND(a.incurred_loss,2) AS incurred_loss, ROUND(a.paid_loss,2) AS paid_loss, a.claim_count, ROUND(a.commissions,2) AS commissions, ROUND(a.other_expenses,2) AS other_expenses
        FROM mart_p1_ay_product_state a WHERE a.yr BETWEEN 2019 AND 2024""",
 "fact_segment": """SELECT s.yr AS year, pr.product_id, s.state_code, i.industry_id, s.risk_tier, s.size_band, ROUND(SUM(s.written_premium),2) AS written_premium,
        ROUND(SUM(s.earned_premium),2) AS earned_premium, ROUND(SUM(s.incurred_loss),2) AS incurred_loss, SUM(s.claim_count) AS claim_count,
        ROUND(SUM(s.earned_policy_years),4) AS earned_policy_years
        FROM mart_p1_ay_segment s JOIN products pr ON pr.product_name=s.product_name JOIN industries i ON i.industry_name=s.industry_name
        WHERE s.yr BETWEEN 2019 AND 2024 GROUP BY 1,2,3,4,5,6""",
}
ROLES = {"dim_product": ("Dimension", "1 row per product"), "dim_state": ("Dimension", "1 row per state"), "dim_industry": ("Dimension", "1 row per industry"),
         "dim_year": ("Dimension", "1 row per year"), "dim_risk_tier": ("Dimension", "1 row per tier"),
         "fact_product_state": ("Fact", "year x product x state (premium, loss, expense, commission)"),
         "fact_segment": ("Fact", "year x product x state x industry x tier x size band (premium and loss; no expenses)")}
RELATIONSHIPS = [("fact_product_state[product_id]", "dim_product[product_id]", ""), ("fact_product_state[state_code]", "dim_state[state_code]", ""), ("fact_product_state[year]", "dim_year[year]", ""),
                 ("fact_segment[product_id]", "dim_product[product_id]", ""), ("fact_segment[state_code]", "dim_state[state_code]", ""), ("fact_segment[industry_id]", "dim_industry[industry_id]", ""),
                 ("fact_segment[risk_tier]", "dim_risk_tier[risk_tier]", ""), ("fact_segment[year]", "dim_year[year]", "")]
RULES = ["Expenses/commissions exist only in `fact_product_state`; do NOT slice expense or combined ratio by industry or risk tier (they would show blank/misleading values). Use loss ratio on `fact_segment` for those cuts.",
         "All ratios divide by EARNED premium. Never divide incurred loss by written premium.",
         "Accident year 2024 is immature (case-incurred, no IBNR). Offer a slicer default of 2019-2023 and show a note on 2024.",
         "Hide the key columns and numeric base columns; expose only measures.", "A What-if parameter table `Target Margin` (Modeling > New parameter; 0%-10%, default 3%) drives the indicated rate change."]
f = lambda tbl, col: f"SUM({tbl}[{col}])"
MEASURES = [
 ("Premium", "GWP", "SUM(fact_product_state[written_premium])", "$#,##0", "Gross written premium"),
 ("Premium", "Earned Premium", "SUM(fact_product_state[earned_premium])", "$#,##0", "Earned premium (pro-rata)"),
 ("Premium", "GWP Growth %", "VAR prev = CALCULATE([GWP], FILTER(ALL(dim_year), dim_year[year] = MAX(dim_year[year]) - 1))\nRETURN DIVIDE([GWP] - prev, prev)", "0.0%", "Year-over-year GWP growth"),
 ("Loss", "Incurred Loss", "SUM(fact_product_state[incurred_loss])", "$#,##0", "Paid + case reserves (case-incurred)"),
 ("Loss", "Paid Loss", "SUM(fact_product_state[paid_loss])", "$#,##0", "Cumulative loss payments"),
 ("Loss", "Loss Ratio", "DIVIDE([Incurred Loss], [Earned Premium])", "0.0%", "Incurred / earned"),
 ("Loss", "Paid Loss Ratio", "DIVIDE([Paid Loss], [Earned Premium])", "0.0%", "Paid / earned"),
 ("Loss", "Claim Count", "SUM(fact_product_state[claim_count])", "#,##0", "Claims by accident year"),
 ("Expense", "Commissions", "SUM(fact_product_state[commissions])", "$#,##0", "Broker commissions"),
 ("Expense", "Other Expenses", "SUM(fact_product_state[other_expenses])", "$#,##0", "UW/admin/tech/ULAE/tax expense"),
 ("Expense", "Expense Ratio", "DIVIDE([Commissions] + [Other Expenses], [Earned Premium])", "0.0%", "Expense / earned"),
 ("Profitability", "Combined Ratio", "[Loss Ratio] + [Expense Ratio]", "0.0%", "Loss + expense ratio"),
 ("Profitability", "Underwriting Margin", "[Earned Premium] - [Incurred Loss] - [Commissions] - [Other Expenses]", "$#,##0", "EP - incurred - commissions - expenses"),
 ("Profitability", "Underwriting Margin %", "DIVIDE([Underwriting Margin], [Earned Premium])", "0.0%", "Margin as % of EP"),
 ("Pricing", "Selected Target Margin", "SELECTEDVALUE('Target Margin'[Target Margin], 0.03)", "0.0%", "Reads the What-if parameter table (Modeling > New parameter: Target Margin, 0 to 0.10, step 0.005, default 0.03)"),
 ("Pricing", "Permissible Loss Ratio", "1 - [Expense Ratio] - [Selected Target Margin]", "0.0%", "Loss ratio that leaves the target margin"),
 ("Pricing", "Indicated Rate Change", "DIVIDE([Loss Ratio], [Permissible Loss Ratio]) - 1", "+0.0%;-0.0%", "Directional; no IBNR/trend"),
 ("Concentration", "State GWP Share", "DIVIDE([GWP], CALCULATE([GWP], ALL(dim_state)))", "0.0%", "Share of GWP"),
 ("Concentration", "State HHI", "SUMX(VALUES(dim_state[state_code]), [State GWP Share] ^ 2)", "0.0000", "Herfindahl index across states"),
 ("Segment", "Segment Earned Premium", "SUM(fact_segment[earned_premium])", "$#,##0", "From the segment fact"),
 ("Segment", "Segment Loss Ratio", "DIVIDE(SUM(fact_segment[incurred_loss]), SUM(fact_segment[earned_premium]))", "0.0%", "Use for industry/tier/size cuts"),
 ("Segment", "Segment Frequency", "DIVIDE(SUM(fact_segment[claim_count]), SUM(fact_segment[earned_policy_years]))", "0.000", "Claims per earned policy-year"),
 ("Segment", "Segment Premium per Policy-Year", "DIVIDE(SUM(fact_segment[earned_premium]), SUM(fact_segment[earned_policy_years]))", "$#,##0", "Average rate level"),
]
PAGES = [
 ("Executive Overview", "One-screen health check of the book: size, growth, profitability.", ["Year", "Product", "Region"], [
   ("GWP", "Card", "[GWP]"), ("Earned Premium", "Card", "[Earned Premium]"), ("Loss Ratio", "Card", "[Loss Ratio]"), ("Combined Ratio", "Card", "[Combined Ratio]"), ("UW Margin", "Card", "[Underwriting Margin]"),
   ("GWP by year", "Column chart", "dim_year[year], [GWP]"), ("Ratios by year", "Line chart", "[Loss Ratio], [Expense Ratio], [Combined Ratio]"), ("GWP by product", "Donut", "dim_product[product_name], [GWP]")]),
 ("Product Profitability", "Which lines make or lose money and why.", ["Year", "State"], [
   ("Combined ratio by product", "Stacked bar", "[Loss Ratio], [Expense Ratio] by product"), ("Product table", "Table", "product, EP, LR, ER, CR, UW margin"), ("Indicated rate change", "Bar chart", "[Indicated Rate Change] by product; What-if Target Margin slicer"),
   ("Loss ratio heatmap", "Matrix", "product x year, [Loss Ratio], conditional colour"), ("Margin waterfall", "Waterfall", "EP, incurred, commissions, expenses, margin")]),
 ("State & Industry Performance", "Where profitability and concentration problems sit.", ["Year", "Region", "Hazard group"], [
   ("State combined ratio", "Filled map / bar", "state, [Combined Ratio]"), ("Growth vs loss ratio", "Scatter", "x [GWP Growth %], y [Loss Ratio], size [GWP], detail state"), ("Industry loss ratio", "Bar chart", "dim_industry[industry_name], [Segment Loss Ratio]"),
   ("State share & HHI", "Card", "[State HHI]"), ("Hot spots", "Table", "industry, state, [Segment Earned Premium], [Segment Loss Ratio]")]),
 ("Pricing & Risk Tier", "Is premium adequate for the risk taken?", ["Year", "Product"], [
   ("Loss ratio by tier", "Column chart", "dim_risk_tier[risk_tier], [Segment Loss Ratio]"), ("Premium per policy-year by tier", "Column chart", "[Segment Premium per Policy-Year]"),
   ("Frequency by tier", "Column chart", "[Segment Frequency]"), ("Size band profitability", "Bar chart", "size_band, [Segment Loss Ratio]"), ("Tier table", "Table", "tier, EP, LR, frequency, premium per policy-year")]),
]
