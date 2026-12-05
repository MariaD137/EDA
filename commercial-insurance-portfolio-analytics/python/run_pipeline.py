"""End-to-end data pipeline: generate raw -> clean -> build SQLite + marts -> data quality checks.
    python python/run_pipeline.py [--small]
"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
small = ["--small"] if "--small" in sys.argv else []
title = json.load(open(os.path.join(ROOT, "config", "project.json")))["title"]
steps = [[PY, "python/data_generation.py"] + small, [PY, "python/data_cleaning.py"], [PY, "database/database_setup.py"],
         [PY, "python/dq_checks.py", "--report", "reports/data_quality_report.md", "--title", title]]
for s in steps:
    print("\n>>", " ".join(os.path.relpath(x, ROOT) if os.path.isabs(x) and x != PY else x for x in s), flush=True)
    r = subprocess.run(s, cwd=ROOT)
    if r.returncode:
        sys.exit(r.returncode)
