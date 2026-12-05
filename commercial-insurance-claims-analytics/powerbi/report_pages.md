# Report pages - Commercial Insurance Claims Analytics & Risk Intelligence

Canvas 16:9 (1280x720). Theme: `theme.json`. Every page carries the footer **"Fictional synthetic data - not real insurance data"**.

## Page 1: Claims Overview

**Purpose:** Volume, cost and status in one screen.

**Slicers:** Accident year, Product, State

| Visual | Type | Fields / measures |
|---|---|---|
| Claims | Card | [Claim Count] |
| Incurred | Card | [Incurred Loss] |
| Mean severity | Card | [Mean Severity] |
| Open rate | Card | [Open Rate] |
| Large-loss share | Card | [Large Loss Share] |
| Incurred by accident year | Stacked column | year; [Paid Loss], [Case Reserve] |
| Claims by product | Donut | product; [Claim Count] |
| Status mix | 100% stacked bar | claim_status by accident year |

## Page 2: Frequency & Severity

**Purpose:** Where claims are frequent vs expensive.

**Slicers:** Accident year, Risk tier, Size band

| Visual | Type | Fields / measures |
|---|---|---|
| Frequency by product and year | Line chart | [Claim Frequency] |
| Mean vs median severity | Clustered bar | [Mean Severity], [Median Severity] by product |
| Loss cost by state | Filled map | [Loss Cost per Policy-Year] |
| Risk-tier table | Table | tier; frequency, severity, loss cost |
| Industry loss cost | Bar chart | industry; [Loss Cost per Policy-Year] |

## Page 3: Reserves & Open Inventory

**Purpose:** How much is unpaid, how old, how it develops.

**Slicers:** Product, Accident year

| Visual | Type | Fields / measures |
|---|---|---|
| Case reserve | Card | [Case Reserve] |
| Reserve share | Card | [Reserve Share] |
| Reserve by product | Stacked bar | [Paid Loss], [Case Reserve] |
| Open-claim age | Column chart | age bucket calculated column; [Case Reserve] |
| Development triangle | Matrix | accident_year x evaluation_year; [Development Incurred] |
| Link ratios | Matrix | [Link Ratio] |

## Page 4: Large Loss & Catastrophe

**Purpose:** Tail risk and event concentration.

**Slicers:** Accident year, Product, State

| Visual | Type | Fields / measures |
|---|---|---|
| Large losses | Card | [Large Losses] |
| Large-loss share by product | Bar chart | [Large Loss Share] |
| Top 20 claims | Table | claim_number, product, state, cause, [Incurred Loss] (Top N filter) |
| Cat events | Bar chart | cat_event_code; [Cat Incurred] |
| Severity scatter | Scatter | x report_lag_days, y incurred (log axis), legend product |

## Page 5: Line Deep Dive

**Purpose:** Workers' comp, GL, Auto and Property specifics (field-parameter or bookmark per line).

**Slicers:** Product (bookmarks), Accident year

| Visual | Type | Fields / measures |
|---|---|---|
| WC medical vs indemnity | Stacked column | year; medical_paid, indemnity_paid; [WC Medical Share] |
| Lost time vs medical only | Donut | coverage_part; [Incurred Loss] |
| GL BI vs PD | Clustered bar | coverage_part; [Mean Severity], [Claim Count] |
| Auto liability vs physical damage | Bar chart | coverage_part; [Incurred Loss] |
| Top causes | Bar chart | cause_of_loss; [Incurred Loss] (Top 5) |
| Days to close | Column chart | coverage_part; [Avg Days to Close] |
