import csv

from pathlib import Path

path = Path("data/quantum_research_dataset.csv")

with path.open(newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    row_count = 0
    unique_timestamps = set()

    for row in reader:
        row_count += 1

        timestamp = row.get("timestamp", "").strip()
        if timestamp:
            unique_timestamps.add(timestamp)

print("Rows:", row_count)
print("Unique timestamps:", len(unique_timestamps))
