"""Rebuild every deliverable of this project from scratch:  python python/run_all.py [--skip-data]
data -> clean -> SQLite+marts -> DQ -> SQL results -> analysis/charts -> Excel -> PowerBI package -> PPTX -> docs -> tests"""
import glob, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key = json.load(open(os.path.join(ROOT, "config", "project.json")))["project_key"]
PY = sys.executable
sql_files = sorted(f for f in glob.glob(os.path.join(ROOT, "sql", "[0-9]*.sql")) if "marts" not in f)
steps = []
if "--skip-data" not in sys.argv: steps.append([PY, "python/run_pipeline.py"])
else: steps.append([PY, "database/render_sql.py"])
steps += [[PY, "python/run_sql.py"] + [os.path.relpath(f, ROOT) for f in sql_files]]
for s in [f"analysis_{key}.py", f"build_excel_{key}.py", "build_powerbi_pkg.py", f"build_pptx_{key}.py", "build_docs.py"]:
    if os.path.exists(os.path.join(ROOT, "python", s)): steps.append([PY, f"python/{s}"])
for s in steps:
    print("\n>>", " ".join(s[1:]), flush=True)
    if subprocess.run(s, cwd=ROOT).returncode: sys.exit("step failed: " + " ".join(s))
import datetime
print("\n>> pytest tests", flush=True)
r = subprocess.run([PY, "-m", "pytest", "tests", "-v", "--junitxml=reports/test_results.xml"], cwd=ROOT, capture_output=True, text=True)
open(os.path.join(ROOT, "reports", "test_results.txt"), "w").write(f"Run {datetime.date.today()} with Python {sys.version.split()[0]}\n\n" + r.stdout)
print(r.stdout[-600:])
if r.returncode: sys.exit("tests failed")
print("\nALL STEPS PASSED")
