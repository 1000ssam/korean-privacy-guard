"""PDF 읽기. 표의 칸은 pdfplumber(MIT)로 찾는다. 이 파이썬에 없으면 uv가 준비한 임시 환경에서 돌린다."""
import json, os, re, shutil, subprocess, sys
from .reader import Unreadable

LIB = 'pdfplumber==0.11.11'
WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pdfwork.py')
NEED = 'PDF를 읽는 부품(pdfplumber)을 준비하지 못함. 처음 한 번은 인터넷 연결이 필요함'

def _command():
    import importlib.util as u
    try:
        if u.find_spec('pdfplumber'): return [sys.executable, '-I']
    except Exception: pass
    uv = os.environ.get('UV') or shutil.which('uv')
    return [uv, 'run', '--no-project', '--no-config', '--quiet', '--python', '%d.%d' % sys.version_info[:2], '--with', LIB, 'python', '-I'] if uv else None

def layout(path, seconds, mode):
    cmd = _command()
    if not cmd: raise Unreadable(NEED)
    env = {k: v for k, v in os.environ.items() if not re.search(r'^PYTHON|^VIRTUAL_ENV|^CONDA_', k, re.I)}; env['PYTHONUTF8'] = '1'
    kw = {'creationflags': 0x08000000} if os.name == 'nt' else {}
    try: p = subprocess.run(cmd + [WORK, os.path.abspath(path), str(seconds), mode], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=seconds + 30, env=env, **kw)
    except subprocess.TimeoutExpired: raise Unreadable('검사 시간 초과')
    except OSError: raise Unreadable(NEED)
    try: res = json.loads(p.stdout.decode('utf-8'))
    except ValueError: raise Unreadable(NEED if p.returncode else 'PDF가 아니거나 깨진 파일')
    if res.get('error') == 'password': raise Unreadable('암호가 걸린 PDF')
    if res.get('error'): raise Unreadable('PDF가 아니거나 깨진 파일')
    return res

def read_pdf(path, b, mode='all', seconds=100):
    from .document import _Doc, _book
    res = layout(path, seconds, mode); doc = _Doc(); last = None; lost = 0; blank = 0
    for pg in res['pages']:
        items = pg['items']; blank += pg['blank']
        for i, x in enumerate(items):
            if 'cells' in x:
                sh = None; base = 0
                if last and last['page'] == pg['page'] - 1 and not any('cells' in y for y in items[:i]) and _same(last['xs'], x['xs']) and len([y for y in items[:i] if 'text' in y]) <= 2: sh, base = last['sheet'], last['rows']     # 앞쪽에서 넘어온 표는 이어 붙여 열 이름이 뒤쪽에도 미치게 한다
                else: sh = doc.open()
                top = {c: t for r, c, t in x['cells'] if r == 0}
                if base and top and top == {c: v for c, v in sh.rows.get(min(sh.rows, default=0), {}).items()}: skip = 1               # 쪽마다 되풀이된 열 이름 줄
                else: skip = 0
                for r, c, t in x['cells']:
                    if t and r >= skip: sh.rows.setdefault(base + r - skip + 1, {})[c] = t
                sh.merges += [(base + a - skip + 1, k, base + d - skip + 1, m) for a, k, d, m in x['merges'] if a >= skip]
                last = {'page': pg['page'], 'xs': x['xs'], 'sheet': sh, 'rows': base + x['rows'] - skip}
        # 글: 칸이 벌어진 줄이 셋 이상 이어지면 선이 없는 표로 본다
        run = []
        def flush():
            nonlocal run, lost
            if len(run) >= 3: doc.flow.append(('선 없는 표', [t for t, _ in run]))
            else:
                for t, _ in run: doc.say(t, None)
            run = []
        k = 0
        for x in items:
            if 'cells' in x: flush(); continue
            if x['gap'] >= 3: run.append((x['text'], x['gap']))
            else: flush(); doc.say(x['text'], None)
        flush()
    book = _book(path, 'pdf', doc, b); book.pictures = blank; book.cut = res['cut']
    return book

def _same(a, b): return len(a) == len(b) and all(abs(x - y) <= 3 for x, y in zip(a, b))
