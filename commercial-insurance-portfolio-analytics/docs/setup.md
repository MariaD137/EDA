# Setup (Windows and macOS)

Requires Python 3.11+ (developed on 3.13). Optional: PostgreSQL 13+ client/server (`psql`), LibreOffice (only to recalculate the Excel workbook), Power BI Desktop (Windows) to build the dashboard.

## macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python python/run_all.py
```

## Windows (PowerShell)
```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python python\run_all.py
```
If script execution is blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`.

## Step by step
| Step | Command | Output |
|---|---|---|
| 1. Generate synthetic raw data (about 1-2 min) | `python python/data_generation.py` | `data/raw/*.csv` |
| 2. Clean | `python python/data_cleaning.py` | `data/processed/*.csv`, `reports/cleaning_log.json` |
| 3. Build SQLite + marts | `python database/database_setup.py` | `database/insurance.sqlite` |
| 4. Data-quality checks | `python python/dq_checks.py --report reports/data_quality_report.md` | exit code 1 on any failure |
| 5. Run SQL | `python python/run_sql.py sql/02_*.sql sql/03_*.sql` | `reports/sql_results/` |
| 6. Everything else | `python python/run_all.py --skip-data` | charts, workbook, deck, package, docs, tests |

`data/sample/` holds a committed ~1% FK-consistent sample (`python python/make_sample.py`), so the repository is browsable without regenerating. The full data (about 130 MB of CSV and a 190 MB SQLite file) is git-ignored and rebuilt by the pipeline.
Data is deterministic (seed 20260131): the same code produces the same files.

## PostgreSQL
```bash
createdb insurance
python database/postgres_setup.py --conninfo "host=localhost dbname=insurance user=postgres"
python python/run_sql.py sql/postgres/02_business_analysis.sql --postgres "host=localhost dbname=insurance user=postgres"
python python/compare_engines.py --conninfo "host=localhost dbname=insurance user=postgres"
```
Credentials: never commit them. Use `PGPASSWORD` or a `~/.pgpass` file.
