"""Write a small FK-consistent sample (about 1% of customers and everything that hangs off them) to data/sample/ from the PROCESSED layer.
The full data set is regenerated deterministically by the pipeline; the sample keeps the repository light and browsable."""
import os, sqlite3
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect(os.path.join(ROOT, "database", "insurance.sqlite")); out = os.path.join(ROOT, "data", "sample"); os.makedirs(out, exist_ok=True)
q = lambda s: pd.read_sql(s, con)
cust = "(SELECT customer_id FROM customers WHERE customer_id % 100 = 0)"
pol = f"(SELECT policy_id FROM policies WHERE customer_id IN {cust})"
clm = f"(SELECT claim_id FROM claims WHERE policy_id IN {pol})"
sets = {
 "customers": f"SELECT * FROM customers WHERE customer_id IN {cust}",
 "policies": f"SELECT * FROM policies WHERE policy_id IN {pol}",
 "premium_transactions": f"SELECT * FROM premium_transactions WHERE policy_id IN {pol}",
 "commissions": f"SELECT * FROM commissions WHERE policy_id IN {pol}",
 "cancellations": f"SELECT * FROM cancellations WHERE policy_id IN {pol}",
 "renewals": f"SELECT * FROM renewals WHERE expiring_policy_id IN {pol}",
 "locations_exposures": f"SELECT * FROM locations_exposures WHERE policy_id IN {pol}",
 "claims": f"SELECT * FROM claims WHERE claim_id IN {clm}",
 "claims_transactions": f"SELECT * FROM claims_transactions WHERE claim_id IN {clm}",
 "claim_reserve_snapshots": f"SELECT * FROM claim_reserve_snapshots WHERE claim_id IN {clm}",
 "quotes": f"SELECT * FROM quotes WHERE customer_id IN {cust} OR bound_policy_id IN {pol}",
}
n = {}
for t, s in sets.items():
    df = q(s); df.to_csv(os.path.join(out, t + ".csv"), index=False); n[t] = len(df)
bro = q(f"SELECT * FROM brokers WHERE broker_id IN (SELECT broker_id FROM policies WHERE policy_id IN {pol}) OR broker_id IN (SELECT broker_id FROM quotes WHERE customer_id IN {cust}) ORDER BY broker_id")
bro.to_csv(os.path.join(out, "brokers.csv"), index=False); n["brokers"] = len(bro)
for t in ["products", "states", "industries", "cat_events", "expenses"]:
    df = q(f"SELECT * FROM {t}"); df.to_csv(os.path.join(out, t + ".csv"), index=False); n[t] = len(df)
open(os.path.join(out, "README.md"), "w").write("# Sample data (synthetic)\n\nAbout 1% of customers (customer_id divisible by 100) and every row that references them, from the cleaned PROCESSED layer. Fictional data; foreign keys are consistent within the sample (broker rows limited to those referenced).\n\n" + "\n".join(f"- {k}: {v:,} rows" for k, v in n.items()) + "\n")
print(n)
