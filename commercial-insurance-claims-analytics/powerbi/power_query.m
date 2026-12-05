// Power Query (M). Set the parameter DataFolder to the absolute path of powerbi/data on your machine.
let
    DataFolder = "C:\\path\\to\\powerbi\\data"  // e.g. "/Users/you/EDA/<project>/powerbi/data" on macOS
in    DataFolder

// One query per table (Get Data > Text/CSV, or paste as a blank query):
// --- dim_product ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_product.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"product_id", type text}, {"product_name", type text}, {"product_code", type text}})
in
    Typed

// --- dim_state ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_state.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"state_code", type text}, {"state_name", type text}, {"region", type text}, {"cat_zone", type text}})
in
    Typed

// --- dim_industry ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_industry.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"industry_id", type text}, {"industry_name", type text}, {"hazard_group", type text}})
in
    Typed

// --- dim_year ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_year.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"year", Int64.Type}})
in
    Typed

// --- fact_claims ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_claims.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"claim_number", type text}, {"product_id", type text}, {"state_code", type text}, {"industry_id", type text}, {"accident_year", Int64.Type}, {"loss_date", type date}, {"report_date", type date}, {"closed_date", type date}, {"claim_status", type text}, {"reopen_count", Int64.Type}, {"coverage_part", type text}, {"cause_of_loss", type text}, {"risk_tier", type text}, {"size_band", type text}, {"cat_event_code", type text}, {"is_cat", Int64.Type}, {"is_large_loss", Int64.Type}, {"is_open", Int64.Type}, {"paid_loss", type number}, {"case_reserve", type number}, {"incurred_loss", type number}, {"report_lag_days", Int64.Type}, {"days_to_close", Int64.Type}, {"medical_paid", type number}, {"indemnity_paid", type number}})
in
    Typed

// --- fact_exposure ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_exposure.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"year", Int64.Type}, {"product_id", type text}, {"state_code", type text}, {"earned_policy_years", type number}, {"earned_premium", type number}})
in
    Typed

// --- fact_development ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_development.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"accident_year", Int64.Type}, {"evaluation_year", Int64.Type}, {"claims_reported", Int64.Type}, {"paid", type number}, {"case_reserve", type number}, {"incurred", type number}})
in
    Typed
