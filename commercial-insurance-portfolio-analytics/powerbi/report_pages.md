# Report pages - Commercial Insurance Portfolio & Profitability Analytics

Canvas 16:9 (1280x720). Theme: `theme.json`. Every page carries the footer **"Fictional synthetic data - not real insurance data"**.

## Page 1: Executive Overview

**Purpose:** One-screen health check of the book: size, growth, profitability.

**Slicers:** Year, Product, Region

| Visual | Type | Fields / measures |
|---|---|---|
| GWP | Card | [GWP] |
| Earned Premium | Card | [Earned Premium] |
| Loss Ratio | Card | [Loss Ratio] |
| Combined Ratio | Card | [Combined Ratio] |
| UW Margin | Card | [Underwriting Margin] |
| GWP by year | Column chart | dim_year[year], [GWP] |
| Ratios by year | Line chart | [Loss Ratio], [Expense Ratio], [Combined Ratio] |
| GWP by product | Donut | dim_product[product_name], [GWP] |

## Page 2: Product Profitability

**Purpose:** Which lines make or lose money and why.

**Slicers:** Year, State

| Visual | Type | Fields / measures |
|---|---|---|
| Combined ratio by product | Stacked bar | [Loss Ratio], [Expense Ratio] by product |
| Product table | Table | product, EP, LR, ER, CR, UW margin |
| Indicated rate change | Bar chart | [Indicated Rate Change] by product; What-if Target Margin slicer |
| Loss ratio heatmap | Matrix | product x year, [Loss Ratio], conditional colour |
| Margin waterfall | Waterfall | EP, incurred, commissions, expenses, margin |

## Page 3: State & Industry Performance

**Purpose:** Where profitability and concentration problems sit.

**Slicers:** Year, Region, Hazard group

| Visual | Type | Fields / measures |
|---|---|---|
| State combined ratio | Filled map / bar | state, [Combined Ratio] |
| Growth vs loss ratio | Scatter | x [GWP Growth %], y [Loss Ratio], size [GWP], detail state |
| Industry loss ratio | Bar chart | dim_industry[industry_name], [Segment Loss Ratio] |
| State share & HHI | Card | [State HHI] |
| Hot spots | Table | industry, state, [Segment Earned Premium], [Segment Loss Ratio] |

## Page 4: Pricing & Risk Tier

**Purpose:** Is premium adequate for the risk taken?

**Slicers:** Year, Product

| Visual | Type | Fields / measures |
|---|---|---|
| Loss ratio by tier | Column chart | dim_risk_tier[risk_tier], [Segment Loss Ratio] |
| Premium per policy-year by tier | Column chart | [Segment Premium per Policy-Year] |
| Frequency by tier | Column chart | [Segment Frequency] |
| Size band profitability | Bar chart | size_band, [Segment Loss Ratio] |
| Tier table | Table | tier, EP, LR, frequency, premium per policy-year |
