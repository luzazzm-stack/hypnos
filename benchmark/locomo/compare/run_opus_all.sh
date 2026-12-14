#!/bin/bash
# 7 systems (report_hymem.json set) answered by Opus 5.5 medium, graded by Haiku 5.5. Detached from Claude Code.
export PYTHONIOENCODING=utf-8 MEM0_TELEMETRY=False WORKERS=${WORKERS:-3} PARALLEL_CALLS=${PARALLEL_CALLS:-3} PAUSE_HAIKU=0 JUDGE_MODEL=claude-opus-5-5 JUDGE_EFFORT=medium
SM=https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
cd "$(dirname "$0")"; L=${LOG:-opusall.log}
[ -n "$START_AT" ] && { echo "$(date +%T) waiting until $START_AT" >> $L; while [ "$(date +%H%M)" -lt "$START_AT" ]; do sleep 60; done; }
curl -s -m 3 http://127.0.0.1:8080/health >/dev/null || { echo "$(date +%T) embed server down" >> $L; exit 1; }
for step in ${STEPS:-ctx answer grade}; do
  echo "$(date +%T) STEP $step start" >> $L
  STEP=$step uv run --no-project --python 3.12 --with "mem0ai[nlp]" --with fastembed --with "en_core_web_sm @ $SM" \
    --with-editable ../../../hypnos python run_opus_all.py >> $L 2>&1 || { echo "$(date +%T) STEP $step FAILED" >> $L; exit 1; }
done
echo "$(date +%T) ALL DONE" >> $L
