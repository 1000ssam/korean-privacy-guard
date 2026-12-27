"""줄글 속 전화번호·주민번호·이메일: 기록 열은 남기고 번호만 바꾼다. 연락처 열은 통째로 뺀다."""
import csv, json, random, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugin'))
from stg.service import call
from stg.tables import judge_path

SECRET = {'전화번호': ['010-0000-1234', '01000005678', '010 0000 4321'], '주민번호': ['080101-3000000'], '이메일': ['test@example.com']}
PLAIN = ['토론에서 근거를 정리해 발표함', '지도를 그려 친구에게 설명함', '실험 결과를 표로 정리함', '자작시를 써서 낭독함', '모둠의 의견을 모아 결론을 냄']

def save(tmp_path, rows):
    p = tmp_path / '표.csv'
    with open(p, 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows(rows)
    return str(p)

@pytest.fixture(autouse=True)
def state(tmp_path, monkeypatch): monkeypatch.setenv('STG_STATE_DIR', str(tmp_path / 'state'))

@pytest.mark.parametrize('named', [True, False])
@pytest.mark.parametrize('share', [1, 2, 4])
@pytest.mark.parametrize('kind', list(SECRET))
def test_prose_column_is_kept_and_scrubbed(tmp_path, kind, share, named):
    text = [('보호자가 %s 로 연락해 달라고 함' % SECRET[kind][i % len(SECRET[kind])]) if i < share else PLAIN[i] for i in range(5)]
    names = ['김가상', '이가상', '박가상', '최가상', '정가상']
    rows = [['번호', '성명', '기록']] + [[i + 1, names[i], t] for i, t in enumerate(text)] if named else [['날짜', '기록']] + [['2026-04-0%d' % (i + 1), t] for i, t in enumerate(text)]
    p = save(tmp_path, rows); out, bad = call('view', {'path': p}); s = json.dumps(out, ensure_ascii=False)
    assert not bad and '기록' in out['열'].values()
    assert s.count('[%s]' % kind) == share and not any(x in s for v in SECRET.values() for x in v)
    assert all(t in s for t in text[share:]) and judge_path(p)[0] == '막음'

@pytest.mark.parametrize('label', ['연락처', '비고', '확인'])
@pytest.mark.parametrize('cell', ['010-0000-%04d', '어머니 010-0000-%04d', '010-0000-%04d (박가상 어머니)', '모 010-0000-%04d / 부 010-1111-%04d'])
def test_contact_column_is_dropped(tmp_path, label, cell):
    rows = [['번호', '성명', label]] + [[i + 1, n, cell % ((i,) * cell.count('%'))] for i, n in enumerate(['김가상', '이가상', '박가상', '최가상', '정가상'])]
    out, bad = call('view', {'path': save(tmp_path, rows)})
    assert not bad and 'C' in out['뺀 열'] and '어머니' not in json.dumps(out['자료'], ensure_ascii=False)
