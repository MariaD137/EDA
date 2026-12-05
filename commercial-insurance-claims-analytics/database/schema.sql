-- Shared synthetic commercial insurance data model v1.0
-- Portable DDL: runs unchanged on SQLite 3.35+ and PostgreSQL 13+.
-- All data is SYNTHETIC. Dates are ISO (YYYY-MM-DD). Money is NUMERIC(14,2).
-- Valuation (as-of) date for every analysis: 2024-12-31.

CREATE TABLE products (
    product_id        INTEGER PRIMARY KEY,
    product_name      VARCHAR(60) NOT NULL UNIQUE,
    product_code      VARCHAR(5)  NOT NULL UNIQUE,
    exposure_basis    VARCHAR(60) NOT NULL
);

CREATE TABLE states (
    state_code  CHAR(2) PRIMARY KEY,
    state_name  VARCHAR(40) NOT NULL,
    region      VARCHAR(20) NOT NULL,
    cat_zone    VARCHAR(10) NOT NULL CHECK (cat_zone IN ('Low','Moderate','High'))
);

CREATE TABLE industries (
    industry_id    INTEGER PRIMARY KEY,
    industry_name  VARCHAR(80) NOT NULL UNIQUE,
    naics_sector   VARCHAR(8)  NOT NULL,
    hazard_group   VARCHAR(10) NOT NULL CHECK (hazard_group IN ('Low','Moderate','High'))
);

CREATE TABLE cat_events (
    cat_event_code  VARCHAR(20) PRIMARY KEY,
    event_date      DATE NOT NULL,
    event_type      VARCHAR(60) NOT NULL,
    states_affected VARCHAR(60) NOT NULL,
    note            VARCHAR(120)
);

CREATE TABLE brokers (
    broker_id        INTEGER PRIMARY KEY,
    broker_name      VARCHAR(100) NOT NULL,
    broker_type      VARCHAR(30) NOT NULL,
    hq_state         CHAR(2) NOT NULL REFERENCES states(state_code),
    appointment_tier VARCHAR(10) NOT NULL CHECK (appointment_tier IN ('Platinum','Gold','Silver','Bronze')),
    appointed_date   DATE NOT NULL,
    terminated_date  DATE
);

CREATE TABLE customers (
    customer_id          INTEGER PRIMARY KEY,
    customer_name        VARCHAR(120) NOT NULL,
    industry_id          INTEGER NOT NULL REFERENCES industries(industry_id),
    state_code           CHAR(2) NOT NULL REFERENCES states(state_code),
    employee_count       INTEGER,
    annual_revenue       NUMERIC(16,2),
    years_in_business    INTEGER,
    legal_entity_type    VARCHAR(40),
    customer_since       DATE NOT NULL,
    size_band            VARCHAR(10),
    revenue_imputed_flag INTEGER NOT NULL DEFAULT 0,
    employee_imputed_flag INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE policies (
    policy_id          INTEGER PRIMARY KEY,
    policy_number      VARCHAR(20) NOT NULL,
    term_number        INTEGER NOT NULL CHECK (term_number >= 1),
    prior_policy_id    INTEGER REFERENCES policies(policy_id),
    customer_id        INTEGER NOT NULL REFERENCES customers(customer_id),
    product_id         INTEGER NOT NULL REFERENCES products(product_id),
    broker_id          INTEGER NOT NULL REFERENCES brokers(broker_id),
    state_code         CHAR(2) NOT NULL REFERENCES states(state_code),
    risk_tier          VARCHAR(12) NOT NULL CHECK (risk_tier IN ('Preferred','Standard','Select','High Hazard')),
    effective_date     DATE NOT NULL,
    expiration_date    DATE NOT NULL,
    policy_status      VARCHAR(10) NOT NULL CHECK (policy_status IN ('In Force','Expired','Cancelled')),
    cancellation_date  DATE,
    exposure_units     NUMERIC(16,2) NOT NULL,
    written_premium    NUMERIC(14,2) NOT NULL,
    rate_change_pct    NUMERIC(8,4),
    premium_change_pct NUMERIC(8,4),
    new_or_renewal     VARCHAR(12) NOT NULL CHECK (new_or_renewal IN ('New Business','Renewal')),
    UNIQUE (policy_number, term_number)
);

CREATE TABLE premium_transactions (
    transaction_id   INTEGER PRIMARY KEY,
    policy_id        INTEGER NOT NULL REFERENCES policies(policy_id),
    transaction_date DATE NOT NULL,
    transaction_type VARCHAR(15) NOT NULL CHECK (transaction_type IN ('NEW_BUSINESS','RENEWAL')),
    written_premium  NUMERIC(14,2) NOT NULL
);

CREATE TABLE commissions (
    commission_id     INTEGER PRIMARY KEY,
    transaction_id    INTEGER NOT NULL REFERENCES premium_transactions(transaction_id),
    policy_id         INTEGER NOT NULL REFERENCES policies(policy_id),
    broker_id         INTEGER NOT NULL REFERENCES brokers(broker_id),
    commission_rate   NUMERIC(7,4) NOT NULL,
    commission_amount NUMERIC(14,2) NOT NULL
);

CREATE TABLE cancellations (
    cancellation_id     INTEGER PRIMARY KEY,
    policy_id           INTEGER NOT NULL UNIQUE REFERENCES policies(policy_id),
    cancellation_date   DATE NOT NULL,
    cancellation_reason VARCHAR(40) NOT NULL,
    initiated_by        VARCHAR(10) NOT NULL CHECK (initiated_by IN ('Insured','Carrier')),
    return_premium      NUMERIC(14,2) NOT NULL
);

CREATE TABLE quotes (
    quote_id                INTEGER PRIMARY KEY,
    customer_id             INTEGER REFERENCES customers(customer_id),
    product_id              INTEGER NOT NULL REFERENCES products(product_id),
    broker_id               INTEGER NOT NULL REFERENCES brokers(broker_id),
    state_code              CHAR(2) NOT NULL REFERENCES states(state_code),
    industry_id             INTEGER NOT NULL REFERENCES industries(industry_id),
    quote_date              DATE NOT NULL,
    effective_date_requested DATE NOT NULL,
    quoted_premium          NUMERIC(14,2),
    quote_status            VARCHAR(30) NOT NULL CHECK (quote_status IN ('Bound','Quoted - Not Bound','Declined by Underwriting')),
    bound_policy_id         INTEGER REFERENCES policies(policy_id),
    decline_reason          VARCHAR(40),
    lost_reason             VARCHAR(40)
);

CREATE TABLE renewals (
    renewal_id             INTEGER PRIMARY KEY,
    expiring_policy_id     INTEGER NOT NULL UNIQUE REFERENCES policies(policy_id),
    renewed_policy_id      INTEGER UNIQUE REFERENCES policies(policy_id),
    renewal_offer_date     DATE NOT NULL,
    expiring_premium       NUMERIC(14,2) NOT NULL,
    renewal_quoted_premium NUMERIC(14,2),
    renewal_outcome        VARCHAR(40) NOT NULL CHECK (renewal_outcome IN
        ('Renewed','Non-Renewed - Insured Declined','Non-Renewed - Carrier Action','Pending')),
    non_renewal_reason     VARCHAR(40)
);

CREATE TABLE locations_exposures (
    location_id           INTEGER PRIMARY KEY,
    policy_id             INTEGER NOT NULL REFERENCES policies(policy_id),
    location_number       INTEGER NOT NULL,
    location_type         VARCHAR(30) NOT NULL,
    state_code            CHAR(2) NOT NULL REFERENCES states(state_code),
    cat_zone              VARCHAR(10) NOT NULL,
    construction_type     VARCHAR(30),
    year_built            INTEGER,
    stories               INTEGER,
    protection_class      INTEGER,
    building_value        NUMERIC(16,2),
    contents_value        NUMERIC(16,2),
    business_income_value NUMERIC(16,2),
    total_insured_value   NUMERIC(16,2),
    employee_count        INTEGER,
    vehicle_count         INTEGER
);

CREATE TABLE claims (
    claim_id        INTEGER PRIMARY KEY,
    claim_number    VARCHAR(20) NOT NULL UNIQUE,
    policy_id       INTEGER NOT NULL REFERENCES policies(policy_id),
    loss_date       DATE NOT NULL,
    report_date     DATE NOT NULL,
    claim_status    VARCHAR(10) NOT NULL CHECK (claim_status IN ('Open','Closed','Reopened')),
    closed_date     DATE,
    reopen_date     DATE,
    reopen_count    INTEGER NOT NULL DEFAULT 0,
    cause_of_loss   VARCHAR(60) NOT NULL,
    coverage_part   VARCHAR(40) NOT NULL,
    cat_event_code  VARCHAR(20) REFERENCES cat_events(cat_event_code)
);

CREATE TABLE claims_transactions (
    transaction_id   INTEGER PRIMARY KEY,
    claim_id         INTEGER NOT NULL REFERENCES claims(claim_id),
    transaction_date DATE NOT NULL,
    transaction_type VARCHAR(20) NOT NULL CHECK (transaction_type IN
        ('INITIAL_RESERVE','RESERVE_CHANGE','PAYMENT','REOPEN_RESERVE')),
    loss_category    VARCHAR(30),
    paid_amount      NUMERIC(14,2) NOT NULL,   -- loss payment (>= 0)
    reserve_change   NUMERIC(14,2) NOT NULL    -- signed movement in the OUTSTANDING case reserve (payments draw it down)
);

CREATE TABLE claim_reserve_snapshots (
    snapshot_id      INTEGER PRIMARY KEY,
    claim_id         INTEGER NOT NULL REFERENCES claims(claim_id),
    snapshot_date    DATE NOT NULL,            -- quarter-end valuation date
    paid_to_date     NUMERIC(14,2) NOT NULL,
    case_reserve     NUMERIC(14,2) NOT NULL,   -- outstanding case reserve at snapshot
    incurred_to_date NUMERIC(14,2) NOT NULL,   -- paid + case reserve (case-incurred; NOT ultimate; no IBNR)
    UNIQUE (claim_id, snapshot_date)
);

CREATE TABLE expenses (
    expense_id       INTEGER PRIMARY KEY,
    expense_month    DATE NOT NULL,
    product_id       INTEGER NOT NULL REFERENCES products(product_id),
    state_code       CHAR(2) NOT NULL REFERENCES states(state_code),
    expense_category VARCHAR(50) NOT NULL,
    amount           NUMERIC(14,2) NOT NULL,
    UNIQUE (expense_month, product_id, state_code, expense_category)
);

-- Derived reference tables built by database_setup.py (not part of the raw layer)
CREATE TABLE calendar (
    calendar_date DATE PRIMARY KEY,
    year          INTEGER NOT NULL,
    quarter       INTEGER NOT NULL,
    month         INTEGER NOT NULL,
    month_start   DATE NOT NULL,
    year_month    VARCHAR(7) NOT NULL,
    year_quarter  VARCHAR(7) NOT NULL,
    is_month_end  INTEGER NOT NULL
);

CREATE TABLE earned_premium_monthly (       -- pro-rata earning of each policy term; cent-exact (see methodology)
    policy_id      INTEGER NOT NULL REFERENCES policies(policy_id),
    earned_month   DATE NOT NULL,
    earned_premium NUMERIC(14,2) NOT NULL,
    PRIMARY KEY (policy_id, earned_month)
);
