#!/bin/bash
export PYTHONIOENCODING=utf-8 WORKERS=3 PARALLEL_CALLS=3 PAUSE_HAIKU=0
cd "$(dirname "$0")"; L=hymem_grade.log
for step in answer grade; do
  echo "$(date +%T) STEP $step start" >> $L
  STEP=$step uv run --no-project --python 3.12 --with-editable ../../../hypnos python run_hymem_grade.py >> $L 2>&1 || { echo "$(date +%T) STEP $step FAILED" >> $L; exit 1; }
done
echo "$(date +%T) ALL DONE" >> $L
