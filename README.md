# EDA - Commercial Data Analyst portfolio for three different projects

Three independent, reproducible commercial-insurance analytics projects built on one **fictional, synthetic** data model (fixed seed 20260131). Each folder is self-contained (README, requirements, SQL, Python, Excel, Power BI package, executive deck, docs, tests).

| Project | Folder | Business question | Headline |
|---|---|---|---|
| 1. Portfolio & Profitability | [`commercial-insurance-portfolio-analytics`](commercial-insurance-portfolio-analytics/) | Where does the book make or lose money? | 102.4% combined ratio; Commercial Auto 115%; High Hazard under-priced (LR 93% vs 46%) |
| 2. Claims & Risk Intelligence | [`commercial-insurance-claims-analytics`](commercial-insurance-claims-analytics/) | Where do claim dollars come from and what is unpaid? | 2.7% of claims = 39% of incurred; GL 48% unpaid; WC lost-time 86% of cost |
| 3. Retention & Broker Performance | [`commercial-insurance-retention-broker-analytics`](commercial-insurance-retention-broker-analytics/) | Who stays, why do others leave, which brokers matter? | Renewal 81%; 20%+ increase drops it to 76%; 45 top-200 brokers flagged after credibility weighting |

## Shared data model
40,000 customers, 100,000 policy terms, 100,000 premium transactions, 35,000 claims, 70,000 claim transactions, 272,132 reserve snapshots, 60,000 location rows, 2,000 brokers, 75,000 renewal offers, 161,725 quotes. All three projects regenerate byte-identical data (verified by checksum). See each project's `docs/data_dictionary.md`.

## What is verified (and what is not)
- **Verified here:** 97 data-quality checks per project; all SQL executed on SQLite **and** PostgreSQL 16 with matching results; Excel formulas recalculated and compared with SQL; automated tests (see each `reports/test_results.txt`).
- **Not created:** Power BI `.pbix` files (Power BI Desktop is unavailable here). Each project has a complete build kit in `powerbi/`.
- **Not used:** any external/public dataset (hosts were blocked); `docs/public_data_sources.md` lists candidates as "not accessed". Nothing in this repository claims a real-world benchmark.

## Quick start
```bash
cd commercial-insurance-portfolio-analytics   # or either sibling project
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python python/run_all.py
```
Windows PowerShell and PostgreSQL instructions: `docs/setup.md` in each project.

*All data is fictional. Not affiliated with any insurance company.*
