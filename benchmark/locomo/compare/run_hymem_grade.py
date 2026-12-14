"""Hy-Memory 2.0 answers (Claude Haiku 5.5, same prompt and cache tag as every other system) and one grading pass with
Hypnos v0.9.13 (Jev / no Jev), Mem0, GBrain, keyword and the whole-conversation ceiling.   STEP=answer | STEP=grade"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
import run_locomo as R, hypnos.llm as HL
from hypnos.config import Config
OUT = HERE / 'results'
for t in ('haiku-answer', 'haiku55-hymem'):
    R.PAUSE[t] = 0
QS = json.load(open(OUT / 'results_v08.json', encoding='utf-8'))
data = json.load(open(R.HERE / 'locomo10.json', encoding='utf-8'))
ctx = json.load(open(OUT / 'hymem_contexts.json', encoding='utf-8'))
if os.environ.get('STEP') == 'answer':
    w = R.Cached(HL.ClaudeWriter(Config(writer='claude'), model='claude-haiku-5-5'), 'haiku-answer')
    def one(x):
        c = ctx[x['question']]
        return {'question': x['question'], 'answer': R.answer(w, data[x['conv']], x['question'], c['context']), 'ctx_tokens': c['ctx_tokens']}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    json.dump(res, open(OUT / 'hymem_answers.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log('ANSWERS DONE')
else:
    L = lambda p: {x['question']: x for x in json.load(open(OUT / p, encoding='utf-8'))}
    hy, full, jev, nojev, oth = L('hymem_answers.json'), L('ceiling_full.json'), L('fix_v0913_jev.json'), L('fix_v0913_llm.json'), L('s1v0912_others.json')
    S = ['Whole conversation', 'Hy-Memory 2.0', 'Hypnos v0.9.13 (Jev)', 'Hypnos v0.9.13 (no Jev)', 'Mem0', 'GBrain', 'keyword']
    j = R.Cached(R.HaikuJudge(), 'haiku55-hymem')
    def one(x):
        k = x['question']; q = next(q for q in data[x['conv']]['qa'] if q['question'] == k)
        ans = {'Whole conversation': full[k]['answer'], 'Hy-Memory 2.0': hy[k]['answer'], 'Hypnos v0.9.13 (Jev)': jev[k]['answer'],
               'Hypnos v0.9.13 (no Jev)': nojev[k]['answer'], **oth[k]['answers']}
        tok = {'Whole conversation': full[k]['ctx_tokens'], 'Hy-Memory 2.0': hy[k]['ctx_tokens'], 'Hypnos v0.9.13 (Jev)': jev[k]['ctx_tokens'],
               'Hypnos v0.9.13 (no Jev)': nojev[k]['ctx_tokens'], **oth[k]['ctx_tokens']}
        return {'category': x['category'], 'question': k, 'gold': q['answer'], 'answers': ans, 'correct': R.judge(j, q, ans), 'ctx_tokens': tok}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    rep = {'n': len(res), 'judge': 'claude-haiku-5-5, all 7 answers graded together, anonymised', 'accuracy': {}, 'by_category': {}, 'ctx_tokens': {}, 'not_mentioned': {}}
    for s in S:
        rep['accuracy'][s] = round(100 * sum(r['correct'][s] for r in res) / len(res), 1)
        rep['ctx_tokens'][s] = round(sum(r['ctx_tokens'][s] for r in res) / len(res))
        rep['not_mentioned'][s] = sum(1 for r in res if str(r['answers'][s]).strip().lower().startswith('not mentioned'))
        rep['by_category'][s] = {c: round(100 * sum(r['correct'][s] for r in res if r['category'] == c) / 50, 1) for c in R.CATS.values()}
    json.dump(rep, open(OUT / 'report_hymem.json', 'w', encoding='utf-8'), indent=1)
    json.dump(res, open(OUT / 'results_hymem.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log('REPORT ' + json.dumps(rep['accuracy']))
