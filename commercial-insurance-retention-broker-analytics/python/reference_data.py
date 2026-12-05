"""Reference (lookup) data and simulation parameters for the synthetic commercial insurance portfolio.

Everything in this file is an ASSUMPTION used to drive a synthetic data generator.
None of these values are real carrier, industry or regulatory statistics.
"""
import numpy as np

SEED = 20260131
WINDOW_START = np.datetime64("2019-01-01")
ASOF = np.datetime64("2024-12-31")          # valuation / reporting date
CALENDAR_END = np.datetime64("2025-03-31")

TARGETS = dict(
    customers=40_000, policies=100_000, premium_transactions=100_000, claims=35_000,
    claims_transactions=70_000, locations_exposures=60_000, brokers=2_000, renewals=75_000,
)

# ---------------------------------------------------------------- products
# id, name, code, exposure basis, expense-ratio (non-commission, % of earned premium), target loss ratio used
# to calibrate the premium LEVEL (documented simulation assumption, not an industry statistic)
PRODUCTS = [
    dict(product_id=1, product_name="Commercial Property", product_code="CP",
         exposure_basis="Total insured value ($100s)", other_exp=0.215, target_lr=0.58, base_rate=0.30,
         freq=0.30, freq_trend=0.00, sev_infl=0.075, comm=0.120, cancel=0.030,
         base_logit=2.05, adq_mu=-0.02, large_p=0.010),
    dict(product_id=2, product_name="General Liability", product_code="GL",
         exposure_basis="Annual revenue ($1,000s)", other_exp=0.225, target_lr=0.63, base_rate=1.60,
         freq=0.30, freq_trend=0.01, sev_infl=0.055, comm=0.130, cancel=0.030,
         base_logit=2.15, adq_mu=-0.10, large_p=0.015),
    dict(product_id=3, product_name="Workers' Compensation", product_code="WC",
         exposure_basis="Payroll ($100s)", other_exp=0.190, target_lr=0.62, base_rate=1.50,
         freq=0.62, freq_trend=-0.03, sev_infl=0.020, comm=0.080, cancel=0.035,
         base_logit=2.50, adq_mu=-0.05, large_p=0.010),
    dict(product_id=4, product_name="Commercial Auto", product_code="CA",
         exposure_basis="Power units (vehicles)", other_exp=0.235, target_lr=0.74, base_rate=2200.0,
         freq=0.75, freq_trend=0.02, sev_infl=0.090, comm=0.110, cancel=0.045,
         base_logit=1.85, adq_mu=-0.12, large_p=0.014),
    dict(product_id=5, product_name="Business Owners Policy (BOP)", product_code="BOP",
         exposure_basis="Total insured value ($100s)", other_exp=0.250, target_lr=0.55, base_rate=0.40,
         freq=0.24, freq_trend=0.00, sev_infl=0.050, comm=0.140, cancel=0.035,
         base_logit=2.35, adq_mu=0.00, large_p=0.008),
]
PROD_TARGET_MIX = np.array([0.25, 0.20, 0.20, 0.20, 0.15])      # policy-term mix from the project specification

# pure rate change by renewal-effective year (assumption) 2019..2024
RATE_CHANGE = {1: [0.04, 0.06, 0.09, 0.14, 0.16, 0.10],
               2: [0.03, 0.05, 0.06, 0.06, 0.05, 0.04],
               3: [-0.03, -0.02, -0.01, 0.00, 0.01, 0.01],
               4: [0.04, 0.05, 0.08, 0.11, 0.14, 0.10],
               5: [0.03, 0.04, 0.06, 0.09, 0.10, 0.07]}
# exposure growth (payroll / revenue / insured value inflation) by year
EXPOSURE_GROWTH = {1: [0.03, 0.03, 0.06, 0.08, 0.07, 0.04], 2: [0.03] * 6, 3: [0.03, -0.04, 0.04, 0.05, 0.04, 0.03],
                   4: [0.01, 0.00, 0.02, 0.02, 0.01, 0.01], 5: [0.03, 0.03, 0.06, 0.07, 0.06, 0.04]}

# ---------------------------------------------------------------- states (20 US states, synthetic weights)
STATES = [  # code, name, region, cat_zone, weight, rate_factor, freq_factor, sev_factor
    ("CA", "California", "West", "High", 12.0, 1.15, 1.05, 1.15),
    ("TX", "Texas", "South", "High", 11.0, 1.00, 1.08, 1.00),
    ("FL", "Florida", "South", "High", 10.0, 1.25, 1.10, 1.12),
    ("NY", "New York", "Northeast", "Moderate", 8.0, 1.20, 1.00, 1.18),
    ("IL", "Illinois", "Midwest", "Moderate", 6.0, 1.05, 1.02, 1.10),
    ("PA", "Pennsylvania", "Northeast", "Low", 5.5, 1.00, 0.98, 1.02),
    ("OH", "Ohio", "Midwest", "Low", 5.0, 0.92, 0.95, 0.95),
    ("GA", "Georgia", "South", "Moderate", 4.5, 1.00, 1.04, 1.02),
    ("NC", "North Carolina", "South", "Moderate", 4.5, 0.95, 0.98, 0.97),
    ("NJ", "New Jersey", "Northeast", "Moderate", 4.0, 1.15, 1.00, 1.12),
    ("MI", "Michigan", "Midwest", "Low", 4.0, 1.05, 1.00, 1.05),
    ("VA", "Virginia", "South", "Low", 3.5, 0.93, 0.95, 0.96),
    ("WA", "Washington", "West", "Moderate", 3.5, 1.00, 0.97, 1.02),
    ("AZ", "Arizona", "West", "Low", 3.0, 0.97, 1.00, 0.98),
    ("MA", "Massachusetts", "Northeast", "Moderate", 3.0, 1.10, 0.96, 1.08),
    ("TN", "Tennessee", "South", "Moderate", 3.0, 0.92, 1.00, 0.96),
    ("IN", "Indiana", "Midwest", "Low", 2.5, 0.90, 0.95, 0.94),
    ("MO", "Missouri", "Midwest", "Moderate", 2.5, 0.93, 1.00, 0.97),
    ("CO", "Colorado", "West", "Moderate", 2.5, 1.00, 0.98, 1.00),
    ("MN", "Minnesota", "Midwest", "Low", 2.5, 0.92, 0.94, 0.95),
]

# ---------------------------------------------------------------- industries
# name, NAICS sector (public classification scheme), hazard multiplier, weight, product affinity P/GL/WC/CA/BOP,
# wage ($), revenue per employee ($), vehicles per employee
INDUSTRIES = [
    ("Construction", "23", 1.90, 12, (.15, .28, .30, .22, .05), 62000, 230000, 0.35),
    ("Manufacturing", "31-33", 1.50, 9, (.25, .20, .30, .15, .10), 58000, 330000, 0.12),
    ("Wholesale Trade", "42", 1.10, 6, (.25, .20, .20, .25, .10), 60000, 700000, 0.30),
    ("Retail Trade", "44-45", 1.00, 11, (.22, .18, .10, .10, .40), 36000, 210000, 0.08),
    ("Transportation & Warehousing", "48-49", 1.80, 7, (.10, .12, .23, .50, .05), 52000, 190000, 0.80),
    ("Accommodation & Food Services", "72", 1.20, 9, (.18, .14, .14, .04, .50), 28000, 90000, 0.04),
    ("Health Care & Social Assistance", "62", 0.90, 8, (.18, .20, .20, .05, .37), 55000, 120000, 0.06),
    ("Professional, Scientific & Technical Services", "54", 0.50, 8, (.12, .25, .08, .05, .50), 88000, 190000, 0.04),
    ("Real Estate & Rental", "53", 0.80, 7, (.45, .20, .05, .05, .25), 62000, 280000, 0.06),
    ("Administrative & Waste Services", "56", 1.40, 5, (.10, .20, .30, .30, .10), 40000, 110000, 0.25),
    ("Other Services", "81", 0.90, 6, (.20, .20, .15, .10, .35), 38000, 95000, 0.10),
    ("Agriculture, Forestry & Fishing", "11", 1.70, 3, (.22, .15, .28, .30, .05), 36000, 180000, 0.40),
    ("Finance & Insurance", "52", 0.40, 3, (.15, .30, .05, .02, .48), 95000, 380000, 0.02),
    ("Educational Services", "61", 0.70, 3, (.25, .25, .15, .05, .30), 54000, 85000, 0.05),
    ("Arts, Entertainment & Recreation", "71", 1.30, 3, (.20, .30, .10, .05, .35), 34000, 100000, 0.05),
    ("Utilities", "22", 1.10, 1.5, (.30, .20, .25, .20, .05), 98000, 900000, 0.30),
    ("Mining & Extraction", "21", 2.00, 1.5, (.20, .15, .30, .30, .05), 82000, 600000, 0.45),
    ("Information", "51", 0.50, 3, (.15, .25, .08, .04, .48), 95000, 300000, 0.03),
]
RISK_TIERS = ["Preferred", "Standard", "Select", "High Hazard"]
TIER_PREM = np.array([0.88, 1.00, 1.10, 1.28])    # premium factor
TIER_FREQ = np.array([0.75, 1.00, 1.18, 1.60])    # true loss-propensity factor (High Hazard is under-priced, by design)

# ---------------------------------------------------------------- claims: coverage parts and causes
# per product: list of (coverage_part, mean severity $, sigma, loss_category)
COVERAGE_PARTS = {
    1: {"Property Damage": (9000, 1.30, "PROPERTY_DAMAGE"), "Business Income": (25000, 1.20, "BUSINESS_INCOME")},
    2: {"Bodily Injury": (13500, 1.40, "BODILY_INJURY"), "Property Damage": (4500, 1.15, "PROPERTY_DAMAGE"),
        "Personal & Advertising Injury": (7000, 1.20, "PERSONAL_ADVERTISING_INJURY")},
    3: {"Medical Only": (1800, 1.00, "MEDICAL"), "Lost Time": (24000, 1.25, "MEDICAL")},
    4: {"Liability - Bodily Injury": (19000, 1.30, "BODILY_INJURY"), "Liability - Property Damage": (6000, 1.00, "PROPERTY_DAMAGE"),
        "Physical Damage": (5500, 0.90, "PHYSICAL_DAMAGE")},
    5: {"Property": (5000, 1.15, "PROPERTY_DAMAGE"), "Liability": (8500, 1.25, "BODILY_INJURY")},
}
# per product: cause -> (probability, severity multiplier, {coverage_part: probability})
CAUSES = {
    1: {"Fire": (.17, 1.6, {"Property Damage": .75, "Business Income": .25}),
        "Water Damage / Pipe Burst": (.22, .9, {"Property Damage": .92, "Business Income": .08}),
        "Wind / Hail": (.21, 1.0, {"Property Damage": .94, "Business Income": .06}),
        "Theft / Vandalism": (.12, .45, {"Property Damage": 1.0}),
        "Lightning / Power Surge": (.05, .6, {"Property Damage": 1.0}),
        "Equipment Breakdown": (.07, 1.1, {"Property Damage": .85, "Business Income": .15}),
        "Winter Storm / Freeze": (.08, 1.0, {"Property Damage": .95, "Business Income": .05}),
        "Other Property Loss": (.08, .7, {"Property Damage": 1.0})},
    2: {"Slip / Trip & Fall": (.30, 1.0, {"Bodily Injury": .92, "Property Damage": .08}),
        "Products Liability": (.10, 1.5, {"Bodily Injury": .55, "Property Damage": .45}),
        "Third-Party Property Damage": (.20, .6, {"Property Damage": .97, "Bodily Injury": .03}),
        "Operations Negligence": (.12, 1.3, {"Bodily Injury": .40, "Property Damage": .60}),
        "Customer Injury": (.14, 1.1, {"Bodily Injury": .93, "Property Damage": .07}),
        "Personal & Advertising Injury": (.04, 1.0, {"Personal & Advertising Injury": 1.0}),
        "Other Liability": (.10, .8, {"Bodily Injury": .5, "Property Damage": .5})},
    3: {"Strain / Overexertion": (.27, 1.0, {"Lost Time": .33, "Medical Only": .67}),
        "Fall / Slip": (.19, 1.2, {"Lost Time": .38, "Medical Only": .62}),
        "Struck By / Against": (.14, 1.0, {"Lost Time": .30, "Medical Only": .70}),
        "Cut / Laceration": (.10, .6, {"Lost Time": .12, "Medical Only": .88}),
        "Motor Vehicle": (.06, 1.5, {"Lost Time": .45, "Medical Only": .55}),
        "Repetitive Motion": (.09, 1.0, {"Lost Time": .42, "Medical Only": .58}),
        "Burn / Chemical Exposure": (.05, 1.0, {"Lost Time": .25, "Medical Only": .75}),
        "Other Injury": (.10, .8, {"Lost Time": .20, "Medical Only": .80})},
    4: {"Rear-End Collision": (.22, 1.0, {"Liability - Bodily Injury": .45, "Liability - Property Damage": .30, "Physical Damage": .25}),
        "Intersection / Side-Impact": (.17, 1.2, {"Liability - Bodily Injury": .45, "Liability - Property Damage": .25, "Physical Damage": .30}),
        "Single-Vehicle / Loss of Control": (.11, 1.1, {"Liability - Bodily Injury": .10, "Liability - Property Damage": .15, "Physical Damage": .75}),
        "Parking / Low-Speed": (.14, .5, {"Liability - Bodily Injury": .02, "Liability - Property Damage": .43, "Physical Damage": .55}),
        "Backing": (.09, .5, {"Liability - Bodily Injury": .05, "Liability - Property Damage": .45, "Physical Damage": .50}),
        "Theft / Vandalism": (.06, .7, {"Physical Damage": 1.0}),
        "Hit-and-Run / Uninsured Motorist": (.04, 1.0, {"Liability - Bodily Injury": .50, "Liability - Property Damage": .10, "Physical Damage": .40}),
        "Weather / Road Hazard": (.09, .8, {"Liability - Bodily Injury": .05, "Liability - Property Damage": .15, "Physical Damage": .80}),
        "Cargo / Other": (.08, .9, {"Liability - Bodily Injury": .15, "Liability - Property Damage": .45, "Physical Damage": .40})},
    5: {"Water Damage": (.20, .9, {"Property": 1.0}),
        "Fire": (.12, 1.8, {"Property": 1.0}),
        "Theft / Vandalism": (.15, .5, {"Property": 1.0}),
        "Customer Slip / Fall": (.22, 1.0, {"Liability": 1.0}),
        "Wind / Hail": (.15, 1.0, {"Property": 1.0}),
        "Other": (.16, .8, {"Property": .70, "Liability": .30})},
}
# claim reporting lag (median days, sigma) and settlement duration (median days, sigma) by product
REPORT_LAG = {1: (5, 1.0), 2: (25, 1.2), 3: (3, 1.1), 4: (2, 1.0), 5: (6, 1.0)}
SETTLE_DAYS = {1: (50, .7), 2: (190, .7), 3: (100, .8), 4: (65, .7), 5: (60, .7)}
LONG_SETTLE_PARTS = {"Lost Time": 1.9, "Liability - Bodily Injury": 2.0, "Bodily Injury": 1.5, "Business Income": 1.5}

# synthetic catastrophe events (FICTIONAL labels; dates are not calibrated to real events)
CAT_EVENTS = [
    # code, date, states, cause label, hit probability per in-force property/BOP policy
    ("SYN-CAT-2019-A", "2019-09-07", ["FL", "GA", "NC"], "Hurricane / Named Windstorm", 0.050),
    ("SYN-CAT-2020-A", "2020-08-24", ["TX", "FL"], "Hurricane / Named Windstorm", 0.090),
    ("SYN-CAT-2021-A", "2021-02-14", ["TX", "TN", "MO"], "Winter Storm / Freeze (CAT)", 0.080),
    ("SYN-CAT-2021-B", "2021-09-03", ["NY", "NJ", "PA"], "Flood / Water (CAT)", 0.055),
    ("SYN-CAT-2022-A", "2022-09-27", ["FL", "GA"], "Hurricane / Named Windstorm", 0.120),
    ("SYN-CAT-2022-B", "2022-12-22", ["NY", "PA", "OH", "MI", "IL"], "Winter Storm / Freeze (CAT)", 0.045),
    ("SYN-CAT-2023-A", "2023-05-09", ["TX", "MO", "IL", "CO"], "Hail / Tornado (CAT)", 0.060),
    ("SYN-CAT-2023-B", "2023-08-16", ["CA", "WA"], "Wildfire", 0.040),
    ("SYN-CAT-2024-A", "2024-05-14", ["TX"], "Hail / Tornado (CAT)", 0.075),
    ("SYN-CAT-2024-B", "2024-09-25", ["FL", "GA", "NC"], "Hurricane / Named Windstorm", 0.100),
]
CAT_SEV_MULT = 1.9

# premium level index base (before calibration)
BROKER_TYPES = [("Independent Agency", .68), ("Regional Brokerage", .12), ("Wholesale / MGA", .10),
                ("Affinity / Association", .06), ("National Brokerage", .04)]
CANCEL_REASONS = [("Non-Payment", .45), ("Insured Request", .25), ("Business Closure", .12),
                  ("Underwriting Action", .10), ("Replaced by Another Carrier", .08)]
QUOTE_LOST_REASONS = [("Lost on Price", .52), ("Lost to Competitor Coverage", .20), ("Insured Withdrew", .18), ("No Response", .10)]
UW_DECLINE_REASONS = [("Hazard Class Outside Appetite", .35), ("Loss History", .30), ("Insufficient Information", .15),
                      ("Fleet / Operations Risk", .12), ("Catastrophe Exposure Limit", .08)]
NONRENEWAL_INSURED = [("Premium Increase", .40), ("Moved to Another Carrier", .30), ("Business Closed / Sold", .18), ("Coverage No Longer Needed", .12)]
NONRENEWAL_CARRIER = [("Adverse Loss Experience", .45), ("Class Outside Appetite", .25), ("Catastrophe Exposure Reduction", .15), ("Underwriting Review", .15)]

NAME_A = ["Alder", "Birch", "Cedar", "Dover", "Elm", "Falcon", "Granite", "Harbor", "Iron", "Juniper", "Keystone", "Lakeview",
          "Maple", "Northgate", "Oakridge", "Pinecrest", "Quarry", "Ridgeway", "Summit", "Timber", "Union", "Valley", "Westfield",
          "Yarrow", "Zenith", "Anchor", "Beacon", "Cobalt", "Delta", "Evergreen", "Frontier", "Gateway", "Horizon", "Ivory",
          "Jasper", "Kestrel", "Lantern", "Meridian", "Nova", "Orchard", "Pioneer", "Quail", "Redwood", "Sterling", "Trident",
          "Upland", "Vanguard", "Willow", "Apex", "Bluebird", "Crestview", "Driftwood", "Eastbrook", "Foxglove", "Glenwood",
          "Hollis", "Ironwood", "Kingsley", "Larkspur", "Mosaic"]
NAME_B = ["Ash", "Bay", "Bridge", "Brook", "Canyon", "Cove", "Creek", "Dale", "Field", "Forge", "Glen", "Grove", "Hill", "Isle",
          "Lake", "Mill", "Peak", "Point", "Run", "Shore", "Springs", "Stone", "Trail", "Vista", "Wood", "Crossing", "Hollow",
          "Meadow", "Ridge", "Harbor", "Landing", "Station", "Works", "Park", "View", "Gate", "Haven", "Mesa", "Plains", "Bend"]
CUST_SUFFIX = ["LLC", "Inc.", "Co.", "Group", "Holdings", "Partners", "Enterprises", "& Sons"]
INDUSTRY_NOUN = {"Construction": "Builders", "Manufacturing": "Manufacturing", "Wholesale Trade": "Distributors",
                 "Retail Trade": "Retail", "Transportation & Warehousing": "Logistics",
                 "Accommodation & Food Services": "Hospitality", "Health Care & Social Assistance": "Care Services",
                 "Professional, Scientific & Technical Services": "Consulting", "Real Estate & Rental": "Properties",
                 "Administrative & Waste Services": "Services", "Other Services": "Solutions",
                 "Agriculture, Forestry & Fishing": "Farms", "Finance & Insurance": "Financial",
                 "Educational Services": "Academy", "Arts, Entertainment & Recreation": "Entertainment",
                 "Utilities": "Utility", "Mining & Extraction": "Resources", "Information": "Systems"}
BROKER_SUFFIX = ["Insurance Agency", "Risk Advisors", "Insurance Brokers", "Insurance Group", "Benefits & Risk"]
