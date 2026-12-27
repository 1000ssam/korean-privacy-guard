"""개발용 무작위 시험. 사용법: python tests/<이 파일> plugin tests"""
import sys, random, tempfile, os
from pathlib import Path
sys.path[:0] = [sys.argv[1], sys.argv[2]]
import test_headless as H
from stg import reader, tables as T
d = Path(tempfile.mkdtemp()); st = wrong = miss = 0
for seed in range(1000, 4000):
    R = random.Random(seed); cols, who, rows = H.table(R); lead = [['2학년 3반 활동 기록']] * (R.random() < .2); p = H.save(R, d, lead + rows); t = T.find_table(reader.read(p).sheets[0])
    if not t.problem: miss += 1; print('열 이름 없는데 통과', seed, cols, t.header, rows[t.header[0] - 1 - len(lead)], len(rows)) if miss < 8 else None
    R = random.Random(seed); cols, who, rows = H.table(R); lead = R.choice([[], [['2학년 3반 활동 기록']], [['2학년 3반 활동 기록'], ['담임', '문서윤'], []]]); p = H.save(R, d, lead + [cols] + rows); sh = reader.read(p).sheets[0]; t = T.find_table(sh)
    if t.problem: st += 1; print('멈춤', seed, t.problem, t.detail[:60], cols, len(rows)) if st < 8 else None
    elif t.header != [len(lead) + 1] or len(t.data) != len(rows): wrong += 1; print('줄 다름', seed, cols, t.header, len(t.data), len(rows), t.notes, t.totals) if wrong < 8 else None
print('열 이름 없음 3000 가운데 통과', miss, '/ 있음 3000 가운데 멈춤', st, '줄 다름', wrong)
