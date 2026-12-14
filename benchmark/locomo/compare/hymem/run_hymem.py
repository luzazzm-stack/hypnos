"""Hy-Memory 2.0 (mode pro) on the 13 Dec LoCoMo setup: memory written by Claude Haiku 5.5 (claude_shim.py), embeddings
bge-small (embed_server.py), same 10 conversations and 200 questions. Writes, per question, the top-20 memory context
to hymem_contexts.json; answering and grading happen with the other systems.   CONVS=1 MAX_Q=3 for a smoke test."""
import json, os, re, time
from datetime import datetime
from pathlib import Path
HERE = Path(__file__).resolve().parent
os.environ.update({'MEMORY_LLM_BASE_URL': 'http://127.0.0.1:8765/v1', 'MEMORY_LLM_API_KEY': 'local', 'MEMORY_LLM_MODEL': 'claude-haiku-5-5',
                   'MEMORY_LLM_TIMEOUT': '900', 'MEMORY_EMBEDDER_BASE_URL': 'http://127.0.0.1:8080/v1', 'MEMORY_EMBEDDER_API_KEY': 'local',
                   'MEMORY_EMBEDDER_MODEL': 'bge-small', 'MEMORY_EMBEDDING_DIMS': '384', 'MEMORY_LANGUAGE': 'en',
                   'MEMORY_DATA_DIR': str(HERE / 'hydata'), 'ANONYMIZED_TELEMETRY': 'False'})
from hy_memory import HyMemoryClient
data = json.load(open(HERE / 'locomo10.json', encoding='utf-8'))
QS = json.load(open(HERE / 'questions.json', encoding='utf-8'))
CONVS = [int(c) for c in os.environ.get('CONVS', '').split(',') if c.strip()]
MAX_Q = int(os.environ.get('MAX_Q', '0'))
if CONVS: QS = [q for q in QS if q['conv'] in CONVS]
if MAX_Q: QS = QS[:MAX_Q]
BUDGET = 16000                               # ~4,000 tokens, the same cap Mem0 and GBrain got
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def sessions(conv):
    out = []
    for k, v in conv.items():
        m = re.fullmatch(r'session_(\d+)', k)
        if m and isinstance(v, list):
            out.append((int(m.group(1)), conv.get(f'{k}_date_time', ''), v))
    return sorted(out)
def when(dt):
    try: return datetime.strptime(dt.strip(), '%I:%M %p on %d %B, %Y')
    except ValueError: return None
def turn(t):
    s = f"{t['speaker']}: {t['text']}"
    if t.get('blip_caption'): s += f" [shares a photo: {t['blip_caption']}]"
    return s
client = HyMemoryClient(mode='pro')
for i in sorted({q['conv'] for q in QS}):
    done_f = HERE / f'done_conv{i}.json'
    done = set(json.load(open(done_f))) if done_f.exists() else set()
    for n, dt, turns in sessions(data[i]['conversation']):
        if n in done: continue
        t0 = time.time()
        client.add([{'role': 'user', 'content': turn(t)} for t in turns], user_id=f'conv{i}', session_id=f'session_{n}', memory_at=when(dt))
        done.add(n); json.dump(sorted(done), open(done_f, 'w'))
        log(f'conv {i} session {n} added ({len(turns)} turns, {time.time() - t0:.0f}s)')
    log(f'conv {i}: memory ready')
out = {}
for q in QS:
    r = client.search(q['question'], user_ids=[f"conv{q['conv']}"], limit=20)
    mems = (r.get('memories') or {})
    lines, used = [], 0
    for m in (mems.get('normal') or []) + (mems.get('profile') or []) + (mems.get('proactive') or []):
        c = m.get('content') if isinstance(m, dict) else str(m)
        d = (m.get('memory_at') or m.get('created_at') or m.get('event_time') or '') if isinstance(m, dict) else ''
        line = f'- {c}'                     # the content already ends with its own 'When:' line
        if used + len(line) > BUDGET: break
        lines.append(line); used += len(line)
    out[q['question']] = {'context': '\n'.join(lines), 'ctx_tokens': used // 4, 'n': len(lines)}
    if len(out) == 1: log('first result keys:', json.dumps(mems, default=str)[:600])
json.dump(out, open(HERE / ('hymem_contexts_smoke.json' if (CONVS or MAX_Q) else 'hymem_contexts.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
log(f'CONTEXTS DONE {len(out)}')
