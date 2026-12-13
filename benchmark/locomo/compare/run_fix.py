"""Hypnos fix trials on the 13 Dec Haiku setup (no rebuild): the memories built by run_s1_v0912.py are recalled again with
config overrides (FIX_CFG, JSON), answered by Claude Haiku 5.5 with the same prompt, and graded together with the saved
answers of Hypnos before the fix, Mem0, GBrain and keyword search (all on the same setup), anonymised.
  FIX=<name> FIX_CFG='{"resolve_dates": true}' STEP=jev|llm|grade
"""
from __future__ import annotations
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_locomo as R                                          # noqa: E402
import hypnos.llm as HL                                         # noqa: E402
from hypnos import Memory                                       # noqa: E402
from hypnos.config import Config                                # noqa: E402

FIX = os.environ['FIX']
OVR = json.loads(os.environ.get('FIX_CFG', '{}'))
STEP = os.environ.get('STEP', 'jev')
OUT = HERE / 'results'
MODEL = 'claude-haiku-5-5'
for t in ('haiku-answer', 'haiku-s1', f'haiku55-fix-{FIX}'):
    R.PAUSE[t] = 0
QS = json.loads((OUT / 'results_v08.json').read_text(encoding='utf-8'))


def run_arm(arm):
    data = json.loads((R.HERE / 'locomo10.json').read_text(encoding='utf-8'))
    if arm == 'llm':
        HL.make_writer = lambda c: R.Cached(HL.ClaudeWriter(c, model=MODEL), 'haiku-s1')
    cfg = Config(home=R.HERE / f'.agentmem-s1-{arm}-v0912', writer='claude', writer_model=MODEL, jev=True, vectors=True,
                 systemone=arm, speaker_check=True, rules_need_ok=True, **OVR)
    answerer = R.Cached(HL.ClaudeWriter(cfg, model=MODEL), 'haiku-answer')
    mems = {i: Memory(f'locomo-{i}', 'chat', cfg=cfg) for i in sorted({x['conv'] for x in QS})}

    def one(x):
        r = mems[x['conv']].recall(x['question'], budget=4000)
        return {'question': x['question'], 'answer': R.answer(answerer, data[x['conv']], x['question'], r.context),
                'ctx_tokens': r.tokens, 'context': r.context}

    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    (OUT / f'fix_{FIX}_{arm}.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    R.log(f'FIX {FIX} ARM DONE {arm}')


def grade():
    data = json.loads((R.HERE / 'locomo10.json').read_text(encoding='utf-8'))
    load = lambda p: {x['question']: x for x in json.loads((OUT / p).read_text(encoding='utf-8'))}
    before = {a: {x['question']: x for x in json.loads((OUT / f's1v0912_{a}.json').read_text(encoding='utf-8'))['results']}
              for a in ('jev', 'llm')}
    after = {a: load(f'fix_{FIX}_{a}.json') for a in ('jev', 'llm')}
    oth = load('s1v0912_others.json')
    systems = ['Hypnos Jev before', 'Hypnos Jev fix', 'Hypnos Haiku before', 'Hypnos Haiku fix', 'Mem0', 'GBrain', 'keyword']
    judge_w = R.Cached(R.HaikuJudge(), f'haiku55-fix-{FIX}')

    def one(x):
        q = next(q for q in data[x['conv']]['qa'] if q['question'] == x['question'])
        k = x['question']
        ans = {'Hypnos Jev before': before['jev'][k]['answer'], 'Hypnos Jev fix': after['jev'][k]['answer'],
               'Hypnos Haiku before': before['llm'][k]['answer'], 'Hypnos Haiku fix': after['llm'][k]['answer'],
               **oth[k]['answers']}
        tok = {'Hypnos Jev before': before['jev'][k]['ctx_tokens'], 'Hypnos Jev fix': after['jev'][k]['ctx_tokens'],
               'Hypnos Haiku before': before['llm'][k]['ctx_tokens'], 'Hypnos Haiku fix': after['llm'][k]['ctx_tokens'],
               **oth[k]['ctx_tokens']}
        return {'conv': x['conv'], 'category': x['category'], 'question': k, 'gold': q['answer'], 'answers': ans,
                'correct': R.judge(judge_w, q, ans), 'ctx_tokens': tok}

    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    rep = {'fix': FIX, 'cfg': OVR, 'n': len(res), 'accuracy': {}, 'by_category': {}, 'not_mentioned': {}, 'ctx_tokens': {}}
    for s in systems:
        rep['accuracy'][s] = round(100 * sum(r['correct'][s] for r in res) / len(res), 1)
        rep['ctx_tokens'][s] = round(sum(r['ctx_tokens'][s] for r in res) / len(res))
        rep['not_mentioned'][s] = sum(1 for r in res if str(r['answers'][s]).strip().lower().startswith('not mentioned'))
        rep['by_category'][s] = {c: round(100 * sum(r['correct'][s] for r in res if r['category'] == c) /
                                          max(1, sum(1 for r in res if r['category'] == c)), 1) for c in R.CATS.values()}
    (OUT / f'report_fix_{FIX}.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    (OUT / f'results_fix_{FIX}.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    R.log('REPORT ' + json.dumps({k: rep[k] for k in ('fix', 'accuracy', 'by_category', 'not_mentioned', 'ctx_tokens')}))


if __name__ == '__main__':
    grade() if STEP == 'grade' else run_arm(STEP)
