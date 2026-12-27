"""사용자가 대화창에 직접 적은 '원본 허용 파일이름'만 그 대화에서 연다.
규칙에 예외를 늘리는 대신, 개인정보로 보이면 일단 막고 여는 결정은 사람이 한다.
이 문구는 사람이 입력한 글에서만 찾는다. 연결부(adapters)가 그런 글만 넘겨야 한다. 주민등록번호·여권번호·운전면허번호가 든 파일은 허용해도 열지 않는다."""
import hashlib, json, os, re, time
from . import guard as g
from .tables import FIXED
from .tools import STATE as _STATE
SAY = '원본 허용 파일이름'
CLOUD = '클라우드'                                                    # 인터넷에서 가져온 표. 이름을 짚을 수 없어 대화 단위로 허용한다
_HEAD = re.compile(r'^\s*원본\s*허용\s*[:：]?\s+(.+)$')
_FILE = re.compile(r'''"([^"]+)"|'([^']+)'|@?\[?(.+?\.(?:xlsx|xlsm|xltx|xltm|xlsb|xls|cell|csv|tsv|tab|ods|numbers|nxl|hcdt|txt|dat|psv))\]?(?=[\s,、]|$)''', re.I)

def key(path): return CLOUD if path == CLOUD else hashlib.sha256(os.path.normcase(os.path.realpath(path)).encode('utf-8', 'surrogatepass')).hexdigest()[:32]

def asked(prompt):
    """첫 줄이 '원본 허용'으로 시작할 때만 그 줄의 파일 이름들을 돌려준다. 글 중간이나 붙여 넣은 자료 속 문구는 보지 않는다."""
    first = next((x for x in (prompt or '').splitlines() if x.strip()), ''); m = _HEAD.match(first)
    if m and re.match(r'(?:클라우드|구글\s*시트|구글\s*드라이브|드라이브|노션)(?=\s|,|$)', m[1]) and not _FILE.search(m[1]): return [CLOUD]
    return [(x[1] or x[2] or x[3]).strip(' ,、').lstrip('@') for x in _FILE.finditer(m[1])] if m else None

def find(name, cwd):
    """이름에 맞는 파일 하나. 여러 개면 고르지 않는다: (경로 또는 None, 까닭)"""
    hit = []
    for v in g._variants(name):
        p = v if os.path.isabs(v) else os.path.join(cwd, v)
        if os.path.isfile(p): return p, ''
    base = re.split(r'[\\/]', name)[-1]
    try: hit = [f for f in g._listing(cwd) if os.path.basename(f) == base]
    except g.Unsure: return None, '폴더가 커서 찾지 못했습니다. 전체 경로를 적어 주세요'
    if len(hit) == 1: return hit[0], ''
    return None, '같은 이름의 파일이 여러 개입니다. 전체 경로를 적어 주세요' if hit else '그런 파일을 찾지 못했습니다'

def decide(prompt, cwd):
    """허용할 파일과 알릴 말: ([경로], [설명]). 문구가 없으면 (None, [])."""
    names = asked(prompt)
    if names is None: return None, []
    ok, notes = [], []
    if not names: notes.append("파일 이름을 알아보지 못했습니다. '원본 허용 명단.xlsx'처럼 확장자까지 적어야 합니다")
    for n in names:
        if n == CLOUD: ok.append(CLOUD); notes.append('인터넷에서 가져온 표: 이 대화에서 그대로 볼 수 있습니다'); continue
        p, why = find(n, cwd)
        if p and set(FIXED) & set(g.judged(p)[1]): p, why = None, '주민등록번호나 여권번호, 운전면허번호가 들어 있어 허용해도 열지 않습니다'
        if p: ok.append(p); notes.append('%s: 이 대화에서 직접 열 수 있습니다' % n)
        else: notes.append('%s: %s' % (n, why))
    return ok, notes

def _file(session): return 'allow-%s.json' % hashlib.sha256(str(session).encode('utf-8', 'surrogatepass')).hexdigest()[:24]   # 대화마다 따로 둔다. 한 파일에 모으면 동시에 시작한 대화끼리 덮어쓴다
def remember(session, paths):
    g._save(_file(session), {key(p): int(time.time()) for p in paths}, 200)
    try:                                                           # 한 달 지난 기록은 지운다
        d = g._state()
        for n in os.listdir(d):
            if n == 'allow.json' or n.startswith('allow-') and time.time() - os.path.getmtime(os.path.join(d, n)) > 30 * 86400: os.unlink(os.path.join(d, n))
    except OSError: pass

def recall(session):
    g.ALLOWED.clear(); g.ALLOWED.update(g._load(_file(session)) if session else {})

# ---------- 열 하나만 보기: '열 허용 섬현황.xlsx 섬이름' ----------
# 규칙이 '섬이름'을 사람 이름 열로 잘못 본 경우, AI가 후보를 알리고 사용자가 입력하면 그 열만 view에 나온다. 원본을 직접 여는 것은 그대로 막힌다.
SAY_COLUMN = '열 허용 파일이름 열이름'
_COL = re.compile(r'^\s*열\s*허용\s*[:：]?\s+(.+)$')
def asked_columns(prompt):
    first = next((x for x in (prompt or '').splitlines() if x.strip()), ''); m = _COL.match(first)
    if not m: return None
    f = _FILE.search(m[1])
    if not f: return '', []
    return (f[1] or f[2] or f[3]).strip(' ,、').lstrip('@'), [x.strip(' "\'') for x in re.split(r'[,、]', m[1][f.end():]) if x.strip(' "\'')]

def decide_columns(prompt, cwd):
    """(경로, [열 이름], [설명]). 문구가 없으면 (None, [], [])."""
    a = asked_columns(prompt)
    if a is None: return None, [], []
    name, want = a
    if not name or not want: return None, [], ["'%s'처럼 파일 이름과 열 이름을 모두 적어야 합니다" % '열 허용 섬현황.xlsx 섬이름']
    p, why = find(name, cwd)
    if not p: return None, [], ['%s: %s' % (name, why)]
    from . import words as W
    from .reader import read
    from .tables import find_table
    try: cols = [x for sh in read(p).sheets for x in find_table(sh).columns]
    except Exception: return None, [], ['%s: 파일을 읽지 못했습니다' % name]
    ok, notes = [], []
    for w in want:
        hit = [x for x in cols if W.N(w) in (W.N(x.raw), W.N(x.raw.split(' / ')[-1]))]
        if not hit: notes.append("'%s' 열을 찾지 못했습니다. 파일에 적힌 열 이름 그대로 적어 주세요" % w)
        elif any(x.kind in FIXED for x in hit): notes.append("'%s' 열에는 주민등록번호나 여권번호, 운전면허번호가 있어 허용해도 열지 않습니다" % w)
        else: ok.append(W.N(w)); notes.append("'%s' 열: 이 대화에서 view로 볼 수 있습니다" % w)
    return p, ok, notes

def _colfile(session): return _file(session).replace('allow-', 'allow-col-')
def remember_columns(session, path, names):
    old = g._load(_colfile(session)); k = key(path); g._save(_colfile(session), {k: sorted(set(old.get(k, []) + names))}, 200)

def _sources(path):
    """이 파일과, 이 파일을 만든 원본일 수 있는 경로들. 원본의 허용은 '…_작성본'과 '…_결과' 폴더에도 이어진다."""
    d, b = os.path.split(os.path.abspath(path)); stem = os.path.splitext(b)[0]; out = [path]; up, folder = os.path.split(d)
    for base, s in ((d, re.sub(r'_작성본(?:_\d+)?$', '', stem)), (up, re.sub(r'_결과(?:_\d+)?$', '', folder))):
        if s not in (stem, folder): out += [os.path.join(base, s + e) for e in ('.xlsx', '.xlsm', '.xls', '.cell', '.csv', '.tsv')]
    return out

def _slot(path): return os.path.join(os.path.expanduser('~'), _STATE, 'open-%s.json' % key(path))
def grant(columns, args, cwd):
    """훅이 도구 실행 직전에 부른다. 대화를 모르는 MCP 도구에게 이 대화에서 허용한 열을 잠깐(2분) 알려 준다. 허용이 없으면 남은 것을 지운다."""
    ps = [args.get(k) for k in ('path', 'link_path')] + (args.get('paths') if isinstance(args.get('paths'), list) else [])
    for p in ps:
        if not isinstance(p, str) or not p: continue
        p = g.local(p); p = p if os.path.isabs(p) else os.path.join(cwd, p); names = sorted({n for s in _sources(p) for n in columns.get(key(s), [])}); f = _slot(p)
        try:
            if names:
                os.makedirs(os.path.dirname(f), exist_ok=True); t = f + '.%d' % os.getpid()
                with open(t, 'w', encoding='utf-8') as h: json.dump({'until': time.time() + 120, 'columns': names}, h, ensure_ascii=False)
                os.replace(t, f)
            elif os.path.exists(f): os.unlink(f)
        except OSError: pass
def granted(path):
    try: d = json.load(open(_slot(path), encoding='utf-8'))
    except (OSError, ValueError): return set()
    return set(d.get('columns', [])) if isinstance(d, dict) and d.get('until', 0) > time.time() else set()
def columns_of(session): return g._load(_colfile(session)) if session else {}
COLUMN_NOTE = '[AI 개인정보 보호기] 사용자가 열 보기를 허용했습니다. %s. 이 플러그인의 schema와 view로 다시 여세요. 파일을 직접 여는 것은 계속 막힙니다. 허용되지 않은 열이 있으면 사용자에게 까닭을 알리세요.'
