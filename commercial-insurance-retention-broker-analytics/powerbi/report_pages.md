# Report pages - Commercial Insurance Customer Retention & Broker Performance Analytics

Canvas 16:9 (1280x720). Theme: `theme.json`. Every page carries the footer **"Fictional synthetic data - not real insurance data"**.

## Page 1: Retention Overview

**Purpose:** Renewal health and the customer- vs carrier-driven split.

**Slicers:** Expiry year, Product, State

| Visual | Type | Fields / measures |
|---|---|---|
| Renewal rate | Card | [Renewal Rate] |
| Insured declined | Card | [Insured Declined Rate] |
| Carrier non-renewal | Card | [Carrier Non-Renewal Rate] |
| Retained premium | Card | [Retained Premium %] |
| Pending premium | Card | [Pending Premium] |
| Outcome by year | 100% stacked column | expiry_year; renewed / declined / carrier |
| Renewal by product | Bar chart | [Renewal Rate] |
| Reasons | Bar chart | non_renewal_reason; count |

## Page 2: Price & Claims Drivers

**Purpose:** What causes customers to leave.

**Slicers:** Expiry year, Product

| Visual | Type | Fields / measures |
|---|---|---|
| Renewal by price band | Column chart | calculated band on renewal_premium_change; [Renewal Rate] |
| Price sensitivity by line | Clustered bar | [Renewal Rate Small Change], [Renewal Rate Large Increase] |
| Prior claims effect | Column chart | prior_claim_count bucket; [Renewal Rate] |
| Claim x price matrix | Matrix | claim flag x price flag; [Renewal Rate] |
| Tenure curve | Line chart | term_number; [Renewal Rate] |

## Page 3: Customer Value & Cohorts

**Purpose:** Who the valuable customers are and how cohorts decay.

**Slicers:** Cohort year, Size band, State

| Visual | Type | Fields / measures |
|---|---|---|
| Customers | Card | [Customers] |
| Active share | Card | [Active Share] |
| Lifetime premium | Card | [Lifetime Premium] |
| Premium by value decile | Column chart | decile calculated column; [Lifetime Premium] |
| Cohort retention | Matrix | cohort_year x years since start; active share |
| Segments | Table | segment label; customers; active share (import reports/customer_segments.csv) |

## Page 4: Broker Performance

**Purpose:** Production, concentration, profitability and quality.

**Slicers:** Year, Broker type, Appointment tier

| Visual | Type | Fields / measures |
|---|---|---|
| Broker GWP | Card | [Broker GWP] |
| Loss ratio | Card | [Broker Loss Ratio] |
| Commission rate | Card | [Broker Commission Rate] |
| Quote-to-bind | Card | [Quote-to-Bind] |
| Pareto | Combo chart | broker rank; [GWP Share]; [Cumulative GWP Share] |
| Production vs loss ratio | Scatter | x [Broker GWP], y [Broker Loss Ratio], details broker (filter earned premium >= $250K) |
| Channel scorecard | Table | broker_type; GWP, LR, commission, bind, decline |

## Page 5: Broker Review & Pipeline

**Purpose:** Action lists: brokers to review and renewals to rescue.

**Slicers:** Broker type, Product

| Visual | Type | Fields / measures |
|---|---|---|
| Broker review list | Table | broker, GWP, [Broker Loss Ratio], [Broker Margin]; import reports/broker_review_list.csv for credibility-weighted LR |
| Tier vs loss ratio | Column chart | appointment_tier; [Broker Loss Ratio] |
| Commission quartile | Column chart | commission-rate quartile; [Broker Loss Ratio] |
| Pending pipeline | Bar chart | product; [Pending Premium] |
| Fastest-growing brokers | Table | broker; GWP growth; loss ratio |
