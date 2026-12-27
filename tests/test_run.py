"""run 도구: 화면 출력·오류 원문·파일 이름·종료 번호로 값이 새지 않는지, 원본과 바깥 폴더를 건드리지 않는지."""
import glob, hashlib, json, os, tempfile, pytest
import shapes as S
from conftest import hook
from stg.service import call

def go(p, code, **k):
    old, tempfile.tempdir = tempfile.tempdir, tempfile.mkdtemp(prefix='run-시험-')                      # 다른 프로그램의 임시 폴더와 섞이지 않게 따로 둔다
    try: o, bad = call('run', {'paths': [str(p)], 'code': code, **k}); t = json.dumps(o, ensure_ascii=False); assert os.listdir(tempfile.tempdir) == []   # 임시 폴더가 남지 않음
    finally: os.rmdir(tempfile.tempdir); tempfile.tempdir = old
    leak = [n for n in S.NAMES + S.PH + S.SID if n in t]; assert not leak, (leak, t)
    return o

READ = 'import pandas as pd\ndf = pd.read_excel(INPUTS[0])\n'
LEAKS = {
    'print': READ + 'print(df)\nprint(df["성명"].tolist())', 'stderr': 'import sys\n' + READ + 'sys.stderr.write(str(df))', 'value_error': READ + 'raise ValueError(df["성명"][0])',
    'key_error': READ + 'd = {}\nd[df["성명"][0]]', 'int': READ + 'int(df["성명"][1])', 'assert': READ + 'assert False, df.to_string()', 'exit_text': READ + 'raise SystemExit(df["성명"][0])', 'exit_code': READ + 'raise SystemExit(len(df))',
    'class_name': READ + 'raise type(df["성명"][0], (Exception,), {})()', 'warning': READ + 'import warnings; warnings.warn(df["성명"][0])', 'fd': READ + 'import os\nos.write(1, df.to_string().encode()); os.write(2, b"x")',
    'attr': READ + 'getattr(df, df["성명"][0])', 'files': READ + 'for n in df["성명"]: open(n + ".txt", "w").write(n)', 'group': READ + 'raise ExceptionGroup(df["성명"][0], [ValueError(df["성명"][1])])', 'hard_exit': READ + 'import os\nprint(df)\nos._exit(7)'}

@pytest.mark.parametrize('name', LEAKS)
def test_no_leak(name, box):
    p, *_ = S.plain(box); o = go(p, LEAKS[name])
    if name in ('value_error', 'key_error', 'int'): assert o['오류 종류'] in ('ValueError', 'KeyError') and o['코드 줄'] == LEAKS[name].count('\n') + 1
    if name == 'files': assert '12개' in o['이름을 가린 파일'] and o['결과 파일'] == []

def test_result_is_saved_and_protected(box):
    p, *_ = S.plain(box); h = hashlib.sha256(p.read_bytes()).hexdigest()
    o = go(p, READ + 'df.to_excel("정리.xlsx", index=False)\ndf.groupby("성별").size().reset_index(name="인원").to_csv("집계.csv", index=False)\nopen("메모.md", "w").write(df["성명"][0])')
    assert o['성공'] and sorted(o['결과 파일']) == ['메모.md', '정리.xlsx', '집계.csv'] and hashlib.sha256(p.read_bytes()).hexdigest() == h; d = o['결과 폴더']
    assert hook('Bash', {'command': 'cat "%s/메모.md"' % d}, box)[0] and hook('Read', {'file_path': d + '/메모.md'}, box)[0] and hook('Bash', {'command': 'python3 -c "import openpyxl; openpyxl.load_workbook(\'%s/정리.xlsx\')"' % d}, box)[0]
    assert hook('Bash', {'command': 'cat *'}, d)[0] and not hook('Read', {'file_path': d + '/집계.csv'}, box)[0]
    v, bad = call('view', {'path': d + '/집계.csv'}); assert not bad and ['남', '6'] == v['자료'][0][1:]
    o2 = go(p, READ + 'df.to_excel("정리.xlsx", index=False)'); assert o2['결과 파일'] == ['정리_2.xlsx']

def test_known_name_hint_only_from_code(box):
    p, *_ = S.plain(box); o = go(p, READ + 'df["없는 열"]'); assert o['오류 종류'] == 'KeyError' and o['코드에 쓴 이름'] == '없는 열'

def test_accidents_are_blocked(box):
    p, *_ = S.plain(box); h = p.read_bytes(); other = box / '남의 파일.txt'; other.write_text('그대로')
    for code in ('df.to_excel(r"%s")' % p, 'open(r"%s", "w")' % other, 'import os; os.remove(r"%s")' % other, 'import shutil; shutil.move(r"%s", "x")' % other, 'import subprocess; subprocess.run(["echo", "x"])', 'import os; os.system("echo x")', 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:9")', 'open(INPUTS[0], "ab")'):
        o = go(p, READ + code); assert not o['성공'] and '막힌 동작' in o['오류 종류'] or 'INPUTS' in code, (code, o)
    assert p.read_bytes() == h and other.read_text() == '그대로'

def test_timeout_syntax_empty(box):
    p, *_ = S.plain(box); assert go(p, 'while True: pass', timeout=5)['오류 종류'] == '시간 초과'
    assert go(p, 'def x(:')['오류 종류'] == 'SyntaxError'; assert '만든 파일이 없' in go(p, 'x = 1')['안내']
    assert call('run', {'paths': [str(box / '없음.xlsx')], 'code': 'x'})[1]
