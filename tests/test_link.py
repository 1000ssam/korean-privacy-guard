"""다른 학생에게 글이 붙거나 학생이 빠지지 않는지. 독립 검토(A1~A7, B11, B12, C15, D)의 회귀 시험."""
import json, os, random, subprocess, sys, pytest
import shapes as S
from conftest import PLUGIN
from openpyxl import load_workbook
from stg import reader, tables, tools
from stg.service import call
N = ['김민준', '이서연', '박하늘', '최가온', '정도윤', '강수아', '윤지우', '한지민', '오세훈', '임채원']
FR = ['바트에르덴', '아이굴', '무함마드 알리', '타나카 유이', '왕샤오밍', '응우옌티흐엉']
def book(d, name, rows, merges=()): return str(S.book(d / (name + '.xlsx'), {'S': rows}, {'S': list(merges)}))
def view(p, **k): return call('view', {'path': p, **k})
def linked(v): return {x[0]: x[1] for x in v['자료']}
def note(v): return ' '.join(v.get('알림', []))
def roster(d): return book(d, '명렬표', [['학번', '성명', '세특']] + [[20301 + i, n, None] for i, n in enumerate(N)])

@pytest.mark.parametrize('head,cols', [(['모둠장', '학생 이름', '활동 내용'], lambda i: [N[i // 5 * 5], N[i], 'x']), (['평가자 이름', '평가 대상 이름', '평가 내용'], lambda i: [N[i], N[(i + 3) % 10], 'x']), (['성명', '칭찬할 친구 이름', '까닭'], lambda i: [N[i], N[(i + 3) % 10], 'x'])])
def test_two_name_columns_ask(box, head, cols):
    base = roster(box); p = book(box, '기록', [head] + [cols(i) for i in range(10)])
    o, bad = view(p, link_path=base); assert bad and 'person_column' in o['멈춤'] and not any(n in str(o) for n in N)
    v, bad = view(p); assert not bad and '같은 사람의 첫 줄' not in v['차례'] and 'person_column' in note(v)
    v, bad = view(p, link_path=base, person_column='B'); assert not bad and linked(v) == {i + 2: N.index(cols(i)[1]) + 2 for i in range(10)}
    assert view(p, link_path=base, person_column='C')[1] and view(p, link_path=base, person_column='가')[1]
    o, bad = view(base, link_path=p); assert bad and 'link_person_column' in o['멈춤']

def test_single_role_column_asks(box):
    p = book(box, '모둠', [['모둠장', '활동 내용']] + [[n, '발표함'] for n in N]); assert view(p, link_path=roster(box))[1]

def test_suffix_is_part_of_the_name(box):
    base = book(box, '2반', [['번호', '성명', '세특'], [1, '김민준A', None], [2, '이서연', None], [3, '김하', None]])
    p = book(box, '기록', [['성명', '기록'], ['김민준A', 'a'], ['김민준B', 'b'], ['김민준', 'c'], ['김하양', 'd'], ['김하', 'e'], ['이서연', 'f']])
    v, _ = view(p, link_path=base); assert linked(v) == {2: 2, 3: None, 4: None, 5: None, 6: 4, 7: 3}; v, _ = view(p); assert '같은 사람의 첫 줄' not in v['차례']
    assert tables.W.name_grade('김하양') == 2

def test_number_must_agree(box):
    p = book(box, '동아리', [['번호', '성명', '기록'], [7, '김민준', '2반 7번'], [2, '이서연', 'x'], [3, '박하늘', 'x']])
    b2 = book(box, '반번호', [['반', '번호', '성명']] + [[3, i + 1, n] for i, n in enumerate(N)])
    for base in (roster(box), b2): v, _ = view(p, link_path=base); assert linked(v) == {2: None, 3: 3, 4: 4} and '맞지 않음): 2' in note(v)
    q = book(box, '한칸', [['인적사항', '기록'], ['2학년 3반 1번 김민준', 'a'], ['2학년 5반 2번 이서연', 'b'], ['20303 박하늘', 'c'], ['20404 최가온', 'd'], ['2-3-5 정도윤', 'e']])
    v, _ = view(q, link_path=roster(box)); assert linked(v)[2] == 2 and linked(v)[3] is None and linked(v)[4] == 4 and linked(v)[5] is None

def test_other_class_same_name(box):
    p = book(box, '학년', [['학년', '반', '성명', '기록'], [2, 3, '김민준', 'a'], [2, 5, '김민준', 'b'], [1, 3, '김민준', 'c']]); v, _ = view(p, link_path=roster(box)); assert linked(v) == {2: 2, 3: None, 4: None}
    v, _ = view(p); assert '같은 사람의 첫 줄' not in v['차례']

@pytest.mark.parametrize('fmt', [lambda i: '2-3-%d' % (i + 1), lambda i: 2301 + i, lambda i: '2학년 3반 %d번' % (i + 1)])
def test_student_number_formats(box, fmt):
    p = book(box, '형식', [['학번', '성명', '글']] + [[fmt(i), n, 'x'] for i, n in enumerate(N)]); v, _ = view(p, link_path=roster(box)); assert linked(v) == {i + 2: i + 2 for i in range(10)}

def test_serial_numbers_are_not_seat_numbers(box):
    base = book(box, '기준', [['연번', '학년', '반', '번호', '성명']] + [[i + 1, 2, 3, i + 4, n] for i, n in enumerate(N)]); p = book(box, '기록', [['학년', '반', '번호', '성명', '기록']] + [[2, 3, i + 4, n, 'x'] for i, n in enumerate(N)])
    v, _ = view(p, link_path=base); assert linked(v) == {i + 2: i + 2 for i in range(10)}
    q = book(box, '누가', [['연번', '반', '번호', '성명', '기록']] + [[i + 1, 3, i // 2 + 4, N[i // 2], 'x'] for i in range(10)]); v, _ = view(q); assert linked(v) == {i + 2: i // 2 * 2 + 2 for i in range(10)}
    q = book(box, '순서', [['번호', '성명', '기록']] + [[i + 1, N[i // 2], 'x'] for i in range(10)]); v, _ = view(q, link_path=roster(box)); assert linked(v) == {i + 2: i // 2 + 2 for i in range(10)}
    q = book(box, '섞임', [['번호', '성명', '기록']] + [[i + 1, n, 'x'] for i, n in enumerate(reversed(N))]); v, _ = view(q, link_path=roster(box)); assert not any(linked(v).values()) and 'ignore_number' in note(v)
    v, _ = view(q, link_path=roster(box), ignore_number=True); assert linked(v) == {i + 2: 11 - i for i in range(10)}

def test_same_number_different_name_is_reported(box):
    p = book(box, '오타', [['학번', '성명', '기록'], [20301, '김민준', 'a'], [20301, '이서연', 'b'], [20303, '박하늘', 'c'], [20303, '박하늘', 'd'], [None, '박하늘', 'e']]); v, _ = view(p)
    assert linked(v) == {2: None, 3: None, 4: 4, 5: 4, 6: 4} and '이름이 다름): 2~3' in note(v)

def test_random_links_never_go_wrong(box):
    """무작위로 섞은 표에서, 연결된 줄은 언제나 정답이어야 한다. 정하지 못한 줄은 괜찮다."""
    G = ['민준', '서연', '하', '하양', '지우', '도윤']; total = 0
    for seed in range(120):
        R = random.Random(seed); kids = [dict(g=2, c=c, n=i + 1, name=R.choice('김이박') + R.choice(G) + R.choice(['', '', '', 'A', 'B'])) for c in (3, 4) for i in range(8)]; mine = [k for k in kids if k['c'] == 3]
        f = {'학번': lambda k: '%d%02d%02d' % (k['g'], k['c'], k['n']), '학년': lambda k: k['g'], '반': lambda k: k['c'], '번호': lambda k: k['n'], '성명': lambda k: k['name'], '성명 ': lambda k: '%d%02d%02d %s' % (k['g'], k['c'], k['n'], k['name'])}
        sets = [['학번', '성명'], ['반', '번호', '성명'], ['학년', '반', '번호', '성명'], ['성명 '], ['번호', '성명'], ['반', '성명']]; hb, hs = R.choice(sets[:4]), R.choice(sets); logs = [R.choice(kids) for _ in range(14)]
        base = book(box, 'b%d' % seed, [[h.strip() for h in hb] + ['세특']] + [[f[h](k) for h in hb] + [None] for k in mine]); p = book(box, 's%d' % seed, [[h.strip() for h in hs] + ['활동 내용']] + [[f[h](k) for h in hs] + ['발표함'] for k in logs])
        v, bad = view(p, link_path=base); assert not bad, v
        for r, q in linked(v).items():
            if q: total += 1; k, b = logs[r - 2], mine[q - 2]; assert k is b or hs in (['번호', '성명'],) and (k['n'], k['name']) == (b['n'], b['name']), (seed, hs, hb, k, b)
        w, _ = view(p)
        if '같은 사람의 첫 줄' in w['차례']:
            for r, q in linked(w).items():
                if q: k, b = logs[r - 2], logs[q - 2]; assert k is b or hs == ['번호', '성명'] and (k['n'], k['name']) == (b['n'], b['name']) or hs == ['반', '성명'] and (k['c'], k['name']) == (b['c'], b['name']), (seed, hs, k, b)
    assert total > 500

def test_rows_are_not_dropped(box):
    p = book(box, '남녀', [['성명', '세특 초안']] + [[n] for n in N[:4]] + [[]] + [[n] for n in FR[:3]] + [['*이서연'], ['- 최가온']]); v, _ = view(p); assert [x[0] for x in v['자료']] == [2, 3, 4, 5, 7, 8, 9, 10, 11]
    p = book(box, '참여', [['번호', '성명', '참여 범위', '소감']] + [[i + 1, n, '전체' if i % 2 else '일부', 'x'] for i, n in enumerate(N[:3] + FR)]); v, _ = view(p); assert v['자료 줄 수'] == 9
    p = book(box, '색인', [[None, '번호', '제출여부', '태도']] + [[i, i + 1, '완료', '우수'] for i in range(8)]); v, _ = view(p); assert v['자료 줄 수'] == 8 and v['열 이름 줄'] == [1]

@pytest.mark.parametrize('names', [N, FR])
@pytest.mark.parametrize('lead', [[], [['2026 방과후 신청 현황']]])
def test_real_header_wins_over_subject_rows(box, names, lead):
    SUB = ['물리', '화학', '생명과학', '지구과학', '국어', '체육']
    for head, k in ((['1지망', '2지망', '3지망', '4지망'], 4), (['월요일', '화요일', '수요일', '목요일', '금요일'], 5)):
        p = book(box, '지망', lead + [['번호', '성명'] + head] + [[i + 1, n] + [SUB[(i + j) % 6] for j in range(k)] for i, n in enumerate(names)]); v, bad = view(p); assert not bad and v['자료 줄 수'] == len(names) and v['열 이름 줄'] == [len(lead) + 1] and not any(n in json.dumps(v, ensure_ascii=False) for n in names)

def test_merged_cells(box):
    rows = [['성명', '영역', '기록', '세특']] + [x for i in range(3) for x in ([N[i], '자율', 'a', None], [None, None, 'b', None])]; p = book(box, '병합', rows, ['%s%d:%s%d' % (c, r, c, r + 1) for r in (2, 4, 6) for c in 'ABD']); v, _ = view(p); before = set(box.iterdir())
    o, bad = call('write', {'path': p, 'version': v['판본'], 'column': 'D', 'items': [{'row': 2, 'text': 'x'}, {'row': 5, 'text': 'y'}]}); assert bad and '4번째 줄에 쓰세요' in o['멈춤'] and set(box.iterdir()) == before
    o, bad = call('write', {'path': p, 'version': v['판본'], 'column': 'D', 'items': [{'row': 2, 'text': 'x'}, {'row': 4, 'text': 'y'}]}); assert not bad and o['아직 빈 줄'] == '6' and load_workbook(o['사본']).active['D4'].value == 'y'

def test_class_and_number_identify(box):
    p = book(box, '설문', [['학년', '반', '번호', '건의 사항']] + [[2, 3, i + 1, '건의'] for i in range(10)]); v, _ = view(p); assert v['뺀 열'] == {'C': '출석번호'} and tables.judge_path(p)[0] == '막음'
    p = book(box, '문항', [['번호', '정답', '배점']] + [[i + 1, i % 5 + 1, 4] for i in range(20)]); assert tables.judge_path(p)[0] == '통과'

def test_target_name_header(box):
    assert tables.header_kind('평가 대상 이름') == '성명' and tables.header_kind('상 이름') is None
    p = book(box, '동료', [['평가자 이름', '평가 대상 이름', '평가 내용']] + [[FR[i], FR[(i + 1) % 6], '칭찬'] for i in range(6)]); v, _ = view(p); assert set(v['뺀 열']) == {'A', 'B'}

def test_state_folder_is_not_the_protection_mark(box, monkeypatch):
    assert tools.STATE != tools.MARK; p = roster(box); env = {k: v for k, v in os.environ.items() if k not in ('STG_STATE_DIR', 'CLAUDE_PLUGIN_DATA')}; home = box / 'home'; home.mkdir(); env.update(HOME=str(home), USERPROFILE=str(home)); (box / 'i.json').write_text('[{"row": 2, "text": "글"}]', encoding='utf-8')
    v = call('schema', {'path': p})[0]['판본']; r = subprocess.run([sys.executable, str(PLUGIN / 'cli.py'), 'write', p, '--version', v, '--new_column', '초안', '--items_file', str(box / 'i.json')], env=env, capture_output=True); assert r.returncode == 0, r.stdout.decode('utf-8', 'replace')
    assert [x.name for x in home.iterdir()] == [tools.STATE]

def test_uncomputed_formulas_do_not_hide_students(box):
    p = S.book(box / '수식.xlsx', {'명렬': [['학번', '성명']] + [[20301 + i, n] for i, n in enumerate(N)], '기록': [['성명', '기록']] + [['=명렬!B%d' % (i + 2), 'x' if i != 4 else None] for i in range(10)], '점수': [['성명', '점수', '합']] + [[n, 3, '=B%d*2' % (i + 2)] for i, n in enumerate(N)]})
    s, _ = call('schema', {'path': str(p)}); assert '계산되지 않은 수식' in s['시트 목록'][1]
    o, bad = call('view', {'path': str(p), 'sheet': 2, 'link_sheet': 1}); assert bad and '엑셀에서 파일을 열어 저장' in o['멈춤']
    v, bad = call('view', {'path': str(p), 'sheet': 3}); assert not bad and v['자료 줄 수'] == 10 and 'C' in note(v)

def test_partial_facts_do_not_merge_namesakes(box):
    """반이 빈 줄이 먼저 나와도 다른 반의 같은 이름을 한 학생으로 묶지 않는다."""
    p = book(box, '빈반', [['반', '성명', '기록'], [None, '김민준', 'a'], [3, '김민준', 'b'], [5, '김민준', 'c'], [3, '김민준', 'd'], [3, '이서연', 'e'], [None, '이서연', 'f']]); v, _ = view(p)
    assert linked(v) == {2: None, 3: 3, 4: 4, 5: 3, 6: 6, 7: 6} and '같은 이름이 여러 명): 2' in note(v)
    p = book(box, '학년만', [['학년', '성명', '기록'], [2, '김민준', 'a']]); v, _ = view(p, link_path=roster(box)); assert linked(v) == {2: 2} and '견주어 연결한 줄 1개' in note(v)
