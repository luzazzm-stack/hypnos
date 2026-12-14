"""LoCoMo ceiling, 13 Dec 2026: Claude Haiku 5.5 answers from the WHOLE conversation (no memory system), same prompt, and
is graded together with Hypnos v0.9.13 (Jev and no Jev), Mem0, GBrain and keyword search on the same Haiku setup.
  STEP=answer | STEP=grade"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
import run_locomo as R, hypnos.llm as HL
from hypnos.config import Config
OUT = HERE / 'results'
for t in ('haiku-full', 'haiku55-ceiling'):
    R.PAUSE[t] = 0
QS = json.load(open(OUT / 'results_v08.json', encoding='utf-8'))
data = json.load(open(R.HERE / 'locomo10.json', encoding='utf-8'))
if os.environ.get('STEP', 'answer') == 'answer':
    w = R.Cached(HL.ClaudeWriter(Config(writer='claude'), model='claude-haiku-5-5'), 'haiku-full')
    def one(x):
        ctx = R.full_text(data[x['conv']])
        return {'question': x['question'], 'answer': R.answer(w, data[x['conv']], x['question'], ctx), 'ctx_tokens': len(ctx) // 4}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    json.dump(res, open(OUT / 'ceiling_full.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log('ANSWERS DONE')
else:
    L = lambda p: {x['question']: x for x in json.load(open(OUT / p, encoding='utf-8'))}
    full, jev, nojev, oth = L('ceiling_full.json'), L('fix_v0913_jev.json'), L('fix_v0913_llm.json'), L('s1v0912_others.json')
    S = ['Whole conversation', 'Hypnos v0.9.13 (Jev)', 'Hypnos v0.9.13 (no Jev)', 'Mem0', 'GBrain', 'keyword']
    j = R.Cached(R.HaikuJudge(), 'haiku55-ceiling')
    def one(x):
        k = x['question']; q = next(q for q in data[x['conv']]['qa'] if q['question'] == k)
        ans = {'Whole conversation': full[k]['answer'], 'Hypnos v0.9.13 (Jev)': jev[k]['answer'],
               'Hypnos v0.9.13 (no Jev)': nojev[k]['answer'], **oth[k]['answers']}
        tok = {'Whole conversation': full[k]['ctx_tokens'], 'Hypnos v0.9.13 (Jev)': jev[k]['ctx_tokens'],
               'Hypnos v0.9.13 (no Jev)': nojev[k]['ctx_tokens'], **oth[k]['ctx_tokens']}
        return {'category': x['category'], 'question': k, 'gold': q['answer'], 'answers': ans, 'correct': R.judge(j, q, ans), 'ctx_tokens': tok}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    rep = {'accuracy': {}, 'by_category': {}, 'ctx_tokens': {}}
    for s in S:
        rep['accuracy'][s] = round(100 * sum(r['correct'][s] for r in res) / len(res), 1)
        rep['ctx_tokens'][s] = round(sum(r['ctx_tokens'][s] for r in res) / len(res))
        rep['by_category'][s] = {c: round(100 * sum(r['correct'][s] for r in res if r['category'] == c) / 50, 1) for c in R.CATS.values()}
    json.dump(rep, open(OUT / 'report_ceiling.json', 'w', encoding='utf-8'), indent=1)
    json.dump(res, open(OUT / 'results_ceiling.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log('REPORT ' + json.dumps(rep))
