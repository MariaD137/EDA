-- GENERATED from sql/templates/02_claims_analysis.sql by database/render_sql.py (postgres dialect). Edit the template, not this file.
-- Project 2 claims analysis. Incurred = paid + case reserve (case-incurred; no IBNR). Valuation 2024-12-31. AY2023-24 immature.
-- name: P2_Q01_claim_frequency_by_product_year
-- question: 1. What is claim frequency (claims per earned policy-year) by line and accident year?
-- kpi: Claim Frequency
-- action: Rising frequency with flat severity points to underwriting/mix; compare with exposure growth.
WITH ey AS (SELECT d.product_name, e.calendar_year AS yr, SUM(e.earned_policy_years) AS epy
            FROM analytics_p2.earned_year e JOIN analytics_p2.policy_dim d ON d.policy_id = e.policy_id GROUP BY d.product_name, e.calendar_year),
cl AS (SELECT product_name, accident_year AS yr, COUNT(*) AS claims FROM analytics_p2.claim_detail GROUP BY product_name, accident_year)
SELECT ey.product_name, ey.yr AS accident_year, ROUND(ey.epy, 0) AS earned_policy_years, cl.claims, ROUND(cl.claims / ey.epy, 4) AS frequency
FROM ey JOIN cl ON cl.product_name = ey.product_name AND cl.yr = ey.yr WHERE ey.yr BETWEEN 2019 AND 2024 ORDER BY 1, 2;

-- name: P2_Q02_severity_mean_median_by_product
-- question: 2. What are mean and median incurred severity by line (median via window function)?
-- kpi: Claim Severity
-- action: A mean far above the median signals a heavy tail; manage large losses separately.
WITH r AS (SELECT product_name, incurred_loss, ROW_NUMBER() OVER (PARTITION BY product_name ORDER BY incurred_loss) AS rn, COUNT(*) OVER (PARTITION BY product_name) AS n FROM analytics_p2.claim_detail),
med AS (SELECT product_name, AVG(incurred_loss) AS median_severity FROM r WHERE rn IN ((n + 1) / 2, (n + 2) / 2) GROUP BY product_name)
SELECT c.product_name, COUNT(*) AS claims, ROUND(AVG(c.incurred_loss), 0) AS mean_severity, ROUND(m.median_severity, 0) AS median_severity,
       ROUND(AVG(c.incurred_loss) / m.median_severity, 2) AS mean_to_median, ROUND(MAX(c.incurred_loss), 0) AS max_claim
FROM analytics_p2.claim_detail c JOIN med m ON m.product_name = c.product_name GROUP BY c.product_name, m.median_severity ORDER BY mean_severity DESC;

-- name: P2_Q03_paid_reserve_incurred_by_product
-- question: 3. How are incurred dollars split between paid and outstanding case reserves by line?
-- kpi: Paid, Case Reserve, Incurred
-- action: A high reserve share marks long-tail lines whose ultimate cost is more uncertain.
SELECT product_name, ROUND(SUM(paid_loss), 0) AS paid, ROUND(SUM(case_reserve), 0) AS case_reserve, ROUND(SUM(incurred_loss), 0) AS incurred,
       ROUND(SUM(case_reserve) / SUM(incurred_loss), 4) AS reserve_share_of_incurred
FROM analytics_p2.claim_detail GROUP BY product_name ORDER BY incurred DESC;

-- name: P2_Q04_status_mix_by_accident_year
-- question: 4. What share of claims is open, closed or reopened by accident year?
-- kpi: Open Claim Rate, Reopen Rate
-- action: Open share decays with age; a high share on old years signals slow closure.
SELECT accident_year, COUNT(*) AS claims, SUM(CASE WHEN claim_status = 'Closed' THEN 1 ELSE 0 END) AS closed, SUM(CASE WHEN claim_status = 'Open' THEN 1 ELSE 0 END) AS open_claims,
       SUM(CASE WHEN claim_status = 'Reopened' THEN 1 ELSE 0 END) AS reopened, ROUND(SUM(is_open) * 1.0 / COUNT(*), 4) AS open_rate
FROM analytics_p2.claim_detail GROUP BY accident_year ORDER BY accident_year;

-- name: P2_Q05_open_rate_by_product
-- question: 5. Which lines have the highest open-claim rate for developed years (AY2019-2022)?
-- kpi: Open Claim Rate
-- action: Persistent openness (GL) drives reserve uncertainty and ULAE cost.
SELECT product_name, COUNT(*) AS claims, ROUND(SUM(is_open) * 1.0 / COUNT(*), 4) AS open_rate, ROUND(SUM(case_reserve), 0) AS case_reserve
FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2019 AND 2022 GROUP BY product_name ORDER BY open_rate DESC;

-- name: P2_Q06_report_lag_distribution
-- question: 6. How long do claims take to be reported (lag buckets) by line?
-- kpi: Report Lag
-- action: Long lag lines (GL) need IBNR-style provisions and late-report monitoring.
SELECT product_name, CASE WHEN report_lag_days <= 1 THEN '0-1 days' WHEN report_lag_days <= 7 THEN '2-7 days' WHEN report_lag_days <= 30 THEN '8-30 days'
       WHEN report_lag_days <= 90 THEN '31-90 days' ELSE '91+ days' END AS lag_bucket, COUNT(*) AS claims,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY product_name), 4) AS share
FROM analytics_p2.claim_detail GROUP BY product_name, 2 ORDER BY 1, 2;

-- name: P2_Q07_days_to_close_by_product
-- question: 7. How many days from report to close for closed claims (mean, 90th percentile via window)?
-- kpi: Days to Close
-- action: Slow-closing lines tie up reserves and adjuster capacity.
WITH r AS (SELECT product_name, days_to_close, ROW_NUMBER() OVER (PARTITION BY product_name ORDER BY days_to_close) AS rn, COUNT(*) OVER (PARTITION BY product_name) AS n
           FROM analytics_p2.claim_detail WHERE claim_status = 'Closed' AND days_to_close IS NOT NULL)
SELECT product_name, COUNT(*) AS closed_claims, ROUND(AVG(days_to_close), 1) AS mean_days, MAX(CASE WHEN rn = (n + 1) / 2 THEN days_to_close END) AS median_days,
       MAX(CASE WHEN rn = CAST(0.9 * n AS INTEGER) + 1 THEN days_to_close END) AS p90_days
FROM r GROUP BY product_name ORDER BY mean_days DESC;

-- name: P2_Q08_settlement_by_coverage
-- question: 8. How does time-to-close differ by coverage part?
-- kpi: Days to Close
-- action: Bodily-injury and lost-time coverages settle slowest; set reserving and staffing accordingly.
SELECT product_name, coverage_part, COUNT(*) AS closed_claims, ROUND(AVG(days_to_close), 0) AS mean_days_to_close, ROUND(AVG(incurred_loss), 0) AS mean_severity
FROM analytics_p2.claim_detail WHERE claim_status = 'Closed' GROUP BY product_name, coverage_part ORDER BY 1, mean_days_to_close DESC;

-- name: P2_Q09_large_loss_by_product
-- question: 9. How much incurred comes from large losses (>= $100,000) by line?
-- kpi: Large Loss Count, Large Loss Share
-- action: Large-loss share above 40% means results hinge on a few claims; consider per-risk limits or reinsurance.
SELECT product_name, SUM(is_large_loss) AS large_losses, COUNT(*) AS claims, ROUND(SUM(is_large_loss) * 1.0 / COUNT(*), 4) AS large_loss_frequency,
       ROUND(SUM(CASE WHEN is_large_loss = 1 THEN incurred_loss ELSE 0 END), 0) AS large_incurred,
       ROUND(SUM(CASE WHEN is_large_loss = 1 THEN incurred_loss ELSE 0 END) / SUM(incurred_loss), 4) AS large_loss_share
FROM analytics_p2.claim_detail GROUP BY product_name ORDER BY large_loss_share DESC;

-- name: P2_Q10_top_20_claims
-- question: 10. What are the 20 largest claims?
-- kpi: Largest Losses
-- action: Review each for cause, coverage, and whether it was a cat or a single severe event.
SELECT claim_number, product_name, state_code, industry_name, coverage_part, cause_of_loss, accident_year, claim_status, ROUND(paid_loss, 0) AS paid, ROUND(case_reserve, 0) AS case_reserve, ROUND(incurred_loss, 0) AS incurred
FROM analytics_p2.claim_detail ORDER BY incurred_loss DESC LIMIT 20;

-- name: P2_Q11_top_causes_by_product
-- question: 11. What are the top 3 causes of loss by incurred dollars within each line?
-- kpi: Loss by Cause
-- action: Target loss-control programs at the dominant causes.
WITH c AS (SELECT product_name, cause_of_loss, COUNT(*) AS claims, SUM(incurred_loss) AS incurred, AVG(incurred_loss) AS severity FROM analytics_p2.claim_detail GROUP BY product_name, cause_of_loss),
r AS (SELECT c.*, RANK() OVER (PARTITION BY product_name ORDER BY incurred DESC) AS rk, incurred / SUM(incurred) OVER (PARTITION BY product_name) AS share FROM c)
SELECT product_name, rk AS rank, cause_of_loss, claims, ROUND(incurred, 0) AS incurred, ROUND(severity, 0) AS avg_severity, ROUND(share, 4) AS share_of_line FROM r WHERE rk <= 3 ORDER BY 1, 2;

-- name: P2_Q12_wc_medical_vs_indemnity
-- question: 12. In workers' compensation, what share of paid loss is medical versus indemnity, by accident year?
-- kpi: Medical vs Indemnity Mix
-- action: Medical-heavy growth calls for medical management and provider-network actions.
SELECT accident_year, ROUND(SUM(medical_paid), 0) AS medical_paid, ROUND(SUM(indemnity_paid), 0) AS indemnity_paid,
       ROUND(SUM(medical_paid) / NULLIF(SUM(medical_paid) + SUM(indemnity_paid), 0), 4) AS medical_share
FROM analytics_p2.claim_detail WHERE product_code = 'WC' GROUP BY accident_year ORDER BY accident_year;

-- name: P2_Q13_wc_lost_time_vs_medical_only
-- question: 13. How do lost-time and medical-only WC claims differ in count, severity and total cost?
-- kpi: Frequency / Severity by Coverage Part
-- action: A small lost-time share drives most cost; prioritize return-to-work programs.
SELECT coverage_part, COUNT(*) AS claims, ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4) AS claim_share, ROUND(AVG(incurred_loss), 0) AS avg_severity,
       ROUND(SUM(incurred_loss), 0) AS incurred, ROUND(SUM(incurred_loss) / SUM(SUM(incurred_loss)) OVER (), 4) AS incurred_share
FROM analytics_p2.claim_detail WHERE product_code = 'WC' GROUP BY coverage_part ORDER BY incurred DESC;

-- name: P2_Q14_gl_bodily_injury_vs_property_damage
-- question: 14. In general liability, how do bodily-injury and property-damage claims compare?
-- kpi: BI vs PD Mix
-- action: BI has higher severity and longer tail; watch BI reserves.
SELECT coverage_part, COUNT(*) AS claims, ROUND(AVG(incurred_loss), 0) AS avg_severity, ROUND(SUM(incurred_loss), 0) AS incurred, ROUND(AVG(report_lag_days), 1) AS avg_report_lag, ROUND(SUM(is_open) * 1.0 / COUNT(*), 4) AS open_rate
FROM analytics_p2.claim_detail WHERE product_code = 'GL' GROUP BY coverage_part ORDER BY incurred DESC;

-- name: P2_Q15_auto_liability_vs_physical_damage
-- question: 15. In commercial auto, how do liability and physical-damage coverages compare?
-- kpi: Frequency / Severity by Coverage Part
-- action: Liability severity drives the underwriting loss; fleet safety programs target it.
SELECT coverage_part, COUNT(*) AS claims, ROUND(AVG(incurred_loss), 0) AS avg_severity, ROUND(SUM(incurred_loss), 0) AS incurred, ROUND(SUM(is_large_loss) * 1.0 / COUNT(*), 4) AS large_loss_frequency
FROM analytics_p2.claim_detail WHERE product_code = 'CA' GROUP BY coverage_part ORDER BY incurred DESC;

-- name: P2_Q16_property_cat_vs_noncat
-- question: 16. How do catastrophe and non-catastrophe property claims compare?
-- kpi: Cat Loss
-- action: Cat claims are correlated; price and reinsure them separately from attritional losses.
SELECT CASE WHEN is_cat = 1 THEN 'Catastrophe' ELSE 'Non-catastrophe' END AS claim_type, COUNT(*) AS claims, ROUND(AVG(incurred_loss), 0) AS avg_severity, ROUND(SUM(incurred_loss), 0) AS incurred,
       ROUND(SUM(incurred_loss) / SUM(SUM(incurred_loss)) OVER (), 4) AS incurred_share
FROM analytics_p2.claim_detail WHERE product_code IN ('CP', 'BOP') GROUP BY is_cat ORDER BY is_cat DESC;

-- name: P2_Q17_cat_event_summary
-- question: 17. Which (fictional) catastrophe events were most costly and how many claims did each generate?
-- kpi: Cat Loss
-- action: Events concentrated in few states highlight geographic accumulation.
SELECT c.cat_event_code, e.event_type, e.event_date, COUNT(*) AS claims, COUNT(DISTINCT c.state_code) AS states, ROUND(SUM(c.incurred_loss), 0) AS incurred, ROUND(AVG(c.incurred_loss), 0) AS avg_severity
FROM analytics_p2.claim_detail c JOIN cat_events e ON e.cat_event_code = c.cat_event_code GROUP BY c.cat_event_code, e.event_type, e.event_date ORDER BY incurred DESC;

-- name: P2_Q18_monthly_claims_rolling
-- question: 18. What is the monthly claim count with a trailing 12-month total and month-over-month change?
-- kpi: Claim Count trend
-- action: Separates trend from seasonality; the latest months are incomplete (reporting lag).
WITH m AS (SELECT accident_month AS ym, COUNT(*) AS claims, SUM(incurred_loss) AS incurred FROM analytics_p2.claim_detail GROUP BY accident_month)
SELECT ym, claims, ROUND(incurred, 0) AS incurred, SUM(claims) OVER (ORDER BY ym ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS trailing_12m_claims,
       ROUND(claims * 1.0 / NULLIF(LAG(claims) OVER (ORDER BY ym), 0) - 1, 4) AS mom_change
FROM m WHERE ym >= '2019-01' ORDER BY ym;

-- name: P2_Q19_seasonality_by_product
-- question: 19. Which calendar months have the most claims by line (seasonality index vs average month)?
-- kpi: Seasonality Index
-- action: Staff adjusters and plan catastrophe response around seasonal peaks. Uses AY2021-2023 to reduce growth distortion.
WITH m AS (SELECT product_name, CAST(EXTRACT(MONTH FROM (loss_date)::date) AS INTEGER) AS month, COUNT(*) AS claims FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2021 AND 2023 GROUP BY product_name, CAST(EXTRACT(MONTH FROM (loss_date)::date) AS INTEGER))
SELECT product_name, month, claims, ROUND(claims * 12.0 / SUM(claims) OVER (PARTITION BY product_name), 3) AS seasonality_index FROM m ORDER BY 1, 2;

-- name: P2_Q20_state_frequency_severity
-- question: 20. How do states compare on claim frequency, severity and rank (AY2021-2023)?
-- kpi: Frequency, Severity by State
-- action: High-severity states may need local legal/medical cost analysis.
WITH ey AS (SELECT d.state_code, SUM(e.earned_policy_years) AS epy FROM analytics_p2.earned_year e JOIN analytics_p2.policy_dim d ON d.policy_id = e.policy_id WHERE e.calendar_year BETWEEN 2021 AND 2023 GROUP BY d.state_code),
cl AS (SELECT state_code, COUNT(*) AS claims, AVG(incurred_loss) AS sev FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2021 AND 2023 GROUP BY state_code)
SELECT cl.state_code, cl.claims, ROUND(cl.claims / ey.epy, 4) AS frequency, ROUND(cl.sev, 0) AS avg_severity, ROUND(cl.claims / ey.epy * cl.sev, 0) AS loss_cost_per_policy_year,
       RANK() OVER (ORDER BY cl.claims / ey.epy * cl.sev DESC) AS loss_cost_rank
FROM cl JOIN ey ON ey.state_code = cl.state_code ORDER BY loss_cost_rank;

-- name: P2_Q21_industry_frequency_severity
-- question: 21. Which industries have the highest loss cost per policy-year (AY2021-2023)?
-- kpi: Frequency x Severity by Industry
-- action: Refer high-loss-cost industries to underwriting for appetite review.
WITH ey AS (SELECT d.industry_name, SUM(e.earned_policy_years) AS epy FROM analytics_p2.earned_year e JOIN analytics_p2.policy_dim d ON d.policy_id = e.policy_id WHERE e.calendar_year BETWEEN 2021 AND 2023 GROUP BY d.industry_name),
cl AS (SELECT industry_name, COUNT(*) AS claims, SUM(incurred_loss) AS inc FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2021 AND 2023 GROUP BY industry_name)
SELECT cl.industry_name, cl.claims, ROUND(cl.claims / ey.epy, 4) AS frequency, ROUND(cl.inc / cl.claims, 0) AS avg_severity, ROUND(cl.inc / ey.epy, 0) AS loss_cost_per_policy_year
FROM cl JOIN ey ON ey.industry_name = cl.industry_name ORDER BY loss_cost_per_policy_year DESC;

-- name: P2_Q22_risk_tier_frequency_severity
-- question: 22. Do frequency and severity increase with risk tier?
-- kpi: Frequency, Severity by Risk Tier
-- action: Validates (or challenges) tier relativities.
WITH ey AS (SELECT d.risk_tier, SUM(e.earned_policy_years) AS epy FROM analytics_p2.earned_year e JOIN analytics_p2.policy_dim d ON d.policy_id = e.policy_id WHERE e.calendar_year BETWEEN 2021 AND 2023 GROUP BY d.risk_tier),
cl AS (SELECT risk_tier, COUNT(*) AS claims, SUM(incurred_loss) AS inc FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2021 AND 2023 GROUP BY risk_tier)
SELECT cl.risk_tier, cl.claims, ROUND(cl.claims / ey.epy, 4) AS frequency, ROUND(cl.inc / cl.claims, 0) AS avg_severity, ROUND(cl.inc / ey.epy, 0) AS loss_cost_per_policy_year
FROM cl JOIN ey ON ey.risk_tier = cl.risk_tier ORDER BY loss_cost_per_policy_year;

-- name: P2_Q23_reopen_analysis
-- question: 23. Which lines and coverages reopen most often, and what reserve is added on reopening?
-- kpi: Reopen Rate
-- action: Frequent reopening suggests premature closure or latent injury development.
SELECT d.product_name, COUNT(*) AS closed_or_reopened, SUM(CASE WHEN d.reopen_count > 0 THEN 1 ELSE 0 END) AS ever_reopened,
       ROUND(SUM(CASE WHEN d.reopen_count > 0 THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS reopen_rate,
       ROUND(SUM(CASE WHEN t.transaction_type = 'REOPEN_RESERVE' THEN t.reserve_change ELSE 0 END), 0) AS reopen_reserve_added
FROM analytics_p2.claim_detail d LEFT JOIN claims_transactions t ON t.claim_id = d.claim_id AND t.transaction_type = 'REOPEN_RESERVE'
WHERE d.claim_status IN ('Closed', 'Reopened') GROUP BY d.product_name ORDER BY reopen_rate DESC;

-- name: P2_Q24_incurred_development_triangle
-- question: 24. How does case-incurred develop by accident year at each year-end evaluation (with link ratios)?
-- kpi: Case-Incurred Development
-- action: Positive link ratios show reserve strengthening after first report; this is case-incurred development only (no IBNR).
SELECT accident_year, evaluation_year, claims_reported, ROUND(paid, 0) AS paid, ROUND(case_reserve, 0) AS case_reserve, ROUND(incurred, 0) AS incurred,
       ROUND(incurred / NULLIF(LAG(incurred) OVER (PARTITION BY accident_year ORDER BY evaluation_year), 0), 4) AS link_ratio
FROM analytics_p2.ay_dev ORDER BY 1, 2;

-- name: P2_Q25_reserve_movements
-- question: 25. How often are reserves raised versus lowered after initial setting, by line?
-- kpi: Reserve Development
-- action: Systematic upward revisions suggest initial reserves are set too low.
SELECT d.product_name, SUM(CASE WHEN t.reserve_change > 0 THEN 1 ELSE 0 END) AS increases, SUM(CASE WHEN t.reserve_change < 0 THEN 1 ELSE 0 END) AS decreases,
       ROUND(SUM(CASE WHEN t.reserve_change > 0 THEN t.reserve_change ELSE 0 END), 0) AS total_increase, ROUND(SUM(CASE WHEN t.reserve_change < 0 THEN t.reserve_change ELSE 0 END), 0) AS total_decrease
FROM claims_transactions t JOIN analytics_p2.claim_detail d ON d.claim_id = t.claim_id WHERE t.transaction_type = 'RESERVE_CHANGE' GROUP BY d.product_name ORDER BY 1;

-- name: P2_Q26_open_inventory_aging
-- question: 26. How old is the open-claim inventory and how much reserve sits in each age bucket?
-- kpi: Open Inventory Aging
-- action: Old open claims with large reserves deserve file reviews.
SELECT CASE WHEN age_days_at_valuation <= 90 THEN '0-90 days' WHEN age_days_at_valuation <= 180 THEN '91-180 days' WHEN age_days_at_valuation <= 365 THEN '181-365 days' ELSE '366+ days' END AS age_bucket,
       COUNT(*) AS open_claims, ROUND(SUM(case_reserve), 0) AS case_reserve, ROUND(AVG(case_reserve), 0) AS avg_reserve
FROM analytics_p2.claim_detail WHERE is_open = 1 GROUP BY 1 ORDER BY MIN(age_days_at_valuation);

-- name: P2_Q27_paid_to_incurred_by_age
-- question: 27. How much of incurred has been paid by claim age at valuation (all claims)?
-- kpi: Paid-to-Incurred
-- action: Shows the payment pattern used for cash-flow and reserving diagnostics.
SELECT CASE WHEN age_days_at_valuation <= 180 THEN '0-180 days' WHEN age_days_at_valuation <= 365 THEN '181-365 days' WHEN age_days_at_valuation <= 730 THEN '366-730 days' ELSE '731+ days' END AS claim_age,
       COUNT(*) AS claims, ROUND(SUM(paid_loss) / SUM(incurred_loss), 4) AS paid_to_incurred
FROM analytics_p2.claim_detail GROUP BY 1 ORDER BY MIN(age_days_at_valuation);

-- name: P2_Q28_size_band_loss_cost
-- question: 28. How does loss cost differ by customer size band?
-- kpi: Frequency x Severity by Size Band
-- action: Informs minimum-premium and large-account strategy.
WITH ey AS (SELECT d.size_band, SUM(e.earned_policy_years) AS epy FROM analytics_p2.earned_year e JOIN analytics_p2.policy_dim d ON d.policy_id = e.policy_id WHERE e.calendar_year BETWEEN 2021 AND 2023 GROUP BY d.size_band),
cl AS (SELECT size_band, COUNT(*) AS claims, SUM(incurred_loss) AS inc FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2021 AND 2023 GROUP BY size_band)
SELECT cl.size_band, cl.claims, ROUND(cl.claims / ey.epy, 4) AS frequency, ROUND(cl.inc / cl.claims, 0) AS avg_severity, ROUND(cl.inc / ey.epy, 0) AS loss_cost_per_policy_year FROM cl JOIN ey ON ey.size_band = cl.size_band ORDER BY loss_cost_per_policy_year DESC;

-- name: P2_Q29_loss_timing_in_policy_term
-- question: 29. When in the policy term do losses occur (quartiles of term elapsed)?
-- kpi: Loss timing
-- action: Early-term skew here is partly an artefact: terms still in force at 2024-12-31 are right-censored (their late-term losses have not happened yet). Do not read it as an inception problem without excluding in-force terms.
SELECT CASE WHEN days_into_term < 91 THEN 'Q1 (0-90d)' WHEN days_into_term < 182 THEN 'Q2 (91-181d)' WHEN days_into_term < 273 THEN 'Q3 (182-272d)' ELSE 'Q4 (273d+)' END AS term_quarter,
       COUNT(*) AS claims, ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4) AS share
FROM analytics_p2.claim_detail GROUP BY 1 ORDER BY 1;

-- name: P2_Q30_broker_type_claim_experience
-- question: 30. Do claim frequency and severity differ by broker channel?
-- kpi: Frequency x Severity by Broker Type
-- action: Feeds broker-quality conversations (see Project 3 for broker-level analysis).
WITH ey AS (SELECT d.broker_type, SUM(e.earned_policy_years) AS epy FROM analytics_p2.earned_year e JOIN analytics_p2.policy_dim d ON d.policy_id = e.policy_id WHERE e.calendar_year BETWEEN 2021 AND 2023 GROUP BY d.broker_type),
cl AS (SELECT broker_type, COUNT(*) AS claims, SUM(incurred_loss) AS inc FROM analytics_p2.claim_detail WHERE accident_year BETWEEN 2021 AND 2023 GROUP BY broker_type)
SELECT cl.broker_type, cl.claims, ROUND(cl.claims / ey.epy, 4) AS frequency, ROUND(cl.inc / cl.claims, 0) AS avg_severity, ROUND(cl.inc / ey.epy, 0) AS loss_cost_per_policy_year FROM cl JOIN ey ON ey.broker_type = cl.broker_type ORDER BY loss_cost_per_policy_year DESC;
