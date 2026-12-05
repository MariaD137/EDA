# Business question bank (50 questions)

| # | Question | Answered by |
|---|---|---|
| 1 | What are renewal, insured-declined and carrier non-renewal rates by expiry year? | SQL P3_Q01; Python chart 01; Excel Renewal_Analysis |
| 2 | How does renewal differ by line and year? | SQL P3_Q02; Python chart 02; Excel Renewal_Analysis |
| 3 | Which states retain best/worst? | SQL P3_Q03 |
| 4 | Which industries have the lowest renewal rates? | SQL P3_Q04 |
| 5 | How do size band and risk tier affect retention? | SQL P3_Q05 |
| 6 | How strongly does renewal premium change predict non-renewal? | SQL P3_Q06; Python chart 03; Excel Price_Sensitivity |
| 7 | Is price sensitivity different by line? | SQL P3_Q07; Python chart 03 |
| 8 | How do prior claims relate to renewal? | SQL P3_Q08 |
| 9 | Do customers with a claim and a big increase leave more? | SQL P3_Q09; Python chart 04 |
| 10 | Why do customers and the carrier end relationships? | SQL P3_Q10; Python chart 05 |
| 11 | How does dollar-weighted retention compare with count-based? | SQL P3_Q11 |
| 12 | How many mid-term cancellations occur and why? | SQL P3_Q12 |
| 13 | Does retention improve with tenure? | SQL P3_Q13 |
| 14 | How is lifetime premium distributed (deciles)? | SQL P3_Q14 |
| 15 | What does cohort retention look like? | SQL P3_Q15; Python chart 06; Excel Cohort_Retention |
| 16 | Who are the top 25 brokers by premium? | SQL P3_Q16; Excel Broker_Top50 |
| 17 | How concentrated is premium among brokers? | SQL P3_Q17; Python chart 07 |
| 18 | Which large producers have the worst loss ratios? | SQL P3_Q18; Python chart 08 |
| 19 | How do broker channels compare (scorecard)? | SQL P3_Q19; Excel Broker_Scorecard |
| 20 | What is quote-to-bind by line and year? | SQL P3_Q20 |
| 21 | Why are quotes declined or lost? | SQL P3_Q21 |
| 22 | Does appointment tier track performance? | SQL P3_Q22; Python chart 09 |
| 23 | Which brokers retain business worst? | SQL P3_Q23 |
| 24 | Which brokers grew fastest and at what loss ratio? | SQL P3_Q24 |
| 25 | Do higher commissions go to better brokers? | SQL P3_Q25; Python chart 09 |
| 26 | Which pending renewals are at risk? | SQL P3_Q26; Python chart 10 |
| 27 | How many customers are active, new, retained each year? | SQL P3_Q27 |
| 28 | Are multi-line customers more loyal? | SQL P3_Q28 |
| 29 | How has rate change moved with retention by year? | SQL P3_Q29 |
| 30 | What share of brokers is unprofitable after loss and commission? | SQL P3_Q30 |
| 31 | Which customer segments exist (value, tenure, claims, lines)? | Python segmentation, chart 11, reports/customer_segments.csv |
| 32 | Which segment is at the highest lapse risk? | Python segmentation (active share) |
| 33 | Are broker loss ratios persistent or noise? | Python persistence test (key_findings.json) |
| 34 | Which top-200 brokers merit review after credibility weighting? | Python reports/broker_review_list.csv |
| 35 | How sensitive is the broker flag list to the credibility constant? | Python key_findings.json sensitivity_flagged_by_K |
| 36 | Can renewal be predicted from offer-time information (exploratory)? | Python renewal model, chart 12 |
| 37 | What drives the renewal model most? | Python chart 12 coefficients |
| 38 | How does the renewal rate change if the price-band cutoff changes? | Excel Price_Sensitivity (cutoff inputs) |
| 39 | How does retention change if the window changes? | Excel Inputs (year window) |
| 40 | What does a broker-type scorecard look like for a selected window? | Excel Broker_Scorecard |
| 41 | What share of premium sits in the top customer decile? | SQL P3_Q14; key_findings.json |
| 42 | What is the premium at risk in the pending pipeline? | SQL P3_Q26 |
| 43 | How do cohorts differ in year-1 retention? | SQL P3_Q15; chart 06 |
| 44 | Does quote-to-bind differ by channel? | SQL P3_Q19 |
| 45 | Do carrier-driven non-renewals concentrate in specific industries? | SQL P3_Q04 |
| 46 | Is the renewal denominator defined correctly (Pending excluded)? | SQL P3_V02; tests |
| 47 | Do broker marts conserve premium, loss, commission, quotes? | SQL P3_V03; tests |
| 48 | Which data defects were found and how treated? | reports/data_quality_report.md; Excel DQ_Report |
| 49 | Which accounts should retention outreach target first? | SQL P3_Q26; segments; model scores |
| 50 | What are the leadership recommendations? | Presentation slide 9; README |