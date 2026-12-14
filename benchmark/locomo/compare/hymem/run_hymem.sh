#!/bin/bash
# Hy-Memory 2.0 (mode pro) on the LoCoMo Haiku setup: Claude Haiku 5.5 through claude -p via claude_shim.py.
# (claude_shim.py on :8765), bge-small embeddings (embed_server.py on :8080). Detached from Claude Code.
export PYTHONIOENCODING=utf-8 SHIM_PARALLEL=3
cd "$(dirname "$0")"
curl -s -m 3 http://127.0.0.1:8080/health >/dev/null || { (cd .. && uv run --no-project --python 3.12 --with fastembed python embed_server.py >> embed_server.log 2>&1 &); sleep 40; }
curl -s -m 3 http://127.0.0.1:8765/v1/models >/dev/null || { uv run --no-project --python 3.12 python claude_shim.py >> shim_out.log 2>&1 & sleep 8; }
uv run --no-project --python 3.12 --with hy-memory python run_hymem.py >> full.log 2>&1 && echo "$(date +%T) ALL DONE" >> full.log || echo "$(date +%T) FAILED" >> full.log
