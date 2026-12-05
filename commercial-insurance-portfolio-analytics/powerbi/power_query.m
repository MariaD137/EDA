// Power Query (M). Set the parameter DataFolder to the absolute path of powerbi/data on your machine.
let
    DataFolder = "C:\\path\\to\\powerbi\\data"  // e.g. "/Users/you/EDA/<project>/powerbi/data" on macOS
in    DataFolder

// One query per table (Get Data > Text/CSV, or paste as a blank query):
// --- dim_product ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_product.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"product_id", type text}, {"product_name", type text}, {"product_code", type text}, {"exposure_basis", type text}})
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

// --- dim_risk_tier ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\dim_risk_tier.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"risk_tier", type text}, {"tier_sort", type text}})
in
    Typed

// --- fact_product_state ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_product_state.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"year", Int64.Type}, {"product_id", type text}, {"state_code", type text}, {"written_premium", type number}, {"earned_premium", type number}, {"incurred_loss", type number}, {"paid_loss", type number}, {"claim_count", Int64.Type}, {"commissions", type number}, {"other_expenses", type number}})
in
    Typed

// --- fact_segment ---
let
    Source = Csv.Document(File.Contents(DataFolder & "\\fact_segment.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"year", Int64.Type}, {"product_id", type text}, {"state_code", type text}, {"industry_id", type text}, {"risk_tier", type text}, {"size_band", type text}, {"written_premium", type number}, {"earned_premium", type number}, {"incurred_loss", type number}, {"claim_count", Int64.Type}, {"earned_policy_years", type number}})
in
    Typed
