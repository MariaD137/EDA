-- GENERATED from sql/templates/02_retention_broker_analysis.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Project 3 retention and broker analysis. Renewal denominator = decided expiring terms (Pending excluded; mid-term cancellations are separate).
-- name: P3_Q01_renewal_rates_by_expiry_year
-- question: 1. What are the renewal, insured-declined and carrier non-renewal rates by expiry year?
-- kpi: Renewal Rate, Non-Renewal Rate
-- action: Track the split between customer-driven and carrier-driven loss of business.
SELECT expiry_year, SUM(is_eligible) AS eligible_terms, SUM(is_renewed) AS renewed, ROUND(SUM(is_renewed) * 1.0 / SUM(is_eligible), 4) AS renewal_rate,
       ROUND(SUM(is_insured_declined) * 1.0 / SUM(is_eligible), 4) AS insured_declined_rate, ROUND(SUM(is_carrier_nonrenewed) * 1.0 / SUM(is_eligible), 4) AS carrier_nonrenewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 GROUP BY expiry_year ORDER BY expiry_year;

-- name: P3_Q02_renewal_by_product_year
-- question: 2. How does the renewal rate differ by line and year?
-- kpi: Renewal Rate by Product
-- action: Lines with falling retention need pricing or service attention.
SELECT product_name, expiry_year, SUM(is_eligible) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / SUM(is_eligible), 4) AS renewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND expiry_year BETWEEN 2020 AND 2024 GROUP BY product_name, expiry_year ORDER BY 1, 2;

-- name: P3_Q03_renewal_by_state_rank
-- question: 3. Which states retain best and worst (expiry 2022-2024), with ranking?
-- kpi: Renewal Rate by State
-- action: Investigate low-retention states for competitive pricing pressure or service gaps.
SELECT state_code, SUM(is_eligible) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / SUM(is_eligible), 4) AS renewal_rate,
       RANK() OVER (ORDER BY SUM(is_renewed) * 1.0 / SUM(is_eligible)) AS worst_rank
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND expiry_year BETWEEN 2022 AND 2024 GROUP BY state_code ORDER BY worst_rank;

-- name: P3_Q04_renewal_by_industry
-- question: 4. Which industries have the lowest renewal rates (expiry 2022-2024)?
-- kpi: Renewal Rate by Industry
-- action: Pair with loss ratio to decide whether to defend or let go.
SELECT industry_name, hazard_group, SUM(is_eligible) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / SUM(is_eligible), 4) AS renewal_rate,
       ROUND(SUM(is_carrier_nonrenewed) * 1.0 / SUM(is_eligible), 4) AS carrier_nonrenewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND expiry_year BETWEEN 2022 AND 2024 GROUP BY industry_name, hazard_group ORDER BY renewal_rate;

-- name: P3_Q05_renewal_by_size_and_tier
-- question: 5. How do size band and risk tier affect retention?
-- kpi: Renewal Rate by Segment
-- action: Retention differences by segment shape service models.
SELECT size_band, risk_tier, SUM(is_eligible) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / SUM(is_eligible), 4) AS renewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND expiry_year BETWEEN 2022 AND 2024 GROUP BY size_band, risk_tier ORDER BY 1, 2;

-- name: P3_Q06_price_change_vs_retention
-- question: 6. How strongly does the renewal premium increase predict non-renewal (price sensitivity)?
-- kpi: Renewal Premium Change, Renewal Rate
-- action: Quantify the retention cost of rate actions before filing them.
SELECT CASE WHEN renewal_premium_change < 0 THEN '1. decrease' WHEN renewal_premium_change < 0.05 THEN '2. 0 to 5%' WHEN renewal_premium_change < 0.10 THEN '3. 5 to 10%' WHEN renewal_premium_change < 0.20 THEN '4. 10 to 20%' ELSE '5. 20%+' END AS premium_change_band,
       COUNT(*) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate, ROUND(SUM(is_insured_declined) * 1.0 / COUNT(*), 4) AS insured_declined_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND renewal_quoted_premium IS NOT NULL GROUP BY 1 ORDER BY 1;

-- name: P3_Q07_price_sensitivity_by_product
-- question: 7. Is price sensitivity different by line (renewal rate when increase >= 15% vs < 5%)?
-- kpi: Renewal Rate by Price Band and Product
-- action: Lines with steep drop-offs need gradual, targeted rate rather than blanket increases.
SELECT product_name, SUM(CASE WHEN renewal_premium_change < 0.05 THEN is_renewed END) * 1.0 / NULLIF(SUM(CASE WHEN renewal_premium_change < 0.05 THEN 1 END), 0) AS renewal_rate_small_change,
       SUM(CASE WHEN renewal_premium_change >= 0.15 THEN is_renewed END) * 1.0 / NULLIF(SUM(CASE WHEN renewal_premium_change >= 0.15 THEN 1 END), 0) AS renewal_rate_large_increase,
       SUM(CASE WHEN renewal_premium_change >= 0.15 THEN 1 ELSE 0 END) AS large_increase_terms
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND renewal_quoted_premium IS NOT NULL GROUP BY product_name ORDER BY 1;

-- name: P3_Q08_prior_claims_vs_renewal
-- question: 8. How do prior claims on the expiring term relate to renewal outcome?
-- kpi: Prior Claim Effect on Renewal
-- action: Claims experience drives both carrier action and customer dissatisfaction; separate the two effects.
SELECT CASE WHEN prior_claim_count >= 3 THEN '3+' ELSE CAST(prior_claim_count AS VARCHAR(2)) END AS prior_claims, COUNT(*) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate,
       ROUND(SUM(is_insured_declined) * 1.0 / COUNT(*), 4) AS insured_declined_rate, ROUND(SUM(is_carrier_nonrenewed) * 1.0 / COUNT(*), 4) AS carrier_nonrenewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 GROUP BY 1 ORDER BY 1;

-- name: P3_Q09_prior_claim_and_price_interaction
-- question: 9. Do customers with claims who also get large increases leave more (interaction)?
-- kpi: Renewal Rate by Claim x Price
-- action: Customers with a claim and a 15%+ increase are the highest-attrition group.
SELECT CASE WHEN prior_claim_count > 0 THEN 'Had claim' ELSE 'No claim' END AS claim_flag, CASE WHEN renewal_premium_change >= 0.15 THEN '15%+ increase' ELSE '<15% change' END AS price_flag,
       COUNT(*) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND renewal_quoted_premium IS NOT NULL GROUP BY 1, 2 ORDER BY 1, 2;

-- name: P3_Q10_nonrenewal_reasons
-- question: 10. Why do customers and the carrier end relationships?
-- kpi: Non-Renewal Reason Mix
-- action: Premium-increase and competitor losses are addressable; business closures are not.
SELECT renewal_outcome, non_renewal_reason, COUNT(*) AS terms, ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4) AS share_of_nonrenewals
FROM analytics_p3.renewal_fact WHERE renewal_outcome LIKE 'Non-Renewed%' GROUP BY renewal_outcome, non_renewal_reason ORDER BY terms DESC;

-- name: P3_Q11_retained_premium_vs_count
-- question: 11. How does dollar-weighted retention compare to count-based retention by year?
-- kpi: Retained Premium %
-- action: A gap means larger or smaller accounts are leaving disproportionately.
SELECT expiry_year, ROUND(SUM(is_renewed) * 1.0 / SUM(is_eligible), 4) AS count_retention,
       ROUND(SUM(CASE WHEN is_renewed = 1 THEN expiring_premium ELSE 0 END) / SUM(expiring_premium), 4) AS premium_retention, ROUND(SUM(expiring_premium), 0) AS eligible_expiring_premium
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 GROUP BY expiry_year ORDER BY expiry_year;

-- name: P3_Q12_cancellations_by_reason
-- question: 12. How many mid-term cancellations occur and why, by line?
-- kpi: Mid-Term Cancellation Rate
-- action: Non-payment is the largest driver in most books; address via payment plans.
SELECT d.product_name, c.cancellation_reason, c.initiated_by, COUNT(*) AS cancellations, ROUND(SUM(c.return_premium), 0) AS return_premium
FROM cancellations c JOIN analytics_p3.policy_dim d ON d.policy_id = c.policy_id GROUP BY d.product_name, c.cancellation_reason, c.initiated_by ORDER BY 1, cancellations DESC;

-- name: P3_Q13_retention_by_term_number
-- question: 13. Does retention improve with customer tenure (term number)?
-- kpi: Renewal Rate by Tenure
-- action: Early-term attrition suggests onboarding/first-renewal focus.
SELECT CASE WHEN term_number >= 5 THEN '5+' ELSE CAST(term_number AS VARCHAR(2)) END AS term_number, COUNT(*) AS eligible_terms, ROUND(SUM(is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 GROUP BY 1 ORDER BY 1;

-- name: P3_Q14_customer_value_deciles
-- question: 14. How is lifetime premium distributed across customers (deciles) and how do high-value customers behave?
-- kpi: Customer Lifetime Premium
-- action: Protect the top deciles with account management.
WITH c AS (SELECT customer_id, lifetime_premium, claims, terms_in_force, NTILE(10) OVER (ORDER BY lifetime_premium DESC) AS decile FROM analytics_p3.customer_fact WHERE policy_terms > 0)
SELECT decile, COUNT(*) AS customers, ROUND(SUM(lifetime_premium), 0) AS lifetime_premium, ROUND(SUM(lifetime_premium) / SUM(SUM(lifetime_premium)) OVER (), 4) AS share_of_premium,
       ROUND(AVG(CASE WHEN terms_in_force > 0 THEN 1.0 ELSE 0 END), 4) AS active_share, ROUND(AVG(claims), 3) AS avg_claims
FROM c GROUP BY decile ORDER BY decile;

-- name: P3_Q15_customer_cohort_retention
-- question: 15. How many customers from each start-year cohort still hold a policy in later years (cohort table)?
-- kpi: Cohort Retention
-- action: Cohort curves show whether newer cohorts retain better or worse than older ones.
WITH act AS (SELECT DISTINCT d.customer_id, c.cohort_year, d.effective_year AS active_year FROM analytics_p3.policy_dim d JOIN analytics_p3.customer_fact c ON c.customer_id = d.customer_id),
sz AS (SELECT cohort_year, COUNT(DISTINCT customer_id) AS cohort_size FROM act GROUP BY cohort_year)
SELECT a.cohort_year, a.active_year, a.active_year - a.cohort_year AS years_since_start, COUNT(DISTINCT a.customer_id) AS active_customers, s.cohort_size,
       ROUND(COUNT(DISTINCT a.customer_id) * 1.0 / s.cohort_size, 4) AS retention
FROM act a JOIN sz s ON s.cohort_year = a.cohort_year WHERE a.cohort_year BETWEEN 2019 AND 2023 AND a.active_year <= 2024 GROUP BY a.cohort_year, a.active_year, s.cohort_size ORDER BY 1, 2;

-- name: P3_Q16_broker_production_ranking
-- question: 16. Who are the top 25 brokers by written premium (2022-2024) and what is their cumulative share?
-- kpi: Broker Production, Cumulative Share
-- action: Top producers deserve relationship management and performance reviews.
WITH b AS (SELECT broker_id, SUM(written_premium) AS gwp FROM analytics_p3.broker_year WHERE yr BETWEEN 2022 AND 2024 GROUP BY broker_id)
SELECT * FROM (SELECT b.broker_id, br.broker_name, br.broker_type, br.appointment_tier, ROUND(b.gwp, 0) AS gwp_2022_24, RANK() OVER (ORDER BY b.gwp DESC) AS production_rank,
       ROUND(SUM(b.gwp) OVER (ORDER BY b.gwp DESC) / SUM(b.gwp) OVER (), 4) AS cumulative_share FROM b JOIN brokers br ON br.broker_id = b.broker_id) t WHERE production_rank <= 25 ORDER BY production_rank;

-- name: P3_Q17_broker_concentration
-- question: 17. How concentrated is premium among brokers (top 10, top 100, HHI)?
-- kpi: Broker Concentration
-- action: Dependence on a few brokers is a business-continuity risk.
WITH b AS (SELECT broker_id, SUM(written_premium) AS gwp FROM analytics_p3.broker_year WHERE yr BETWEEN 2022 AND 2024 GROUP BY broker_id),
r AS (SELECT gwp, ROW_NUMBER() OVER (ORDER BY gwp DESC) AS rn, gwp / SUM(gwp) OVER () AS share FROM b)
SELECT COUNT(*) AS brokers_with_premium, ROUND(SUM(CASE WHEN rn <= 10 THEN share END), 4) AS top_10_share, ROUND(SUM(CASE WHEN rn <= 100 THEN share END), 4) AS top_100_share,
       ROUND(SUM(CASE WHEN rn <= 200 THEN share END), 4) AS top_200_share, ROUND(SUM(share * share), 5) AS hhi FROM r;

-- name: P3_Q18_broker_loss_ratio_vs_production
-- question: 18. Which large producers (top 200) have the worst loss ratios (2021-2023)?
-- kpi: Broker Loss Ratio, Production
-- action: High production plus a high loss ratio is the priority review list.
SELECT * FROM (
  SELECT b.broker_id, br.broker_name, br.broker_type, br.appointment_tier, ROUND(SUM(b.written_premium), 0) AS gwp, ROUND(SUM(b.earned_premium), 0) AS earned_premium, SUM(b.claim_count) AS claims,
         ROUND(SUM(b.incurred_loss) / NULLIF(SUM(b.earned_premium), 0), 4) AS loss_ratio, ROUND(SUM(b.commission_amount) / NULLIF(SUM(b.written_premium), 0), 4) AS commission_rate,
         ROUND(SUM(b.earned_premium) - SUM(b.incurred_loss) - SUM(b.commission_amount), 0) AS premium_after_loss_and_commission,
         RANK() OVER (ORDER BY SUM(b.written_premium) DESC) AS production_rank
  FROM analytics_p3.broker_year b JOIN brokers br ON br.broker_id = b.broker_id WHERE b.yr BETWEEN 2021 AND 2023 GROUP BY b.broker_id, br.broker_name, br.broker_type, br.appointment_tier
) t WHERE production_rank <= 200 ORDER BY loss_ratio DESC LIMIT 20;

-- name: P3_Q19_broker_type_scorecard
-- question: 19. How do broker channels compare on production, loss ratio, commission, quote-to-bind and decline rate (2021-2023)?
-- kpi: Broker Scorecard
-- action: Channel-level view for distribution strategy.
SELECT br.broker_type, COUNT(DISTINCT b.broker_id) AS brokers, ROUND(SUM(b.written_premium), 0) AS gwp, ROUND(SUM(b.incurred_loss) / SUM(b.earned_premium), 4) AS loss_ratio,
       ROUND(SUM(b.commission_amount) / SUM(b.written_premium), 4) AS commission_rate, ROUND(SUM(b.quotes_bound) * 1.0 / NULLIF(SUM(b.quotes_bound) + SUM(b.quotes_quoted_not_bound), 0), 4) AS quote_to_bind,
       ROUND(SUM(b.quotes_declined) * 1.0 / SUM(b.quotes), 4) AS decline_rate
FROM analytics_p3.broker_year b JOIN brokers br ON br.broker_id = b.broker_id WHERE b.yr BETWEEN 2021 AND 2023 GROUP BY br.broker_type ORDER BY gwp DESC;

-- name: P3_Q20_quote_to_bind_by_product_year
-- question: 20. What is the quote-to-bind ratio by line and year?
-- kpi: Quote-to-Bind Ratio
-- action: Falling conversion signals pricing competitiveness issues.
SELECT p.product_name, CAST(EXTRACT(YEAR FROM (q.quote_date)::date) AS INTEGER) AS quote_year, COUNT(*) AS quotes, SUM(CASE WHEN q.quote_status = 'Bound' THEN 1 ELSE 0 END) AS bound,
       ROUND(SUM(CASE WHEN q.quote_status = 'Bound' THEN 1 ELSE 0 END) * 1.0 / NULLIF(SUM(CASE WHEN q.quote_status <> 'Declined by Underwriting' THEN 1 ELSE 0 END), 0), 4) AS quote_to_bind
FROM quotes q JOIN products p ON p.product_id = q.product_id WHERE CAST(EXTRACT(YEAR FROM (q.quote_date)::date) AS INTEGER) BETWEEN 2019 AND 2024 GROUP BY p.product_name, CAST(EXTRACT(YEAR FROM (q.quote_date)::date) AS INTEGER) ORDER BY 1, 2;

-- name: P3_Q21_decline_and_lost_reasons
-- question: 21. Why are quotes declined or lost?
-- kpi: Decline Reason, Lost Reason Mix
-- action: Lost-on-price is addressable by rate competitiveness; declines reflect appetite.
SELECT quote_status, COALESCE(decline_reason, lost_reason, 'n/a') AS reason, COUNT(*) AS quotes, ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY quote_status), 4) AS share_within_status
FROM quotes WHERE quote_status <> 'Bound' GROUP BY quote_status, COALESCE(decline_reason, lost_reason, 'n/a') ORDER BY 1, quotes DESC;

-- name: P3_Q22_broker_tier_performance
-- question: 22. Does broker appointment tier (Platinum..Bronze) track performance?
-- kpi: Broker Tier Scorecard
-- action: If tier is unrelated to loss ratio, tiering rules need redesign.
SELECT br.appointment_tier, COUNT(DISTINCT b.broker_id) AS brokers, ROUND(SUM(b.written_premium), 0) AS gwp, ROUND(SUM(b.written_premium) / COUNT(DISTINCT b.broker_id), 0) AS gwp_per_broker,
       ROUND(SUM(b.incurred_loss) / SUM(b.earned_premium), 4) AS loss_ratio, ROUND(SUM(b.commission_amount) / SUM(b.written_premium), 4) AS commission_rate
FROM analytics_p3.broker_year b JOIN brokers br ON br.broker_id = b.broker_id WHERE b.yr BETWEEN 2021 AND 2023 GROUP BY br.appointment_tier ORDER BY gwp DESC;

-- name: P3_Q23_broker_renewal_rates
-- question: 23. Which brokers (at least 100 eligible renewals, expiry 2022-2024) retain best and worst?
-- kpi: Broker Renewal Rate
-- action: Low-retention brokers may be shopping the account; service-level conversations needed.
SELECT * FROM (SELECT r.broker_id, br.broker_name, br.broker_type, COUNT(*) AS eligible_terms, ROUND(SUM(r.is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate,
       RANK() OVER (ORDER BY SUM(r.is_renewed) * 1.0 / COUNT(*)) AS worst_rank
FROM analytics_p3.renewal_fact r JOIN brokers br ON br.broker_id = r.broker_id WHERE r.is_eligible = 1 AND r.expiry_year BETWEEN 2022 AND 2024 GROUP BY r.broker_id, br.broker_name, br.broker_type HAVING COUNT(*) >= 100) t
WHERE worst_rank <= 15 ORDER BY worst_rank;

-- name: P3_Q24_broker_growth_vs_loss_ratio
-- question: 24. Which brokers grew fastest (GWP 2022 to 2024, min $1M in 2024) and what are their loss ratios?
-- kpi: Broker Growth, Loss Ratio
-- action: Fast growth with a poor loss ratio flags adverse selection by the broker.
WITH g AS (SELECT broker_id, SUM(CASE WHEN yr = 2024 THEN written_premium END) AS w24, SUM(CASE WHEN yr = 2022 THEN written_premium END) AS w22 FROM analytics_p3.broker_year GROUP BY broker_id),
l AS (SELECT broker_id, SUM(incurred_loss) / NULLIF(SUM(earned_premium), 0) AS lr FROM analytics_p3.broker_year WHERE yr BETWEEN 2021 AND 2023 GROUP BY broker_id)
SELECT g.broker_id, br.broker_name, br.broker_type, ROUND(g.w22, 0) AS gwp_2022, ROUND(g.w24, 0) AS gwp_2024, ROUND(g.w24 / g.w22 - 1, 4) AS growth, ROUND(l.lr, 4) AS loss_ratio
FROM g JOIN l ON l.broker_id = g.broker_id JOIN brokers br ON br.broker_id = g.broker_id WHERE g.w24 >= 1000000 AND g.w22 >= 200000 ORDER BY growth DESC LIMIT 15;

-- name: P3_Q25_broker_commission_vs_quality
-- question: 25. Is higher commission paid to brokers with better loss ratios (commission band vs loss ratio)?
-- kpi: Commission vs Quality
-- action: Commission should reward quality; a flat or inverse relation suggests redesigning incentives.
WITH b AS (SELECT broker_id, SUM(commission_amount) / SUM(written_premium) AS cr, SUM(incurred_loss) / NULLIF(SUM(earned_premium), 0) AS lr, SUM(earned_premium) AS ep FROM analytics_p3.broker_year WHERE yr BETWEEN 2021 AND 2023 GROUP BY broker_id HAVING SUM(earned_premium) > 250000 AND SUM(written_premium) > 0)
SELECT commission_quartile, COUNT(*) AS brokers, ROUND(AVG(cr), 4) AS avg_commission_rate, ROUND(SUM(lr * ep) / SUM(ep), 4) AS premium_weighted_loss_ratio
FROM (SELECT cr, lr, ep, NTILE(4) OVER (ORDER BY cr) AS commission_quartile FROM b) q GROUP BY commission_quartile ORDER BY 1;

-- name: P3_Q26_pending_renewal_pipeline_at_risk
-- question: 26. Which pending renewals (offer made, outcome unknown) carry large increases or prior claims and are at risk?
-- kpi: Renewal Pipeline at Risk
-- action: Prioritise retention outreach on high-premium pending accounts with 15%+ increases.
SELECT product_name, COUNT(*) AS pending_terms, ROUND(SUM(expiring_premium), 0) AS pending_expiring_premium,
       SUM(CASE WHEN renewal_premium_change >= 0.15 THEN 1 ELSE 0 END) AS large_increase_terms, ROUND(SUM(CASE WHEN renewal_premium_change >= 0.15 THEN expiring_premium ELSE 0 END), 0) AS premium_with_large_increase,
       SUM(CASE WHEN prior_claim_count > 0 THEN 1 ELSE 0 END) AS with_prior_claim
FROM analytics_p3.renewal_fact WHERE renewal_outcome = 'Pending' GROUP BY product_name ORDER BY premium_with_large_increase DESC;

-- name: P3_Q27_active_customers_by_year
-- question: 27. How many customers hold a policy in each year, and how many are new, retained and lost?
-- kpi: Customer Counts
-- action: Net customer growth decomposition (new + retained - lost).
WITH cy AS (SELECT DISTINCT customer_id, effective_year AS y FROM analytics_p3.policy_dim)
SELECT a.y AS year, COUNT(*) AS active_customers, SUM(CASE WHEN p.customer_id IS NULL THEN 1 ELSE 0 END) AS new_or_returning, SUM(CASE WHEN p.customer_id IS NOT NULL THEN 1 ELSE 0 END) AS retained_from_prior_year
FROM cy a LEFT JOIN cy p ON p.customer_id = a.customer_id AND p.y = a.y - 1 WHERE a.y BETWEEN 2019 AND 2024 GROUP BY a.y ORDER BY a.y;

-- name: P3_Q28_multi_product_customers
-- question: 28. Are customers who hold more than one line more loyal?
-- kpi: Cross-sell vs Retention
-- action: Cross-sell programs are a retention lever if multi-line customers retain better.
SELECT CASE WHEN f.products_held >= 3 THEN '3+' ELSE CAST(f.products_held AS VARCHAR(2)) END AS lines_held, COUNT(DISTINCT r.customer_id) AS customers, COUNT(*) AS eligible_terms, ROUND(SUM(r.is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate
FROM analytics_p3.renewal_fact r JOIN analytics_p3.customer_fact f ON f.customer_id = r.customer_id WHERE r.is_eligible = 1 GROUP BY 1 ORDER BY 1;

-- name: P3_Q29_rate_change_vs_retention_by_year
-- question: 29. How has the average renewal premium change moved with retention by expiry year?
-- kpi: Renewal Premium Change
-- action: Rising increases with falling retention indicates price-driven attrition.
SELECT expiry_year, ROUND(SUM(renewal_premium_change * expiring_premium) / SUM(expiring_premium), 4) AS premium_weighted_change, ROUND(SUM(is_renewed) * 1.0 / COUNT(*), 4) AS renewal_rate,
       ROUND(SUM(CASE WHEN renewal_premium_change >= 0.15 THEN 1.0 ELSE 0 END) / COUNT(*), 4) AS share_with_15pct_plus
FROM analytics_p3.renewal_fact WHERE is_eligible = 1 AND renewal_quoted_premium IS NOT NULL GROUP BY expiry_year ORDER BY expiry_year;

-- name: P3_Q30_broker_profitability_distribution
-- question: 30. What share of brokers (and of premium) is unprofitable after loss and commission (2021-2023, min $250K earned)?
-- kpi: Broker Profitability
-- action: Quantifies how many appointments to review.
WITH b AS (SELECT broker_id, SUM(earned_premium) - SUM(incurred_loss) - SUM(commission_amount) AS margin, SUM(earned_premium) AS ep FROM analytics_p3.broker_year WHERE yr BETWEEN 2021 AND 2023 GROUP BY broker_id HAVING SUM(earned_premium) >= 250000)
SELECT COUNT(*) AS brokers, SUM(CASE WHEN margin < 0 THEN 1 ELSE 0 END) AS unprofitable_brokers, ROUND(SUM(CASE WHEN margin < 0 THEN 1.0 ELSE 0 END) / COUNT(*), 4) AS share_of_brokers,
       ROUND(SUM(CASE WHEN margin < 0 THEN ep ELSE 0 END) / SUM(ep), 4) AS share_of_earned_premium, ROUND(SUM(CASE WHEN margin < 0 THEN margin ELSE 0 END), 0) AS total_negative_margin FROM b;
