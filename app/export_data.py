"""Builds the small data file the Streamlit app needs.

Run it once from the project folder, after notebooks 04 and 05:
    python app/export_data.py

It writes app/data/customers.parquet (about 3,000 rows), which IS committed to GitHub
so the deployed app can read it. The big raw data stays out of the repo.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "app" / "data"
OUT.mkdir(parents=True, exist_ok=True)

scored = pd.read_parquet(PROCESSED / "scored_test.parquet")
features = pd.read_parquet(PROCESSED / "features_test.parquet")

app_df = scored.merge(
    features[["customer_id", "recency_days", "frequency", "active_months", "distinct_products"]],
    on="customer_id", how="left")
app_df["value_90d"] = app_df["monetary"] / 3
app_df["revenue_at_risk"] = app_df["churn_prob"] * app_df["value_90d"]

cols = ["customer_id", "segment", "churn_prob", "value_90d", "revenue_at_risk", "churned",
        "recency_days", "frequency", "active_months", "distinct_products"]
app_df[cols].to_parquet(OUT / "customers.parquet", index=False)
print(f"Saved {len(app_df):,} customers to {(OUT / 'customers.parquet').relative_to(ROOT)}")
