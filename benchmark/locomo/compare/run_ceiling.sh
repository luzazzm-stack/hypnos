#!/bin/bash
export PYTHONIOENCODING=utf-8 WORKERS=3 PARALLEL_CALLS=3 PAUSE_HAIKU=0
cd "$(dirname "$0")"; L=ceiling.log
for step in answer grade; do
  echo "$(date +%T) STEP $step start" >> $L
  STEP=$step uv run --no-project --python 3.12 --with-editable ../../../hypnos python run_ceiling.py >> $L 2>&1 || { echo "$(date +%T) STEP $step FAILED" >> $L; exit 1; }
done
echo "$(date +%T) ALL DONE" >> $L
