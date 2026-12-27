"""원본에 저장: 기본은 사본이고, 부른 때에만 백업을 남기고 원본을 바꾼다. 의심스러우면 원본을 건드리지 않는다."""
import csv, hashlib, json, os, pytest
import shapes as S
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.chart import BarChart, Reference
from stg.service import call
from stg.tools import MARK
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def ver(p): return call('schema', {'path': str(p)})[0]['판본']
def save(p, v, q): return call('save_original', {'path': str(p), 'version': v, 'result': str(q)})
def clean(o): assert not [n for n in S.NAMES + S.SID + S.PH if n in json.dumps(o, ensure_ascii=False)], o

@pytest.fixture
def rich(box):
    """서식·수식·차트·다른 시트가 있는 표"""
    p = S.book(box / '성적.xlsx', {'표': [['학번', '성명', '점수', '의견']] + [[S.SID[i], n, 50 + i, None] for i, n in enumerate(S.NAMES)], '기준': [['가', '나'], [1, 2]]}); wb = load_workbook(p); ws = wb['표']
    for r in range(1, 14): ws.cell(r, 3).fill = PatternFill('solid', fgColor='FFFF%02d' % r); ws.cell(r, 2).font = Font(bold=True, size=9 + r % 5)
    ch = BarChart(); ch.add_data(Reference(ws, min_col=3, min_row=1, max_row=13)); ws.add_chart(ch, 'H2'); ws['C15'] = '=SUM(C2:C13)'; wb.save(p); return p

def test_write_then_save_with_backup_and_undo(rich, box):
    h, v = sha(rich), ver(rich); o, bad = call('write', {'path': str(rich), 'sheet': 1, 'version': v, 'column': 'D', 'items': [{'row': 3, 'text': '좋음'}]}); assert not bad and sha(rich) == h
    r, bad = save(rich, v, o['사본']); assert not bad, r; clean(r)
    assert load_workbook(rich)['표']['D3'].value == '좋음' and sha(r['백업']) == h and r['판본'] == ver(rich) and not os.path.exists(o['사본']) and '지웠습니다' in r['정리']
    assert sorted(x.name for x in box.iterdir()) == sorted(['성적.xlsx', os.path.basename(r['백업'])]) and '자료 줄 수가 바뀜' not in r and '알림' not in r
    u, bad = save(rich, r['판본'], r['백업']); assert not bad and sha(rich) == h and load_workbook(u['백업'])['표']['D3'].value == '좋음', u

EDIT = 'from openpyxl import load_workbook\nwb = load_workbook(INPUTS[0]); ws = wb["표"]\n%s\nwb.save("결과.xlsx")'
def run(p, code): o, bad = call('run', {'paths': [str(p)], 'code': code}); assert not bad and o['성공'], o; return o['결과 폴더'] + '/' + o['결과 파일'][0]
def test_run_can_edit_and_delete_rows(rich):
    v = ver(rich); q = run(rich, EDIT % 'ws["C2"] = 99; ws.delete_rows(5)'); r, bad = save(rich, v, q); assert not bad, r; clean(r)
    ws = load_workbook(rich)['표']; assert ws['C2'].value == 99 and [c.value for c in ws['B']][4] == S.NAMES[4] and '12줄 → 11줄' in r['자료 줄 수가 바뀜'][0] and not os.path.exists(os.path.dirname(q))

def test_flat_result_does_not_wipe_other_sheets(rich):
    h, v = sha(rich), ver(rich); q = run(rich, 'import pandas as pd\npd.read_excel(INPUTS[0]).to_excel("결과.xlsx", index=False)'); r, bad = save(rich, v, q)
    assert bad and all(w in r['멈춤'] for w in ('시트 2개', '수식', '차트', '서식 대부분')) and sha(rich) == h and os.path.exists(q); assert not [x for x in os.listdir(rich.parent) if '백업' in x or x.startswith('.stg-')]

def test_missing_column_is_told(rich):
    r, bad = save(rich, ver(rich), run(rich, EDIT % 'ws.delete_cols(3); ws["B15"] = "=1+1"')); assert not bad and '점수' in r['알림'][0], r

def test_stale_or_foreign_results_are_refused(rich, box):
    v = ver(rich); o, _ = call('write', {'path': str(rich), 'sheet': 1, 'version': v, 'column': 'D', 'items': [{'row': 3, 'text': '글'}]}); wb = load_workbook(rich); wb['표']['C2'] = 1; wb.save(rich); h = sha(rich)
    assert save(rich, v, o['사본'])[1] and save(rich, ver(rich), o['사본'])[1] and save(rich, ver(rich), rich)[1] and sha(rich) == h
    p, *_ = S.title(box); r, bad = save(rich, ver(rich), p); assert bad and '만든 결과가 아닙니다' in r['멈춤'] and sha(rich) == h and not [x for x in os.listdir(box) if '백업' in x]

def test_open_in_excel_is_refused(rich):
    v = ver(rich); o, _ = call('write', {'path': str(rich), 'sheet': 1, 'version': v, 'column': 'D', 'items': [{'row': 3, 'text': '글'}]}); h = sha(rich); k = rich.parent / ('~$' + rich.name); k.write_bytes(b'x')
    r, bad = save(rich, v, o['사본']); assert bad and '닫은 뒤' in r['멈춤'] and sha(rich) == h; k.unlink(); assert not save(rich, v, o['사본'])[1]

def test_failed_replace_leaves_everything(rich, monkeypatch):
    v = ver(rich); o, _ = call('write', {'path': str(rich), 'sheet': 1, 'version': v, 'column': 'D', 'items': [{'row': 3, 'text': '글'}]}); h = sha(rich); before = sorted(os.listdir(rich.parent)); from stg import original
    def no(*a): raise PermissionError
    monkeypatch.setattr(original.os, 'replace', no); r, bad = save(rich, v, o['사본']); assert bad and '원본은 그대로' in r['멈춤'] and sha(rich) == h and sorted(os.listdir(rich.parent)) == before

def test_csv_keeps_its_encoding(box):
    p, *_ = S.cp949(box); h = sha(p); load = 'import pandas as pd\ndf = %s\n' % call('schema', {'path': str(p)})[0]['시트 목록'][0]['run에서 읽는 법'].replace('encoding=', 'dtype=str, keep_default_na=False, encoding=')
    q = run(p, load + 'df = df.iloc[1:]\ndf.to_csv("결과.csv", index=False, encoding="utf-8-sig")'); r, bad = save(p, ver(p), q); assert not bad, r; clean(r)
    a, b = (list(csv.reader(open(x, encoding='cp949', newline=''))) for x in (r['백업'], p)); assert sha(r['백업']) == h and b == a[:1] + a[2:]

def test_old_excel_says_why(box):
    import xlwt
    w = xlwt.Workbook(); s = w.add_sheet('명단'); p = box / '옛.xls'
    for r, row in enumerate([['학번', '성명', '점수']] + [[a, n, 60] for a, n in zip(S.SID, S.NAMES)]):
        for c, x in enumerate(row): s.write(r, c, x)
    w.save(str(p)); v = ver(p); o, _ = call('write', {'path': str(p), 'version': v, 'new_column': '글', 'items': [{'row': 2, 'text': '가'}]}); h = sha(p); r, bad = save(p, v, o['사본']); assert bad and 'xlsx로 다시 저장' in r['멈춤'] and sha(p) == h and os.path.exists(o['사본'])

def test_hancell_write_result(box):
    import shutil; from pathlib import Path
    f = next(x for x in sorted((Path(__file__).parent / 'fixtures').rglob('*.cell')) if '사본은 .cell' in str(call('schema', {'path': str(x)})[0].get('형식', '')) or 'write는 .cell' in str(call('schema', {'path': str(x)})[0].get('형식', ''))); p = box / '한셀.cell'; shutil.copy(f, p)
    n = next((s for s in call('schema', {'path': str(p)})[0]['시트 목록'] if '자료 줄' in s and '멈춤' not in s), None)
    if not n: pytest.skip('명단이 든 견본이 없음')
    row = int(n['자료 줄'].split('~')[0]); v = ver(p); o, bad = call('write', {'path': str(p), 'sheet': n['시트'], 'version': v, 'new_column': '새 글', 'items': [{'row': row, 'text': '가'}]}); assert not bad, o; r, bad = save(p, v, o['사본']); assert not bad and p.read_bytes()[:2] == b'PK', r
