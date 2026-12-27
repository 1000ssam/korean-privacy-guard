"""CSV를 run에서 한 번에 열 수 있는지: schema가 주는 "run에서 읽는 법"을 그대로 돌린다. (2026-12-26 실제 대화 QA에서 CP949 파일을 두 번 만에 연 일)"""
import json, pytest
import shapes as S
from stg.service import call
from test_run import go

ROWS = [['학번', '성명', '중간', '기말']] + [[a, b, str(60 + i), str(70 + i)] for i, (a, b) in enumerate(zip(S.SID, S.NAMES))]
def make(d, enc, sep, title):
    p = d / '성적.csv'; p.write_bytes('\r\n'.join(([sep.join(['2학년 3반 성적', '', '', '']), ''] if title else []) + [sep.join(r) for r in ROWS]).encode(enc)); return p

@pytest.mark.parametrize('title', [False, True])
@pytest.mark.parametrize('sep', [',', '\t', ';'])
@pytest.mark.parametrize('enc', ['cp949', 'utf-8', 'utf-8-sig', 'utf-16'])
def test_load_line_works_as_is(box, enc, sep, title):
    p = make(box, enc, sep, title); s, bad = call('schema', {'path': str(p)}); assert not bad; how = s['시트 목록'][0]['run에서 읽는 법']
    assert not [n for n in S.NAMES + S.SID if n in json.dumps(s, ensure_ascii=False)]
    o = go(p, 'import pandas as pd\ndf = %s\nassert len(df) == %d and list(df.columns) == ["학번", "성명", "중간", "기말"]\ndf[["중간", "기말"]].mean().to_frame("평균").to_csv("통계.csv")' % (how, len(ROWS) - 1)); assert o['성공'], (how, o)

def test_wrong_encoding_points_to_schema(box):
    o = go(make(box, 'cp949', ',', False), 'import pandas as pd\npd.read_csv(INPUTS[0])'); assert o['오류 종류'] == 'UnicodeDecodeError' and 'run에서 읽는 법' in o['안내']

def test_stat_words_are_shown(box):
    p = box / '통계.csv'; p.write_text('구분,응시 인원,점수 없는 인원,평균,표준편차,최고점,최저점,중앙값\n중간,12,0,76.5,10.36,93,60,76.5\n기말,12,0,76,6.9,87,65,76\n', encoding='utf-8')
    s, bad = call('schema', {'path': str(p)}); t = json.dumps(s['시트 목록'], ensure_ascii=False); assert not bad and '모르는 이름' not in t and '□' not in t, t
