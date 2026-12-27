"""2026-12-26 독립 검토에서 나온 xls·한셀 지적의 회귀 시험. 이름·번호는 모두 지어낸 것이다."""
import datetime, itertools, json, re, shutil, time, zipfile
from struct import pack
import pytest
pytest.importorskip('xlwt')
import oldfiles as O, shapes as S
from openpyxl import Workbook, load_workbook
from conftest import hook
from stg import guard as G, legacy, reader, tools
from stg.reader import Unreadable, read, sniff
from stg.service import call
from test_oldfiles import ROSTER, SECRET, csv_xls, dump, real
from test_run import go

ROWS = [[S.SID[i], n, 70 + i, S.T(i)] for i, n in enumerate(S.NAMES)]
TABLE = '<table border="1">\r\n<tr><th>학번</th><th>성명</th><th>점수</th><th>활동 내용</th></tr>\r\n' + ''.join('<tr>%s</tr>\r\n' % ''.join('<td>%s</td>' % v for v in r) for r in ROWS) + '</table>'

# ---------- 1. 시간 ----------
LONG = {'주소 목록': b'https://example.com/page/1\r\n', '파일 경로': b'C:\\Users\\user\\docs\\file.hwp\r\n', '시각 기록': b'09:01:00 INFO start\r\n', '설정': b'name: value\r\n', '빈 값': b'a:\r\n', '쌍점만': b':', '줄 끝만': b'\r\n', '빈칸': b' ', '꺾쇠': b'<', '꺾쇠 글자': b'<a', '접두사': b'<a:', '표 시작': b'<table', '느낌표': b'<!--', '물음표': b'<?xml ', 'MIME': b'MIME-Version: 1.0\r\n', 'MIME 비슷': b'MIME-Version', '이름과 줄': b'x-y:\r', '큰따옴표': b'"', '대괄호': b'[', '쉼표': b',', '한글': '가'.encode('cp949'), '묶음': b'<mc:AlternateContent ', '묶음2': b'<mc:AlternateContent><mc:Fallback>', '통합 문서': b'<a:Workbook'}
@pytest.mark.parametrize('name', LONG)
def test_repeated_text_is_sniffed_in_linear_time(name, box):
    """같은 글이 되풀이되는 큰 파일에서도 형식 가리기가 길이에 비례하는 시간에 끝난다."""
    for end in (b'', b'\r\n', b'<table>', b'>'):
        b = LONG[name] * (3_000_000 // len(LONG[name])) + end
        for f in (sniff, tools._unwrap, lambda x: reader.date_code(x[:300000].decode('latin-1'))): t = time.process_time(); f(b); assert time.process_time() - t < 2, (name, end, f)

def test_every_new_pattern_is_linear():
    """모듈에 있는 정규식을 모두 꺼내, 되풀이되는 글에서 길이를 네 배로 늘려도 시간이 그 언저리로만 느는지 본다."""
    rx = [v for m in (reader, legacy) for v in vars(m).values() if isinstance(v, re.Pattern)] + [tools._ALT]; assert len(rx) >= 5
    def cost(p, x): t = time.perf_counter(); p.search(x); sum(1 for _ in itertools.islice(p.finditer(x), 10 ** 6)); return time.perf_counter() - t
    for p, piece in itertools.product(rx, LONG.values()):
        a, b = (piece * (n // len(piece)) for n in (50_000, 200_000)); a, b = (a, b) if isinstance(p.pattern, bytes) else (a.decode('latin-1'), b.decode('latin-1')); slow = cost(p, b); assert slow < .5 or slow < 8 * cost(p, a), (p.pattern, piece)

@pytest.mark.parametrize('name', ['links.txt', '파일목록.txt', 'log.out', '.clang-format'])
def test_crlf_text_files_do_not_stall_the_hook(name, box):
    line = {'links.txt': 'https://example.com/page/%d', '파일목록.txt': 'C:\\Users\\user\\docs\\file%d.hwp', 'log.out': '09:%02d:00 INFO start', '.clang-format': 'Option%d: true'}[name]; (box / name).write_bytes(''.join(line % i + '\r\n' for i in range(60)).encode()); t = time.time()
    assert hook('Read', {'file_path': str(box / name)}, box) == (False, '') and not hook('Bash', {'command': 'cat "%s"' % name}, box)[0] and not hook('', {}, box, 'UserPromptSubmit', prompt='@%s 요약' % name)[0]; assert time.time() - t < 20

@pytest.mark.parametrize('piece', ['<a', '<', '<!--', '<![', '</a ', '&', '<style>', '<td a="', '<table><tr><td>'])
def test_odd_html_ends_in_time(piece, box):
    p = box / 'a.xls'; p.write_text('<table><tr><td>' + piece * (1_500_000 // len(piece)) + '</table>'); t = time.process_time(); G.check_file(str(p)); assert time.process_time() - t < 30

def test_long_prompts_and_code_are_fast(box):
    for t in ('@' + '.' * 1_000_000, '@a' * 500_000, '@' + '.xls' * 250_000, '@"' * 300_000, '{' * 300_000 + '.cell'): a = time.process_time(); G.check_prompt(t, str(box)); assert time.process_time() - a < 5, t[:8]
    a = time.process_time(); G.check_shell('python -c "' + "print(f'{ws.cell(1)}');" * 20000 + '"', str(box)); assert time.process_time() - a < 15

# ---------- 2. 확실하지 않으면 막음 ----------
HEADS = {'h3': '<h3>2학년 3반 명렬표</h3>', 'center': '<center><b>명렬표</b></center>', 'script': '<script>var a = "<table>";</script>', 'title': '<title>명단</title>', 'p': '<p>명렬표</p>', 'font': '<font size=2>', 'br': '<br>', '글자': '2학년 3반 명렬표<br>', '쉼표 든 글': '2학년, 3반, 명렬표, 2026<br>\r\n', 'nbsp': '&nbsp;', '빈 줄 많음': '\r\n' * 5000, '긴 머리': '<!-- ' + 'x' * 9000 + ' -->', '조건문': '<![if gte mso 9]>', '처음 보는 것': '<zzz>'}
@pytest.mark.parametrize('enc', ['utf-8', 'cp949', 'utf-16'])
@pytest.mark.parametrize('head', HEADS)
def test_any_html_head_is_still_a_table(head, enc, box):
    p = box / '명렬표.xls'; p.write_bytes((HEADS[head] + TABLE).encode(enc)); assert G.check_file(str(p)).block and G.check_shell('cat 명렬표.xls', str(box)).block and G.check_shell('grep -rn 토론 .', str(box)).block and G.check_grep(None, None, 'content', str(box), None, '토론').block and G.check_prompt('@명렬표.xls 정리', str(box)).block
    v, bad = call('view', {'path': str(p)}); assert not bad and len(v['자료']) == 12 and not [x for x in SECRET if x in dump(v)]

def test_text_we_cannot_name_is_blocked(box):
    """표 확장자인데 무엇인지 확실하지 않은 글은 '통과'가 아니라 '모름'이다."""
    who = [dict(zip(('학번', '성명', '점수'), r)) for r in ROWS]
    for n, t in {'json': json.dumps(who, ensure_ascii=False), 'json 여러 줄': json.dumps(who, ensure_ascii=False, indent=1), 'json 줄마다': '\n'.join(json.dumps(x, ensure_ascii=False) for x in who), 'xml': '<list>' + ''.join('<s no="%s">%s</s>' % tuple(r[:2]) for r in ROWS) + '</list>', '줄글': '\n'.join('%s 학생은 %s' % (r[1], r[3]) for r in ROWS), '이름만': '\n'.join(S.NAMES), 'div로 만든 표': ''.join('<div><span>%s</span><span>%s</span></div>\n' % tuple(r[:2]) for r in ROWS), 'tr만': '<tr><td>20301<td>김민준</tr>', '빈칸 정렬': '\n'.join('%-8s %-6s %3d' % tuple(r[:3]) for r in ROWS)}.items():
        for e in ('.xls', '.cell', '.xlsx'):
            p = box / ('a' + e); p.write_text(t, encoding='utf-8'); d = G.check_file(str(p)); assert d.block, (n, e); assert not [x for x in S.NAMES if x in dump([d.why, d.kinds, call('schema', {'path': str(p)})[0]])], n; p.unlink()

def test_real_csv_named_xls_still_works(box):
    """진짜 CSV·TSV는 이름이 xls여도 그대로 읽는다."""
    head = ['학번', '성명', '점수', '활동 내용']; line = lambda sep, rows: '\r\n'.join(sep.join('' if v is None else str(v) for v in r) for r in rows)
    cases = {'탭': line('\t', [head] + ROWS), '쉼표': line(',', [head] + ROWS), '쌍반점': line(';', [head] + ROWS), '제목 줄': '2학년 3반 명렬표\r\n담임 문서윤\r\n\r\n' + line('\t', [head] + ROWS), '대괄호 제목': '[2-3반] 명렬표\r\n' + line('\t', [head] + ROWS), '학생 둘': '명렬표\r\n\r\n' + line('\t', [head] + ROWS[:2]), '뒤 빈칸 생략': line('\t', [head] + [r[:4 - i % 3] for i, r in enumerate(ROWS)]), '표시가 든 칸 없는 따옴표': line(',', [head] + [r[:3] + ['"쉼표, 줄\n바꿈"'] for r in ROWS]), '빈칸 많은 표': line(',', [head] + [r[:2] + [None, None] for r in ROWS])}
    for (n, t), enc in itertools.product(cases.items(), ('cp949', 'utf-8-sig', 'utf-16')):
        p = box / 'a.xls'; p.write_bytes(t.encode(enc)); s, bad = call('schema', {'path': str(p)}); assert not bad and 'CSV' in s['형식'], (n, enc, s); assert G.check_file(str(p)).block, (n, enc); v, bad = call('view', {'path': str(p)}); assert not bad and len(v['자료']) == (2 if n == '학생 둘' else 12), (n, v); p.unlink()
    p = box / '예산.xls'; p.write_bytes(line('\t', [['항목', '금액'], ['교구', 500], ['도서', 600]]).encode('cp949')); assert not G.check_file(str(p)).block; (box / '빈.xls').write_bytes(b'\r\n'); assert not G.check_file(str(box / '빈.xls')).block

def test_csv_with_markup_inside_cells(box):
    """칸 안에 표시가 든 진짜 CSV는 CSV로 읽는다."""
    p = box / '게시글.csv'; p.write_text('번호,본문\n' + ''.join('%d,"공지 <table><tr><td>%d</td></tr></table>"\n' % (i, i) for i in range(9)), encoding='utf-8'); assert read(str(p)).kind == 'csv' and not G.check_file(str(p)).block

# ---------- 3. '#'으로 시작하는 시트 ----------
def test_sheet_names_starting_with_hash(box):
    rows = {'명렬표': ROSTER, '#2반': ROSTER, '#메모·글상자': ROSTER}; p = O.xls(box / 'a.xls', rows); c = O.cell8(box / 'b.cell', rows); x = S.book(box / 'c.xlsx', rows)
    for q in (p, c, x):
        s, _ = call('schema', {'path': str(q)}); assert len(s['시트 목록']) == 3 and s['시트 목록'][1]['자료 줄'], q.name; v, _ = call('view', {'path': str(q), 'sheet': 2}); assert len(v['자료']) == 12
        w, bad = call('write', {'path': str(q), 'sheet': 2, 'version': v['판본'], 'new_column': '세특', 'items': [{'row': 2, 'text': '글'}]}); assert not bad, w; b = load_workbook(w['사본']); assert b.sheetnames == list(rows) and b['#2반']['F2'].value == '글' and b['명렬표']['F2'].value is None and b['#메모·글상자']['B2'].value == '김민준'
    q = O.xls(box / 'd.xls', {'예산': [['항목', '금액'], ['교구', 500]], '#숨긴 반': ROSTER}); assert G.check_file(str(q)).block

# ---------- 4. 깨진 글자 ----------
def test_broken_letters_are_not_written_back(box):
    cut = '발표를 맡음'.encode('cp949')[:-1]; html = O.web(box / 'a.xls', [ROSTER], 'cp949').read_bytes().replace(S.T(0).encode('cp949'), cut); xml = O.xml2003(box / 'b.xls', {'명렬표': ROSTER}).read_bytes().decode().encode('cp949').replace(S.T(0).encode('cp949'), cut); b5 = O.biff5(box / 'c.xls', ROSTER).read_bytes()
    t = S.T(0).encode('cp949'); b5 = b5.replace(t, t[:-2] + b'\xb8<')                                                # 끝 글자의 반쪽 뒤에 다른 글자가 온다
    for n, b in (('a.xls', html), ('b.xls', xml), ('c.xls', b5)):
        p = box / n; p.write_bytes(b); s, bad = call('schema', {'path': str(p)}); assert not bad and '깨진 글자' in s['형식'], (n, s); v, bad = call('view', {'path': str(p)}); assert not bad; before = set(box.iterdir())
        w, bad = call('write', {'path': str(p), 'version': v['판본'], 'new_column': '세특', 'items': [{'row': 3, 'text': 'x'}]}); assert bad and '깨진 글자' in w['멈춤'] and set(box.iterdir()) == before, (n, w)

# ---------- 5·6. 평소 작업 ----------
TH = lambda head, rows: '<!doctype html><html><head><title>Docs</title></head><body><h1>문서</h1><table><tr>%s</tr>%s</table><footer>문의 02-123-4567 help@example.com</footer></body></html>' % (''.join('<th>%s</th>' % x for x in head), ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % x for x in r) for r in rows))
PAGES = {'기여자': TH(['이름', '역할', 'GitHub'], [[n, '개발', 'dev%d' % i] for i, n in enumerate(S.NAMES[:6])]), 'API': TH(['Name', 'Type', 'Description'], [['id', 'int', '식별자'], ['title', 'string', '제목']]), 'props': TH(['Name', 'Default'], [['Anna Smith', 'x'], ['John Miller', 'y']]), '연락처': TH(['담당', '전화'], [['교무실', '031-123-4567'], ['행정실', '031-123-4568']]), '인물': TH(['연도', '인물'], [[1910 + i, n] for i, n in enumerate(['안중근', '윤봉길', '이봉창', '김구', '신채호'])]), '메일': TH(['From', 'a@example.com'], [['To', 'b@example.com']])}
@pytest.mark.parametrize('page', PAGES)
def test_saved_web_pages_are_not_blocked(page, box):
    """txt·확장자 없음·out·tmp로 저장해 둔 웹 문서는 사람 이름이나 전화번호가 있어도 전처럼 지나간다."""
    for e in ('.txt', '', '.out', '.tmp', '.bak', '.dat', '.html'): p = box / ('page' + e); p.write_text(PAGES[page], encoding='utf-8'); assert not G.check_file(str(p)).block, e; assert not G.check_shell('cat page%s' % e, str(box)).block

def test_renamed_student_pages_are_still_blocked(box):
    for t in (TABLE, HEADS['글자'] + TABLE, TH(['번호', '성명', '점수'], [[i + 1, n, 70] for i, n in enumerate(S.NAMES)])):
        for e in ('.txt', '', '.out', '.tmp', '.xls.bak'): p = box / ('page' + e); p.write_text(t, encoding='utf-8'); assert G.check_file(str(p)).block, (e, t[:40]); p.unlink()

LINES = ["print(f'{ws.cell(r, 1).value}: {ws.cell(r, 2).value}')", "print(f'금액 {ws.cell(r, 2).value}')", "print(f'r{r} {ws.cell(row=r, column=2).value}')", 'print(f"{wb.active.cell(r, 1).value!r:>10}")', "x = f'{row.cell}'"]
def test_cell_method_is_not_a_file(box):
    """f-string 속의 ws.cell(…)은 한셀 파일 이름이 아니다."""
    wb = Workbook(); ws = wb.active; [ws.append(r) for r in (['항목', '금액'], ['교구', 500], ['도서', 600])]; wb.save(box / 'budget.xlsx')
    for line in LINES:
        code = "import openpyxl\nwb = openpyxl.load_workbook('budget.xlsx')\nws = wb.active\nfor r in range(1, 4):\n    %s\n" % line; (box / 'report.py').write_text(code, encoding='utf-8')
        for c in ('python report.py', "python - <<'E'\n%sE" % code): d = G.check_shell(c, str(box)); assert not d.block, (line, d.why)
    S.plain(box)
    for c in ("python -c \"import pandas as pd; n='명렬표'; print(pd.read_excel(f'{n}.xlsx'))\"", 'cat {명렬표.xlsx,budget.xlsx}', "python -c \"import pandas as pd,sys; print(pd.read_excel(f'{sys.argv[1]}/없는것.xls'))\" a"): assert G.check_shell(c, str(box)).block, c

# ---------- 7·8·9. 새는 길 ----------
def test_git_prints_binary_files_too(box, monkeypatch):
    (box / '.git').mkdir(); O.xls(box / '명렬표.xls', {'명렬표': ROSTER}); O.cell8(box / '명렬표.cell', {'명렬표': ROSTER}); O.xls(box / '예산.xls', {'a': [['항목', '금액'], ['교구', 500]]}); names = ['명렬표.xls', '명렬표.cell']; monkeypatch.setattr(G, '_git_run', lambda base, args: list(names))
    for c in ('git show HEAD:명렬표.xls', 'git show HEAD~1:./명렬표.xls | strings', 'git cat-file -p HEAD:명렬표.xls', 'git cat-file blob HEAD:명렬표.cell | strings -el', 'git show HEAD:없어진.xls', 'git diff --text -- 명렬표.xls', 'git diff -a', 'git log -p --text', 'git show -a HEAD', 'git grep -a 203'): assert G.check_shell(c, str(box)).block, c
    for c in ('git diff', 'git log -p', 'git show HEAD', 'git show HEAD:예산.xls', 'git diff --stat --text', 'git add 명렬표.xls', 'git grep 203'): assert not G.check_shell(c, str(box)).block, c

@pytest.mark.parametrize('name', ['명렬표.xlsx', '명렬표.xlsm', '명렬표.cell', '명렬표.ods'])
def test_text_under_any_table_name_is_found_by_search(name, box):
    (box / name).write_text(TABLE, encoding='utf-8'); (box / 'a.py').write_text('토론 = 1')
    for c in ('grep -rn 토론 .', 'rg 토론', 'rg -g "*%s" 토론' % name[3:], 'grep 토론 %s' % name): assert G.check_shell(c, str(box)).block, c
    assert G.check_grep(None, None, 'content', str(box), None, '토론').block and G.check_prompt('@%s 정리' % name, str(box)).block; assert not G.check_shell('grep -rn 토론 a.py', str(box)).block

def test_real_xlsx_does_not_stop_a_search(box):
    S.plain(box)
    for c in ('grep -rn 토론 .', 'rg 토론', 'rg -E euc-kr 토론', 'rg -g "*.xlsx" 토론'): assert not G.check_shell(c, str(box)).block, c
    assert not G.check_prompt('@명렬표.xlsx 정리', str(box)).block

def test_searches_that_open_binary_files(box):
    O.xls(box / 'a.xls', {'명렬표': ROSTER})
    for c in ('grep --binary-files=text 203 a.xls', 'grep -r --binary-files text 203 .', 'grep -a 203 a.xls', 'rg -a 203', 'rg -E utf-16le 토론', 'rg --encoding=UTF-16LE 토론 a.xls'): assert G.check_shell(c, str(box)).block, c
    for c in ('grep --binary-files=without-match 203 a.xls', 'grep -r 203 .', 'rg 203', 'rg -E euc-kr 토론'): assert not G.check_shell(c, str(box)).block, c

def _biff8(path, body):
    rec = lambda i, b: pack('<HH', i, len(b)) + b; bof = lambda dt: rec(0x809, pack('<4HII', 0x600, dt, 0x1FD8, 0x07CD, 0, 0x0306)); name = '명단'.encode('utf-16-le'); head = bof(5) + rec(0x42, pack('<H', 1200)) + rec(0xE0, bytes(20)); at = len(head) + 4 + 8 + len(name) + 4
    return O._ole((head + rec(0x85, pack('<IBBBB', at, 0, 0, 2, 1) + name) + rec(0x0A, b'') + bof(0x10) + body + rec(0x0A, b'')).ljust(4096, b'\0'), path)
def test_formula_text_that_went_missing_is_reported(box):
    """결과 글이 와야 할 자리에 없는 수식은 빈칸으로 넘기지 않는다."""
    rec = lambda i, b: pack('<HH', i, len(b)) + b; label = lambda r, c, s: rec(0x204, pack('<HHHHB', r, c, 0, len(s), 1) + s.encode('utf-16-le')); fml = lambda r, c: rec(0x06, pack('<HHH', r, c, 0) + b'\0\0\0\0\0\0\xff\xff' + pack('<HIH', 0, 0, 3) + b'\x1e\x01\x00'); text = lambda s: rec(0x207, pack('<HB', len(s), 1) + s.encode('utf-16-le'))
    head = label(0, 0, '학번') + label(0, 1, '성명') + label(0, 2, '활동 내용'); row = lambda r, name: label(r, 0, S.SID[r]) + name + label(r, 2, S.T(r))
    ok = _biff8(box / 'ok.xls', head + row(1, fml(1, 1) + text('김민준')) + row(2, fml(2, 1) + rec(0x4BC, bytes(10)) + text('이서연'))); assert real(ok)[0].rows[2][1] == '김민준' and real(ok)[0].rows[3][1] == '이서연' and not real(ok)[0].pending
    for tail in (row(2, fml(2, 1)), row(2, label(2, 1, '이서연')) + fml(3, 1)):
        p = _biff8(box / 'a.xls', head + row(1, fml(1, 1) + text('김민준')) + tail); assert len(real(p)[0].pending) == 1; v, bad = call('view', {'path': str(p)}); assert bad and '계산' in v['멈춤'], v
    p = _biff8(box / 'b.xls', head + label(1, 0, '20301') + label(1, 1, '김민준') + fml(1, 2) + label(2, 0, '20302') + label(2, 1, '이서연') + label(2, 2, '글')); v, bad = call('view', {'path': str(p)}); assert not bad and '계산된 값이 없는 수식' in dump(v['알림'])

def test_code_page_is_decided_for_the_whole_file(box):
    """서유럽 코드로 잘못 적힌 엑셀 95 파일에서 똠·쀼 같은 확장 한글이 든 칸만 깨지지 않는다."""
    rows = [['학번', '성명'], [20301, '김민준'], [20302, '이똠방'], [20303, '박쀼리']]
    for cp in (1252, None, 949): assert [r.get(1) for r in real(O.biff5(box / 'a.xls', rows, cp))[0].rows.values()] == ['성명', '김민준', '이똠방', '박쀼리'], cp
    for enc in ('cp949', 'utf-8'): assert [r.get(1) for r in real(O.php(box / 'b.xls', rows, enc))[0].rows.values()] == ['성명', '김민준', '이똠방', '박쀼리']
    west = [['Name', 'Ort'], ['Müller', 'Köln'], ['Ägypten', 'Ätna'], ['José García', 'Málaga']]; p = O.biff5(box / 'c.xls', [['a', 'b']] * 4, 1252); b = p.read_bytes()
    import oldfiles; keep = str.encode; s = ''.join; body = lambda r, c, v: pack('<6H', 0x204, 8 + len(v), r, c, 0, len(v)) + v; raw = pack('<6H', 0x809, 8, 0x500, 0x10, 0, 0) + pack('<HHH', 0x42, 2, 1252) + b''.join(body(i, j, v.encode('cp1252')) for i, l in enumerate(west) for j, v in enumerate(l)) + pack('<HH', 0x0A, 0); p.write_bytes(raw); assert [list(l.values()) for l in real(p)[0].rows.values()] == west

def test_row_repeats_do_not_explode(box):
    """몇 KB짜리 옛 한셀 파일이 칸 수백만 개로 불어나지 않는다."""
    def bomb(n):
        keep = O._ole; x = pack('<HHII', 0xB002, 8, 1, n); eof = pack('<HH', 0x0A, 0)
        def patched(stream, path, name=None): s = stream.rstrip(b'\0') + bytes(3); assert s.endswith(eof); return keep((s[:-4] + x + eof).ljust(4096, b'\0'), path, name)
        O._ole = patched
        try: return O.cell8(box / 'a.cell', {'가': [['학번', '성명', '점수'], [20301, '김민준', 80]]})
        finally: O._ole = keep
    p = bomb(1048575); t = time.process_time(); assert G.check_file(str(p)).block and time.process_time() - t < 3
    with pytest.raises(Unreadable): read(str(p))
    assert len(real(bomb(5000))[0].rows) == 5001

def test_styles_without_fallback_keep_their_place(box):
    """표준판이 없는 묶음도 서식 하나로 남아 번호가 밀리지 않는다."""
    s = b'<x:cellXfs><mc:AlternateContent xmlns:mc="m"><mc:Choice Requires="hs"><x:xf a="1"/></mc:Choice></mc:AlternateContent><mc:AlternateContent xmlns:mc="m"><mc:Choice Requires="hs"><x:xf a="2"/></mc:Choice><mc:Fallback><x:xf b="2"/></mc:Fallback></mc:AlternateContent><x:xf a="3"/></x:cellXfs>'
    assert tools._unwrap(s) == b'<x:cellXfs><x:xf a="1"/><x:xf b="2"/><x:xf a="3"/></x:cellXfs>'; assert tools._unwrap(b'<a><mc:AlternateContent>') == b'<a><mc:AlternateContent>'

def test_form_values_inside_cells(box):
    p = box / 'a.xls'; p.write_text('<table><tr><td>학번<td>성명<td>점수</tr>' + ''.join('<tr><td>%s<td><input type=text value="%s"><input type=hidden value="z"><td>5</tr>' % (S.SID[i], n) for i, n in enumerate(S.NAMES)) + '</table>', encoding='utf-8'); assert real(p)[0].rows[2] == {0: '20301', 1: '김민준', 2: '5'}
