#!/bin/bash

REPO_DIR=/home/pi/SciFair2026-27
LOCKFILE=/tmp/sci_collection.lock

cd "$REPO_DIR" || exit 1

# Prevent concurrent runs
exec 200>"$LOCKFILE"
flock -n 200 || { echo "Another collection job is running. Exiting."; exit 0; }

source venv/bin/activate

# Ensure we have latest remote refs before running
git fetch origin main || true

# Run collection (keep output unbuffered)
python -u data/calibData.py

# Stage changes
git add .

# If there are staged changes, attempt a safe update + push with retries
if ! git diff --cached --quiet; then
    # Stash any worktree changes safely, update from origin, then restore
    STASH_NAME="pre-collection-$(date +%s)"
    git stash push -u -m "$STASH_NAME" || true
    git pull --rebase origin main || git pull origin main || true
    git stash pop || true

    git add .
    if ! git diff --cached --quiet; then
        git commit -m "Calib Data Update $(date '+%Y-%m-%d %H:%M:%S')"

        MAX_RETRIES=3
        for i in $(seq 1 "$MAX_RETRIES"); do
            git pull --rebase origin main >/dev/null 2>&1 || true
            if git push origin main; then
                echo "Push succeeded"
                break
            fi
            echo "Push failed, retry $i/$MAX_RETRIES"
            sleep $((i * 5))
        done
    else
        echo "No changes to commit after updating from remote."
    fi
fi

# Release lock (implicit on script exit)
exit 0

