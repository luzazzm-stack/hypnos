#!/bin/bash
# Jev vs Haiku System One on LoCoMo with Hypnos v0.9.12. Claude calls use the account in CLAUDE_CONFIG_DIR, if set. One model call at a time.
# Usage: bash run_s1_v0912.sh            (full run)   |   CONVS=1 MAX_Q=3 bash run_s1_v0912.sh   (smoke)
export PYTHONIOENCODING=utf-8 WORKERS=1 PARALLEL_CALLS=1 PAUSE_HAIKU=${PAUSE_HAIKU:-25}
cd "$(dirname "$0")"
LOG=s1v0912${CONVS:+_smoke}.log
for step in jev llm grade; do
  echo "$(date +%T) STEP $step start" >> $LOG
  STEP=$step uv run --no-project --python 3.12 --with fastembed --with-editable ../../../hypnos python run_s1_v0912.py >> $LOG 2>&1 \
    || { echo "$(date +%T) STEP $step FAILED" >> $LOG; exit 1; }
done
echo "$(date +%T) ALL DONE" >> $LOG
