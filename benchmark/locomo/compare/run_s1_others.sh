#!/bin/bash
# Mem0, GBrain, keyword on the same Haiku setup as the v0.9.12 Jev vs Haiku run. Detached from Claude Code.
export PYTHONIOENCODING=utf-8 MEM0_TELEMETRY=False WORKERS=3 PARALLEL_CALLS=3 PAUSE_HAIKU=0
SM=https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
cd "$(dirname "$0")"; L=others.log
curl -s -m 3 http://127.0.0.1:8080/health >/dev/null || { echo "$(date +%T) embed server down" >> $L; exit 1; }
for step in run grade; do
  echo "$(date +%T) STEP $step start" >> $L
  STEP=$step uv run --no-project --python 3.12 --with "mem0ai[nlp]" --with fastembed --with "en_core_web_sm @ $SM" \
    --with-editable ../../../hypnos python run_s1_others.py >> $L 2>&1 || { echo "$(date +%T) STEP $step FAILED" >> $L; exit 1; }
done
echo "$(date +%T) ALL DONE" >> $L
