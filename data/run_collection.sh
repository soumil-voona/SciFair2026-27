#!/bin/bash

cd /home/pi/SciFair2026-27

source venv/bin/activate

# Pull latest changes first
git pull --no-rebase origin main

# Run collection
python -u data/calibData.py

# Commit only if there are changes
git add .

if ! git diff --cached --quiet; then
    git commit -m "Calib Data Update $(date '+%Y-%m-%d %H:%M:%S')"
    git push origin main
fi

