// Power Query (M). Set the parameter DataFolder to the absolute path of powerbi/data on your machine.
let
    DataFolder = "C:\\path\\to\\powerbi\\data"  // e.g. "/Users/you/EDA/<project>/powerbi/data" on macOS
in    DataFolder

// One query per table (Get Data > Text/CSV, or paste as a blank query):
// --- dim_product ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_product.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"product_id", Int64.Type}, {"product_name", type text}, {"product_code", type text}})
in
    Typed

// --- dim_state ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_state.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"state_code", type text}, {"state_name", type text}, {"region", type text}, {"cat_zone", type text}})
in
    Typed

// --- dim_broker ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_broker.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"broker_id", Int64.Type}, {"broker_name", type text}, {"broker_type", type text}, {"hq_state", type text}, {"appointment_tier", type text}, {"appointed_date", type text}, {"terminated_date", type text}})
in
    Typed

// --- dim_year ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_year.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"year", Int64.Type}})
in
    Typed

// --- fact_renewals ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_renewals.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"renewal_id", type text}, {"customer_id", Int64.Type}, {"product_id", Int64.Type}, {"state_code", type text}, {"broker_id", Int64.Type}, {"industry_name", type text}, {"size_band", type text}, {"risk_tier", type text}, {"expiry_year", Int64.Type}, {"term_number", Int64.Type}, {"renewal_outcome", type text}, {"non_renewal_reason", type text}, {"is_eligible", Int64.Type}, {"is_renewed", Int64.Type}, {"is_insured_declined", Int64.Type}, {"is_carrier_nonrenewed", Int64.Type}, {"expiring_premium", type number}, {"renewal_quoted_premium", type number}, {"renewal_premium_change", type number}, {"prior_claim_count", Int64.Type}})
in
    Typed

// --- fact_broker_year ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_broker_year.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"broker_id", Int64.Type}, {"year", Int64.Type}, {"written_premium", type number}, {"earned_premium", type number}, {"incurred_loss", type number}, {"claim_count", type text}, {"commission_amount", type number}, {"policies", type text}, {"quotes", Int64.Type}, {"quotes_bound", Int64.Type}, {"quotes_declined", Int64.Type}, {"quotes_quoted_not_bound", Int64.Type}})
in
    Typed

// --- fact_customers ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_customers.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"customer_id", Int64.Type}, {"industry_name", type text}, {"state_code", type text}, {"size_band", type text}, {"cohort_year", type text}, {"policy_terms", type text}, {"products_held", type text}, {"lifetime_premium", type number}, {"claims", type text}, {"terms_in_force", type text}})
in
    Typed
