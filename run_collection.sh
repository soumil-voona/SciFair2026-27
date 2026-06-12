#!/bin/bash

cd /home/pi/SciFair2026-27

source venv/bin/activate

python calibData.py

git add .
git commit -m "Calib Data Update $(date '+%Y-%m-%d %H:%MS')"
git push
