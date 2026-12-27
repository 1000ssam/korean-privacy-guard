"""xls·한셀(.cell)과, .xls 이름을 단 HTML·XML·CSV·xlsx. 자료는 모두 지어낸 것이다."""
import datetime, hashlib, io, json, os, shutil, time, zipfile
from collections import Counter
import pytest
pytest.importorskip('xlwt')
import oldfiles as O, shapes as S
from openpyxl import load_workbook
from conftest import PLUGIN, hook
from stg import guard as G, tools
from stg.reader import Unreadable, read, sniff
from stg.service import call
from test_run import go

def dump(x): return json.dumps(x, ensure_ascii=False)
def real(p): return [s for s in read(str(p)).sheets if not s.note]
def same(a, b): return [(s.name, s.hidden, s.rows, sorted(s.merges)) for s in real(a)] == [(s.name, s.hidden, s.rows, sorted(s.merges)) for s in real(b)]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
DAY = datetime.date(2009, 3, 2)
ROSTER = [['학번', '성명', '생년월일', '점수', '활동 내용']] + [[int(S.SID[i]), n, DAY + datetime.timedelta(i), 70.5 + i, S.T(i)] for i, n in enumerate(S.NAMES)]
SECRET = S.NAMES + S.SID + ['2009-03-04', '39874', '20301.0']
MAKE = {'xls': lambda d: O.xls(d / '명렬표.xls', {'명렬표': ROSTER}), 'biff5': lambda d: O.biff5(d / '명렬표.xls', ROSTER), 'biff5_잘못된코드': lambda d: O.biff5(d / '명렬표.xls', ROSTER, 1252), 'php': lambda d: O.php(d / '명렬표.xls', [[v.isoformat() if isinstance(v, datetime.date) else v for v in l] for l in ROSTER]),
        'cell8': lambda d: O.cell8(d / '명렬표.cell', {'명렬표': ROSTER}), 'html': lambda d: O.web(d / '명렬표.xls', [ROSTER]), 'html_euckr': lambda d: O.web(d / '명렬표.xls', [ROSTER], 'cp949', 'sloppy'), 'html_utf16': lambda d: O.web(d / '명렬표.xls', [ROSTER], 'utf-16'),
        'xml': lambda d: O.xml2003(d / '명렬표.xls', {'명렬표': ROSTER}), 'cell': lambda d: O.hancell(S.book(d / 'x.xlsx', {'명렬표': ROSTER}), d / '명렬표.cell'), 'xlsx_이름만xls': lambda d: shutil.move(S.book(d / 'x.xlsx', {'명렬표': ROSTER}), d / '명렬표.xls'), 'csv_이름만xls': lambda d: csv_xls(d)}
def csv_xls(d, enc='cp949', sep='\t'): p = d / '명렬표.xls'; p.write_bytes('\r\n'.join(sep.join(map(str, l)) for l in ROSTER).encode(enc)); return p
def clear(d, p):
    for x in d.iterdir():
        if x != p and x.is_file(): x.unlink()

@pytest.mark.parametrize('kind', MAKE)
def test_whole_flow(kind, box):
    """어느 꼴이든: 훅이 막고, 도구는 식별 열을 빼고, 글은 새 사본의 그 학생 줄에 들어가고, 원본은 그대로다."""
    p = MAKE[kind](box); clear(box, p); h = sha(p); assert G.check_file(str(p)).block and G.check_shell('cat "%s"' % p, str(box)).block
    s, bad = call('schema', {'path': str(p)}); assert not bad and s['시트 목록'][0]['자료 줄'] == '2~13번째 줄, 12줄', s
    v, bad = call('view', {'path': str(p)}); assert not bad, v
    for o in (s, v): assert not [x for x in SECRET if x in dump(o)]
    assert set(v['뺀 열']) == {'A', 'B', 'C'} and [l[1:] for l in v['자료']] == [[str(70.5 + i) if i % 2 or 1 else '', S.T(i)] for i in range(12)]
    w, bad = call('write', {'path': str(p), 'version': v['판본'], 'new_column': '세특', 'items': [{'row': r, 'text': '글 %d <&>\n둘째 줄' % r} for r in (3, 13)]}); assert not bad, w
    assert sha(p) == h and not [x for x in SECRET if x in dump(w)]; q = w['사본']
    want = {'cell': '.cell', 'csv_이름만xls': '.csv'}.get(kind, '.xlsx'); assert q.endswith('_작성본' + want), q
    assert ('알림' in w) == (kind != 'cell') and G.check_file(q).block
    a, b = real(p)[0].rows, real(q)[0].rows
    for r in range(1, 14): assert {c: v for c, v in b[r].items() if c < 5} == a[r] and b[r].get(5) == {1: '세특', 3: '글 3 <&>\n둘째 줄', 13: '글 13 <&>\n둘째 줄'}.get(r)
    w2, bad = call('write', {'path': str(p), 'version': v['판본'], 'new_column': '세특', 'append_to': q, 'items': [{'row': 5, 'text': '이어 씀'}]}); assert not bad and real(q)[0].rows[5][5] == '이어 씀' and real(q)[0].rows[3][5].startswith('글 3'), w2

@pytest.mark.parametrize('kind', ['xls', 'cell8', 'html', 'xml', 'cell', 'xlsx_이름만xls'])
def test_run_can_read_every_kind(kind, box):
    """에이전트 코드는 형식을 몰라도 pandas·openpyxl로 INPUTS를 읽는다. 날짜와 숫자의 자료형도 지킨다."""
    p = MAKE[kind](box); clear(box, p); h = sha(p)
    o = go(p, 'import pandas as pd, openpyxl\ndf = pd.read_excel(INPUTS[0])\nassert len(df) == 12 and df["점수"].sum() == 912\n%sassert openpyxl.load_workbook(INPUTS[0]).active["B2"].value == df["성명"][0]\ndf[["점수"]].to_excel("점수.xlsx", index=False)' % ('' if kind == 'html' else 'assert str(df["생년월일"][1])[:10] == "2009-03-03", 1\n'))
    assert o['성공'] and o['결과 파일'] == ['점수.xlsx'] and sha(p) == h, o

def test_run_gets_csv_for_text(box):
    p = csv_xls(box); o = go(p, 'import pandas as pd\npd.read_csv(INPUTS[0], sep="\\t", encoding="cp949")[["점수"]].to_csv("a.csv", index=False)'); assert o['성공'], o
    s, _ = call('schema', {'path': str(p)}); assert 'CSV' in s['형식']

# ---------- 한셀이 저장한 파일 ----------
def test_hancell_2024_sample(box):
    """한셀 2024가 저장한 견본(경로·이름을 지운 사본): 접두사 x:, 묶인 서식, 숨긴 시트, 병합, 날짜."""
    p = box / '한셀 견본.cell'; shutil.copy(O.FIX / 'hancell2024.cell', p); t = zipfile.ZipFile(p); raw = b''.join(t.read(n) for n in t.namelist()); assert b'absPath' not in raw and b'Users' not in raw and b'<dc:creator></dc:creator>' in raw
    b = read(str(p)); assert b.kind == 'xlsx' and [x.hidden for x in b.sheets] == [False, False, False, True] and all(x.rows for x in b.sheets) and any(x.merges for x in b.sheets); assert hook('Read', {'file_path': str(p)}, box)[0]
    s, bad = call('schema', {'path': str(p)}); assert not bad and '한셀' in s['형식']; v, bad = call('view', {'path': str(p), 'sheet': 1}); assert not bad and '성명' in v['뺀 열'].values(), v
    row = v['자료'][0][0]; w, bad = call('write', {'path': str(p), 'sheet': 1, 'version': v['판본'], 'new_column': '세특 초안', 'items': [{'row': row, 'text': '가상 글'}]}); assert not bad and w['사본'].endswith('_작성본.cell') and '알림' not in w, w
    a, c = zipfile.ZipFile(p), zipfile.ZipFile(w['사본']); assert a.namelist() == c.namelist() and [n for n in a.namelist() if a.read(n) != c.read(n)] == ['xl/worksheets/sheet1.xml']
    assert read(w['사본']).sheets[0].rows[row][6] == '가상 글'; o = go(p, 'import openpyxl, datetime\nw = openpyxl.load_workbook(INPUTS[0])\nassert len(w.sheetnames) == 4 and isinstance(w.worksheets[0]["C3"].value, datetime.datetime)\nw.save("a.xlsx")'); assert o['성공'], o

def test_hancell_styles_keep_dates(box):
    """한셀이 묶어 저장한 서식을 하나로 세지 않으면 그 뒤 서식 번호가 밀려 날짜가 숫자로 읽힌다."""
    p = MAKE['cell'](box); assert real(p)[0].rows[3][2] == '2009-03-03'
    with pytest.raises(IndexError): load_workbook(io.BytesIO(p.read_bytes()))
    q = box / '한셀이 저장한.xlsx'; shutil.copy(p, q); assert go(q, 'import openpyxl, datetime\nassert isinstance(openpyxl.load_workbook(INPUTS[0]).active["C3"].value, datetime.datetime)\nopen("a.csv","w").write("a")')['성공']

@pytest.mark.parametrize('name', ['orders', 'csv-import'])
def test_old_hancell_files_match_their_xls_twin(name):
    """한셀 2020이 같은 내용을 옛 한셀 형식과 xls로 저장한 견본."""
    a, b = O.FIX / (name + '-native.cell'), O.FIX / (name + '-biff8.xls'); assert read(str(a)).kind == 'cell' and read(str(b)).kind == 'xls' and same(a, b) and sum(map(len, real(a)[0].rows.values())) > 20

def test_old_hancell_details(box):
    s = [x for x in real(O.FIX / 'formula-repeated.cell') if x.name == 'Formula Context'][0]; assert [s.rows[r][2] for r in (6, 7, 8, 9)] == ['6'] * 4 and 10 not in s.rows                 # 반복해 적은 줄(견본 설명과 같은 값)
    b = real(O.FIX / 'ledger-native.cell'); assert [x.hidden for x in b].count(True) == 1 and any(v == '12.5' for x in b for l in x.rows.values() for v in l.values()) and any('Reviewed in HanCell' in t for x in read(str(O.FIX / 'ledger-native.cell')).sheets for t in x.side)
    p = box / '잠긴.cell'; shutil.copy(O.FIX / 'protected-native.cell', p); o, bad = call('schema', {'path': str(p)}); assert bad and '암호' in o['멈춤'] and '한셀에서 열어' in o['멈춤'] and G.check_file(str(p)).block
    for f in ('orders-native.cell', 'ledger-native.cell'): d = tools.moved(str(O.FIX / f)); assert [[c.value for c in r] for r in load_workbook(io.BytesIO(d)).worksheets[0].iter_rows()]

# ---------- xlsx와 같은 판정 ----------
def sheets_of(p):
    wb = load_workbook(p, data_only=True); return {w.title: [list(r) for r in w.iter_rows(values_only=True)] for w in wb}, {w.title: [(m.min_row, m.min_col, m.max_row, m.max_col) for m in w.merged_cells.ranges] for w in wb}, [w.title for w in wb if w.sheet_state != 'visible']
def answers(p):
    s, _ = call('schema', {'path': str(p)}); out = [s['시트 목록']]
    for x in s['시트 목록']: v, bad = call('view', {'path': str(p), 'sheet': x['시트']}); v.pop('판본', 0); out.append(v)
    return out
@pytest.mark.parametrize('make', [f for f in S.ALL if f.__name__ not in ('cp949', 'form', 'no_header', 'comments')], ids=lambda f: f.__name__)
def test_same_answers_as_xlsx(make, box):
    p, secrets, _, _ = make(box); rows, merges, hid = sheets_of(p); want, verdict = answers(p), G.check_file(str(p)); assert verdict.block
    for q in (O.xls(box / 'a.xls', rows, merges, hid), O.cell8(box / 'b.cell', rows, merges, hid), O.hancell(p, box / 'c.cell')):
        got = answers(q); assert got == want, q.name; d = G.check_file(str(q)); assert (d.block, d.why, d.kinds) == (True, verdict.why, verdict.kinds), q.name; assert not [x for x in secrets if x in dump(got)]

def test_harmless_old_files_pass(box):
    for p in S.safe(box):
        if p.suffix != '.xlsx': continue
        rows, merges, hid = sheets_of(p)
        for q in (O.xls(box / 'a.xls', rows, merges), O.cell8(box / 'b.cell', rows, merges), O.web(box / 'c.xls', list(rows.values())), O.xml2003(box / 'd.xls', rows)): assert not hook('Read', {'file_path': str(q)}, box)[0], (p.name, q.name)

def test_notes_and_lists_are_seen(box):
    """칸이 아닌 자리(메모, HTML 표 밖의 글)에 있는 학생 정보도 xlsx처럼 막는다."""
    rows = [['물품', '수량'], ['삼각대', 3], ['마이크', 2]]; assert not G.check_file(str(O.web(box / 'a.xls', [rows]))).block; assert G.check_file(str(O.web(box / 'b.xls', [rows], title='<p>김도윤 학생이 빌려감 010-2345-6789</p>'))).block

# ---------- 새는 길 ----------
@pytest.mark.parametrize('kind', ['html', 'html_euckr', 'xml', 'csv_이름만xls'])
def test_text_inside_xls_does_not_leak(kind, box):
    """속이 글인 .xls는 검색과 @첨부로 내용이 그대로 나온다. 이진 xls와 달리 막아야 한다."""
    p = MAKE[kind](box); clear(box, p); (box / 'src').mkdir(); (box / 'src' / 'a.py').write_text('x = 1  # 활동 내용')
    for c in ('rg 활동 .', 'grep -rn 활동 .', 'grep 활동 명렬표.xls', 'rg -g "*.xls" 활동', 'rg -g "!*.csv" 활동', 'findstr 활동 명렬표.xls', 'cat 명렬표.xls', 'head -3 *.xls', 'less < 명렬표.xls', 'python3 -c "import pandas as pd; print(pd.read_html(\'명렬표.xls\'))"', 'python3 -c "print(open(\'명렬표.xls\').read())"'): assert G.check_shell(c, str(box)).block, c
    for c in ('rg -g "!*.xls" 활동', 'grep -rn --exclude="*.xls" 활동 .', 'grep -rn 활동 src', 'rg -l 활동', 'rg -t py 활동', 'ls -la', 'mv 명렬표.xls 새이름.xls', 'cp 명렬표.xls 백업.xls'): assert not G.check_shell(c, str(box)).block, c
    assert G.check_grep(None, None, 'content', str(box), pattern='활동').block and not G.check_grep(None, '!*.xls', 'content', str(box), pattern='활동').block and not G.check_grep(None, None, 'files_with_matches', str(box), pattern='활동').block
    for t in ('@명렬표.xls로 세특 써 줘', '@"명렬표.xls" 봐 줘'): assert hook('', {}, box, 'UserPromptSubmit', prompt=t)[0], t
    assert not hook('', {}, box, 'UserPromptSubmit', prompt='명렬표.xls로 세특 써 줘')[0]

@pytest.mark.parametrize('kind', ['xls', 'cell8', 'cell'])
def test_binary_files_and_everyday_work(kind, box):
    p = MAKE[kind](box); clear(box, p); n = p.name
    for c in ('rg 활동 .', 'grep -rn 활동 .', 'ls -la', 'cp %s 백업%s' % (n, p.suffix), 'mv %s 옮김/' % n, 'explorer.exe %s' % n, 'find . -name "*%s"' % p.suffix): assert not G.check_shell(c, str(box)).block, c
    for c in ('strings -el %s' % n, 'cat %s | iconv -f utf-16le' % n, 'python3 -c "import xlrd; print(xlrd.open_workbook(\'%s\').sheet_by_index(0).row_values(1))"' % n, 'cp %s 명렬표.zip' % n, 'cp %s 명렬표.html' % n, 'soffice --headless --convert-to csv %s --cat' % n, 'python3 -c "import xlrd,sys; print(xlrd.open_workbook(sys.argv[1]))"'): assert G.check_shell(c, str(box)).block, c
    if kind != 'cell': assert G.check_shell('grep -a 203 %s' % n, str(box)).block and G.check_shell('grep -ra 203 .', str(box)).block
    assert hook('', {}, box, 'UserPromptSubmit', prompt='@%s로 세특' % n)[0] == (kind != 'cell')                  # 한셀 새 형식은 압축돼 있어 xlsx와 같다

@pytest.mark.parametrize('kind', ['xls', 'cell8', 'html', 'xml', 'cell'])
@pytest.mark.parametrize('to', ['사본.txt', '사본', '사본.bak', '사본.csv', '사본.xlsx', '사본.cell', '사본.dat'])
def test_renamed_copies_stay_protected(kind, to, box):
    p = MAKE[kind](box); shutil.copy(p, box / to); assert G.check_file(str(box / to)).block, to; assert G.check_shell('cat %s' % to, str(box)).block

def test_git_looks_inside_xls(box, monkeypatch):
    p = MAKE['html'](box); run = lambda names: lambda base, args: list(names); (box / '.git').mkdir()
    for names, want in ((['명렬표.xls'], True), (['없어진.xls'], True), (['a.py'], False)): monkeypatch.setattr(G, '_git_run', run(names)); assert G.check_shell('git diff', str(box)).block is want, names
    O.xls(p, {'명렬표': ROSTER}); monkeypatch.setattr(G, '_git_run', run(['명렬표.xls'])); assert not G.check_shell('git diff', str(box)).block        # 이진 파일은 git이 내용을 내놓지 않는다

def test_verdicts_from_the_older_rules_are_forgotten(box, monkeypatch):
    """앞 판이 '읽지 못함'으로 기억해 둔 xls를 새 판이 다시 살핀다."""
    p = O.xls(box / '예산.xls', {'a': [['항목', '금액'], ['교구', 500], ['도서', 600]]}); monkeypatch.setattr(G, 'RULES', 1); monkeypatch.setattr(G, 'judge_path', lambda q: ('모름', ['x'])); assert G.check_file(str(p)).block
    monkeypatch.undo(); assert not G.check_file(str(p)).block

# ---------- 칸의 성질 ----------
def test_cell_kinds(box):
    """숫자 학번, 1904 날짜, 오류 값, 참거짓, 긴 글, 이모지, 병합, 빈 줄."""
    import xlwt
    wb = xlwt.Workbook(encoding='utf-8'); wb.dates_1904 = True; ws = wb.add_sheet('한글 시트'); long = '가나다 abc😀' * 1500
    for c, v in enumerate((20301, 20301.0, 0.1, 1e15, True, long, ' 앞뒤 ', '여러\n줄')): ws.write(3, c, v)
    ws.write(3, 8, 1.5, xlwt.easyxf(num_format_str='yyyy-mm-dd hh:mm')); ws.write_merge(5, 7, 0, 1, '병합'); ws.row(3).set_cell_error(9, 0x2A); p = box / 'a.xls'; wb.save(str(p))
    s = real(p)[0]; assert s.rows[4] == {0: '20301', 1: '20301', 2: '0.1', 3: '1000000000000000.0', 4: 'TRUE', 5: long, 6: '앞뒤', 7: '여러\n줄', 8: '1904-01-02 12:00', 9: '#N/A'} and s.merges == [(6, 0, 8, 1)] and s.rows[6] == {0: '병합'}
    w = load_workbook(io.BytesIO(tools.moved(str(p)))); x = w.active; assert w.epoch.year == 1904 and x['A4'].value == 20301 and x['E4'].value is True and x['F4'].value == long and x['I4'].value == datetime.datetime(1904, 1, 2, 12) and x['J4'].value == '#N/A' and [str(m) for m in x.merged_cells.ranges] == ['A6:B8']

def test_uncalculated_formulas_stop(box):
    """다른 프로그램이 쓴 수식은 값이 비어 있다. 학생 칸이면 조용히 빠뜨리지 않고 멈춘다."""
    p = O.xls(box / 'a.xls', {'명단': [['학번', '성명', '점수']] + [['="203"&"%02d"' % i, n, 50] for i, n in enumerate(S.NAMES, 1)]}); v, bad = call('view', {'path': str(p)}); assert bad and '계산' in v['멈춤']
    p = O.xls(box / 'b.xls', {'명단': [['학번', '성명', '점수', '합']] + [[S.SID[i], n, 50, '=C%d+1' % (i + 2)] for i, n in enumerate(S.NAMES)]}); v, bad = call('view', {'path': str(p)}); assert not bad and '계산된 값이 없는 수식' in dump(v['알림'])
    o, bad = call('write', {'path': str(p), 'version': v['판본'], 'column': 'D', 'items': [{'row': 2, 'text': 'x'}]}); assert bad and '수식' in o['멈춤']

def test_merged_log_and_hidden_sheet(box):
    rows = [['성명', '날짜', '누가기록']] + [[n if k == 0 else None, '2026-04-%02d' % (k + 1), S.T(k)] for n in S.NAMES[:5] for k in range(3)]; m = [(2 + 3 * i, 1, 4 + 3 * i, 1) for i in range(5)]
    for p in (O.xls(box / 'a.xls', {'기록': rows, '숨김': ROSTER}, {'기록': m}, ['숨김']), O.cell8(box / 'a.cell', {'기록': rows, '숨김': ROSTER}, {'기록': m}, ['숨김'])):
        v, bad = call('view', {'path': str(p), 'sheet': 1}); assert not bad and [x[1] for x in v['자료']] == [2 + i // 3 * 3 for i in range(15)], v
        s, _ = call('schema', {'path': str(p)}); assert s['시트 목록'][1]['숨긴 시트']; o, bad = call('write', {'path': str(p), 'sheet': 1, 'version': v['판본'], 'new_column': '초안', 'items': [{'row': 2, 'text': 'x'}]}); assert not bad and load_workbook(o['사본']).worksheets[1].sheet_state == 'hidden'

def test_html_layouts(box):
    """걸친 칸, 여러 표, 표 안의 표, 제목 줄, 빠진 닫는 표시."""
    p = box / 'a.xls'; p.write_text('<html><body><table><tr><td><table><tr><td colspan=3>2학년 3반</td></tr></table></td></tr></table><table><thead><tr><th rowspan="2">학번</th><th rowspan=2>성명</th><th colspan="2">점수</th></tr><tr><th>중간</th><th>기말</th></tr></thead>' + ''.join('<tr><td>%s<td>%s<td> 7%d <td><b>8</b>%d' % (S.SID[i], n, i % 9, i % 9) for i, n in enumerate(S.NAMES)) + '</table></body></html>', encoding='utf-8')
    b = real(p); assert len(b) == 2 and b[1].rows[1] == {0: '학번', 1: '성명', 2: '점수'} and b[1].rows[2] == {2: '중간', 3: '기말'} and b[1].rows[3] == {0: '20301', 1: '김민준', 2: '70', 3: '80'} and (1, 0, 2, 0) in b[1].merges
    v, bad = call('view', {'path': str(p), 'sheet': 2}); assert not bad and len(v['자료']) == 12 and v['열'] == {'C': '점수 / 중간', 'D': '점수 / 기말'}, v
    v, bad = call('view', {'path': str(p), 'link_sheet': 2}); assert bad                                          # 시트가 둘이면 고르게 한다

# ---------- 깨진 파일 ----------
@pytest.mark.parametrize('kind', ['xls', 'biff5', 'cell8', 'html', 'xml', 'cell', 'php'])
def test_cut_files_never_lose_students_quietly(kind, box):
    """어디서 잘려도 전부 읽거나 멈춘다. 일부만 읽고 넘어가지 않는다."""
    p = MAKE[kind](box); b = p.read_bytes(); full = [s.rows for s in real(p)]; q = box / ('잘림' + p.suffix); C = Counter()
    for n in sorted({*range(0, len(b), max(1, len(b) // 150)), *range(max(0, len(b) - 40), len(b))}):
        q.write_bytes(b[:n]); C['모두'] += 1
        try: got = [s.rows for s in real(q)]
        except Unreadable as e: assert len(str(e)) < 60 and not any(x in str(e) for x in S.NAMES); C['멈춤'] += 1; continue
        assert got == full or got in ([], [{}]) and n < 8, (n, len(b))
    assert C['멈춤'] > .5 * C['모두']

@pytest.mark.parametrize('kind', ['xls', 'biff5', 'cell8', 'cell', 'html', 'xml'])
def test_damaged_files_do_not_hang_or_echo(kind, box):
    """아무 데나 망가뜨려도 멈춤·예외 원문·값 노출이 없다."""
    import random
    p = MAKE[kind](box); b = p.read_bytes(); R = random.Random(5); q = box / ('망가짐' + p.suffix); t = time.time()
    for _ in range(150):
        x = bytearray(b)
        for _ in range(R.choice((1, 3, 30))): x[R.randrange(len(x))] = R.randrange(256)
        q.write_bytes(x); o, bad = call('schema', {'path': str(q)}); assert '도구 안에서 오류' not in dump(o), o
        if bad: assert not any(n in dump(o) for n in S.NAMES)
    assert time.time() - t < 60

def test_other_documents_named_xls(box):
    """엑셀이 아닌 것, 암호, 아주 옛 형식, 웹 보관 파일은 막고 쉬운 말로 알린다."""
    O._ole(b'\0' * 5000, box / '한글문서.xls', 'WordDocument'); (box / '보관.xls').write_bytes(b'MIME-Version: 1.0\r\nContent-Type: multipart/related; boundary="x"\r\n\r\n--x\r\n'); (box / '엑셀4.xls').write_bytes(b'\x09\x04\x06\x00\x00\x00\x10\x00\x00\x00' + bytes(60)); (box / '나뉜 웹.xls').write_text('<html><frameset><frame src="a.files/sheet001.htm"></frameset></html>'); (box / '이진.cell').write_bytes(zipped({'xl/workbook.bin': b'x'})); (box / '빈.xls').write_bytes(b'')
    for n, word in (('한글문서.xls', '엑셀이 아닌'), ('보관.xls', '웹 보관'), ('엑셀4.xls', '옛 형식'), ('나뉜 웹.xls', '웹 문서'), ('이진.cell', '이진')):
        o, bad = call('schema', {'path': str(box / n)}); assert bad and word in o['멈춤'] and 'xlsx' in o['멈춤'], (n, o); assert hook('Read', {'file_path': str(box / n)}, box)[0], n; o, bad = call('run', {'paths': [str(box / n)], 'code': 'x = 1'}); assert bad and word in o['멈춤']
    assert not G.check_file(str(box / '빈.xls')).block
def zipped(files):
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w') as z: [z.writestr(k, v) for k, v in files.items()]
    return f.getvalue()

def test_big_old_files_in_time(box):
    rows = [['학번', '성명'] + ['과목%d' % i for i in range(10)]] + [[20000 + i, S.NAMES[i % 12]] + [i % 100] * 10 for i in range(8000)]
    for p in (O.xls(box / 'a.xls', {'a': rows}), O.cell8(box / 'a.cell', {'a': rows}), O.web(box / 'b.xls', [rows])):
        t = time.time(); assert hook('Read', {'file_path': str(p)}, box)[0]; a = time.time() - t; t = time.time(); hook('Read', {'file_path': str(p)}, box); b = time.time() - t; print(p.name, '%.1f초, 다시 %.2f초' % (a, b)); assert a < 15 and b < 2

def test_light_hook_does_not_load_this_module():
    """xls와 관계없는 명령에서는 이 모듈을 부르지 않는다(훅 시간)."""
    import subprocess, sys
    assert subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, %r); sys.dont_write_bytecode = True; from stg import guard, tools; sys.exit("stg.legacy" in sys.modules or "html.parser" in sys.modules)' % str(PLUGIN)]).returncode == 0

def test_first_visible_sheet_opens():
    """첫 시트가 숨긴 시트여도 엑셀에서 보이는 시트가 열린다. (2026-12-26 엑셀 화면에서 숨긴 시트가 떠서 고침)"""
    w = load_workbook(io.BytesIO(tools.moved(str(O.FIX / 'ledger-native.cell')))); assert w.worksheets[0].sheet_state == 'hidden' and w.active.sheet_state == 'visible'
