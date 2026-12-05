-- GENERATED from sql/templates/02_business_analysis.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Project 1 business analysis. Every block: name / question / kpi / action. Valuation 2024-12-31 (AY2024 immature, case-incurred only).
-- name: P1_Q01_gwp_by_year
-- question: 1. What is gross written premium (GWP) by year, and how fast is it growing?
-- kpi: Gross Written Premium
-- action: Compare growth with rate change to separate rate-driven from exposure-driven growth.
SELECT yr AS year, ROUND(SUM(written_premium), 0) AS gwp,
       ROUND(SUM(written_premium) / NULLIF(LAG(SUM(written_premium)) OVER (ORDER BY yr), 0) - 1, 4) AS yoy_growth
FROM analytics_p1.ay_product_state WHERE yr BETWEEN 2019 AND 2024 GROUP BY yr ORDER BY yr;

-- name: P1_Q02_gwp_by_product_year
-- question: 2. How is GWP split by commercial line and how has each line grown?
-- kpi: Gross Written Premium
-- action: Identify lines driving growth and test whether growth is profitable (see Q08).
SELECT p.product_name, a.yr AS year, ROUND(SUM(a.written_premium), 0) AS gwp,
       ROUND(SUM(a.written_premium) / NULLIF(LAG(SUM(a.written_premium)) OVER (PARTITION BY p.product_name ORDER BY a.yr), 0) - 1, 4) AS yoy_growth
FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id
WHERE a.yr BETWEEN 2019 AND 2024 GROUP BY p.product_name, a.yr ORDER BY p.product_name, a.yr;

-- name: P1_Q03_new_vs_renewal_premium
-- question: 3. How much written premium is new business versus renewal each year?
-- kpi: New Business Premium / Renewal Premium
-- action: A rising renewal share signals a seasoned book; low new business signals growth risk.
SELECT effective_year AS year, new_or_renewal, COUNT(*) AS policies, ROUND(SUM(written_premium), 0) AS gwp,
       ROUND(SUM(written_premium) * 1.0 / SUM(SUM(written_premium)) OVER (PARTITION BY effective_year), 4) AS share_of_year
FROM analytics_p1.policy_dim WHERE effective_year BETWEEN 2019 AND 2024 GROUP BY effective_year, new_or_renewal ORDER BY 1, 2;

-- name: P1_Q04_earned_premium_by_product_year
-- question: 4. What is earned premium (EP) by line and year?
-- kpi: Earned Premium
-- action: EP is the correct denominator for every loss, expense and combined ratio.
SELECT p.product_name, a.yr AS year, ROUND(SUM(a.earned_premium), 0) AS earned_premium
FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id
WHERE a.yr BETWEEN 2019 AND 2024 GROUP BY p.product_name, a.yr ORDER BY 1, 2;

-- name: P1_Q05_loss_ratio_by_product_year
-- question: 5. What is the accident-year case-incurred loss ratio by line?
-- kpi: Loss Ratio = Incurred Loss / Earned Premium
-- action: Lines above ~65% need pricing/underwriting action. AY2024 is immature and understated.
SELECT p.product_name, a.yr AS accident_year, ROUND(SUM(a.earned_premium), 0) AS earned_premium, ROUND(SUM(a.incurred_loss), 0) AS incurred_loss,
       SUM(a.claim_count) AS claims, ROUND(SUM(a.incurred_loss) / NULLIF(SUM(a.earned_premium), 0), 4) AS loss_ratio
FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id
WHERE a.yr BETWEEN 2019 AND 2024 GROUP BY p.product_name, a.yr ORDER BY 1, 2;

-- name: P1_Q06_paid_vs_incurred_loss_ratio
-- question: 6. How different are paid and incurred loss ratios (how much is still in case reserves)?
-- kpi: Paid Loss Ratio, Incurred Loss Ratio
-- action: A wide gap marks immature years and long-tail lines (WC, GL) whose ultimate losses are higher than shown.
SELECT p.product_name, a.yr AS accident_year, ROUND(SUM(a.paid_loss) / NULLIF(SUM(a.earned_premium), 0), 4) AS paid_loss_ratio,
       ROUND(SUM(a.incurred_loss) / NULLIF(SUM(a.earned_premium), 0), 4) AS incurred_loss_ratio,
       ROUND((SUM(a.incurred_loss) - SUM(a.paid_loss)) / NULLIF(SUM(a.incurred_loss), 0), 4) AS case_reserve_share_of_incurred
FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id
WHERE a.yr BETWEEN 2019 AND 2024 GROUP BY p.product_name, a.yr ORDER BY 1, 2;

-- name: P1_Q07_combined_ratio_by_product
-- question: 7. What are the expense, commission and combined ratios by line (AY2019-2023, the more mature years)?
-- kpi: Expense Ratio, Combined Ratio, Underwriting Margin
-- action: Combined ratio above 100% means an underwriting loss before investment income.
SELECT p.product_name, ROUND(SUM(a.earned_premium), 0) AS earned_premium,
       ROUND(SUM(a.incurred_loss) / SUM(a.earned_premium), 4) AS loss_ratio,
       ROUND(SUM(a.commissions) / SUM(a.earned_premium), 4) AS commission_ratio,
       ROUND(SUM(a.other_expenses) / SUM(a.earned_premium), 4) AS other_expense_ratio,
       ROUND((SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium), 4) AS expense_ratio,
       ROUND((SUM(a.incurred_loss) + SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium), 4) AS combined_ratio,
       ROUND(SUM(a.earned_premium) - SUM(a.incurred_loss) - SUM(a.commissions) - SUM(a.other_expenses), 0) AS underwriting_margin
FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id
WHERE a.yr BETWEEN 2019 AND 2023 GROUP BY p.product_name ORDER BY combined_ratio DESC;

-- name: P1_Q08_combined_ratio_trend
-- question: 8. How has the portfolio combined ratio moved by year?
-- kpi: Combined Ratio (portfolio)
-- action: Track the direction; AY2024 is flagged immature.
SELECT yr AS year, ROUND(SUM(earned_premium), 0) AS earned_premium, ROUND(SUM(incurred_loss) / SUM(earned_premium), 4) AS loss_ratio,
       ROUND((SUM(commissions) + SUM(other_expenses)) / SUM(earned_premium), 4) AS expense_ratio,
       ROUND((SUM(incurred_loss) + SUM(commissions) + SUM(other_expenses)) / SUM(earned_premium), 4) AS combined_ratio,
       CASE WHEN yr = 2024 THEN 'immature' ELSE 'developed' END AS maturity_note
FROM analytics_p1.ay_product_state WHERE yr BETWEEN 2019 AND 2024 GROUP BY yr ORDER BY yr;

-- name: P1_Q09_state_profitability_rank
-- question: 9. Which states are most and least profitable (AY2021-2023), ranked by combined ratio?
-- kpi: Combined Ratio by State, Underwriting Margin
-- action: Review appetite and rate adequacy in the worst-ranked states with material premium.
SELECT * FROM (
  SELECT a.state_code, s.region, ROUND(SUM(a.earned_premium), 0) AS earned_premium,
         ROUND(SUM(a.incurred_loss) / SUM(a.earned_premium), 4) AS loss_ratio,
         ROUND((SUM(a.incurred_loss) + SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium), 4) AS combined_ratio,
         ROUND(SUM(a.earned_premium) - SUM(a.incurred_loss) - SUM(a.commissions) - SUM(a.other_expenses), 0) AS underwriting_margin,
         RANK() OVER (ORDER BY (SUM(a.incurred_loss) + SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium) DESC) AS worst_rank
  FROM analytics_p1.ay_product_state a JOIN states s ON s.state_code = a.state_code
  WHERE a.yr BETWEEN 2021 AND 2023 GROUP BY a.state_code, s.region
) t ORDER BY worst_rank;

-- name: P1_Q10_industry_loss_ratio
-- question: 10. Which industries have the weakest loss ratios (AY2021-2023, minimum earned premium)?
-- kpi: Loss Ratio by Industry
-- action: Tighten appetite or price for hazardous classes that run well above the portfolio average.
SELECT industry_name, hazard_group, ROUND(SUM(earned_premium), 0) AS earned_premium, SUM(claim_count) AS claims,
       ROUND(SUM(incurred_loss) / SUM(earned_premium), 4) AS loss_ratio,
       ROUND(SUM(incurred_loss) / SUM(earned_premium) - (SELECT SUM(incurred_loss) / SUM(earned_premium) FROM analytics_p1.ay_segment WHERE yr BETWEEN 2021 AND 2023), 4) AS vs_portfolio
FROM analytics_p1.ay_segment WHERE yr BETWEEN 2021 AND 2023 GROUP BY industry_name, hazard_group
HAVING SUM(earned_premium) > 1000000 ORDER BY loss_ratio DESC;

-- name: P1_Q11_pricing_adequacy_by_tier
-- question: 11. Is premium adequate for each risk tier (loss ratio and rate per exposure unit)?
-- kpi: Pricing Adequacy (Loss Ratio by Risk Tier)
-- action: A High Hazard loss ratio far above Preferred suggests tier relativities are too flat.
SELECT risk_tier, ROUND(SUM(earned_premium), 0) AS earned_premium, ROUND(SUM(incurred_loss), 0) AS incurred_loss,
       ROUND(SUM(incurred_loss) / SUM(earned_premium), 4) AS loss_ratio, ROUND(SUM(earned_premium) / SUM(earned_policy_years), 0) AS avg_earned_premium_per_policy_year,
       ROUND(SUM(claim_count) / SUM(earned_policy_years), 4) AS claim_frequency_per_policy_year
FROM analytics_p1.ay_segment WHERE yr BETWEEN 2021 AND 2023 GROUP BY risk_tier ORDER BY loss_ratio DESC;

-- name: P1_Q12_indicated_rate_change
-- question: 12. What rate change would restore a 3% underwriting margin on each line (permissible loss ratio method)?
-- kpi: Permissible Loss Ratio, Indicated Rate Change
-- action: Positive indications flag lines needing rate; read with trend and immaturity caveats (case-incurred, no IBNR).
SELECT p.product_name, ROUND(SUM(a.incurred_loss) / SUM(a.earned_premium), 4) AS loss_ratio,
       ROUND((SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium), 4) AS expense_ratio,
       ROUND(1 - (SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium) - 0.03, 4) AS permissible_loss_ratio,
       ROUND((SUM(a.incurred_loss) / SUM(a.earned_premium)) / (1 - (SUM(a.commissions) + SUM(a.other_expenses)) / SUM(a.earned_premium) - 0.03) - 1, 4) AS indicated_rate_change
FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id
WHERE a.yr BETWEEN 2021 AND 2023 GROUP BY p.product_name ORDER BY indicated_rate_change DESC;

-- name: P1_Q13_geographic_concentration
-- question: 13. How concentrated is GWP by state (share, cumulative share, HHI)?
-- kpi: State Concentration (Top-5 share, HHI)
-- action: Concentration above internal limits raises cat and regulatory exposure.
WITH s AS (SELECT state_code, SUM(written_premium) AS gwp FROM analytics_p1.ay_product_state WHERE yr = 2024 GROUP BY state_code),
t AS (SELECT state_code, gwp, gwp * 1.0 / SUM(gwp) OVER () AS share FROM s)
SELECT state_code, ROUND(gwp, 0) AS gwp_2024, ROUND(share, 4) AS share,
       ROUND(SUM(share) OVER (ORDER BY gwp DESC), 4) AS cumulative_share, RANK() OVER (ORDER BY gwp DESC) AS rank_by_gwp,
       ROUND((SELECT SUM(share * share) FROM t), 4) AS portfolio_hhi
FROM t ORDER BY gwp DESC;

-- name: P1_Q14_cat_zone_exposure
-- question: 14. How much premium and insured value sits in High catastrophe zones?
-- kpi: Cat-Zone Premium Share, Total Insured Value
-- action: Compare TIV share with premium share to see whether cat exposure is adequately priced.
WITH prem AS (SELECT cat_zone, SUM(written_premium) AS gwp FROM analytics_p1.policy_dim WHERE effective_year = 2024 GROUP BY cat_zone),
tiv AS (SELECT l.cat_zone, SUM(l.total_insured_value) AS tiv, COUNT(DISTINCT l.policy_id) AS property_policies
        FROM locations_exposures l JOIN policies p ON p.policy_id = l.policy_id WHERE CAST(EXTRACT(YEAR FROM (p.effective_date)::date) AS INTEGER) = 2024 GROUP BY l.cat_zone)
SELECT prem.cat_zone, ROUND(prem.gwp, 0) AS gwp_2024, ROUND(prem.gwp * 1.0 / SUM(prem.gwp) OVER (), 4) AS gwp_share,
       tiv.property_policies, ROUND(tiv.tiv, 0) AS total_insured_value, ROUND(tiv.tiv * 1.0 / SUM(tiv.tiv) OVER (), 4) AS tiv_share
FROM prem LEFT JOIN tiv ON tiv.cat_zone = prem.cat_zone ORDER BY prem.gwp DESC;

-- name: P1_Q15_broker_channel_mix
-- question: 15. How do broker channel types compare on premium and loss ratio?
-- kpi: GWP and Loss Ratio by Broker Type
-- action: Re-balance appointments toward channels that grow at acceptable loss ratios.
SELECT broker_type, ROUND(SUM(written_premium), 0) AS gwp, ROUND(SUM(written_premium) * 1.0 / SUM(SUM(written_premium)) OVER (), 4) AS share_of_gwp,
       ROUND(SUM(incurred_loss) / NULLIF(SUM(earned_premium), 0), 4) AS loss_ratio
FROM analytics_p1.ay_segment WHERE yr BETWEEN 2021 AND 2023 GROUP BY broker_type ORDER BY gwp DESC;

-- name: P1_Q16_rate_change_vs_premium_change
-- question: 16. How much of premium growth on renewals is rate versus exposure?
-- kpi: Average Rate Change, Average Premium Change on Renewal
-- action: Premium change above rate change implies exposure growth; the reverse implies exposure shrinkage.
SELECT p.product_name, d.effective_year AS year, COUNT(*) AS renewal_policies,
       ROUND(SUM(d.rate_change_pct * d.written_premium) / SUM(d.written_premium), 4) AS premium_weighted_rate_change,
       ROUND(SUM(d.premium_change_pct * d.written_premium) / SUM(d.written_premium), 4) AS premium_weighted_premium_change
FROM analytics_p1.policy_dim d JOIN products p ON p.product_id = d.product_id
WHERE d.new_or_renewal = 'Renewal' AND d.effective_year BETWEEN 2020 AND 2024 AND d.rate_change_pct IS NOT NULL
GROUP BY p.product_name, d.effective_year ORDER BY 1, 2;

-- name: P1_Q17_inforce_snapshot
-- question: 17. What is in force at the valuation date (policy count, premium, exposure) by line?
-- kpi: In-Force Policies, In-Force Premium
-- action: Baseline for planning and capacity.
SELECT product_name, COUNT(*) AS policies_in_force, ROUND(SUM(written_premium), 0) AS in_force_premium, ROUND(AVG(written_premium), 0) AS avg_premium
FROM analytics_p1.policy_dim WHERE effective_date <= DATE '2024-12-31' AND expiration_date > DATE '2024-12-31' AND policy_status = 'In Force'
GROUP BY product_name ORDER BY in_force_premium DESC;

-- name: P1_Q18_cancellation_rate
-- question: 18. What share of policy terms are cancelled mid-term by line?
-- kpi: Mid-Term Cancellation Rate
-- action: High non-payment cancellations point to credit/payment-plan issues.
SELECT product_name, COUNT(*) AS terms_closed_out, SUM(CASE WHEN policy_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled,
       ROUND(SUM(CASE WHEN policy_status = 'Cancelled' THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS cancellation_rate
FROM analytics_p1.policy_dim WHERE policy_status IN ('Expired', 'Cancelled') GROUP BY product_name ORDER BY cancellation_rate DESC;

-- name: P1_Q19_rolling_12m_earned_premium
-- question: 19. What is trailing-12-month earned premium by month-end (window function)?
-- kpi: Trailing 12-Month Earned Premium
-- action: Smooths seasonality when reporting growth to leadership.
WITH m AS (SELECT to_char((earned_month)::date, 'YYYY-MM') AS ym, SUM(earned_premium) AS ep FROM earned_premium_monthly WHERE earned_month <= DATE '2024-12-31' GROUP BY to_char((earned_month)::date, 'YYYY-MM'))
SELECT ym, ROUND(ep, 0) AS monthly_earned_premium,
       ROUND(SUM(ep) OVER (ORDER BY ym ROWS BETWEEN 11 PRECEDING AND CURRENT ROW), 0) AS trailing_12m_ep
FROM m WHERE ym >= '2019-01' ORDER BY ym;

-- name: P1_Q20_three_year_rolling_loss_ratio
-- question: 20. How does the rolling 3-accident-year loss ratio trend by line?
-- kpi: Rolling 3-Year Loss Ratio
-- action: Rolling windows dampen volatility from single large losses and cat years.
WITH y AS (SELECT p.product_name, a.yr, SUM(a.earned_premium) AS ep, SUM(a.incurred_loss) AS il
           FROM analytics_p1.ay_product_state a JOIN products p ON p.product_id = a.product_id WHERE a.yr BETWEEN 2019 AND 2024 GROUP BY p.product_name, a.yr)
SELECT product_name, yr AS accident_year,
       ROUND(SUM(il) OVER (PARTITION BY product_name ORDER BY yr ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) /
             SUM(ep) OVER (PARTITION BY product_name ORDER BY yr ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 4) AS rolling_3y_loss_ratio
FROM y ORDER BY 1, 2;

-- name: P1_Q21_states_worse_than_portfolio
-- question: 21. Which states combine above-average loss ratio with above-average share of premium?
-- kpi: Loss Ratio vs Portfolio, GWP Share
-- action: These are the highest-leverage states for corrective action.
WITH s AS (SELECT state_code, SUM(earned_premium) AS ep, SUM(incurred_loss) AS il FROM analytics_p1.ay_product_state WHERE yr BETWEEN 2021 AND 2023 GROUP BY state_code),
tot AS (SELECT SUM(ep) AS tep, SUM(il) AS til FROM s)
SELECT s.state_code, ROUND(s.ep, 0) AS earned_premium, ROUND(s.ep / tot.tep, 4) AS premium_share, ROUND(s.il / s.ep, 4) AS loss_ratio, ROUND(tot.til / tot.tep, 4) AS portfolio_loss_ratio
FROM s CROSS JOIN tot WHERE s.il / s.ep > tot.til / tot.tep AND s.ep / tot.tep > 1.0 / (SELECT COUNT(*) FROM s) ORDER BY loss_ratio DESC;

-- name: P1_Q22_customer_premium_pareto
-- question: 22. How concentrated is premium among customers (Pareto)?
-- kpi: Top-Customer Premium Share
-- action: Check dependence on a few accounts and consider account-level limits.
WITH c AS (SELECT customer_id, SUM(written_premium) AS prem FROM policies WHERE effective_date >= DATE '2022-01-01' GROUP BY customer_id),
r AS (SELECT customer_id, prem, ROW_NUMBER() OVER (ORDER BY prem DESC) AS rn, COUNT(*) OVER () AS n, SUM(prem) OVER (ORDER BY prem DESC) AS cum, SUM(prem) OVER () AS total FROM c)
SELECT CASE WHEN rn <= 0.01 * n THEN 'Top 1%' WHEN rn <= 0.05 * n THEN 'Top 5%' WHEN rn <= 0.2 * n THEN 'Top 20%' ELSE 'Rest' END AS customer_tier,
       COUNT(*) AS customers, ROUND(SUM(prem), 0) AS premium, ROUND(SUM(prem) / MAX(total), 4) AS share_of_premium
FROM r GROUP BY 1 ORDER BY premium DESC;

-- name: P1_Q23_size_band_profitability
-- question: 23. How does profitability differ by customer size band?
-- kpi: Loss Ratio by Size Band
-- action: Micro accounts can be expensive to serve; large accounts volatile.
SELECT size_band, ROUND(SUM(earned_premium), 0) AS earned_premium, ROUND(SUM(incurred_loss) / SUM(earned_premium), 4) AS loss_ratio,
       ROUND(SUM(claim_count) / SUM(earned_policy_years), 4) AS claim_frequency
FROM analytics_p1.ay_segment WHERE yr BETWEEN 2021 AND 2023 GROUP BY size_band ORDER BY loss_ratio DESC;

-- name: P1_Q24_industry_state_hotspots
-- question: 24. Which industry-by-state cells with material premium run the highest loss ratios?
-- kpi: Loss Ratio hot spots
-- action: Targeted underwriting review rather than blanket action.
SELECT industry_name, state_code, ROUND(SUM(earned_premium), 0) AS earned_premium, SUM(claim_count) AS claims, ROUND(SUM(incurred_loss) / SUM(earned_premium), 4) AS loss_ratio
FROM analytics_p1.ay_segment WHERE yr BETWEEN 2021 AND 2023 GROUP BY industry_name, state_code
HAVING SUM(earned_premium) > 400000 AND SUM(claim_count) >= 15 ORDER BY loss_ratio DESC LIMIT 15;

-- name: P1_Q25_premium_per_exposure
-- question: 25. What is the average rate per exposure unit by line?
-- kpi: Average Premium per Exposure Unit
-- action: Exposure bases differ by line (payroll, receipts, TIV, vehicles) so compare only within a line over time.
SELECT p.product_name, p.exposure_basis, d.effective_year AS year, ROUND(SUM(d.written_premium) / SUM(d.exposure_units), 4) AS premium_per_exposure_unit
FROM analytics_p1.policy_dim d JOIN products p ON p.product_id = d.product_id WHERE d.effective_year BETWEEN 2019 AND 2024
GROUP BY p.product_name, p.exposure_basis, d.effective_year ORDER BY 1, 3;

-- name: P1_Q26_cat_event_losses
-- question: 26. How much incurred loss is attributed to (fictional) catastrophe events?
-- kpi: Cat Loss, Cat Loss Ratio Load
-- action: Quantify cat load needed in pricing for exposed states.
SELECT c.cat_event_code, e.event_type, COUNT(*) AS claims, ROUND(SUM(c.incurred_loss), 0) AS incurred_loss, ROUND(SUM(c.paid_loss), 0) AS paid_loss
FROM analytics_p1.claim_fact c JOIN cat_events e ON e.cat_event_code = c.cat_event_code GROUP BY c.cat_event_code, e.event_type ORDER BY incurred_loss DESC;

-- name: P1_Q27_commission_rate_by_product
-- question: 27. What are average commission rates and commission dollars by line?
-- kpi: Commission Ratio
-- action: Commission is the largest controllable acquisition cost.
SELECT p.product_name, ROUND(SUM(c.commission_amount) / SUM(t.written_premium), 4) AS effective_commission_rate, ROUND(SUM(c.commission_amount), 0) AS commission_dollars
FROM commissions c JOIN premium_transactions t ON t.transaction_id = c.transaction_id JOIN policies pol ON pol.policy_id = c.policy_id JOIN products p ON p.product_id = pol.product_id
GROUP BY p.product_name ORDER BY effective_commission_rate DESC;

-- name: P1_Q28_growth_vs_profitability_by_state
-- question: 28. Which states are growing fastest, and is that growth profitable?
-- kpi: GWP Growth vs Loss Ratio
-- action: Fast growth with a high loss ratio is adverse selection risk.
WITH g AS (SELECT state_code, SUM(CASE WHEN yr = 2024 THEN written_premium END) AS w24, SUM(CASE WHEN yr = 2022 THEN written_premium END) AS w22 FROM analytics_p1.ay_product_state GROUP BY state_code),
l AS (SELECT state_code, SUM(incurred_loss) / SUM(earned_premium) AS lr FROM analytics_p1.ay_product_state WHERE yr BETWEEN 2021 AND 2023 GROUP BY state_code)
SELECT g.state_code, ROUND(g.w24, 0) AS gwp_2024, ROUND(g.w24 / g.w22 - 1, 4) AS growth_2022_to_2024, ROUND(l.lr, 4) AS loss_ratio,
       CASE WHEN g.w24 / g.w22 - 1 > 0.1 AND l.lr > 0.65 THEN 'Growing, unprofitable' WHEN g.w24 / g.w22 - 1 > 0.1 THEN 'Growing, profitable'
            WHEN l.lr > 0.65 THEN 'Flat, unprofitable' ELSE 'Flat, profitable' END AS quadrant
FROM g JOIN l ON l.state_code = g.state_code ORDER BY growth_2022_to_2024 DESC;
