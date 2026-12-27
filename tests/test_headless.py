"""열 이름이 없는 표에서 학생을 조용히 빠뜨리지 않는지. 별도 시험에서 찾은 오류의 회귀 시험."""
import csv, json, random, re, pytest
import shapes as S
from stg import reader
from stg.service import call
from stg.tables import find_table

WORDS = ['작품', '활동', '발표', '이름', '성명', '번호', '점수', '학번', '제목', '주제', '태도', '과목', '내용', '연락처', '평가']
def sentence(R):
    a = R.sample(WORDS, 4)
    return R.choice(['{0} 준비 과정에서 {1}을 정리하고 {2}에 대한 자기 생각을 {3}로 표현함', '모둠에서 {0}와 {1}를 비교하며 {2}의 의미를 설명함. {3}도 스스로 점검함', '{0} 시간에 {1} 관련 질문을 하고 {2}을 끝까지 완성하였음', '{0}과 {1}을 연결한 글을 써서 친구들에게 {2}와 {3}를 소개함.']).format(*a) + R.choice(['', ' 태도가 성실함', ' 이후 심화 자료를 찾아 읽음'])
KINDS = {'학번': lambda R, i: S.SID[i % 12], '성명': lambda R, i: S.NAMES[i % 12], '학번 성명': lambda R, i: S.SID[i % 12] + ' ' + S.NAMES[i % 12], '월': lambda R, i: '%d월' % R.randint(3, 12), '날짜': lambda R, i: '2026-%02d-%02d' % (R.randint(3, 9), R.randint(1, 28)), '활동 내용': lambda R, i: sentence(R),
         '구분': lambda R, i: R.choice(['발표', '토론', '활동', '과제', '작품']), '점수': lambda R, i: str(R.randint(40, 100)), '등급': lambda R, i: R.choice('상중하'), '연락처': lambda R, i: S.PH[i % 12], '제출': lambda R, i: R.choice(['제출', '미제출', '결시'])}
def table(R, blanks=.08):
    who = R.choice([['학번', '성명'], ['학번 성명'], ['학번'], ['성명'], ['성명', '학번']]); rest = R.sample([k for k in KINDS if k not in ('학번', '성명', '학번 성명')], R.randint(1, 4))
    if R.random() < .7 and '활동 내용' not in rest: rest.append('활동 내용')
    cols = who + rest if R.random() < .7 else R.sample(who + rest, len(who + rest)); n = R.randint(3, 24); order = [i // R.choice([1, 2]) for i in range(n)]
    if R.random() < .5: R.shuffle(order)
    rows = [[KINDS[c](R, i) if c in who or R.random() > blanks else None for c in cols] for i in order]
    return cols, who, rows
def save(R, d, rows):
    if R.random() < .5: return S.book(d / 'a.xlsx', {R.choice(['Sheet1', '3반']): rows})
    with open(d / 'a.csv', 'w', encoding=R.choice(['cp949', 'utf-8', 'utf-8-sig']), newline='') as f: csv.writer(f).writerows([['' if v is None else v for v in r] for r in rows])
    return d / 'a.csv'
def counted(sh, t):
    """내용이 있는 모든 줄이 자료·열 이름·뺀 줄 가운데 꼭 한 곳에 들어 있는지"""
    got = t.header + t.data + t.above + t.totals + t.notes + t.repeats; assert sorted(got) == sorted(sh.rows), (t.header, t.above, t.notes, t.totals)

@pytest.mark.parametrize('block', range(10))
def test_headerless_always_stops(block, tmp_path):
    for seed in range(block * 60, block * 60 + 60):
        R = random.Random(seed); cols, who, rows = table(R); lead = [['2학년 3반 활동 기록']] * (R.random() < .2); p = save(R, tmp_path, lead + rows); t = find_table(reader.read(p).sheets[0])
        assert t.problem, (seed, cols, t.header, rows[t.header[0] - 1 - len(lead)]); o, bad = call('view', {'path': str(p)}); assert bad and not any(n in str(o) for n in S.NAMES)

@pytest.mark.parametrize('block', range(10))
def test_with_header_keeps_everyone(block, tmp_path):
    stopped = 0
    for seed in range(block * 60, block * 60 + 60):
        R = random.Random(seed); cols, who, rows = table(R); lead = R.choice([[], [['2학년 3반 활동 기록']], [['2학년 3반 활동 기록'], ['담임', '문서윤'], []]]); p = save(R, tmp_path, lead + [cols] + rows); sh = reader.read(p).sheets[0]; t = find_table(sh)
        if t.problem: stopped += 1; continue
        counted(sh, t); assert t.header == [len(lead) + 1] and len(t.data) == len(rows), (seed, cols, t.header, len(t.data), len(rows))
    assert stopped <= 3, stopped

def test_reported_shapes(tmp_path):
    R = random.Random(5); a = [[S.SID[i // 2], S.NAMES[i // 2], sentence(R)] for i in range(16)]; b = [[S.SID[i] + ' ' + S.NAMES[i], '%d월' % (3 + i % 8), sentence(R)] for i in range(12)]
    with open(tmp_path / 'a.csv', 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows(a)
    for p, n in ((tmp_path / 'a.csv', 16), (S.book(tmp_path / 'b.xlsx', {'Sheet1': b}), 12)):
        s, _ = call('schema', {'path': str(p)}); d = s['시트 목록'][0]; assert d['멈춤'] == '열 이름을 찾지 못함' and '%d줄' % n in d['설명'] and '열' not in d

def test_header_below_data_stops(tmp_path):
    rows = [['20301', '김민준', '발표'], ['20302', '이서연', '토론'], ['학번', '성명', '구분'], ['20303', '박하늘', '발표'], ['20304', '정도윤', '토론']]
    t = find_table(reader.read(S.book(tmp_path / 'a.xlsx', {'Sheet1': rows})).sheets[0]); assert t.problem and '1, 2' in t.detail

def test_no_data_rows_is_not_a_normal_result(tmp_path):
    p = S.book(tmp_path / 'a.xlsx', {'Sheet1': [['학번', '성명', '활동 내용']]}); s, _ = call('schema', {'path': str(p)}); o, bad = call('view', {'path': str(p)}); assert s['시트 목록'][0]['멈춤'] == '자료 줄이 없음' and bad

def test_every_skipped_row_is_reported(tmp_path):
    rows = [['2학년 3반'], ['번호', '성명', '점수', '활동 내용']] + [[i + 1, n, 70 + i, S.T(i)] for i, n in enumerate(S.NAMES)] + [['번호', '성명', '점수', '활동 내용'], [13, '한지아', 88, '전체 진행을 맡아 모둠을 이끎'], ['평균', None, 75], [], ['※ 확인 필요']]
    p = S.book(tmp_path / 'a.xlsx', {'Sheet1': rows}); sh = reader.read(p).sheets[0]; counted(sh, find_table(sh)); v, bad = call('view', {'path': str(p)}); assert not bad and v['자료 줄 수'] == 13 and v['열 이름 줄'] == [2]
    t = ' '.join(v['알림']); assert all(x in t for x in ('위의 줄(제목·안내로 봄): 1번째', '되풀이된 열 이름 줄: 15번째', '합계·평균 줄: 17번째', '표 밖 글: 19번째'))
    q = S.book(tmp_path / 'b.xlsx', {'Sheet1': [['구분', '성명', '점수'], ['전체', '김민준', 3], ['전체', '이서연', 4], ['평균', None, 3.5]]}); assert find_table(reader.read(q).sheets[0]).data == [2, 3]

@pytest.mark.parametrize('seed', range(16))
def test_next_step_really_works(seed, tmp_path):
    """멈춤 → schema의 코드 예시를 그대로 run → 새 파일을 schema·view → write까지. 첫 학생을 포함해 아무도 빠지지 않는다."""
    from openpyxl import load_workbook
    R = random.Random(1000 + seed); cols, who, rows = table(R, 0); lead = [['2학년 3반 활동 기록']] * (seed % 3 == 0); p = save(R, tmp_path, lead + rows)
    d = call('schema', {'path': str(p)})[0]['시트 목록'][0]; code = d.get('코드 예시')
    if not code: assert d['멈춤'] == '이름이 가로로 놓임'; return
    assert 'header=None' in code and not any(n in json.dumps(d, ensure_ascii=False) for n in S.NAMES)
    code = re.sub(r'df\.columns = .*', 'df.columns = %r' % cols, code)                                     # 에이전트가 사용자에게 물어 고친 열 이름
    o, bad = call('run', {'paths': [str(p)], 'code': code}); assert not bad and o['성공'], (o, code)
    q = o['결과 폴더'] + '/' + o['결과 파일'][0]; v, bad = call('view', {'path': q}); assert not bad, v; assert v['자료 줄 수'] == len(rows) and [x[0] for x in v['자료']] == list(range(2, len(rows) + 2))
    w, bad = call('write', {'path': q, 'version': v['판본'], 'new_column': '세특', 'items': [{'row': r, 'text': 'T%d' % r} for r in (2, len(rows) + 1)]}); assert not bad, w
    ws = load_workbook(w['사본']).active; c = [i for i, x in enumerate(cols) if x in who][0] + 1; assert str(ws.cell(2, c).value) == rows[0][c - 1] and ws.cell(2, len(cols) + 1).value == 'T2' and str(ws.cell(len(rows) + 1, c).value) == rows[-1][c - 1]

def test_example_code_guards_row_count(tmp_path):
    """header=None을 빼먹으면 줄 수 대조에서 멈춘다."""
    p = S.book(tmp_path / 'a.xlsx', {'Sheet1': [[S.SID[i], S.NAMES[i], S.T(i)] for i in range(8)]}); code = call('schema', {'path': str(p)})[0]['시트 목록'][0]['코드 예시'].replace('header=None, ', 'header=0, ')
    o, _ = call('run', {'paths': [str(p)], 'code': code}); assert not o['성공'] and o['오류 종류'] == 'AssertionError'

ROLL = [['점검원번호', '아무개칸', '역할칸', '비상연락(Mobile)', '사는곳(상세주소)']] + [['QX-%d' % (301 + i), n, '반장', '010-0000-%d' % (1200 + i), '가상시 가상동 %d-2 %d호' % (10 + i, 101 + i)] for i, n in enumerate(['윤가람', '조은별', '한도윤', '서지안', '문태오'])]
def test_header_over_code_column_is_found(tmp_path):
    p = tmp_path / 'a.csv'
    with open(p, 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows(ROLL)
    v, bad = call('view', {'path': str(p)}); assert not bad and v['자료 줄 수'] == 5 and 'QX-30' not in str(v) and '윤가람' not in str(v)
def test_old_header_pushed_into_data_still_hides_the_column(tmp_path):
    p = tmp_path / 'b.csv'
    with open(p, 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows([['A열', '성명', 'C열', '전화번호', '주소']] + ROLL)
    v, bad = call('view', {'path': str(p)}); assert not bad and 'QX-30' not in str(v) and '반장' in str(v)
def test_blank_words_are_not_a_header(tmp_path):
    p = tmp_path / 'c.csv'
    with open(p, 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows([['윤가람', '미등록', '없음']] + [[n, '010-0000-%d' % (1300 + i), 'QX-%d' % (401 + i)] for i, n in enumerate(['조은별', '한도윤', '서지안', '문태오'])])
    v, bad = call('view', {'path': str(p)}); assert bad and '윤가람' not in str(v)
