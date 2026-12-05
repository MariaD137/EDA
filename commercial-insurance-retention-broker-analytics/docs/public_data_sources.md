# Public data source register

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
