import csv
from pathlib import Path

path = Path("data/quantum_research_dataset.csv")

with path.open(newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    unique_timestamps = {
        row["timestamp"].strip()
        for row in reader
        if row.get("timestamp", "").strip()
    }

print(len(unique_timestamps))