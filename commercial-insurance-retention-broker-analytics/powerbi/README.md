# Power BI implementation package - Commercial Insurance Customer Retention & Broker Performance Analytics

> **Status: the `.pbix` file was NOT created.** This session has no Power BI Desktop (Windows application), so a real report file cannot be produced here.
> Nothing in this folder pretends to be a finished interactive dashboard. The package below contains everything needed to build it in about an hour.
> The wireframes are static layout drawings, not screenshots of a Power BI report.

## Contents
| File | Purpose |
|---|---|
| `data/*.csv` | Star-schema extracts from the SQLite marts (7 tables) |
| `power_query.m` | Power Query M code (set the `DataFolder` parameter once) |
| `data_model.md` | Tables, grain, relationships, modelling rules |
| `dax_measures.dax` | 24 DAX measures with display folders and format strings |
| `report_pages.md` | 5 page specs (slicers, visuals, fields) |
| `wireframes/*.png` | Layout wireframes per page |
| `theme.json` | Report theme (View > Themes > Browse for themes) |

## Build steps (Windows, Power BI Desktop)
1. Get Data > Text/CSV: load every file in `data/` (or paste `power_query.m`). Set column types as in `power_query.m`.
2. Model view: create the relationships in `data_model.md`; mark the date/year column as appropriate; hide key columns.
3. Create a table `_Measures` (Enter Data, empty), then add each measure from `dax_measures.dax`; set the display folder and format string noted above each measure.
4. Import `theme.json`. Build each page from `report_pages.md` using the wireframe as the layout guide.
5. Add the footer text box on every page: *Fictional synthetic data - not real insurance data*.
6. Save as `Commercial_Insurance_Customer_Retention_and_Broker_Performance_Analytics.pbix`.

Power BI Desktop is Windows-only; on macOS use a Windows VM or Power BI Service (web) with the same CSV files uploaded as a dataset.

## Validation
Every DAX measure has a SQL counterpart in `sql/` and a number in `reports/sql_results/`. After building, compare each KPI card with the matching SQL result (listed in `docs/kpi_dictionary.md`).
