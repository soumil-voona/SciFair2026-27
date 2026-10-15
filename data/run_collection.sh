#!/bin/bash

cd /home/pi/SciFair2026-27

source venv/bin/activate

# Pull latest changes first
git pull --no-rebase origin main

# Run prospective telemetry metadata collector (zero quantum circuits, passive REST properties)
python -u data/collect_prospective_metadata.py

# Commit only if there are changes
git add data/prospective_raw data/prospective_canonical data/cron.out.log data/cron.err.log

if ! git diff --cached --quiet; then
    git commit -m "Prospective Telemetry Update $(date '+%Y-%m-%d %H:%M:%S')"
    git push origin main
fi

