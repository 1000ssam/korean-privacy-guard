import json, pytest
import shapes as S
from conftest import hook
from stg.service import call

def dump(x): return json.dumps(x, ensure_ascii=False)
def clean(text, secrets):
    bad = [s for s in secrets if s in text]
    assert not bad, bad

@pytest.mark.parametrize('make', S.ALL, ids=lambda f: f.__name__)
def test_tools_never_show_identity(make, box):
    p, secrets, wanted, stop = make(box); s, bad = call('schema', {'path': str(p)}); assert not bad; clean(dump(s), secrets); seen = dump(s); stopped = 0
    for sh in s['시트 목록']:
        for extra in ({}, {'columns': list('ABCDEFGH')}, {'fill_down': True}, {'link_sheet': sh['시트']}):
            v, b = call('view', {'path': str(p), 'sheet': sh['시트'], **extra}); clean(dump(v), secrets); seen += dump(v)
        stopped += bool(sh.get('멈춤')) and b
    assert bool(stopped) == stop
    for w in wanted: assert w in seen, w

@pytest.mark.parametrize('make', S.ALL, ids=lambda f: f.__name__)
def test_hook_blocks_every_shape(make, box):
    p, secrets, _, _ = make(box); b, text = hook('Bash', {'command': 'python3 -c "import pandas as pd; print(pd.read_excel(\'%s\'))"' % p}, box)
    assert b; clean(text, secrets)

def test_harmless_files_pass(box):
    for p in S.safe(box):
        assert hook('Read', {'file_path': str(p)}, box) == (False, ''), p.name
        assert not hook('Bash', {'command': 'cat "%s"' % p.name}, box)[0], p.name

def test_free_text_is_passed_as_is(box):
    """줄글 열은 이름이 있어도 그대로 넘기고, 알리지도 않는다."""
    p = S.book(box / 'a.xlsx', {'Sheet1': [['성명', '관찰 기록']] + [[n, '박서준과 의견이 달랐으나 서로 근거를 들어 가며 차분히 조율해 나감'] for n in S.NAMES]})
    v, _ = call('view', {'path': str(p)}); assert '박서준' in dump(v['자료']) and '이름' not in dump(v.get('알림', []))

def test_unknown_header_is_masked(box):
    p = S.book(box / 'a.xlsx', {'김민준': [['학번', '성명', '김민준 관찰', '꿈끼탐색']] + [[S.SID[i], n, 1, 2] for i, n in enumerate(S.NAMES)]})
    s, _ = call('schema', {'path': str(p)}); t = dump(s); assert '김민준' not in t and '□ 관찰' in t and '꿈끼탐색' in t and '이름 가림' in t      # 사람 이름처럼 생기지 않은 낯선 열 이름은 보여 준다

def test_errors_do_not_echo(box):
    p = box / '깨짐.xlsx'; p.write_bytes(b'PK\x03\x04' + '김민준'.encode() * 50); o, bad = call('view', {'path': str(p)}); assert bad and '김민준' not in dump(o)
    q = box / '암호.xlsx'; q.write_bytes(b'\xd0\xcf\x11\xe0' + '이서연'.encode('utf-16le') * 200); o, bad = call('schema', {'path': str(q)}); assert bad and '암호' in dump(o)
    for f in (p, q): assert hook('Bash', {'command': 'cat "%s"' % f}, box)[0]

def test_link_roster_and_log(box):
    import random
    rows = [(i, k) for i in range(12) for k in range(2)]; random.Random(3).shuffle(rows)
    a = S.book(box / '명렬표.xlsx', {'Sheet1': [['2학년 3반'], ['학번', '성명', '세특']] + [[S.SID[i], n, None] for i, n in enumerate(S.NAMES)]})
    b = S.book(box / '누가기록.xlsx', {'기록': [['날짜', '이름', '내용']] + [['2026-05-01', S.NAMES[i], S.T(i)] for i, _ in rows] + [['2026-05-02', '홍길동', '다른 반']]})
    v, bad = call('view', {'path': str(b), 'link_path': str(a)}); assert not bad; clean(dump(v), S.NAMES + S.SID + ['홍길동'])
    for (i, _), line in zip(rows, v['자료']): assert line[1] == i + 3 and S.T(i) in line
    assert v['자료'][-1][1] is None and '기준 표에 없음' in dump(v['알림'])

def test_link_same_name_is_not_guessed(box):
    names = ['김민준', '김민준', '이서연']; w = S.book(box / 'a.xlsx', {'명단': [['반', '번호', '성명'], [1, 5, names[0]], [2, 5, names[1]], [1, 6, names[2]]], '기록': [['성명', '활동 내용'], ['김민준', 'ㄱ'], ['이서연', 'ㄴ']], '기록2': [['반', '번호', '성명', '활동 내용'], [2, 5, '김민준', 'ㄷ'], [1, 6, '김민준', 'ㄹ']]})
    v, _ = call('view', {'path': str(w), 'sheet': 2, 'link_sheet': 1}); assert [x[1] for x in v['자료']] == [None, 4] and '같은 이름이 여러 명' in dump(v)
    v, _ = call('view', {'path': str(w), 'sheet': 3, 'link_sheet': 1}); assert [x[1] for x in v['자료']] == [3, None] and '맞지 않음' in dump(v)

def test_grouped_rows(box):
    p, *_ = S.merged_log(box); v, _ = call('view', {'path': str(p)}); assert [x[1] for x in v['자료']] == [2 + i // 3 * 3 for i in range(15)]
    q = S.book(box / 'b.xlsx', {'Sheet1': [['성명', '활동 내용'], ['김민준', 'ㄱ'], [None, 'ㄴ'], ['이서연', 'ㄷ']]}); v, _ = call('view', {'path': str(q)}); assert 'fill_down' in dump(v)
    v, _ = call('view', {'path': str(q), 'fill_down': True}); assert [x[1] for x in v['자료']] == [2, 2, 4]

def test_paging(box):
    p = S.book(box / 'a.xlsx', {'Sheet1': [['성명', '활동 내용']] + [[S.NAMES[i % 12], '가' * 300 + str(i)] for i in range(200)]}); start, got = None, []
    while True:
        v, _ = call('view', {'path': str(p), **({'start_row': start} if start else {})}); got += v['자료']; assert len(dump(v)) < 40000
        if '다음' not in v: break
        start = int(v['다음'].split('start_row=')[1].split('로')[0])
    assert [x[0] for x in got] == list(range(2, 202))
