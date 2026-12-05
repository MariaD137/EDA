"""Generate docs/: KPI dictionary, question bank, data dictionary, public-source register, methodology/assumptions."""
import csv, json, os, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kpi_defs, question_bank
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(os.path.join(ROOT, "config", "project.json"))); key = cfg["project_key"]
D = os.path.join(ROOT, "docs"); os.makedirs(D, exist_ok=True)

def table(cols, rows): return ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]

k = kpi_defs.get(key)
open(f"{D}/kpi_dictionary.md", "w").write("\n".join([f"# KPI dictionary - {cfg['title']}", "", "Every ratio states its grain and denominator. Premium denominators are always **earned** premium; frequency uses explicit earned policy-years; renewal rate uses an explicit eligible base.", ""] + table(kpi_defs.COLS, k)))
with open(f"{D}/kpi_dictionary.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(kpi_defs.COLS); w.writerows(k)
qb = getattr(question_bank, key.upper())
with open(f"{D}/question_bank.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["id", "question", "answered_by"]); w.writerows(qb)
open(f"{D}/question_bank.md", "w").write("\n".join([f"# Business question bank ({len(qb)} questions)", ""] + table(["#", "Question", "Answered by"], qb)))

con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite"))
dd = ["# Data dictionary", "", "Shared synthetic commercial-insurance data model (19 tables). Dates are ISO text in SQLite / DATE in PostgreSQL. Money is NUMERIC(14,2). Full DDL: `database/schema.sql`.", ""]
for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
    n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    cols = con.execute(f"PRAGMA table_info({t})").fetchall()
    fks = {r[3]: f"{r[2]}.{r[4]}" for r in con.execute(f"PRAGMA foreign_key_list({t})")}
    dd += [f"## {t} ({n:,} rows)", ""] + table(["Column", "Type", "Null?", "Key / FK"], [(c[1], c[2], "NO" if c[3] or c[5] else "yes", ("PK" if c[5] else "") + (f" -> {fks[c[1]]}" if c[1] in fks else "")) for c in cols]) + [""]
dd += ["## Analytical marts (views)", ""] + [f"- `{n}`" for (n,) in con.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
open(f"{D}/data_dictionary.md", "w").write("\n".join(dd))

open(f"{D}/public_data_sources.md", "w").write(f"""# Public data source register

**Status (honest): no external dataset was downloaded or used in this build.** The environment's network proxy returned HTTP 403 for the public
data hosts listed below, so none was accessed. The data in this project is **entirely synthetic**; no result in this repository is derived from, calibrated to,
or benchmarked against any real-world source. The register lists *candidate* sources for the optional enrichment/benchmarking step, with
the fields that would be used and the licensing note to verify before use. "Access date" is blank because nothing was accessed.

| Source | Publisher | URL | Candidate fields | Access date | Licensing (verify on site before use) | Used? |
|---|---|---|---|---|---|---|
| OpenFEMA data sets (disaster declarations, NFIP claims) | FEMA | https://www.fema.gov/about/openfema/data-sets | state, declaration date, incident type | not accessed | U.S. federal data; terms on publisher site | No |
| NOAA Storm Events Database | NOAA NCEI | https://www.ncei.noaa.gov/stormevents/ | event type, state, date, damage estimates | not accessed | U.S. federal data; terms on publisher site | No |
| Census Bureau business/population statistics (CBP, ACS) | U.S. Census Bureau | https://www.census.gov/data/developers/data-sets.html | establishments, employment by NAICS and state | not accessed | U.S. federal data; terms on publisher site | No |
| NAICS code structure | U.S. Census Bureau | https://www.census.gov/naics/ | industry sector codes | not accessed | U.S. federal data | No (sectors in `industries` are hand-written, NAICS-style, fictional mix) |
| BLS Survey of Occupational Injuries and Illnesses | BLS | https://www.bls.gov/iif/ | injury rates by industry | not accessed | U.S. federal data | No |
| CAS Schedule P loss-reserving data | Casualty Actuarial Society (derived from NAIC filings) | https://www.casact.org/publications-research/research/research-resources/loss-reserving-data-pulled-naic-schedule-p | paid/incurred triangles by line | not accessed | See CAS site terms | No |
| NAIC bulk statutory-filing data | NAIC | https://content.naic.org/ | industry loss and expense ratios | not accessed | Paid / licensed product - not purchased | No |

## How these would be used if accessible
- FEMA/NOAA: replace the fictional catastrophe events with real event dates/states (the schema already carries `cat_events`).
- Census CBP: replace the hand-set industry/state mix with real establishment counts, then re-run the generator.
- BLS: sanity-check Workers' Compensation frequency relativities by industry.
- CAS Schedule P: benchmark development patterns for a triangle-based reserve view.

Until then, any statement in this repository about "the market" or "industry benchmarks" would be unsupported and has been deliberately avoided.
""")

open(f"{D}/methodology_and_assumptions.md", "w").write(f"""# Methodology and assumptions - {cfg['title']}

## Data
- Synthetic, deterministic (seed {20260131}); regenerated by `python/data_generation.py`. Targets: 40,000 customers, 100,000 policy terms, 100,000 premium transactions, 35,000 claims, 70,000 claim transactions, 60,000 location rows, 2,000 brokers, 75,000 renewal offers.
- Policies are generated as **chains of annual terms** per customer-product (new business, then renewals/non-renewals/cancellations), so renewal, cancellation and claim relationships are internally consistent.
- Claim frequency and premium levels are **calibrated** so each line lands near a documented target loss ratio (CP 58%, GL 63%, WC 62%, CA 74%, BOP 55%). These are design assumptions, not market facts. Commercial Auto is intentionally the weakest line; High Hazard risks are intentionally under-priced relative to Preferred.
- Latent broker quality and customer price sensitivity drive outcomes but are **not stored** in the data, so analyses must discover them from observable fields.
- Five documented raw defects are injected (state case/padding, missing employees/revenue, broker-name whitespace, blank cause of loss) and corrected or flagged by `python/data_cleaning.py`; counts are in `reports/cleaning_log.json`.

## Accounting basis
- Valuation date 2024-12-31. Incurred = paid + outstanding case reserve (**case-incurred**, not ultimate). **No IBNR, no reinsurance, no salvage/subrogation.**
- Earned premium: pro-rata by day within month, cumulative rounding so each policy's earned sums exactly to written (cancelled terms earn to the cancellation date).
- Accident-year loss ratio = incurred on claims with loss date in year Y / earned premium in calendar year Y. Recent years are immature and understated.
- Commissions are by transaction (written) date; other expenses by month at product x state. Ratios allocate both to the same calendar year as earned premium.

## Limitations
- Results demonstrate analytical method on fictional data; they say nothing about any real insurer.
- Case-incurred loss ratios for long-tail lines (WC, GL) understate ultimate loss.
- Statistical/ML models in this project are exploratory and are labelled non-production.
""")
print("docs written")
