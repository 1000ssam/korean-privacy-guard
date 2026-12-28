"""에이전트가 파일을 직접 읽으려는 동작인지 살펴 막을지 정한다. 특정 에이전트의 입력 모양은 모른다(연결부가 맞춰 넘긴다).
안내문에는 칸 값이나 새로 찾은 파일 이름을 넣지 않는다."""
import glob as G, hashlib, json, os, re, time, unicodedata
from . import RULES, VERSION
from .reader import DOC, MAYBE, MD, RAW, SHEET, TABLE, TEXT, ext, printable, sniff
from .tables import judge_path
from .tools import MARK, OLD_MARKS, _state, local

EXT = r'\.(?:xlsx|xlsm|xltx|xltm|xlsb|xls|csv|tsv|tab|ods|cell|numbers|nxl|hcdt|hwpx|hwp|docx|docm|dotx|doc|pdf)(?![A-Za-z0-9])'
HAS = re.compile(EXT, re.I)
TAIL = re.compile(r'''(?:\\.|[^\\\s"'\x60;|&<>()=,\[\]{}]|\{[^{}\s]*\}|\[[^\]\s]*\])*\\?''' + EXT + '$', re.I)   # 역슬래시는 한 갈래로만 읽는다(두 갈래면 시간이 폭증)
def mentions(text):
    """표 파일 이름처럼 보이는 조각들: (조각, 시작 자리). 따옴표 안과 따옴표 없는 경우를 함께 본다."""
    for n, m in enumerate(HAS.finditer(text)):
        if n > 400: return
        e = m.end(); a = max(0, e - 400, text.rfind('\n', 0, e) + 1); win = text[a:e]; q = max(win.rfind(c) for c in '"\'\x60')
        if q >= 0: yield win[q + 1:], a + q + 1
        t = TAIL.search(win)
        if t: yield t[0], a + t.start()
STRING = re.compile(r'''"((?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*)' ''' .strip())
READER = re.compile(r'read_excel|read_csv|read_table|load_workbook|ExcelFile|csv\.(?:Dict)?reader|read_xlsx|readxl|fread\(|Import-Csv|Import-Excel|Workbooks\.Open|XLSX\.read|CalamineWorkbook|scan_csv|OpenText\(|open_workbook|OleFileIO', re.I)
WALK = re.compile(r'\brglob\b|os\.walk|\*\*|recursive\s*=\s*True|-Recurse|\s-[a-zA-Z]*[rR]\b', re.I)
WRITES = re.compile(r'''(?:to_excel|to_csv|\.save|ExcelWriter|writeFile\w*)\s*\(\s*[rRfFuU]*$|>{1,2}\s*["']?$|(?:-o|--output|-OutFile|-FilePath|Export-Csv|Out-File)\s+["']?$''')
SCRIPT = ('.py', '.pyw', '.js', '.mjs', '.cjs', '.ts', '.sh', '.bash', '.zsh', '.ps1', '.r', '.rb', '.pl', '.bat', '.cmd', '.ipynb', '.php', '.awk', '.sql')
# 파일 내용을 화면에 내놓지 않는 명령: 옮기기·지우기·열기 같은 평소 작업은 막지 않는다
QUIET = set('''ls dir mv cp rm del erase ren move copy mkdir md rmdir rd touch stat file du df test [ [[ cd pushd popd pwd basename dirname realpath readlink open start explorer explorer.exe xdg-open wslview
 wslpath cygpath chmod chown ln sha256sum md5sum sha1sum shasum cksum wc find fd fdfind tree zip which where echo printf true false export set sleep date whoami uname tar
 copy-item move-item rename-item remove-item get-childitem gci get-item gi test-path new-item ni invoke-item ii start-process get-filehash resolve-path split-path join-path set-location write-output write-host unblock-file cpi mi ri rni
 rsync scp sftp robocopy xcopy 7z 7za 7zz unzip gzip gunzip bsdtar code code-insiders cursor notepad excel gh glab done fi esac
 pytest tox nox ruff mypy black flake8 isort pyright pylint eslint prettier tsc vitest jest mocha pre-commit pip pip3 pipx poetry brew apt apt-get winget choco scoop'''.split())
SHOW = set('cat head tail less more bat batcat nl tac sed awk gawk mawk cut sort uniq tr paste column strings xxd od hexdump base64 comm join diff cmp iconv type gc get-content sls select-string findstr fold fmt csvlook csvcut xsv mlr grep egrep fgrep zcat libreoffice soffice in2csv ssconvert xlsx2csv duckdb sqlite3 tee jq'.split())
SEARCH = set('grep egrep fgrep rg ag ack ug ugrep findstr select-string sls'.split())
PSREAD = set('get-content gc cat type select-string sls import-csv ipcsv import-excel'.split())
LISTER = set('find fd fdfind ls dir get-childitem gci get-item gi resolve-path'.split())
MOVER = set('cp mv ln copy move ren copy-item move-item rename-item cpi mi rni rsync scp'.split())
INTERP = re.compile(r'^(?:python[\d.]*|py|node|deno|bun|ruby|perl|Rscript|php|bash|sh|zsh|pwsh|powershell|uv|uvx|npx|tsx|ts-node|source|\.|ipython|jupyter|cmd)(?:\.exe)?$', re.I)
SHELLS = ('powershell', 'pwsh', 'cmd', 'bash', 'sh', 'zsh')
TOOLMOD = set('pytest unittest pip venv ensurepip build compileall py_compile http.server mypy ruff black flake8 isort pylint coverage tox nox'.split())   # python -m 으로 부르는 개발 도구
# 메시지·제목처럼 글을 넘기는 옵션: 그 안의 파일 이름은 읽을 대상이 아니다
PROSEOPT = r'--?(?:body|title|message|msg|text|comment|notes?|label|caption|description|subject|summary|reason)'
PROSE = re.compile(r'''(?<=\s)''' + PROSEOPT + r'''(?:\s+|=)("(?:[^"\\]|\\.)*"|'[^']*')''', re.I)
# 이름만 다루는 코드인지: 내용을 여는 낱말이 없고 표준 모듈만 부를 때만 그렇다고 본다
OPENS = re.compile(r'open|read|load|parse|scan|cat\b|file\(|fs\.|query|select|exec|spawn|system|popen|subprocess|import_|copy|Workbook|Import-|Get-Content|\bgc\b|xlsx|\bcsv\.|pandas|\bpd\.|polars|pyarrow', re.I)
PLAIN_MOD = set('os sys glob pathlib re json datetime time math collections itertools hashlib unicodedata string functools'.split())
def names_only(code):
    t = HAS.sub('', code)
    mods = [x.strip().split(' ')[0].split('.')[0] for m in re.finditer(r'(?:^|[;\n"\'])\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+))', t) for x in (m[1] or m[2]).split(',')]
    return not OPENS.search(t) and all(m in PLAIN_MOD for m in mods if m)
SKIP_DIR = {'.git', 'node_modules', '.venv', 'venv', '__pycache__', '.cache', 'AppData', 'Library', 'site-packages', '.uv', '.npm'}

class Decision:
    def __init__(s, block=False, why='', kinds=(), hint=''): s.block, s.why, s.kinds, s.hint = block, why, list(kinds), hint

class Unsure(Exception):
    """시간 안에 다 확인하지 못함. 내용을 내놓는 명령이면 막고 해결법을 알려 준다."""
_DL, _LIST, _MEM = [None], {}, {}
def _bounded(f):
    """명령 하나를 살피는 데 쓰는 시간을 묶는다(훅 제한 60초보다 넉넉히 짧게)."""
    def g(*a, **k):
        top = _DL[0] is None
        if top: _DL[0] = time.monotonic() + 25; _LIST.clear()
        try: return f(*a, **k)
        except Unsure as e:
            if not top: raise
            return Decision(True, '폴더가 크거나 표 파일이 많아 시간 안에 다 확인하지 못했습니다', hint=e.args[0] if e.args else 'many')
        finally:
            if top: _DL[0] = None
    return g
def _until(seconds): return min(time.monotonic() + seconds, _DL[0] or float('inf'))

def _load(name):
    try: c = json.load(open(os.path.join(_state(), name), encoding='utf-8'))
    except Exception: c = {}
    return c if isinstance(c, dict) else {}
def _save(name, c, keep):
    try:
        f = os.path.join(_state(), name); t = f + '.%d' % os.getpid(); c = dict(list({**_load(name), **c}.items())[-keep:])
        with open(t, 'w', encoding='utf-8') as h: json.dump(c, h, ensure_ascii=False)
        os.replace(t, f)
    except OSError: pass
ALLOWED = {}                                                       # 사용자가 이 대화에서 직접 허용한 파일(allow.py)
def _allowed(path):
    if not ALLOWED: return False
    from .allow import key
    return key(path) in ALLOWED

def judged(path, new=None):
    """파일 하나의 판정. 같은 파일(크기·고친 시각이 같음)은 전에 정한 결과를 쓴다. 저장하는 것은 경로의 해시와 판정뿐이다.
    new를 주면 새 판정을 거기 모으고, 저장은 부른 쪽이 한꺼번에 한다."""
    if _allowed(path): return '통과', []
    st = os.stat(path); key = hashlib.sha256(('%s.%s|%s|%d|%d' % (VERSION, RULES, os.path.realpath(path), st.st_size, st.st_mtime_ns)).encode('utf-8', 'surrogatepass')).hexdigest()[:32]
    d = _state()
    if new is None or d not in _MEM: _MEM.clear(); _MEM[d] = _load('judged.json')
    c = _MEM[d]
    if isinstance(c.get(key), list) and len(c[key]) == 2: return c[key][0], c[key][1]
    v = judge_path(path)
    if v[0] != '모름' or '시간 초과' not in ' '.join(v[1]):
        c[key] = list(v)
        if new is None: _save('judged.json', {key: list(v)}, 4000)
        else: new[key] = list(v)
    return v

def in_results(path):
    d = os.path.dirname(os.path.realpath(path))
    for _ in range(12):
        if any(os.path.isfile(os.path.join(d, m)) for m in (MARK, *OLD_MARKS)): return True     # 같은 이름의 폴더(상태 폴더)는 표시가 아니다
        n = os.path.dirname(d)
        if n == d: break
        d = n
    return False

SAVED = re.compile(r'/tool-results/|/\.system_generated/|/tool_outputs?/')          # 에이전트가 큰 도구 결과를 스스로 저장해 두는 곳
def _saved_result(path):
    """인터넷에서 가져온 결과가 커서 에이전트가 파일로 저장해 둔 경우: 표에 개인정보가 있으면 표만 따로 저장하고 그 위치를 알린다."""
    from . import allow, incoming
    if allow.CLOUD in ALLOWED or os.path.getsize(path) > 50_000_000: return None
    try: raw = open(path, 'rb').read(); t = incoming.check(next((raw.decode(c) for c in ('utf-8-sig', 'cp949') if incoming._ok(raw, c)), raw.decode('utf-8', 'replace')))
    except Exception as x: t = '[AI 개인정보 보호기] 저장된 결과를 살피다가 오류(%s)가 나서 막았습니다. 범위를 줄여 다시 가져오세요.' % type(x).__name__
    return Decision(True, t, hint='saved') if t else None

def check_file(path, new=None):
    """존재하는 파일 하나를 직접 읽어도 되는지."""
    if os.path.isdir(path) or not os.path.exists(path): return Decision()
    e = ext(path)
    if os.path.basename(path).startswith('~$') or _allowed(path): return Decision()
    if e not in TABLE and SAVED.search(path.replace(os.sep, '/')):
        d = _saved_result(path)
        if d: return d
    if e not in TABLE + MAYBE:
        return Decision(True, '개인정보가 든 표로 만든 결과 폴더의 파일입니다', hint='result') if in_results(path) and os.path.basename(path) not in (MARK, *OLD_MARKS) else Decision()
    v, why = judged(path, new)
    if v == '통과' and e in MAYBE and in_results(path): return Decision(True, '개인정보가 든 표로 만든 결과 폴더의 파일입니다', hint='result')
    if v == '통과': return Decision()
    doc = e in DOC + MD
    if v == '막음': return Decision(True, '사람을 알아볼 수 있는 정보가 든 %s입니다' % ('문서' if doc else '표'), why, 'doc' if doc else '')
    return Decision(True, '개인정보가 있는지 판단하지 못한 %s입니다' % ('문서' if doc else '표'), why, 'doc' if doc else '')

def _bases(cwd, extra=()):
    out = []
    for b in [cwd, *extra]:
        if b and os.path.isdir(b) and b not in out: out.append(b)
    return out

def _expand(s):
    """환경 변수와 ~를 풀고 지금 환경의 경로 모양으로 바꾼다."""
    home = os.path.expanduser('~')
    s = re.sub(r'\$env:USERPROFILE|%USERPROFILE%|\$\{?HOME\}?(?=[/\\]|$)|\$env:HOME|\$env:HOMEPATH', lambda m: home, s, flags=re.I)
    s = re.sub(r'^file://(?:localhost)?', '', s)
    return local(s)

def _variants(s):
    s = s.strip().lstrip('@'); out = [s]
    if '\\' in s: out += [s.replace('\\\\', '\\'), re.sub(r'\\(.)', r'\1', s)]
    return list(dict.fromkeys(_expand(x) for x in out))

def locate(s, bases, walk=False, cap=5000):
    """글 속 경로 조각을 실제 파일로 찾는다: (찾은 파일들, 변수나 별표가 있어 넓게 찾았는지)"""
    hit = []
    for v in _variants(s):
        for b in bases:
            p = v if os.path.isabs(v) else os.path.join(b, v)
            if os.path.isfile(p): return [p], False
    loose = bool(re.search(r'[*?\[]|\$|\{|%[sd(]', s)) or re.fullmatch(EXT, s.strip().lower()) is not None
    for v in _variants(s):
        pat = re.sub(r'\$\{[^}]*\}|\$\([^)]*\)|\$[A-Za-z_]\w*|\{[^{}]*\}|%\(?\w*\)?[sd]|%\w+%', '*', v)
        if re.fullmatch(EXT, pat, re.I): pat = '*' + pat
        tries = [pat if os.path.isabs(pat) else os.path.join(b, pat) for b in bases]
        base = re.split(r'[\\/]', pat)[-1]
        if loose or not hit: tries += [os.path.join(b, base) for b in bases]
        if walk: tries += [os.path.join(b, '**', base) for b in bases]
        for t in dict.fromkeys(tries):
            if '**' in t: found = _walk(t.split('**')[0], G.fnmatch.translate(base))
            else: found = G.iglob(t)
            for f in found:
                if os.path.isfile(f) and f not in hit: hit.append(f)
                if len(hit) >= cap: raise Unsure('many')
    return hit, loose

WALK_SECONDS = 2.5
def _listing(root):
    """폴더 아래의 표 파일 목록. 한 명령 안에서는 한 번만 훑는다. 다 못 훑은 큰 폴더는 10분 동안 기억해 매번 기다리지 않는다."""
    root = os.path.abspath(root or '.')
    for r, fs in _LIST.items():
        if root == r or root.startswith(r.rstrip(os.sep) + os.sep) and not set(os.path.relpath(root, r).split(os.sep)) & SKIP_DIR: return [f for f in fs if root == r or f.startswith(root.rstrip(os.sep) + os.sep)]
    key = hashlib.sha256(root.encode('utf-8', 'surrogatepass')).hexdigest()[:24]; was = _load('slow.json').get(key)
    if isinstance(was, (int, float)) and 0 <= time.time() - was < 600: raise Unsure('many')
    end, out, rx = _until(WALK_SECONDS), [], re.compile('.*' + EXT + '$', re.I | re.S)
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in SKIP_DIR]
        out += [os.path.join(d, f) for f in fs if rx.match(f) and not f.startswith('~$')]
        if time.monotonic() > end: _save('slow.json', {key: int(time.time())}, 50); raise Unsure('many')
    _LIST[root] = out; return out

def _walk(root, rx):
    rx = re.compile(rx, re.I); return [f for f in _listing(root) if rx.match(os.path.basename(f))]

def _any(files, seconds=12):
    """막을 파일이 하나라도 있으면 그 판정. 시간 안에 다 보지 못하면 통과시키지 않고 Unsure를 낸다."""
    end, new = _until(seconds), {}
    try:
        for f in files:
            if time.monotonic() > end: raise Unsure('more')
            try: d = check_file(f, new)
            except OSError: continue
            if d.block: return d
    finally:
        if new: _save('judged.json', new, 4000)
    return None

def tables_under(roots, exts, walk):
    rx = r'(?s:.*)(?:%s)$' % '|'.join(re.escape(e) for e in exts); out = []
    for r in roots:
        if walk: out += _walk(r, rx)
        else: out += [os.path.join(r, f) for f in sorted(os.listdir(r)) if re.match(rx, f, re.I) and not f.startswith('~$')]
    return list(dict.fromkeys(out))

def _texts(roots, raw=False):
    """폴더 아래에서 검색하면 내용이 글자로 나올 표들. raw면(grep -a) 이진 파일인 xls·cell도 넣는다. 이름만 xlsx인 웹 문서도 있어 첫머리를 읽어 가린다."""
    for f in tables_under(roots, TABLE, True):
        if time.monotonic() > (_DL[0] or float('inf')): raise Unsure('search')
        if raw and ext(f) in RAW or printable(f): yield f

def scan_text(text, cwd, extra=(), args=(), code=True):
    """명령이나 코드 글에서 표 파일 경로를 찾아 살핀다. code가 거짓이면 표를 읽는 함수 이름이 있어도 코드로 보지 않는다(검색어·메모일 뿐)."""
    dirs = list(extra)
    for m in STRING.finditer(text):
        s = m[1] if m[1] is not None else m[2]
        if 0 < len(s) < 400:
            for v in _variants(s):
                for b in (cwd, os.path.expanduser('~')):
                    p = v if os.path.isabs(v) else os.path.join(b, v)
                    if s not in ('.', '/', '\\', '*') and os.path.isdir(p) and len(dirs) < 12: dirs.append(p)
                    elif os.path.isfile(p) and ext(p) not in TABLE and (in_results(p) or ext(p) in MAYBE or SAVED.search(p.replace(os.sep, '/'))):
                        d = check_file(p)
                        if d.block: return d
    for a in args:
        for v in _variants(a):
            p = v if os.path.isabs(v) else os.path.join(cwd, v)
            if os.path.isdir(p): dirs.append(p)
    bases = _bases(cwd, dirs); walk = bool(WALK.search(text)); seen = {}
    for s, at in mentions(text):
        wr = bool(WRITES.search(text[max(0, at - 40):at].rstrip('"\'\x60')))
        if s.strip(): seen[s] = seen.get(s, True) and wr
    found = any(ext(a) in TABLE and locate(a, [cwd])[0] for a in args)   # 명령에 적힌 표 파일은 따로 살핀다
    for s, written in seen.items():
        files, loose = locate(s, bases, walk)
        if written and not (files and text.count(s) > 1): found = True; continue   # 새로 만드는 파일
        if files:
            found = True; d = _any(files)
            if d:
                if loose: d.hint = d.hint or 'glob'
                return d
        elif re.search(r'\$|\{|%[sd(]', s) and not re.search(r'\{[^{}]*$', s) and READER.search(text): return Decision(True, '코드나 명령이 읽는 표 파일의 위치를 확인하지 못했습니다', hint='path')
    if code and not found and READER.search(text):
        d = _any(tables_under(bases, SHEET, walk))
        if d: d.why = '표 파일을 읽는 코드인데 어느 파일인지 알 수 없고, 이 폴더에 보호할 표가 있습니다'; d.hint = 'path'; d.kinds = []; return d
    return None

def _script(path, cwd, args, depth=0):
    try:
        if os.path.getsize(path) > 2_000_000: return None
        text = open(path, encoding='utf-8', errors='replace').read()
    except OSError: return None
    here = os.path.dirname(os.path.abspath(path)); d = scan_text(text, cwd, [here], args)
    if d or depth >= 2 or ext(path) not in ('.py', '.sh', '.js', '.mjs'): return d
    for m in re.finditer(r'^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))|(?:require\(|from\s+)["\'](\./[^"\']+)', text, re.M):
        n = m[1] or m[2] or m[3]
        q = os.path.join(here, n.replace('.', os.sep) + '.py') if not m[3] else os.path.join(here, n if ext(n) else n + '.js')
        if os.path.isfile(q):
            d = _script(q, cwd, args, depth + 1)
            if d: return d
    return None

# ---------- 셸 명령 ----------
PLAIN = re.compile(r'[\w./:+@%,=~^*?\[\]{}!-]+')
def _runs(line, later):
    """heredoc 글이 실행되는 코드인지. 커밋·PR 글이나 cat·tee로 파일을 만드는 것은 읽기가 아니다. 만든 스크립트를 같은 명령에서 돌리면 살핀다."""
    if re.search(r'\bgit\s+commit\b', line): return False
    if re.search(r'(?:^|[;|&(\s])(?:cat|tee)\b[^|;&]*<<', line):
        if re.search(r'\|\s*(?:\S*/)?(?:python|node|bash|sh\b|zsh|ruby|perl|Rscript|duckdb|sqlite3|uv\b)', line): return True
        t = re.search(r'''(?:>{1,2}|\btee\s+(?:-a\s+)?)\s*["']?([^\s"'<>|;&]+)''', line)
        return bool(t) and ext(t[1]) in SCRIPT and os.path.basename(t[1]) in later
    return any(INTERP.match(re.split(r'[\\/]', w)[-1]) or w in ('duckdb', 'sqlite3', 'psql', 'mysql') for w in re.split(r'[\s;|&()]+', line[:line.find('<<')]) if w)
def split(cmd, ps=False):
    """명령을 [[(명령 글, 낱말들), …파이프로 이어진 것들], …]로 나눈다. 따옴표와 heredoc을 지킨다."""
    lines, bodies, i, out = cmd.split('\n'), [], 0, []
    while i < len(lines):
        out.append(lines[i]); m = re.search(r'<<-?\s*(["\']?)([A-Za-z_]\w*)\1', lines[i]); i += 1
        if m and not ps:
            b, line = [], out[-1]
            while i < len(lines) and lines[i].strip() != m[2]: b.append(lines[i]); i += 1
            i += 1
            if _runs(line, line[line.find('<<') + 2:] + '\n' + '\n'.join(lines[i:])): bodies.append((bool(re.search(r'(?:^|[\s;|&/])(?:ba|z)?sh\b[^|;&]*<<', line)), '\n'.join(b)))
    text = '\n'.join(out); pipes, pipe, words, w, raw, q, k = [], [], [], None, '', None, 0
    def word():
        nonlocal w
        if w is not None: words.append(w)
        w = None
    def seg():
        nonlocal words, raw
        word()
        if words or raw.strip(): pipe.append((raw, words))
        words, raw = [], ''
    esc = '\x60' if ps else '\\'
    while k < len(text):
        ch = text[k]
        if q:
            raw += ch
            if ch == esc and q == '"' and k + 1 < len(text): w += text[k + 1] if text[k + 1] in '"\\$\x60' else ch + text[k + 1]; raw += text[k + 1]; k += 1
            elif ch == q: q = None
            else:
                e = min([i for i in (text.find(q, k), text.find(esc, k) if q == '"' else -1) if i > k] or [len(text)])
                w += text[k:e]; raw += text[k + 1:e]; k = e; continue
        elif ch in '"\'': q = ch; w = w or ''; raw += ch
        elif ch == esc and k + 1 < len(text): raw += ch + text[k + 1]; w = (w or '') + ('' if text[k + 1] == '\n' else text[k + 1] if ps or os.name != 'nt' or not text[k + 1].isalnum() else ch + text[k + 1]); k += 1
        elif ch == '#' and w is None and (not raw or raw[-1].isspace()):
            while k < len(text) and text[k] != '\n': k += 1
            continue
        elif ch in ';\n' or ch == '&' and not raw.endswith('>') and text[k + 1:k + 2] != '>' or text[k:k + 2] == '||':
            if ch == '&' and ps and not raw.strip(): k += 1; continue
            seg()
            if pipe: pipes.append(pipe); pipe = []
            if text[k:k + 2] in ('&&', '||', ';;'): k += 1
        elif ch == '|': seg()
        elif ch in '()' and not ps: word(); raw += ch
        elif ch.isspace(): word(); raw += ch
        elif ch in '<>':
            if ch == '>' and w and w.isdigit(): w = None            # 2>/dev/null의 2는 낱말이 아니다
            word(); words.append(ch); raw += ch
        else:
            m = PLAIN.match(text, k); s = m[0] if m else ch; w = (w or '') + s; raw += s; k += len(s); continue
        k += 1
    if q: return None, bodies                                      # 따옴표가 맞지 않으면 나누지 않는다
    seg()
    if pipe: pipes.append(pipe)
    return pipes, bodies

def _command(words):
    """(명령 이름, 나머지 낱말). 앞의 변수 지정·sudo·env·제어어는 건너뛴다."""
    i = 0
    while i < len(words) and (re.match(r'^[A-Za-z_]\w*=', words[i]) or words[i] in ('sudo', 'env', 'time', 'nohup', 'command', 'then', 'do', 'else', 'if', '!', '{', '&', 'exec', 'nice', '$')): i += 1
    if i >= len(words): return '', []
    return re.split(r'[\\/]', words[i])[-1], words[i + 1:]

def _own_cli(words, cli):
    return cli and any(os.path.realpath(_expand(w)) == os.path.realpath(cli) for w in words[:12] if w.endswith('.py'))

def _args_no_out(rest):
    out, skip = [], False
    for w in rest:
        if w == '>': skip = True; continue
        if skip: skip = False; continue
        if w not in ('<', '&'): out.append(w)
    return out

def _files_from(args, cwd):
    """명령에 적힌 파일과 별표·폴더 안의 파일."""
    out = []
    for a in args:
        if a.startswith('-') and '=' not in a: continue
        a = a.split('=', 1)[1] if a.startswith('-') else a
        for v in _variants(a)[:2]:
            p = v if os.path.isabs(v) else os.path.join(cwd, v)
            if os.path.isfile(p): out.append(p)
            elif re.search(r'[*?\[]', v): out += [f for f in G.iglob(p) if os.path.isfile(f)]
    return [f for f in dict.fromkeys(out) if ext(f) in TABLE + MAYBE or in_results(f) or SAVED.search(f.replace(os.sep, '/'))]

def _opts(args, vals):
    """낱말들을 [(옵션, 값)]과 나머지로 나눈다. vals는 값을 받는 옵션."""
    o, pos, i, only = [], [], 0, False
    while i < len(args):
        a = args[i]; i += 1
        if only or a == '-' or not a.startswith('-'): pos.append(a); continue
        if a == '--': only = True; continue
        if a.startswith('--'):
            k, e, v = a.partition('=')
            if not e and k in vals and i < len(args): v = args[i]; i += 1
            o.append((k, v)); continue
        for j in range(1, len(a)):
            k, v = '-' + a[j], a[j + 1:].lstrip('=')
            if k in vals:
                if not v and i < len(args): v = args[i]; i += 1
                o.append((k, v)); break
            o.append((k, ''))
    return o, pos
RG_VALS = set('-g -t -T -e -f -A -B -C -m -M -j -E -r -d --glob --iglob --type --type-not --type-add --type-clear --regexp --file --after-context --before-context --context --max-count --max-columns --threads --encoding --replace --max-depth --maxdepth --max-filesize --pre --pre-glob --path-separator --colors --color --ignore-file --engine --sort --sortr --field-match-separator --field-context-separator --context-separator --regex-size-limit --dfa-size-limit --hyperlink-format'.split())
GREP_VALS = set('-e -f -m -A -B -C -d -D --regexp --file --max-count --after-context --before-context --context --include --exclude --exclude-dir --exclude-from --label --directories --devices --binary-files --group-separator'.split())
VALS = {'rg': RG_VALS, 'ug': (GREP_VALS | RG_VALS) - {'-r', '-d', '-E', '-T'}, 'ag': set('-A -B -C -G -m -g -W -p --ignore --ignore-dir --depth --pager --path-to-ignore --file-search-regex'.split()), 'ack': set('-A -B -C -m -g --type --type-set --type-add --ignore-dir --ignore-directory --ignore-file --pager'.split())}
VALS['ugrep'] = VALS['ug']
NAMES_ONLY = set('-l -c -q --files-with-matches --files-without-match --files-without-matches --count --count-matches --quiet --silent --files --type-list --version --help'.split())
def _silent(name, o):
    """검색 명령이 파일 이름이나 개수만 내놓는지. rg의 -L은 링크 따라가기라 해당하지 않는다."""
    k = {x for x, _ in o}
    return bool(k & NAMES_ONLY) or name != 'rg' and '-L' in k or name in ('ag', 'ack') and '-g' in k

def _as_text(name, o):
    """이진 파일의 내용도 글자로 내놓게 하는 옵션이 있는지. 글자 방식을 정해 주면(rg -E utf-16le) 이진 xls의 한글까지 풀려 나온다."""
    return any(k in ('-a', '--text') or k == '--binary-files' and v == 'text' or name in VALS and k in ('-E', '--encoding') and re.match(r'utf-?16', v, re.I) for k, v in o)

def _patterns(name, o, pos):
    """(정규식 종류, 검색어들). 파일에서 읽거나 뒤집어 찾는 검색은 None(무엇이 나올지 모름)."""
    k = {x for x, _ in o}; mode = 'F' if k & {'-F', '--fixed-strings', '-Q', '--literal'} or name == 'fgrep' else 'E' if name in VALS or name == 'egrep' or k & {'-E', '-P', '--extended-regexp', '--perl-regexp'} else 'B'
    if k & {'-f', '--file', '-v', '--invert-match', '--passthru', '--passthrough'}: return None
    return mode, [v for x, v in o if x in ('-e', '--regexp')] or pos[:1]

def _grx(p):
    out, i = '', 0
    while i < len(p):
        j = p.find(']', i + 2) if p[i] == '[' else -1
        if p.startswith('**/', i): out += '(?:.*/)?'; i += 3
        elif p.startswith('**', i): out += '.*'; i += 2
        elif p[i] == '*': out += '[^/]*'; i += 1
        elif p[i] == '?': out += '[^/]'; i += 1
        elif j > 0: x = p[i + 1:j].replace('\\', '\\\\'); out += '[' + ('^' + x[1:] if x[0] in '!^' else x) + ']'; i = j + 1
        else: out += re.escape(p[i]); i += 1
    return out
def _hit(p, rel, whole, icase=False):
    """rg 방식의 무늬 맞추기: 빗금이 없으면 이름만 본다. whole이 거짓이면(빼는 쪽) 위 폴더 이름도 본다."""
    p = p.replace('\\', '/'); p = p[2:] if p.startswith('./') else p; deep = '/' in p.rstrip('/'); parts = rel.split('/')
    try: rx = re.compile(_grx(p.strip('/')) + r'\Z', re.S | (re.I if icase else 0))
    except re.error: return False
    for i in [len(parts)] if whole else range(1, len(parts) + 1):
        if p.endswith('/') and i == len(parts): continue
        if rx.match('/'.join(parts[:i]) if deep else parts[i - 1]): return True
    return False

def _filter(name, o, raw, cwd):
    """검색 옵션을 풀어 (그 파일이 실제로 검색되는지 답하는 함수, 표가 걸릴 수 있는지, CSV를 뺐는지)를 돌려준다."""
    get = lambda *ks: [v for k, v in o if k in ks]; low = lambda p: p.lower().rsplit('.', 1)[-1]
    def braces(v): return [v] if '{' in v and re.search(r'["\'][^"\'\s]*' + re.escape(v), raw) else _braces(v)   # 따옴표 안의 중괄호는 grep에게는 그냥 글자다
    gl = [(x.lstrip('!'), x.startswith('!'), k == '--iglob') for k, v in o if k in ('--glob', '--iglob') or k == '-g' and name in ('rg', 'ug', 'ugrep') for x in _braces(v)]
    inc = [x for v in get('--include') for x in braces(v)]; exc = [x for v in get('--exclude', '--ignore') for x in braces(v)]; excd = [x.rstrip('/') for v in get('--exclude-dir', '--ignore-dir', '--ignore-directory', '--ignore') for x in braces(v)]
    types = set(get('-t', '--type')) if name == 'rg' and not get('--type-add') else set(); nots = set(get('-T', '--type-not')) if name == 'rg' else set(); same = G.fnmatch.fnmatchcase
    def ok(f):
        rel = os.path.relpath(f, cwd).replace(os.sep, '/'); base = rel.split('/')[-1]; st = None
        if types and 'all' not in types and not ('csv' in types and base.endswith('.csv')) or 'csv' in nots and base.endswith('.csv'): return False
        for p, neg, ic in gl:
            if _hit(p, rel, not neg, ic): st = not neg
        if st is False or st is None and any(not neg for _, neg, _ in gl): return False
        if inc and not any(same(base, p) for p in inc) or any(same(base, p) for p in exc): return False
        return not any(same(d, p) for d in rel.split('/')[:-1] for p in excd)
    want = [p for p, neg, _ in gl if not neg] + inc
    can = not (want and all(re.search(r'\.[A-Za-z0-9]+$', p) and '.' + low(p) not in TABLE for p in want)) and not (types and not types & {'csv', 'all'})
    return ok, can, 'csv' in nots or any(p.lower() == '*.csv' for p in exc + [p for p, neg, _ in gl if neg])

def _rx(p, mode):
    """검색어를 파이썬 정규식으로 옮긴다. mode는 F(글자 그대로) B(grep 기본) E(rg·grep -E). 뜻이 갈리면 None."""
    if mode == 'F': return re.escape(p)
    if re.search(r'\\[nrpPhKRQXzZA1-9]|\[[:.=]|\(\?(?!:|i\))|\)[*+{?]|\}[*+{]|[*+][*+{]', p) or mode == '' and re.search(r'[\\^$*+?()\[\]{}|.]', p): return None
    if mode == 'B':
        out, i = '', 0
        while i < len(p):
            c, n = p[i], p[i + 1:i + 2]
            if c == '\\' and n: out += n if n in '+?|(){}' else c + n; i += 2; continue
            j = p.find(']', i + 2) if c == '[' else -1
            if j > 0: out += p[i:j + 1]; i = j + 1; continue
            out += '\\' + c if c in '+?|(){}' or c == '*' and out in ('', '^') else c; i += 1
        p = out
    return re.sub(r'\\[<>]', lambda m: '\\b', p)
def _may_hit(f, pats):
    """검색어가 그 파일의 어느 줄에 걸릴 수 있는지. 확실히 안 걸릴 때만 거짓이다(안 걸리면 그 파일의 내용은 나오지 않는다)."""
    if not pats or not all(isinstance(p, str) and p and '\n' not in p for p in pats[1]): return True
    rx = [_rx(p, pats[0]) for p in pats[1]]
    if not rx or None in rx: return True
    try:
        if os.path.getsize(f) > 5_000_000: return True
        b = open(f, 'rb').read(); r = [re.compile(unicodedata.normalize('NFC', p), re.I | re.M) for p in rx]
    except (OSError, re.error, OverflowError): return True
    for enc in ('utf-16',) if b[:2] in (b'\xff\xfe', b'\xfe\xff') else ('utf-8-sig', 'cp949'):
        try: t = unicodedata.normalize('NFC', b.decode(enc)).replace('\r\n', '\n')
        except UnicodeError: continue
        return any(p.search(t) for p in r)
    return True                                                    # 글자를 풀지 못하면 모르는 것이다

def _search(name, args, raw, cwd, piped=False):
    """글을 뒤지는 명령: 실제로 검색될 파일만 살핀다. 검색어와 폴더를 자리로 구분하고, 빼는 옵션은 표를 정말 뺄 때만 인정한다."""
    rec = True; o = []; pats = None; binary = False
    if name == 'findstr':
        op = [a.lower() for a in args if a.startswith('/')]; pos = [a for a in args if not a.startswith('/')]
        if '/m' in op: return None
        paths = pos if any(a.startswith(('/c:', '/g:')) for a in op) else pos[1:]; rec = '/s' in op; pats = ('', pos[0].split()) if pos and paths == pos[1:] and '/v' not in op else None
        if rec: o = [('--iglob', os.path.basename(p.replace('\\', '/'))) for p in paths if '*' in p]; paths = [os.path.dirname(p.replace('\\', '/')) or '.' if '*' in p else p for p in paths]
        if not paths: return None
    elif name in ('select-string', 'sls'):
        pos, k, got, pat = [], None, {}, False
        for a in args:
            if k: got.setdefault(k, []).extend(a.split(',')); k = a.endswith(',') and k or None
            elif re.match(r'-[A-Za-z]', a): k = next((x for x in ('path', 'literalpath', 'pattern', 'include', 'exclude', 'context', 'encoding') if x.startswith(a[1:].lower())), None); pat = pat or k == 'pattern'; got.setdefault(a[1:].lower(), [])
            else: pos += a.split(',')
        if 'quiet' in got: return None
        paths = got.get('path', []) + got.get('literalpath', []) + (pos if pat else pos[1:]); o = [('--iglob', x) for x in got.get('include', [])] + [('--iglob', '!' + x) for x in got.get('exclude', [])]
        if not paths: return None
        rec = False
    else:
        o, pos = _opts(args, VALS.get(name, GREP_VALS)); keys = {k for k, _ in o}
        if _silent(name, o): return None
        binary = _as_text(name, o)
        paths = pos if keys & {'-e', '-f', '--regexp', '--file'} else pos[1:]; pats = _patterns(name, o, pos)
        if name not in VALS: rec = bool(keys & {'-r', '-R', '--recursive', '--dereference-recursive'}) or ('-d', 'recurse') in o
        if not paths:
            if piped if name in VALS else not rec: return None      # 앞 명령의 출력만 뒤진다
            paths = ['.']
    roots, files = [], []
    for a in paths:
        for v in _variants(a)[:2]:
            p = v if os.path.isabs(v) else os.path.join(cwd, v)
            if os.path.isfile(p): files.append((p, '')); break
            if os.path.isdir(p): roots.append(p); break
            if '$' in v: roots.append(cwd); break
            if re.search(r'[*?\[]', v):
                for f in G.iglob(p): files.append((f, 'search')) if os.path.isfile(f) else roots.append(f)
                break
    ok, can, dropped = _filter(name, o, raw, cwd)
    for f, h in files:
        if (printable(f) or binary and ext(f) in RAW) and (not h or ok(f) and _may_hit(f, pats)) or in_results(f):
            d = _any([f])
            if d: d.hint = d.hint or h; return d
    if not rec or not roots or not can: return None
    try: d = _any((f for f in _texts(roots, binary) if ok(f) and _may_hit(f, pats)), 10)
    except Unsure as e:
        if dropped and e.args[0] != 'more': return None
        raise Unsure('more' if e.args[0] == 'more' else 'search')
    if d: d.hint = 'search'
    return d

GIT_SHOW = ('diff', 'show', 'grep', 'blame', 'annotate', 'cat-file', 'log', 'stash', 'whatchanged', 'diff-tree')
GIT_KEEP = re.compile(r'--(?:cached|staged|merge-base|all|branches|no-merges|first-parent|follow|reverse|root|(?:diff-filter|since|until|after|before|author|grep|max-count|skip)=.*)|-\d+|-n\d*|-[SG].*')
def _git_run(base, args):
    import subprocess
    r = subprocess.run(['git', *args], cwd=base, stdin=subprocess.DEVNULL, capture_output=True, timeout=4, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    return [x for x in r.stdout.decode('utf-8', 'replace').strip('\n').split('\0') if x.strip()] if getattr(r, 'returncode', 0) == 0 else None

def _git(rest, raw, cwd):
    """git이 내용을 내놓는 명령이면, 실제로 나올 파일 이름을 git에게 물어 그것만 살핀다."""
    base, i = cwd, 0
    while i < len(rest) and rest[i].startswith('-'):
        if rest[i] == '-C' and i + 1 < len(rest): base = os.path.join(base, _expand(rest[i + 1]))
        i += 2 if rest[i] in ('-C', '-c', '--git-dir', '--work-tree') else 1
    sub, a = rest[i] if i < len(rest) else '', _args_no_out(rest[i + 1:]); patch = any(re.fullmatch(r'-p|-u|--patch|-U\d+|--unified=\d+|--patch-with-stat', x) for x in a)
    if sub not in GIT_SHOW or not os.path.isdir(base) or sub in ('log', 'whatchanged') and not patch and not any(x.startswith('-L') for x in a) or sub == 'stash' and not (a[:1] == ['show'] and patch): return None
    if not patch and any(re.fullmatch(r'--(?:stat|shortstat|numstat|name-only|name-status|summary|dirstat|no-patch|quiet|check)(?:=.*)?|-s|-t|-e', x) for x in a) and sub not in ('grep', 'blame', 'annotate'): return None
    top = base
    while not os.path.exists(os.path.join(top, '.git')) and os.path.dirname(top) != top: top = os.path.dirname(top)
    if not os.path.exists(os.path.join(top, '.git')): top = base
    cut = a.index('--') if '--' in a else None; head, spec = a[:cut], a[cut + 1:] if cut is not None else []
    raw_text = any(x in ('-a', '--text') for x in head)
    def one(names, where, whole=raw_text):
        """이름으로 적힌 파일들. 지금 폴더에 없는 CSV는 확인할 수 없으므로 막는다. whole이면 이진 파일도 내용이 그대로 나온다(git show 커밋:파일, --text)."""
        found = [next((p for p in (os.path.join(w, n) for w in where) if os.path.isfile(p)), None) for n in names]
        d = _any([p for p in found if p and (printable(p) or whole and ext(p) in RAW)])
        if d: d.hint = 'search'; return d
        if any(p is None and ext(n) in TEXT + RAW for p, n in zip(found, names)): return Decision(True, '지금 폴더에 없는 표의 옛 내용이 나올 수 있어 확인하지 못했습니다', hint='search')
    if '--no-index' in a: return _any(_files_from([x for x in a if x != '--'], base))
    blobs = [x.split(':', 1)[1] for x in head if re.match(r'^[^:-][^:]*:[^:]', x) and not x.startswith(':')] if sub in ('show', 'cat-file') else []
    if blobs:
        d = one(blobs, [top, base], True)
        if d or len(blobs) == len([x for x in head if not x.startswith('-')]): return d
    if sub == 'cat-file': return None
    if sub in ('blame', 'annotate'): return one((spec or [x for x in head if not x.startswith('-')])[-1:], [base, top])
    try:
        if sub == 'grep':
            o, pos = _opts(head, GREP_VALS)
            if _silent('git', o): return None
            pats = _patterns('git', o, pos); pos = pos if {k for k, _ in o} & {'-e', '-f'} else pos[1:]
            names = _git_run(base, ['ls-files', '-z', '--', *(spec or [p for p in pos if os.path.exists(os.path.join(base, p)) or p.startswith(':') or '*' in p])]); where = [base]
            names = names and [n for n in names if (printable(os.path.join(base, n)) or raw_text and ext(n) in RAW) and _may_hit(os.path.join(base, n), pats)]
        else:
            fmt = ['--format='] if sub in ('show', 'log', 'whatchanged') else []
            names = _git_run(base, [sub, *(['show'] if sub == 'stash' else []), '--name-only', '-z', *fmt, *[x for x in (head[1:] if sub == 'stash' else head) if not x.startswith('-') or GIT_KEEP.fullmatch(x)], *(['--', *spec] if cut is not None else [])]); where = [top]
            if names is None: names = _git_run(base, ['ls-files', '-z', '--', *spec]); where = [base]
        if names is None: return None                              # git 저장소가 아니면 git도 내용을 내놓지 못한다
        return one([n.strip('\n') for n in names], where)
    except Unsure: raise Unsure('search')
    except Exception: pass
    d = _any(_texts([base]))                                       # git에게 묻지 못했으면 폴더 전체로 본다
    if d: d.hint = 'search'
    return d

def _low(name): n = name.lower(); return n if n == 'explorer.exe' else re.sub(r'\.exe$', '', n)
def _unwrap(words):
    """uv run X, npx X, timeout 10 X처럼 다른 명령을 대신 띄우는 명령을 벗긴다."""
    for _ in range(4):
        name, rest = _command(words); low = _low(name)
        if low == 'uv' and rest[:1] == ['run'] or low in ('poetry', 'pipenv', 'pdm', 'hatch', 'rye') and rest[:1] == ['run']: rest = rest[1:]
        elif low == 'uv' and rest[:2] == ['tool', 'run']: rest = rest[2:]
        elif low == 'uv': return ['true']                          # uv sync·add·pip 등은 내용을 내놓지 않는다
        elif low == 'timeout': rest = [x for x in rest]
        elif low not in ('npx', 'bunx', 'pnpx', 'uvx'): return words
        i = 0
        while i < len(rest) and rest[i].startswith('-') and rest[i] != '-': i += 2 if rest[i] in ('--with', '-w', '--with-requirements', '--python', '-p', '--package', '--project', '--directory', '--env-file', '--extra', '--group', '--index', '--from', '-k', '-s') else 1
        if low == 'timeout': i += 1
        if i >= len(rest): return ['true']
        words = rest[i:]
    return words

def _sink(pipe, i, ps, shows):
    """파일 이름 목록이 내용을 내놓는 명령으로 넘어가는지: '' | 'search' | 'show'"""
    words, cand = pipe[i][1], []
    for k, w in enumerate(words):
        if w in ('-exec', '-execdir', '-ok'): cand.append(words[k + 1:])
    for raw, w in pipe[i + 1:]:
        n, a = _command(w); n = _low(n)
        if n in ('xargs', 'parallel'):
            j = 0
            while j < len(a) and a[j].startswith('-'): j += 2 if a[j] in ('-I', '-n', '-P', '-L', '-d', '-s', '-E', '-a', '-j', '--max-args', '--max-procs', '--delimiter') else 1
            cand.append(a[j:])
        elif n in ('while', 'for') and shows: return 'show'
        elif ps and n in PSREAD: cand.append([n])
        elif ps and n in ('foreach-object', '%', 'foreach'): cand += [[x] for x in re.findall(r'[\w-]+', raw) if x.lower() in PSREAD or INTERP.match(x)]
    out = ''
    for c in cand:
        n, a = _command(_unwrap(c)); n = _low(n)
        if not n or n in QUIET or n == 'sed' and any(re.match(r'-[a-zA-Z]*i|--in-place', x) for x in a): continue
        if n in SEARCH and n not in PSREAD:
            if not _silent(n, _opts(a, VALS.get(n, GREP_VALS))[0]): out = out or 'search'
        else: return 'show'
    return out

def _listed(low, rest, here):
    """find·ls·Get-ChildItem이 이름을 내놓을 표 파일들."""
    rest = _args_no_out(rest); at = lambda x: x if os.path.isabs(x) else os.path.join(here, x)
    if low == 'find':
        k = next((i for i, a in enumerate(rest) if a[:1] in '-(!'), len(rest)); tests, pos, neg, flip, j = rest[k:], [], [], False, 0
        while j < len(tests):
            t = tests[j]; j += 1
            if t in ('!', '-not'): flip = True; continue
            if t in ('-exec', '-execdir', '-ok'): break
            if t in ('-name', '-iname', '-path', '-ipath', '-wholename') and j < len(tests): (neg if flip else pos).append((tests[j], t in ('-path', '-ipath', '-wholename'), t.startswith('-i'))); j += 1
            flip = False
        def m(f, p): s = '/' + os.path.relpath(f, here).replace(os.sep, '/') if p[1] else os.path.basename(f); q = p[0].replace('./', '/', 1) if p[1] and p[0].startswith('./') else p[0]; return G.fnmatch.fnmatchcase(s.lower() if p[2] else s, q.lower() if p[2] else q)
        if pos and all(re.search(r'\.[A-Za-z0-9]+$', p[0]) and ext(p[0]) not in TABLE for p in pos): return []   # *.ts처럼 표가 걸릴 수 없음
        roots = [at(_expand(x)) for x in rest[:k] or ['.']]; files = [r for r in roots if os.path.isfile(r)] + tables_under([r for r in roots if os.path.isdir(r)], TABLE, True)
        return [f for f in files if (not pos or any(m(f, p) for p in pos)) and not any(m(f, p) for p in neg)]
    got, paths, k, rec = {'filter': [], 'include': [], 'exclude': [], 'e': []}, [], None, low in ('fd', 'fdfind')
    for a in rest:
        if k: got[k] += a.split(','); k = None if not a.endswith(',') else k; continue
        if a.startswith('-'):
            n = a.lstrip('-').lower(); k = next((x for x in ('filter', 'include', 'exclude') if len(n) > 2 and x.startswith(n)), None) or ('e' if low in ('fd', 'fdfind') and n in ('e', 'extension') else None)
            rec = rec or a in ('-R', '--recursive') or n in ('recurse', 's', 'r') and low not in ('ls', 'find')
            if n == 'directory': return []
        else: paths += a.split(',')
    out = []
    for p in paths or ['.']:
        p = at(_expand(p))
        if os.path.isdir(p): out += tables_under([p], TABLE, True) if rec else [f for f in (os.path.join(p, x) for x in sorted(os.listdir(p))) if os.path.isfile(f) and ext(f) in TABLE + MAYBE]
        elif re.search(r'[*?\[]', p):
            if rec: out += [f for f in tables_under([os.path.dirname(p)] if os.path.isdir(os.path.dirname(p)) else [], TABLE, True) if G.fnmatch.fnmatch(os.path.basename(f), os.path.basename(p))]
            else: out += [f for f in G.iglob(p) if os.path.isfile(f) and ext(f) in TABLE + MAYBE]
        elif os.path.isfile(p): out.append(p)
        elif rec: out += tables_under([here], TABLE, True)
    same = lambda f, ps: any(G.fnmatch.fnmatch(os.path.basename(f), q) for q in ps)
    return [f for f in dict.fromkeys(out) if (not got['filter'] or same(f, got['filter'])) and (not got['include'] or same(f, got['include'])) and not same(f, got['exclude']) and (not got['e'] or ext(f).lstrip('.') in got['e'])]

def _quoted(args, strip=True):
    """낱말들을 다시 글로 잇는다. 메시지·설명으로 보이는 낱말(빈칸이 있고 표 이름으로 끝나지 않는 글)은 뺀다."""
    out, prev = [], ''
    for a in args:
        talk = strip and re.search(r'\s', a) and not re.search(EXT + r'\s*$', a, re.I) and not re.search(r'[=()"\'\x60;|<>]', a) and not re.fullmatch(r'-c|-e|--?(?:command|execute|query|eval|sql|code)', prev, re.I) and '\n' not in a or re.fullmatch(PROSEOPT, prev, re.I) or re.match(PROSEOPT + '=', a, re.I)
        prev = a
        if not talk: out.append('"%s"' % a if '"' not in a else "'%s'" % a if "'" not in a else a)
    return ' ' + ' '.join(out)

@_bounded
def check_shell(cmd, cwd, cli=None, ps=False, depth=0):
    """셸 명령 하나를 살핀다."""
    pipes, bodies = split(cmd, ps); cwd = cwd or os.getcwd()
    if pipes is None: return scan_text(cmd, cwd) or _any(_files_from(cmd.split(), cwd)) and Decision(True, '따옴표가 맞지 않아 어느 파일을 읽는지 확인하지 못한 명령입니다', hint='path') or Decision()
    assigns = dict(re.findall(r'(?:^|[;\s&(])\$?([A-Za-z_]\w*)\s?=\s?["\']?([^"\'\n;]+)', cmd)); cwds = [cwd]
    def fill(s): return re.sub(r'\$\{?([A-Za-z_]\w*)\}?', lambda m: cwds[-1] if m[1] == 'PWD' else assigns.get(m[1], m[0]), s) if '$' in s else s
    names = [_low(_command(_unwrap(w))[0]) for pipe in pipes for _, w in pipe]; shows = any(n in SHOW or n in SEARCH or INTERP.match(n) for n in names)
    for pipe in pipes:
        for i, (raw, words) in enumerate(pipe):
            here = cwds[-1]
            if _own_cli(words, cli): continue
            words = _unwrap([fill(w) for w in words]); name, rest = _command(words); low = _low(name)
            inner = [a or b for a, b in re.findall(r'\$\(([^()]*)\)|\x60([^\x60]*)\x60', raw)] if not ps else []
            for sub in inner if depth < 3 else ():
                d = check_shell(sub, here, cli, ps, depth + 1)
                if d.block: return d
            if low in ('cd', 'pushd', 'set-location', 'chdir') and rest:
                for v in _variants(rest[-1]):
                    p = v if os.path.isabs(v) else os.path.join(here, v)
                    if os.path.isdir(p): cwds.append(p); break
                continue
            raw = fill(raw); args = _args_no_out(rest)
            if '<' in words:
                d = _any(_files_from(args, here))
                if d: return d
            if low in ('unzip', '7z', '7za', '7zz', 'tar', 'bsdtar', 'expand-archive') and (low in ('unzip', 'expand-archive') and not re.search(r'\s-(?:l|Z|t)', raw) or low.startswith('7z') and re.search(r'\s[xe]\s', raw) or 'tar' in low and re.search(r'\s(?:-?\w*x|--extract)', raw)):       # 엑셀·한글문서·워드의 압축을 풀면 속 글이 그대로 나온다
                d = _any([f for f in _files_from(args, here) if ext(f) in DOC + ('.xlsx', '.xlsm', '.cell')])
                if d: d.why = '개인정보가 든 파일의 압축을 풀면 내용이 그대로 나옵니다'; return d
            if low in ('unzip', '7z', '7za', '7zz', 'tar', 'bsdtar', 'zcat', 'gzcat', 'gunzip', 'gzip') and re.search(r'^\s*(?:g?zcat)|\s-(?:[a-zA-Z]*[pcO]|so)\b|\s--(?:stdout|to-stdout)|\sx\w*O', raw):
                d = _packed(args, here, raw)
                if d: return d
            if low == 'git':
                d = _git(rest, raw, here)
                if d: return d
                if 'ls-files' not in rest: continue
            sink = _sink(pipe, i, ps, shows) if low in LISTER or low in ('echo', 'printf', 'rg', 'git', 'write-output') or low in SEARCH and _silent(low, _opts(args, VALS.get(low, GREP_VALS))[0]) else ''
            if sink:
                files = _listed(low, rest, here) if low in LISTER else _files_from(args, here) if low in ('echo', 'printf', 'write-output') else [f for f in tables_under([here], TABLE, True) if _filter(low, _opts(args, VALS.get(low, GREP_VALS))[0], raw, here)[0](f)]
                d = _any([f for f in files if sink != 'search' or printable(f)])
                if d: d.hint = 'search' if sink == 'search' else d.hint or 'glob'; return d
            if low in LISTER or low == 'git': continue
            if low in ('echo', 'printf', 'write-output') and (any(INTERP.match(_command(w)[0]) for _, w in pipe[i + 1:]) or '>' in words and READER.search(raw) and any(INTERP.match(n) for n in names)):
                d = scan_text(raw, here, cwds)                     # 코드를 만들어 바로 돌리는 경우
                if d: return d
            if low in MOVER and len(args) >= 2:
                dst = [a for a in args if not a.startswith('-')][-1:] or ['']; e = ext(dst[0])
                srcs = [a for a in args if a != dst[0] and ext(a) in TABLE]
                if srcs and e and (e not in TABLE + MAYBE or e in MD) and '/' not in e and not os.path.isdir(os.path.join(here, _expand(dst[0]))):
                    d = _any(_files_from(srcs, here))
                    if d: d.why = '개인정보가 든 표를 다른 확장자로 바꾸면 보호가 풀립니다'; return d
            if low in QUIET or not low: continue
            if low == 'sed' and any(re.match(r'-[a-zA-Z]*i|--in-place', a) for a in args) and '-n' not in args: continue
            if low in SEARCH:
                d = _search(low, args, raw, here, i > 0)
                if d: return d
                continue
            if low == 'for' or low in SHOW:
                if low == 'for' and not shows: continue            # 이름만 쓰는 반복문
                if low in ('sed', 'awk', 'gawk', 'mawk', 'jq') and not any(a in ('-e', '-f', '--expression', '--file') for a in args):
                    k = next((j for j, a in enumerate(args) if not a.startswith('-') and not (j and args[j - 1] in ('-F', '-v'))), None)
                    more = args[k] if k is not None and low != 'jq' else ''; args = [a for j, a in enumerate(args) if j != k]
                    args += [m for m in re.findall(r'<\s*"([^"]+)"', more)]                   # awk의 getline < "파일"
                files = _files_from(args, here)
                for j, w in enumerate(args):                       # cat $(ls *.csv | head -1), for f in $(find …)
                    if w in LISTER and '$' in args[:j] + ['$' if '\x60' in raw else '']: files += _listed(w, args[j + 1:], here)
                for sub in inner:
                    n, a = _command((split(sub)[0] or [[('', [])]])[0][0][1]) if split(sub)[0] else ('', [])
                    if _low(n) in LISTER: files += _listed(_low(n), a, here)
                d = _any(dict.fromkeys(files)) or scan_text(_quoted(args, False), here, cwds, args, low in ('duckdb', 'sqlite3'))
                if d: return d
            elif INTERP.match(name) or words and ext(words[0]) in SCRIPT:
                k = next((j for j, a in enumerate(rest) if re.fullmatch(r'-c|-lc|/c|/k|-Command|-ic', a, re.I)), None) if low in SHELLS else None
                if k is not None:
                    d = check_shell(' '.join(rest[k + 1:]), here, cli, low in ('powershell', 'pwsh'), depth + 1) if depth < 4 else Decision()
                    if d.block: return d
                    continue
                if '-m' in rest[:-1] and rest[rest.index('-m') + 1].split('.')[0] in TOOLMOD | {'http'}: continue
                k = next((j for j, a in enumerate(rest[:-1]) if re.fullmatch(r'-[a-z]*[ceE]|-pe|-ne|--eval|--print|-p', a)), None)
                if k is None or not re.match(r'py|node|deno|bun', low) or not names_only(rest[k + 1]) or any(ext(a) in TABLE for a in rest[k + 2:]):
                    d = scan_text(PROSE.sub(' ', re.sub(r'>{1,2}\s*(?:"[^"]*"|\'[^\']*\'|\S+)', ' ', raw)) if k is not None else _quoted(args), here, cwds, args)
                    if d: return d
                for a in [words[0]] + rest:
                    if ext(a) in SCRIPT or low in ('bash', 'sh', 'source', '.', 'zsh') and not a.startswith('-'):
                        for v in _variants(a)[:2]:
                            p = v if os.path.isabs(v) else os.path.join(here, v)
                            if os.path.isfile(p):
                                d = _script(p, here, args)
                                if d: return d
                                break
                    elif re.fullmatch(r'[\w.]+', a) and '-m' in rest and os.path.isfile(os.path.join(here, a.replace('.', os.sep) + '.py')):
                        d = _script(os.path.join(here, a.replace('.', os.sep) + '.py'), here, args)
                        if d: return d
            else:
                if low in ('curl', 'wget', 'http', 'https'):       # 주소나 보내는 글이 아니라 실제로 올리는 파일만 본다
                    args = [a.split('@', 1)[1] if re.match(r'(?:[^=\s"{}]+=)?@', a) else a for j, a in enumerate(args) if re.match(r'(?:[^=\s"{}]+=)?@', a) or 'file:' in a or args[j - 1:j] in (['-T'], ['--upload-file'], ['-K'])]
                    d = _any(_files_from(args, here))
                    if d: return d
                d = scan_text(re.sub(r'>{1,2}\s*(?:"[^"]*"|\'[^\']*\'|\S+)', ' ', raw) if ps else _quoted([name] + args), here, cwds, args, ps)
                if d: return d
            if len(pipe) > 1 and any(INTERP.match(_command(w)[0]) for _, w in pipe):
                for a in rest:
                    p = os.path.join(here, _expand(a))
                    if ext(a) in SCRIPT and os.path.isfile(p):
                        d = _script(p, here, args)
                        if d: return d
    for shell, b in bodies:
        d = check_shell(b, cwds[-1], cli, False, depth + 1) if shell and depth < 4 else None if names_only(b) else scan_text(fill(b), cwds[-1], cwds)
        if d and d.block: return d
    return Decision()

def _packed(args, here, raw):
    """압축 파일 안의 내용을 화면으로 꺼내는 명령: 표가 들었을 때만 막는다."""
    import tarfile, zipfile
    for f in [x for a in args if not a.startswith('-') for v in _variants(a)[:1] for x in (G.glob(os.path.join(here, v)) if re.search(r'[*?\[]', v) else [os.path.join(here, v)]) if os.path.isfile(x)]:
        if ext(f) in TABLE:
            d = _any([f])
            if d: return d
            continue
        try: inside = zipfile.ZipFile(f).namelist() if zipfile.is_zipfile(f) else tarfile.open(f).getnames()[:20000]
        except Exception: inside = [os.path.splitext(f)[0]]
        if any(ext(n) in TABLE for n in inside): return Decision(True, '압축 파일 안의 표를 화면으로 바로 꺼내는 명령입니다', hint='zip')
        return None
    if HAS.search(raw): return Decision(True, '압축 파일 안의 표를 화면으로 바로 꺼내는 명령입니다', hint='zip')

@_bounded
def check_grep(path, pattern_glob, mode, cwd, kind=None, pattern=None):
    """검색 도구. 파일 이름만 찾는 방식은 통과시킨다."""
    p = _expand(path) if path else cwd; p = p if os.path.isabs(p) else os.path.join(cwd, p)
    if os.path.isfile(p): return check_file(p)
    if mode not in ('content',) or not os.path.isdir(p): return Decision()
    globs = [x for w in str(pattern_glob or '').split() for x in ([w] if '{' in w else w.split(',')) if x]
    ok, can, dropped = _filter('rg', [('--glob', x) for x in globs] + ([('--type', str(kind))] if kind else []), '', p)
    if not can: return Decision()
    try: d = _any((f for f in _texts([p]) if ok(f) and _may_hit(f, ('E', [pattern]) if isinstance(pattern, str) else None)), 10)
    except Unsure as e:
        if dropped and e.args[0] != 'more': return Decision()
        raise Unsure('more' if e.args[0] == 'more' else 'search')
    if d: d.hint = 'search'
    return d or Decision()

def _braces(g):
    m = re.search(r'\{([^{}]*)\}', g)
    return [x for a in m[1].split(',') for x in _braces(g[:m.start()] + a + g[m.end():])] if m else [g]

CODEKEY = re.compile(r'code|script|command|cmd|query|sql|program|expression|function|source|formula|cell', re.I)
PATHKEY = re.compile(r'path|file|uri|url|dir|folder|attachment|input|document', re.I)
RUNTOOL = re.compile(r'exec|run|python|code|jupyter|sql|shell|terminal|bash|kernel|eval|script|console|duckdb', re.I)
@_bounded
def check_strings(value, cwd, depth=0, key='', tool=''):
    """모르는 도구(다른 MCP 등)의 입력: 실제로 있는 표 파일 경로면 살핀다. 메모·메시지 글 속에 파일 이름이 나오는 것은 읽기가 아니다."""
    if depth > 6: return Decision()
    if isinstance(value, dict): value = [(k, v) for k, v in value.items()]
    elif isinstance(value, list): value = [(key, v) for v in value]
    if isinstance(value, list):
        for k, v in value[:200]:
            d = check_strings(v, cwd, depth + 1, str(k), tool)
            if d.block: return d
        return Decision()
    if not isinstance(value, str) or len(value) > 200000: return Decision()
    if len(value) < 500 and '\n' not in value.strip():
        for v in _variants(value.strip().strip('"\'')):
            p = v if os.path.isabs(v) else os.path.join(cwd, v)
            if os.path.isfile(p):
                d = check_file(p)
                if d.block: return d
    if re.search(EXT, value, re.I) and (CODEKEY.search(key) or PATHKEY.search(key) and re.search(EXT + r'["\'\]\s]*$', value, re.I) or RUNTOOL.search(tool.split('__')[-1])):
        return scan_text(value, cwd) or Decision()
    return Decision()

MENTION = re.compile(r'(?<![\w.])@(?:"([^"\n]+)"|\'([^\'\n]+)\'|(\S+))')
def check_prompt(prompt, cwd):
    """사용자가 @로 붙인 글 파일(csv 등)은 도구를 거치지 않고 내용이 통째로 들어간다. 엑셀(zip)은 경로만 들어가므로 두고 본다.
    xls·cell은 속이 글이거나, 이진이어도 압축되지 않아 번호가 그대로 보일 수 있으므로 살핀다."""
    def pasted(p):
        if ext(p) in RAW:
            with open(p, 'rb') as f: return sniff(f.read(4096)) != 'zip'
        return printable(p) or ext(p) == '.pdf' or ext(p) not in TABLE and in_results(p)
    seen = set()
    for m in MENTION.finditer(prompt or ''):
        s = m[1] or m[2] or m[3]
        if s in seen: continue                                     # 같은 파일을 여러 번 적은 긴 글에서 되풀이해 찾지 않는다
        seen.add(s)
        if not m[1] and not m[2]:
            k = re.match(r'.*?\.(?:csv|tsv|tab|txt|dat|psv|cell|nxl|hcdt|xls[xmb]?|pdf|docx?|hwpx?|md)', s, re.I); s = k[0] if k else s
        s = re.sub(r'#L?\d+(?:-L?\d+)?$', '', s)
        for v in _variants(s):
            p = v if os.path.isabs(v) else os.path.join(cwd, v)
            if os.path.isfile(p) and pasted(p):
                d = check_file(p)
                if d.block: return d
    return Decision()

def explain(d, names, allow=False):
    """에이전트에게 보여 줄 안내문. names는 도구 이름 {schema, view, run, write, save_original}."""
    if d.hint == 'saved': return d.why
    k = '' if not d.kinds else ' (%s)' % ', '.join(d.kinds[:5])
    s = '[AI 개인정보 보호기] %s%s. 그래서 직접 읽는 것을 막았습니다.\n' % (d.why, k)
    if d.hint == 'search': return s + '개인정보가 없는 곳에서 찾는 중이라면 CSV와 xls를 빼고 다시 찾으세요. 예: 검색 도구 glob에 "!*.{csv,xls}", rg는 -g "!*.csv" -g "!*.xls", grep은 --exclude="*.csv" --exclude="*.xls", git diff는 -- . ":!*.csv" ":!*.xls". 확장자가 대문자이거나 tsv·cell이면 그것도 같은 방법으로 빼고, 찾을 폴더나 파일을 좁혀 적어도 됩니다.'
    if d.hint == 'more': s += '검사한 결과는 기억해 두므로 같은 명령을 다시 시도하면 이어서 검사합니다. '
    if d.hint in ('many', 'more'): return s + '파일이나 폴더를 좁혀서 정확한 이름으로 몇 개씩 나누어 다시 시도하세요. 검색이라면 CSV를 빼고 찾으세요(rg는 -g "!*.csv", grep은 --exclude="*.csv"). 파일 이름만 볼 때는 ls나 find를 쓰면 됩니다.'
    if d.hint == 'zip': return s + '압축을 먼저 폴더에 푼 다음, 나온 표를 이 플러그인의 도구(schema부터)로 다루세요.'
    if d.hint == 'path': s += '개인정보와 관계없는 파일이라면 파일의 전체 경로를 명령에 직접 적어 다시 시도하세요.\n'
    if d.hint == 'glob': s += '여러 파일을 한꺼번에 고르는 명령이라면 개인정보가 든 표를 빼고 파일 이름을 하나씩 적으세요.\n'
    if d.hint == 'doc': return s + ('이 문서는 %(view)s로 다루세요. 본문과 표를 차례대로, 개인정보를 가려서 보여 줍니다. 표 목록만 필요하면 %(schema)s를 부릅니다. ' % names
                + '압축을 풀거나 다른 형식으로 바꾸거나 다른 프로그램으로 읽어 돌아가지 마세요. 사용자가 이름까지 든 원본을 보고 싶어 하면 한글, 워드, PDF 보기 프로그램에서 직접 열도록 안내하세요. 대화창에 내용을 붙여 넣으라고 권하지 마세요.'
                + ('\n이름이나 연락처 자체가 있어야만 할 수 있는 일이면 하던 일을 멈추고 사용자에게 까닭을 알리세요. 사용자가 대화창 첫 줄에 직접 "원본 허용 파일이름"이라고 입력하면 그 파일만 이 대화에서 열 수 있습니다. 위 도구로 되는 일이면 권하지 마세요.' if allow else ''))
    if d.hint == 'result': s += '사용자가 엑셀이나 탐색기에서 직접 열어 보도록 안내하세요. 에이전트가 확인해야 하면 run에서 결과를 xlsx나 csv로 저장하고 schema와 view로 보세요.\n'
    return s + ('이 파일은 다음 도구로 다루세요. ① %(schema)s: 시트와 열 이름 확인 ② %(view)s: 식별 열을 뺀 내용과 줄 번호 보기 ③ %(run)s: 계산·합치기·변환 ④ %(write)s: 줄 번호별 글을 새 사본에 넣기. 결과는 새 파일로 남깁니다. 사용자가 원본에 저장하라고 한 때에만 이어서 ⑤ %(save_original)s로 원본을 바꿉니다. '
                '다른 이름으로 복사하거나 다른 프로그램으로 읽어 돌아가지 마세요. '
                '사용자가 이름까지 든 원본을 보고 싶어 하면 엑셀이나 한셀에서 직접 열도록 안내하세요. 대화창에 "! 명령"을 입력하거나 내용을 붙여 넣으라고 권하지 마세요. 그 결과도 AI에게 그대로 넘어갑니다.' % names
                + ('\n이름이나 연락처 자체가 있어야만 할 수 있는 일이면 하던 일을 멈추고 사용자에게 까닭을 알리세요. 사용자가 대화창 첫 줄에 직접 "원본 허용 파일이름"이라고 입력하면 그 파일만 이 대화에서 열 수 있습니다. '
                   '위 도구로 되는 일이면 권하지 마세요.' if allow else ''))
