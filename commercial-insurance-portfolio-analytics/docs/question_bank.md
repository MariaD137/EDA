# Business question bank (50 questions)

| # | Question | Answered by |
|---|---|---|
| 1 | What is GWP by year and how fast is it growing? | SQL P1_Q01; Excel Year_Trend; Power BI p1 Executive Overview |
| 2 | How is GWP split by commercial line and how has each grown? | SQL P1_Q02; Power BI Executive Overview |
| 3 | How much written premium is new business versus renewal? | SQL P1_Q03 |
| 4 | What is earned premium by line and year? | SQL P1_Q04; Excel Product_Profitability |
| 5 | What is the accident-year loss ratio by line? | SQL P1_Q05; Python chart 04 |
| 6 | How different are paid and incurred loss ratios? | SQL P1_Q06 |
| 7 | What are expense, commission and combined ratios by line? | SQL P1_Q07; Excel Product_Profitability; Python chart 02 |
| 8 | How has the portfolio combined ratio moved by year? | SQL P1_Q08; Excel Year_Trend; Python chart 03 |
| 9 | Which states are most/least profitable? | SQL P1_Q09; Excel State_Profitability; Python chart 05 |
| 10 | Which industries have the weakest loss ratios? | SQL P1_Q10; Excel Industry_Loss_Ratio |
| 11 | Is premium adequate for each risk tier? | SQL P1_Q11; Excel Tier_Pricing; Python chart 06 |
| 12 | What rate change would restore a target margin by line? | SQL P1_Q12; Excel Product_Profitability (indicated rate); Python chart 08 |
| 13 | How concentrated is premium by state (share, HHI)? | SQL P1_Q13; Python chart 07 |
| 14 | How much premium and TIV sits in High cat zones? | SQL P1_Q14 |
| 15 | How do broker channels compare on premium and loss ratio? | SQL P1_Q15; Python chart 11 |
| 16 | How much renewal premium change is rate vs exposure? | SQL P1_Q16 |
| 17 | What is in force at the valuation date? | SQL P1_Q17 |
| 18 | What share of terms is cancelled mid-term? | SQL P1_Q18 |
| 19 | What is trailing-12-month earned premium? | SQL P1_Q19; Python chart 10 |
| 20 | How does the rolling 3-year loss ratio trend by line? | SQL P1_Q20 |
| 21 | Which states are worse than portfolio on loss ratio and material in size? | SQL P1_Q21 |
| 22 | How concentrated is premium among customers (Pareto)? | SQL P1_Q22 |
| 23 | How does profitability differ by customer size band? | SQL P1_Q23 |
| 24 | Which industry-by-state cells are hot spots? | SQL P1_Q24 |
| 25 | What is premium per exposure unit by line? | SQL P1_Q25 |
| 26 | How much loss is attributed to catastrophe events? | SQL P1_Q26 |
| 27 | What are commission rates by line? | SQL P1_Q27 |
| 28 | Which states are growing fastest and is that growth profitable? | SQL P1_Q28; Python chart 09 |
| 29 | What is the underwriting margin in dollars by line and year? | Excel Product_Profitability; Power BI Product Profitability |
| 30 | What is the underwriting margin as a percent of earned premium by line? | Excel Product_Profitability (UW margin % of EP) |
| 31 | Does the loss-ratio ranking of lines change if AY2024 is excluded? | Excel inputs (year range selector) |
| 32 | How sensitive is the indicated rate change to the target margin? | Excel Product_Profitability (target margin input) |
| 33 | Which lines have the largest gap between paid and incurred (long-tail)? | SQL P1_Q06 |
| 34 | What is the average premium per policy by line? | Power BI measure Avg Premium |
| 35 | How many policies are in force by state? | Power BI Geographic Concentration |
| 36 | Which states exceed the concentration guide (share above 8%)? | SQL P1_Q13 (share column) |
| 37 | What is the High-zone share of GWP vs TIV? | SQL P1_Q14 |
| 38 | How profitable is each broker type? | SQL P1_Q15 |
| 39 | How does loss ratio differ by hazard group? | SQL P1_Q10 (hazard_group column) |
| 40 | Which industries combine high premium and high loss ratio? | SQL P1_Q10 + P1_Q24 |
| 41 | What is claim frequency by risk tier? | SQL P1_Q11 |
| 42 | How much of the portfolio loss ratio is cat versus non-cat? | SQL P1_Q26 with Q05 totals |
| 43 | How has average rate change moved by product? | SQL P1_Q16 |
| 44 | Is growth correlated with loss ratio across states? | Python key_findings.json corr_growth_lr; chart 09 |
| 45 | What share of premium comes from the top 5% of customers? | SQL P1_Q22 |
| 46 | Do cancellations differ by product? | SQL P1_Q18 |
| 47 | Does commission ratio differ materially between lines? | SQL P1_Q27; Excel Product_Profitability |
| 48 | Do the marts reconcile to the base tables (premium, loss, earned)? | SQL P1_V01-V05; tests |
| 49 | Which data quality defects were found and how were they treated? | reports/data_quality_report.md; Excel DQ_Report |
| 50 | What are the key portfolio actions for leadership? | Presentation slide 9; README recommendations |