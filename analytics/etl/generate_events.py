import pandas as pd
import numpy as np
from pathlib import Path
import sqlite3

rng = np.random.default_rng(42)

output = Path("data/synthetic/run-42")
output.mkdir(parents=True, exist_ok=True)

if (output / "events.csv").exists() or (output / "synthetic.db").exists():
    raise SystemExit("Existing dataset preserved.")

dates = pd.date_range("2025-12-01", "2026-11-30")
events = []

for garage in range(1, 11):
    for day in dates:
        weekend = day.weekday() >= 5
        probability = 0.60 if weekend else 0.85

        if day.month in (6, 7, 12):
            probability -= 0.10

        if rng.random() > probability:
            continue

        departure = day + pd.Timedelta(
            minutes=int(rng.integers(360, 540))
        )

        arrival = day + pd.Timedelta(
            minutes=int(rng.integers(960, 1260))
        )

        def record(time, event, source, status, before, after):
            events.append({
                "timestamp": time,
                "garage_id": f"G{garage:02}",
                "event_type": event,
                "trigger_source": source,
                "status": status,
                "previous_state": before,
                "new_state": after
            })

        record(departure, "open", "manual",
               "success", "closed", "open")

        record(departure + pd.Timedelta(seconds=30),
               "departure", "simulated_departure",
               "success", "open", "open")

        record(departure + pd.Timedelta(seconds=60),
               "close", "manual",
               "success", "open", "closed")

        adoption = 0.35 + 0.40 * (day - dates[0]).days / 365

        automatic = rng.random() < adoption
        source = "simulated_arrival" if automatic else "manual"

        record(arrival, "open", source,
               "success", "closed", "open")

        if automatic and rng.random() < 0.15:
            record(arrival + pd.Timedelta(seconds=5),
                   "arrival", "simulated_arrival",
                   "ignored", "open", "open")

        record(arrival + pd.Timedelta(seconds=90),
               "close", "manual",
               "success", "open", "closed")

        if rng.random() < 0.05:
            record(day + pd.Timedelta(hours=14),
                   "access_attempt", "guest",
                   "denied", "closed", "closed")

df = pd.DataFrame(events)
df = df.sort_values("timestamp").reset_index(drop=True)
df.insert(0, "id", range(1, len(df) + 1))

assert len(df) > 10000
assert df["garage_id"].nunique() == 10
assert df["timestamp"].dt.to_period("M").nunique() == 12

df.to_csv(output / "events.csv", index=False)

with sqlite3.connect(output / "synthetic.db") as db:
    df.to_sql("events", db, index=False, if_exists="fail")

print("\n=== GARAGEPILOT SYNTHETIC DATASET ===")
print("Total records:", len(df))
print("Total garages:", df["garage_id"].nunique())
print("Missing values:", df.isnull().sum().sum())
print("\nEvent distribution:")
print(df["event_type"].value_counts())
print("\nDataset generated successfully.")
