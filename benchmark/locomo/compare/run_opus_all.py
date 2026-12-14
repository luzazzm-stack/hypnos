"""LoCoMo, 14 Dec 2026: the same 7 systems as report_hymem.json, now answered by Claude Opus 5.5 (effort medium), the way the
user's real setup works (Opus is the main model, Haiku only stands in for Jev inside Hypnos).

Every system keeps the memory it already built on the Haiku setup; only the answering model changes:
  Hypnos v0.9.13 Jev / no Jev  -> saved contexts in fix_v0913_jev.json / fix_v0913_llm.json
  Hy-Memory 2.0                -> hymem_contexts.json
  Mem0, GBrain, keyword        -> searched again here from the same built stores (STEP=ctx, no model calls)
  Whole conversation           -> the full transcript
Claude Opus 5.5 (effort medium) grades all 7 answers to each question together, anonymised (user's pick, 14 Dec).
  STEP=ctx | STEP=answer | STEP=grade
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent))
os.environ.setdefault('MEM0_TELEMETRY', 'False')
import run_locomo as R
OUT = HERE / 'results'
STEP = os.environ.get('STEP', 'ctx')
QS = json.load(open(OUT / 'results_v08.json', encoding='utf-8'))[:int(os.environ.get('MAX_Q', '0')) or None]
data = json.load(open(R.HERE / 'locomo10.json', encoding='utf-8'))
S = ['Whole conversation', 'Hy-Memory 2.0', 'Hypnos v0.9.13 (Jev)', 'Hypnos v0.9.13 (no Jev)', 'Mem0', 'GBrain', 'keyword']
for t in ('opus-all', 'opus55-judge-opusall'):
    R.PAUSE[t] = int(os.environ.get('OPUS_PAUSE', '0'))   # seconds of gap after each real Opus call (14 Dec: spread usage over the 5-hour window)
CTX_F = OUT / 'opusall_ctx_others.json'
ALL_QS = QS
PART = os.environ.get('PART', '')                     # a = questions 1-100 (account 1), b = 101-200 (account 2); '' = all
if PART:
    QS = QS[:100] if PART == 'a' else QS[100:]
ANS_F = OUT / f'opusall_answers{"_" + PART if PART else ""}.json'
GRD_F = OUT / f'opusall_graded{"_" + PART if PART else ""}.json'

if STEP == 'ctx':
    import compare_systems as C, hypnos.llm as HL
    from hypnos import Memory
    from hypnos.config import Config
    C.WORK = Path(os.environ.get('COMPARE_HOME', str(Path.home() / 'locomo-compare-v0912')))
    C.PAGES = HERE / 'gbrain_pages'
    convs = sorted({x['conv'] for x in QS})
    cfg = Config(home=R.HERE / '.agentmem-s1-jev-v0912', writer='claude', writer_model='claude-haiku-5-5', jev=False, vectors=False)
    raw = {i: Memory(f'locomo-{i}', 'chat', cfg=cfg) for i in convs}
    mem0 = {}
    for i in convs:
        C.build_gbrain(i)                                         # already built: only checks .ready
        mem0[i], home = C.mem0_memory(i, HL.ClaudeWriter(cfg, model='claude-haiku-5-5'))
        assert (home / 'done.json').exists(), f'mem0 conv {i} not built'
    def one(x):
        i = x['conv']
        return x['question'], {'Mem0': C.mem0_context(mem0[i], i, x['question']), 'GBrain': C.gbrain_context(i, x['question']),
                               'keyword': R.keyword_context(raw[i], x['question'])}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = dict(ex.map(one, QS))
    json.dump(res, open(CTX_F, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log(f'CTX DONE {len(res)}')

elif STEP == 'answer':
    import run_opus_v0912 as O                                     # Opus 5.5, effort medium, same prompt as 29 Sep / 13 Dec
    O.USAGE = OUT / 'opusall_usage.jsonl'; OpusWriter = O.OpusWriter
    L = lambda p: {x['question']: x for x in json.load(open(OUT / p, encoding='utf-8'))}
    jev, nojev, oth = L('fix_v0913_jev.json'), L('fix_v0913_llm.json'), json.load(open(CTX_F, encoding='utf-8'))
    hy = json.load(open(OUT / 'hymem_contexts.json', encoding='utf-8'))
    w = R.Cached(OpusWriter(), 'opus-all')
    def one(x):
        k = x['question']; conv = data[x['conv']]
        ctx = {'Whole conversation': R.full_text(conv), 'Hy-Memory 2.0': hy[k]['context'],
               'Hypnos v0.9.13 (Jev)': jev[k]['context'], 'Hypnos v0.9.13 (no Jev)': nojev[k]['context'], **oth[k]}
        tok = {'Hy-Memory 2.0': hy[k]['ctx_tokens'], 'Hypnos v0.9.13 (Jev)': jev[k]['ctx_tokens'],
               'Hypnos v0.9.13 (no Jev)': nojev[k]['ctx_tokens']}
        ans = {s: R.answer(w, conv, k, ctx[s]) for s in S}
        R.log(f'[opus-all] [{x["category"]:<11}] done')
        return {'question': k, 'answers': ans, 'ctx_tokens': {s: tok.get(s, len(ctx[s]) // 4) for s in S}}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    json.dump(res, open(ANS_F, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log('ANSWERS DONE')

elif STEP == 'grade':
    ans = {x['question']: x for x in json.load(open(ANS_F, encoding='utf-8'))}
    j = R.Cached(R.HaikuJudge(), 'opus55-judge-opusall')
    def one(x):
        k = x['question']; q = next(q for q in data[x['conv']]['qa'] if q['question'] == k)
        a = ans[k]['answers']
        return {'category': x['category'], 'question': k, 'gold': q['answer'], 'answers': a, 'correct': R.judge(j, q, a),
                'ctx_tokens': ans[k]['ctx_tokens']}
    with ThreadPoolExecutor(R.WORKERS) as ex:
        res = list(ex.map(one, QS))
    json.dump(res, open(GRD_F, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log(f'GRADED {len(res)} part={PART or "all"}')

if STEP == 'report':
    res = [r for x in ('a', 'b') for r in json.load(open(OUT / f'opusall_graded_{x}.json', encoding='utf-8'))]
    assert len(res) == len(ALL_QS), len(res)
    rep = {'n': len(res), 'answerer': 'claude-opus-5-5 (effort medium), same prompt for all 7',
           'judge': 'claude-opus-5-5 (effort medium), all 7 answers graded together, anonymised', 'accuracy': {}, 'by_category': {},
           'ctx_tokens': {}, 'not_mentioned': {}}
    for s in S:
        rep['accuracy'][s] = round(100 * sum(r['correct'][s] for r in res) / len(res), 1)
        rep['ctx_tokens'][s] = round(sum(r['ctx_tokens'][s] for r in res) / len(res))
        rep['not_mentioned'][s] = sum(1 for r in res if str(r['answers'][s]).strip().lower().startswith('not mentioned'))
        rep['by_category'][s] = {c: round(100 * sum(r['correct'][s] for r in res if r['category'] == c) / 50, 1) for c in R.CATS.values()}
    json.dump(rep, open(OUT / 'report_opusall.json', 'w', encoding='utf-8'), indent=1)
    json.dump(res, open(OUT / 'results_opusall.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    R.log('REPORT ' + json.dumps(rep['accuracy']))
