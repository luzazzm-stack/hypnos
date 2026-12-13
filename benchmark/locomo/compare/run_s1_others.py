"""LoCoMo, 13 Dec 2026: Mem0, GBrain and keyword search on the SAME setup as the v0.9.12 Jev vs Haiku run (run_s1_v0912.py).

Same 200 questions, same answering model and prompt (Claude Haiku 5.5, cache tag 'haiku-answer'), and Mem0's own memory
extraction also runs on Claude Haiku 5.5 (Hypnos' writer in that run). GBrain needs no model to build (hybrid keyword +
vector search, bge-small via embed_server.py). Keyword search = top 10 raw turns. Claude Haiku 5.5 then grades all five
answers to each question together, anonymised: v0.9.12 Jev, v0.9.12 Haiku (saved from run_s1_v0912.py), Mem0, GBrain, keyword.
  STEP=run | STEP=grade      (ONLY_CONVS=1 MAX_Q=3: smoke)
"""
from __future__ import annotations
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
os.environ.setdefault('MEM0_TELEMETRY', 'False')
import run_locomo as R                                          # noqa: E402
import compare_systems as C                                     # noqa: E402
import hypnos.llm as HL                                         # noqa: E402
from hypnos import Memory                                       # noqa: E402
from hypnos.config import Config                                # noqa: E402

C.WORK = Path(os.environ.get('COMPARE_HOME', str(Path.home() / 'locomo-compare-v0912')))
C.PAGES = HERE / 'gbrain_pages'
STEP = os.environ.get('STEP', 'run')
ONLY = [int(c) for c in os.environ.get('ONLY_CONVS', '').split(',') if c.strip()]
MAX_Q = int(os.environ.get('MAX_Q', '0'))
TAG = '_smoke' if (ONLY or MAX_Q) else ''
OUT = HERE / 'results'
MODEL = 'claude-haiku-5-5'
for t in ('haiku-mem0', 'haiku-answer', 'haiku55-others'):
    R.PAUSE[t] = int(os.environ.get('PAUSE_HAIKU', '0'))
OTHERS = ['Mem0', 'GBrain', 'keyword']
SYSTEMS = ['v0.9.12 Jev', 'v0.9.12 Haiku'] + OTHERS


def questions():
    qs = json.loads((OUT / 'results_v08.json').read_text(encoding='utf-8'))
    if ONLY:
        qs = [x for x in qs if x['conv'] in ONLY]
    return qs[:MAX_Q] if MAX_Q else qs


def run():
    data = json.loads((R.HERE / 'locomo10.json').read_text(encoding='utf-8'))
    qs = questions()
    convs = sorted({x['conv'] for x in qs})
    cfg = Config(home=R.HERE / '.agentmem-s1-jev-v0912', writer='claude', writer_model=MODEL, jev=False, vectors=False)
    mem0_writer = R.Cached(HL.ClaudeWriter(cfg, model=MODEL), 'haiku-mem0')
    answerer = R.Cached(HL.ClaudeWriter(cfg, model=MODEL), 'haiku-answer')       # same tag/prompt as the Jev vs Haiku run
    raw = {i: Memory(f'locomo-{i}', 'chat', cfg=cfg) for i in convs}             # the same raw turns, for keyword search
    for i in convs:
        C.build_gbrain(i)
    with ThreadPoolExecutor(R.WORKERS) as ex:                                     # 3 conversations at a time
        mem0 = dict(zip(convs, ex.map(lambda i: C.build_mem0(i, data[i], mem0_writer), convs)))

    def one(x):
        i = x['conv']
        ctx = {'Mem0': C.mem0_context(mem0[i], i, x['question']), 'GBrain': C.gbrain_context(i, x['question']),
               'keyword': R.keyword_context(raw[i], x['question'])}
        ans = {k: R.answer(answerer, data[i], x['question'], c) for k, c in ctx.items()}
        R.log(f'[others] [{x["category"]:<11}] ' + ' '.join(f'{k}={len(c) // 4}' for k, c in ctx.items()))
        return {'question': x['question'], 'answers': ans, 'ctx_tokens': {k: len(c) // 4 for k, c in ctx.items()}}

    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, qs))
    (OUT / f's1v0912_others{TAG}.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    R.log(f'OTHERS DONE: {len(res)} questions')


def grade():
    data = json.loads((R.HERE / 'locomo10.json').read_text(encoding='utf-8'))
    qs = questions()
    oth = {x['question']: x for x in json.loads((OUT / f's1v0912_others{TAG}.json').read_text(encoding='utf-8'))}
    arms = {a: {x['question']: x for x in json.loads((OUT / f's1v0912_{a}.json').read_text(encoding='utf-8'))['results']}
            for a in ('jev', 'llm')}
    judge_w = R.Cached(R.HaikuJudge(), 'haiku55-others')

    def one(x):
        q = next(q for q in data[x['conv']]['qa'] if q['question'] == x['question'])
        ans = {'v0.9.12 Jev': arms['jev'][x['question']]['answer'], 'v0.9.12 Haiku': arms['llm'][x['question']]['answer']}
        ans.update(oth[x['question']]['answers'])
        tok = {'v0.9.12 Jev': arms['jev'][x['question']]['ctx_tokens'], 'v0.9.12 Haiku': arms['llm'][x['question']]['ctx_tokens']}
        tok.update(oth[x['question']]['ctx_tokens'])
        g = R.judge(judge_w, q, ans)
        R.log(f'[{x["category"]:<11}] ' + '  '.join(f'{s}={"Y" if g[s] else "n"}' for s in SYSTEMS))
        return {'conv': x['conv'], 'category': x['category'], 'question': x['question'], 'gold': q['answer'],
                'answers': ans, 'correct': g, 'ctx_tokens': tok}

    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, qs))
    rep = {'n': len(res), 'answerer': MODEL + ' (same prompt for all five)', 'judge': MODEL + ' (all five graded together, anonymised)',
           'memory_models': {'v0.9.12 Jev': 'Hypnos, writer Haiku 5.5, System One Jev',
                             'v0.9.12 Haiku': 'Hypnos, writer Haiku 5.5, System One Haiku 5.5',
                             'Mem0': 'mem0ai OSS, its extraction on Haiku 5.5, fastembed bge-small, local Qdrant',
                             'GBrain': 'gbrain, PGLite hybrid search, bge-small, no LLM',
                             'keyword': 'top 10 raw turns'},
           'accuracy': {}, 'by_category': {}, 'ctx_tokens': {}, 'not_mentioned': {}}
    for s in SYSTEMS:
        rep['accuracy'][s] = round(100 * sum(r['correct'][s] for r in res) / len(res), 1)
        rep['ctx_tokens'][s] = round(sum(r['ctx_tokens'][s] for r in res) / len(res))
        rep['not_mentioned'][s] = sum(1 for r in res if str(r['answers'][s]).strip().lower().startswith('not mentioned'))
        rep['by_category'][s] = {c: round(100 * sum(r['correct'][s] for r in res if r['category'] == c) /
                                          max(1, sum(1 for r in res if r['category'] == c)), 1) for c in R.CATS.values()}
    (OUT / f'report_s1v0912_all{TAG}.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    (OUT / f'results_s1v0912_all{TAG}.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    R.log('REPORT ' + json.dumps({k: rep[k] for k in ('n', 'accuracy', 'not_mentioned', 'ctx_tokens')}))


if __name__ == '__main__':
    grade() if STEP == 'grade' else run()
