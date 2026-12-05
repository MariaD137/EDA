# Business question bank (50 questions)

| # | Question | Answered by |
|---|---|---|
| 1 | What is claim frequency per earned policy-year by line and accident year? | SQL P2_Q01; Python chart 01; Excel Claims_by_Product |
| 2 | What are mean and median severity by line? | SQL P2_Q02; Python chart 02 |
| 3 | How is incurred split between paid and case reserves? | SQL P2_Q03; Python chart 03; Excel Claims_by_Product |
| 4 | What share of claims is open, closed, reopened by accident year? | SQL P2_Q04 |
| 5 | Which lines have the highest open-claim rate in developed years? | SQL P2_Q05 |
| 6 | How long do claims take to be reported (lag buckets)? | SQL P2_Q06; Python chart 05 |
| 7 | How long from report to close (mean, median, p90)? | SQL P2_Q07; Python chart 05 |
| 8 | How does time-to-close differ by coverage part? | SQL P2_Q08 |
| 9 | How much incurred comes from large losses? | SQL P2_Q09; Python chart 06; Excel Claims_by_Product (threshold input) |
| 10 | What are the 20 largest claims? | SQL P2_Q10 |
| 11 | What are the top causes of loss per line? | SQL P2_Q11; Excel Cause_Analysis |
| 12 | WC: medical vs indemnity paid mix by accident year? | SQL P2_Q12; Python chart 10 |
| 13 | WC: lost-time vs medical-only severity and cost? | SQL P2_Q13; Python chart 10 |
| 14 | GL: bodily injury vs property damage? | SQL P2_Q14 |
| 15 | Auto: liability vs physical damage? | SQL P2_Q15 |
| 16 | Property: cat vs non-cat? | SQL P2_Q16 |
| 17 | Which catastrophe events were most costly? | SQL P2_Q17; Python chart 11 |
| 18 | What is the monthly claim count and trailing-12-month trend? | SQL P2_Q18; Python chart 08 |
| 19 | Which months have the most claims (seasonality)? | SQL P2_Q19; Python chart 08 |
| 20 | How do states compare on frequency, severity, loss cost? | SQL P2_Q20 |
| 21 | Which industries have the highest loss cost per policy-year? | SQL P2_Q21 |
| 22 | Do frequency and severity rise with risk tier? | SQL P2_Q22; Python frequency model |
| 23 | Which lines reopen most and how much reserve is added? | SQL P2_Q23 |
| 24 | How does case-incurred develop by accident year? | SQL P2_Q24; Excel Development; Python chart 07 |
| 25 | How often are reserves raised vs lowered? | SQL P2_Q25 |
| 26 | How old is the open inventory and where is the reserve? | SQL P2_Q26; Python chart 09 |
| 27 | How much of incurred is paid by claim age? | SQL P2_Q27 |
| 28 | How does loss cost differ by size band? | SQL P2_Q28 |
| 29 | When in the policy term do losses occur (and why is it censored)? | SQL P2_Q29 |
| 30 | Do broker channels differ in claim experience? | SQL P2_Q30 |
| 31 | Which claims are statistical outliers within their line? | Python reports/outlier_summary.csv |
| 32 | How much heavier than lognormal is the severity tail? | Python reports/severity_tail_check.csv |
| 33 | Is there an exposure-adjusted claim-rate trend? | Python chart 08 |
| 34 | Which months are seasonally high? | Python chart 08; key_findings.json |
| 35 | Can closed-claim severity be predicted from observable attributes (exploratory)? | Python severity model, chart 12 |
| 36 | Which attributes drive claim frequency (exploratory GLM)? | Python frequency model, chart 13 |
| 37 | What is the average claim size by cause for a selected product? | Excel Cause_Analysis (selector) |
| 38 | How do results change if the large-loss threshold moves? | Excel Inputs (threshold) |
| 39 | How do results change if recent accident years are excluded? | Excel Inputs (year window) |
| 40 | What is the total open reserve and the share on claims older than a year? | SQL P2_Q26; key_findings.json |
| 41 | What share of incurred is catastrophe? | SQL P2_Q16/Q17 |
| 42 | How concentrated are cat claims by state? | SQL P2_Q17 |
| 43 | Which coverage parts have the longest settlement? | SQL P2_Q08 |
| 44 | What is paid-to-incurred by claim age? | SQL P2_Q27 |
| 45 | How many claims were reopened more than once? | Power BI Reopen visual; SQL P2_Q23 |
| 46 | Does the claim ledger reconcile to snapshots and marts? | SQL P2_V01-V06; tests |
| 47 | Are there duplicates, invalid dates, or inconsistent statuses? | SQL P2_V03-V06; reports/data_quality_report.md |
| 48 | Which data defects were found and how were they treated? | reports/data_quality_report.md; Excel DQ_Report |
| 49 | Which claims should be prioritised for file review? | Python outlier_claims_top200.csv; SQL P2_Q10/Q26 |
| 50 | What are the leadership recommendations? | Presentation slide 9; README |