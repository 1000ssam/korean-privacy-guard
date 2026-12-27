import csv, hashlib, json, zipfile, pytest
import shapes as S
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.chart import BarChart, Reference
from stg.service import call
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

def ver(p): return call('schema', {'path': str(p)})[0]['판본']

def test_write_maps_by_row_not_by_order(box):
    p, *_ = S.title(box); h = sha(p); items = [{'row': r, 'text': '세특 %d & <굵게> "따옴표"\n둘째 줄' % r} for r in (16, 5, 9)]
    o, bad = call('write', {'path': str(p), 'version': ver(p), 'new_column': '세특 초안', 'items': items}); assert not bad, o
    assert sha(p) == h and o['사본'] != str(p); ws = load_workbook(o['사본']).active; src = load_workbook(p).active
    assert ws['F4'].value == '세특 초안'
    for r in range(1, src.max_row + 1):
        assert [c.value for c in ws[r]][:5] == [c.value for c in src[r]][:5]
        assert ws.cell(r, 6).value == ({4: '세특 초안'} | {i['row']: i['text'] for i in items}).get(r)
    assert not any(n in json.dumps(o, ensure_ascii=False) for n in S.NAMES)

def test_existing_column_keeps_format_and_parts(box):
    p = box / '서식.xlsx'; S.book(p, {'표': [['번호', '성명', '점수', '세특']] + [[i + 1, n, 50 + i, None] for i, n in enumerate(S.NAMES)], '다른 시트': [['가', '나'], [1, 2]]}); wb = load_workbook(p); ws = wb['표']
    for r in range(1, 14): ws.cell(r, 4).fill = PatternFill('solid', fgColor='FFFF00'); ws.cell(r, 2).font = Font(bold=True)
    ch = BarChart(); ch.add_data(Reference(ws, min_col=3, min_row=1, max_row=13)); ws.add_chart(ch, 'H2'); ws['C15'] = '=SUM(C2:C13)'; ws.column_dimensions['B'].width = 33; wb.save(p)
    o, bad = call('write', {'path': str(p), 'sheet': 1, 'version': ver(p), 'column': 'D', 'items': [{'row': 4, 'text': '글'}]}); assert not bad, o
    a, b = zipfile.ZipFile(p), zipfile.ZipFile(o['사본']); assert a.namelist() == b.namelist(); diff = [n for n in a.namelist() if a.read(n) != b.read(n)]; assert diff == ['xl/worksheets/sheet1.xml']
    w = load_workbook(o['사본'])['표']; assert w['D4'].value == '글' and w['D4'].fill.fgColor.rgb == '00FFFF00' and w['C15'].value == '=SUM(C2:C13)' and w.column_dimensions['B'].width == 33
    o2, bad = call('write', {'path': str(p), 'sheet': 1, 'version': ver(p), 'column': 'C', 'items': [{'row': 4, 'text': '글'}]}); assert bad and '이미' in o2['멈춤']

@pytest.mark.parametrize('kind', ['xlsx', 'csv'])
def test_stops_when_source_changed_or_sorted(box, kind):
    rows = [['학번', '성명', '활동 내용']] + [[S.SID[i], n, S.T(i)] for i, n in enumerate(S.NAMES)]
    def save(rs):
        if kind == 'xlsx': return S.book(box / 'a.xlsx', {'Sheet1': rs})
        with open(box / 'a.csv', 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows(rs)
        return box / 'a.csv'
    p = save(rows); v = ver(p); before = set(box.iterdir()); save([rows[0]] + rows[:0:-1])                        # 학생 순서를 뒤집음
    o, bad = call('write', {'path': str(p), 'version': v, 'new_column': '세특', 'items': [{'row': 2, 'text': 'x'}]}); assert bad and '판본' in o['멈춤'] and set(box.iterdir()) == before

def test_append_and_guard_user_edits(box):
    p, *_ = S.plain(box); v = ver(p); base = {'path': str(p), 'version': v, 'new_column': '세특'}
    a, _ = call('write', {**base, 'items': [{'row': 2, 'text': '하나'}]}); b, bad = call('write', {**base, 'append_to': a['사본'], 'items': [{'row': 3, 'text': '둘'}]}); assert not bad and b['사본'] == a['사본'], b
    ws = load_workbook(a['사본']).active; assert [ws.cell(r, 5).value for r in (1, 2, 3, 4)] == ['세특', '하나', '둘', None]
    assert call('write', {**base, 'append_to': a['사본'], 'items': [{'row': 2, 'text': '다시'}]})[1]
    wb = load_workbook(a['사본']); wb.active['E4'] = '사용자가 고침'; wb.save(a['사본']); h = sha(a['사본'])
    o, bad = call('write', {**base, 'append_to': a['사본'], 'items': [{'row': 5, 'text': '셋'}]}); assert bad and sha(a['사본']) == h
    assert call('write', {**base, 'append_to': str(p), 'items': [{'row': 5, 'text': '셋'}]})[1]
    c, _ = call('write', {**base, 'items': [{'row': 2, 'text': '새 사본'}]}); assert c['사본'] != a['사본']

def test_rejects_bad_rows_and_identity_columns(box):
    p, *_ = S.title(box); v = ver(p)
    for it, col in (([{'row': 4, 'text': 'x'}], {'new_column': '세특'}), ([{'row': 17, 'text': 'x'}], {'new_column': '세특'}), ([{'row': 19, 'text': 'x'}], {'new_column': '세특'}), ([{'row': 5, 'text': 'x'}, {'row': 5, 'text': 'y'}], {'new_column': '세특'}), ([{'row': 5, 'text': 'x'}], {'column': 'B'}), ([{'row': 5, 'text': 'x'}], {}), ([], {'new_column': '세특'}), ([{'row': 'a'}], {'new_column': '세특'})):
        o, bad = call('write', {'path': str(p), 'version': v, 'items': it, **col}); assert bad, (it, col); assert not any(n in str(o) for n in S.NAMES)
    assert [x.name for x in box.iterdir()] == ['제목 줄.xlsx']

def test_csv_cp949(box):
    p, *_ = S.cp949(box); h = sha(p); o, bad = call('write', {'path': str(p), 'version': ver(p), 'new_column': '세특', 'items': [{'row': 3, 'text': '쉼표, 따옴표 " 줄\n바꿈'}]}); assert not bad, o
    a, b = (list(csv.reader(open(x, encoding='cp949', newline=''))) for x in (p, o['사본'])); assert sha(p) == h and b[0] == a[0] + ['세특'] and b[2] == a[2] + ['쉼표, 따옴표 " 줄\n바꿈'] and b[3][:8] == a[3]
    o, bad = call('write', {'path': str(p), 'version': ver(p), 'new_column': '세특', 'items': [{'row': 3, 'text': '이모지 😀'}]}); assert not bad and 'UTF-8' in o['알림'] and open(o['사본'], 'rb').read(3) == b'\xef\xbb\xbf'

def test_whole_flow_lands_on_the_right_student(box):
    """누가기록(다른 파일, 순서 섞임)을 보고 쓴 글이 명렬표의 그 학생 줄에 들어간다."""
    import random
    order = list(range(12)) * 2; random.Random(7).shuffle(order)
    a = S.book(box / '명렬표.xlsx', {'Sheet1': [['2학년 3반 명렬표'], ['번호', '성명', '비고']] + [[i + 1, n, None] for i, n in enumerate(S.NAMES)]}, {'Sheet1': ['A1:C1']})
    b = S.book(box / '누가기록.xlsx', {'기록': [['날짜', '성명', '활동 내용']] + [['2026-05-01', S.NAMES[i], '기록-%02d' % i] for i in order]})
    v, _ = call('view', {'path': str(b), 'link_path': str(a)}); notes = {}
    for _, row, _, text in v['자료']: notes.setdefault(row, []).append(text)
    o, bad = call('write', {'path': str(a), 'version': ver(a), 'new_column': '세특 초안', 'items': [{'row': r, 'text': ' / '.join(t)} for r, t in notes.items()]}); assert not bad, o
    ws = load_workbook(o['사본']).active
    for r in range(3, 15): assert ws.cell(r, 4).value == ' / '.join(['기록-%02d' % S.NAMES.index(ws.cell(r, 2).value)] * 2)
    assert '아직 빈 줄' not in o
