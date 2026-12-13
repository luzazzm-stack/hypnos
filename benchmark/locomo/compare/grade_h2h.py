"""Same-pass grading: Hypnos Jev before / +dates / +dates+neighbours, Mem0, GBrain (13 Dec Haiku setup)."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
import run_locomo as R
OUT = HERE / 'results'; R.PAUSE['haiku55-h2h2'] = 0
L = lambda p: {x['question']: x for x in json.load(open(OUT / p, encoding='utf-8'))}
before = {x['question']: x for x in json.load(open(OUT / 's1v0912_jev.json', encoding='utf-8'))['results']}
f1, f13, f134, oth = L('fix_dates_jev.json'), L('fix_dates_nb_jev.json'), L('fix_dates_nb_raw_jev.json'), L('s1v0912_others.json')
data = json.load(open(R.HERE / 'locomo10.json', encoding='utf-8'))
QS = json.load(open(OUT / 'results_v08.json', encoding='utf-8'))
S = ['before', 'fix1 dates', 'fix1+3 dates+neighbours', 'fix1+3+4 +raw', 'Mem0', 'GBrain']
j = R.Cached(R.HaikuJudge(), 'haiku55-h2h2')
def one(x):
    k = x['question']; q = next(q for q in data[x['conv']]['qa'] if q['question'] == k)
    ans = {'before': before[k]['answer'], 'fix1 dates': f1[k]['answer'], 'fix1+3 dates+neighbours': f13[k]['answer'], 'fix1+3+4 +raw': f134[k]['answer'],
           'Mem0': oth[k]['answers']['Mem0'], 'GBrain': oth[k]['answers']['GBrain']}
    return x['category'], R.judge(j, q, ans)
with ThreadPoolExecutor(3) as ex:
    res = list(ex.map(one, QS))
for s in S:
    cats = {c: sum(g[s] for cc, g in res if cc == c) * 2 for c in R.CATS.values()}
    print(f"{s:<26} {sum(g[s] for _, g in res) / 2:5}%  " + ' '.join(f'{c[:6]}={v}' for c, v in cats.items()))
