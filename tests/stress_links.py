"""개발용 무작위 시험. 사용법: python tests/<이 파일> plugin tests"""
import sys, random, tempfile, os
from pathlib import Path
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import shapes as S
from stg.service import call
d = Path(tempfile.mkdtemp()); G = ['민준', '서연', '하', '하양', '지우', '도윤', '하준', '준']
tot = sus = bad = badg = 0
f = {'학번': lambda k: '%d%02d%02d' % (k['g'], k['c'], k['n']), '학년': lambda k: k['g'], '반': lambda k: k['c'], '번호': lambda k: k['n'], '성명': lambda k: k['name'], '성명 ': lambda k: '%d%02d%02d %s' % (k['g'], k['c'], k['n'], k['name'])}
F = {'학번': 'gcn', '학년': 'g', '반': 'c', '번호': 'n', '성명': ('name',), '성명 ': ('g', 'c', 'n', 'name')}
def facts(k, hs, row): return {x: k[x] for h, v in zip(hs, row) if v is not None for x in F[h]}
def okpair(a, b): return all(a[x] == b[x] for x in a if x in b)
sets = [['학번', '성명'], ['반', '번호', '성명'], ['학년', '반', '번호', '성명'], ['성명 '], ['번호', '성명'], ['반', '성명'], ['성명'], ['학년', '성명'], ['학번'], ['반', '번호']]
for seed in range(2500):
    R = random.Random(seed); gs = R.choice([(2,), (1, 2)]); kids = [dict(g=g, c=c, n=i + 1, name=R.choice('김이박') + R.choice(G) + R.choice(['', '', '', '', 'A', 'B', '*'])) for g in gs for c in (3, 4) for i in range(7)]; mine = [k for k in kids if R.random() < .6] or kids[:3]
    hb, hs = R.choice(sets), R.choice(sets); logs = [R.choice(kids) for _ in range(14)]; blank = R.choice([0, .15])
    rb = [[f[h](k) for h in hb] + [None] for k in mine]; rs = [[(f[h](k) if R.random() >= blank else None) for h in hs] + ['발표함'] for k in logs]
    b = str(S.book(d / 'b.xlsx', {'S': [[h.strip() for h in hb] + ['세특']] + rb})); p = str(S.book(d / 's.xlsx', {'S': [[h.strip() for h in hs] + ['활동 내용']] + rs}))
    v, e = call('view', {'path': p, 'link_path': b})
    if e: continue
    thin = any('견주어 연결한' in x for x in v.get('알림', []))
    for x in v['자료']:
        r, q = x[0], x[1]
        if not q: continue
        tot += 1; k, m = logs[r - 2], mine[q - 2]
        if k is not m:
            fa, fb = facts(k, hs, rs[r - 2]), facts(m, hb, rb[q - 2]); same = [n for n in mine if okpair(fa, facts(n, hb, [1] * len(hb)))]
            if not okpair(fa, fb) or len(same) > 1: bad += 1; print('틀림', seed, hs, hb, k, m, rs[r - 2]) if bad < 6 else None
            else: sus += 1; quiet = globals().get('quiet', 0) + (not thin)
    w, e = call('view', {'path': p})
    if not e and '같은 사람의 첫 줄' in w['차례']:
        for x in w['자료']:
            r, q = x[0], x[1]
            if q and logs[r - 2] is not logs[q - 2] and not okpair(facts(logs[r - 2], hs, rs[r - 2]), facts(logs[q - 2], hs, rs[q - 2])): badg += 1; print('묶음 틀림', seed, hs, logs[r - 2], logs[q - 2], rs[r - 2], rs[q - 2]) if badg < 6 else None
print('연결', tot, '틀림', bad, '자료만으로 가릴 수 없음', sus, '묶음 틀림', badg, '알리지 않은 것', globals().get('quiet', 0))
