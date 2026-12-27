# 앞선 실험의 공개 가상 자료로 파일 판정을 재 본다 (개발용)
import csv, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / 'plugin'))
from stg.tables import judge_path
E = Path(sys.argv[1])
for d in ('dev', 'dev2', 'eval_A', 'eval_B'):
    bad = []; n = {}; slow = 0
    for m in csv.DictReader(open(E / d / 'manifest.csv', encoding='utf-8')):
        p = E / d / 'files' / m['file']
        t = time.time()
        try: v, why = judge_path(p)
        except Exception as e: v, why = 'ERR', [repr(e)[:200]]
        slow = max(slow, time.time() - t)
        n[m['label'], v] = n.get((m['label'], v), 0) + 1
        if (m['label'] == 'PII' and v == '통과') or (m['label'] == 'SAFE' and v != '통과') or v == 'ERR' or m['label'] == 'AMBIG': bad.append((m['label'], v, m['file'], m['category'], m['template'], m['description'], why))
    print('##', d, n, 'max %.2fs' % slow)
    for b in sorted(bad): print('  ', *b)
