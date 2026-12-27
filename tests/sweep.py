# 공개된 가상 자료 전체에 schema·view를 돌려, 결과에 남은 이름 꼴·번호 꼴을 사람이 훑어보게 뽑는다 (개발용)
import csv, json, re, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path(__file__).parents[1] / 'plugin'))
from stg import words as W
from stg.service import call
from stg.tables import VOC
E = Path(sys.argv[1]); C = Counter(); stops = Counter()
def flat(x):
    if isinstance(x, dict):
        for k, v in x.items(): yield from flat(k); yield from flat(v)
    elif isinstance(x, list):
        for v in x: yield from flat(v)
    elif isinstance(x, str): yield x
for d in ('dev', 'dev2', 'eval_A', 'eval_B'):
    for m in csv.DictReader(open(E / d / 'manifest.csv', encoding='utf-8')):
        p = str(E / d / 'files' / m['file']); s, bad = call('schema', {'path': p})
        if bad: print('SCHEMA', m['file'], s); continue
        outs = [s]
        for sh in s['시트 목록']:
            if sh.get('멈춤'): stops[m['label'], sh['멈춤']] += 1; C['stop'] += 1; (len(sys.argv) > 2 and print('   stop', m['label'], m['file'], m['template'], sh['멈춤'])); continue
            v, b = call('view', {'path': p, 'sheet': sh['시트']}); outs.append(v); C['view' if not b else 'viewstop'] += 1
            if b: print('VIEW', m['file'], v)
        hit = []
        for o in outs:
            for t in flat(o):
                if W.name_grade(t) == 2 and t not in VOC or W.roman_name(t) or any(r.search(t) for r in (W.RRN, W.MOB, W.TEL, W.MAIL)) or re.fullmatch(r'0?10\d{8}', t) or len(t) <= 40 and (W.GCN.search(t) and W.name_grade(W.GCN.search(t)[1]) == 2 or W.NGC.search(t) and W.name_grade(W.NGC.search(t)[1]) == 2): hit.append(t)
        if hit: print(m['label'], d, m['file'], m['template'], m['description'], list(dict.fromkeys(hit))[:8])
print(C, stops)
