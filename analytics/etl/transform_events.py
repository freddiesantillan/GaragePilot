import pandas as pd
from pathlib import Path

source = Path("data/synthetic/run-42/events.csv")
output = Path("data/processed")
output.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(source, parse_dates=["timestamp"])

# Data quality validation
assert df["id"].is_unique
assert not df.isnull().any().any()

# Create analytical columns
df["month"] = df["timestamp"].dt.strftime("%Y-%m")
df["hour"] = df["timestamp"].dt.hour
df["day_name"] = df["timestamp"].dt.day_name()
df["is_weekend"] = df["timestamp"].dt.dayofweek >= 5

# Define business metrics
df["opening"] = (
    (df["event_type"] == "open") &
    (df["status"] == "success")
)

df["automated"] = (
    df["opening"] &
    (df["trigger_source"] == "simulated_arrival")
)

df["manual"] = (
    df["opening"] &
    (df["trigger_source"] == "manual")
)

df["denied"] = df["status"] == "denied"

# Monthly aggregation
monthly = df.groupby("month").agg(
    total_events=("id", "count"),
    total_openings=("opening", "sum"),
    automated_openings=("automated", "sum"),
    manual_openings=("manual", "sum"),
    denied_events=("denied", "sum")
)

monthly["automation_pct"] = (
    monthly["automated_openings"]
    / monthly["total_openings"].replace(0, float("nan"))
    * 100
).round(2)

monthly["growth_pct"] = (
    monthly["total_events"].pct_change(fill_method=None) * 100
).round(2)

# Export processed datasets
monthly.to_csv(output / "monthly_kpis.csv")
df.to_csv(output / "processed_events.csv", index=False)

print("\n=== MONTHLY BUSINESS PERFORMANCE ===\n")
print(monthly.to_string())

print("\nRecords processed:", len(df))
print("Months analyzed:", len(monthly))
print("\nETL pipeline completed successfully.")
