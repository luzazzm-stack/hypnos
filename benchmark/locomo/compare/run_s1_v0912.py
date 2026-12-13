"""LoCoMo, Hypnos v0.9.12 (12 Dec 2026): System One = Jev vs System One = Claude Haiku 5.5 (the LLM setup).

Both arms run the same v0.9.12 code with the live settings (speaker_check, rules_need_ok), the same memory writer and the
same answerer (Claude Haiku 5.5 through `claude -p`, the account picked by CLAUDE_CONFIG_DIR). Only System One changes:
  jev  the Jev API (TypeSafe credits)
  llm  Claude Haiku 5.5 makes the same checks (systemone = "llm"), as on installs without Jev
Grading: Claude Haiku 5.5 grades, per question and anonymised, the two new answers together with the saved answers of the
earlier Jev runs on the website (v0.8 and v0.9b: Muse Spark 1.3 writer and answerer, System One Jev).

  STEP=jev   ...  build the Jev arm's memories and answer      (MAX_Q=3: smoke test on the first questions)
  STEP=llm   ...  the same with Haiku as System One
  STEP=grade ...  grade every answer side by side and write the report
  uv run --no-project --python 3.12 --with fastembed --with-editable ../../../hypnos python run_s1_v0912.py
"""
from __future__ import annotations
import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_locomo as R                                          # noqa: E402
import hypnos.llm as HL                                         # noqa: E402
from hypnos.config import Config                                # noqa: E402
from hypnos.jev import DOWN                                     # noqa: E402

STEP = os.environ.get('STEP', 'jev')
assert STEP in ('jev', 'llm', 'grade'), STEP
MAX_Q = int(os.environ.get('MAX_Q', '0'))
TAG = '_smoke' if (MAX_Q or os.environ.get('CONVS')) else ''
OUT = HERE / 'results'
MODEL = 'claude-haiku-5-5'
R.PAUSE.update({'haiku-writer': R.PAUSE['haiku'], 'haiku-s1': R.PAUSE['haiku'], 'haiku-answer': R.PAUSE['haiku'],
                'haiku55-s1grade': R.PAUSE['haiku']})


CONVS = [int(c) for c in os.environ.get('CONVS', '').split(',') if c.strip()]   # smoke: CONVS=1 MAX_Q=3


def questions():
    qs = json.loads((OUT / 'results_v08.json').read_text(encoding='utf-8'))
    if CONVS:
        qs = [x for x in qs if x['conv'] in CONVS]
    return qs[:MAX_Q] if MAX_Q else qs


def run_arm(arm):
    data = json.loads((R.HERE / 'locomo10.json').read_text(encoding='utf-8'))
    qs = questions()
    if arm == 'llm':      # Jev.verify_many / topic choice call make_writer(cfg) when System One is an LLM: Haiku 5.5 here
        HL.make_writer = lambda c: R.Cached(HL.ClaudeWriter(c, model=MODEL), 'haiku-s1')
    cfg = Config(home=R.HERE / f'.agentmem-s1-{arm}-v0912', writer='claude', writer_model=MODEL, jev=True, vectors=True,
                 systemone=arm, speaker_check=True, rules_need_ok=True)
    cfg.spaces_dir.mkdir(parents=True, exist_ok=True)
    writer = R.Cached(HL.ClaudeWriter(cfg, model=MODEL), 'haiku-writer')    # same tag in both arms: same prompt, same text
    answerer = R.Cached(HL.ClaudeWriter(cfg, model=MODEL), 'haiku-answer')
    mems = {}
    for i in sorted({x['conv'] for x in qs}):
        mems[i] = R.build_memory(i, data[i], writer, cfg)
        if arm == 'jev' and DOWN['reason']:
            raise SystemExit('STOP: Jev refused (' + DOWN['reason'] + ') -- the Jev arm is not real past this point')

    def run(x):
        i = x['conv']
        r = mems[i].recall(x['question'], budget=4000)
        a = R.answer(answerer, data[i], x['question'], r.context)
        R.log(f'[{arm}] [{x["category"]:<11}] level={r.level} tokens={r.tokens}')
        return {'conv': i, 'category': x['category'], 'question': x['question'], 'answer': a, 'level': r.level,
                'ctx_tokens': r.tokens}

    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(run, qs))
    if arm == 'jev' and DOWN['reason']:
        raise SystemExit('STOP: Jev refused (' + DOWN['reason'] + ')')
    meta = {'memory': {i: m.status() for i, m in mems.items()}, 'calls': dict(R.STATS)}
    (OUT / f's1v0912_{arm}{TAG}.json').write_text(json.dumps({'results': res, 'meta': meta}, indent=1, ensure_ascii=False,
                                                             default=str), encoding='utf-8')
    R.log(f'ARM DONE {arm}: {len(res)} answers; memory ' + json.dumps({i: m.status()['facts'] for i, m in mems.items()}))


def grade():
    data = json.loads((R.HERE / 'locomo10.json').read_text(encoding='utf-8'))
    qs = questions()
    arms = {a: {x['question']: x for x in json.loads((OUT / f's1v0912_{a}{TAG}.json').read_text(encoding='utf-8'))['results']}
            for a in ('jev', 'llm')}
    v09b = {x['question']: x for x in json.loads((OUT / 'results_v09b.json').read_text(encoding='utf-8'))}
    judge_w = R.Cached(R.HaikuJudge(), 'haiku55-s1grade')
    systems = ['v0.9.12 Jev', 'v0.9.12 Haiku', 'v0.8 Jev (site)', 'v0.9b Jev (site)']
    res = []
    for x in qs:
        q = next(q for q in data[x['conv']]['qa'] if q['question'] == x['question'])
        ans = {'v0.9.12 Jev': arms['jev'][x['question']]['answer'], 'v0.9.12 Haiku': arms['llm'][x['question']]['answer'],
               'v0.8 Jev (site)': x['answers']['agentmem_v08'], 'v0.9b Jev (site)': v09b[x['question']]['answers']['v0.9']}
        g = R.judge(judge_w, q, ans)
        R.log(f'[{x["category"]:<11}] ' + '  '.join(f'{s}={"Y" if g[s] else "n"}' for s in systems))
        res.append({'conv': x['conv'], 'category': x['category'], 'question': x['question'], 'gold': q['answer'],
                    'answers': ans, 'correct': g,
                    'ctx_tokens': {'v0.9.12 Jev': arms['jev'][x['question']]['ctx_tokens'],
                                   'v0.9.12 Haiku': arms['llm'][x['question']]['ctx_tokens'],
                                   'v0.8 Jev (site)': x['ctx_tokens']['agentmem_v08'],
                                   'v0.9b Jev (site)': v09b[x['question']]['ctx_tokens']['v0.9']}})
    meta = {a: json.loads((OUT / f's1v0912_{a}{TAG}.json').read_text(encoding='utf-8'))['meta'] for a in ('jev', 'llm')}
    rep = {'n': len(res), 'judge': MODEL + ' (all four answers graded together, anonymised)',
           'setups': {'v0.9.12 Jev': 'writer + answers Claude Haiku 5.5, System One Jev',
                      'v0.9.12 Haiku': 'writer + answers Claude Haiku 5.5, System One Claude Haiku 5.5',
                      'v0.8 Jev (site)': 'saved answers: writer + answers Muse Spark 1.3, System One Jev (Sep 2026)',
                      'v0.9b Jev (site)': 'saved answers: writer + answers Muse Spark 1.3, System One Jev (Oct 2026)'},
           'accuracy': {}, 'by_category': {}, 'ctx_tokens': {}, 'not_mentioned': {},
           'facts': {a: {i: s['facts'] for i, s in meta[a]['memory'].items()} for a in meta},
           'calls': {a: meta[a]['calls'] for a in meta}}
    for s in systems:
        rep['accuracy'][s] = round(100 * sum(r['correct'][s] for r in res) / len(res), 1)
        rep['ctx_tokens'][s] = round(sum(r['ctx_tokens'][s] for r in res) / len(res))
        rep['not_mentioned'][s] = sum(1 for r in res if str(r['answers'][s]).strip().lower().startswith('not mentioned'))
        rep['by_category'][s] = {c: round(100 * sum(r['correct'][s] for r in res if r['category'] == c) /
                                          max(1, sum(1 for r in res if r['category'] == c)), 1) for c in R.CATS.values()}
    (OUT / f'report_s1v0912{TAG}.json').write_text(json.dumps(rep, indent=1, default=str), encoding='utf-8')
    (OUT / f'results_s1v0912{TAG}.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
    R.log('REPORT ' + json.dumps({k: rep[k] for k in ('n', 'accuracy', 'by_category', 'not_mentioned', 'ctx_tokens')}))


if __name__ == '__main__':
    grade() if STEP == 'grade' else run_arm(STEP)
