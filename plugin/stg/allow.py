"""사용자가 대화창에 직접 적은 '원본 허용 파일이름'만 그 대화에서 연다.
규칙에 예외를 늘리는 대신, 개인정보로 보이면 일단 막고 여는 결정은 사람이 한다.
이 문구는 사람이 입력한 글에서만 찾는다. 연결부(adapters)가 그런 글만 넘겨야 한다. 주민등록번호·여권번호·운전면허번호가 든 파일은 허용해도 열지 않는다."""
import hashlib, os, re, time
from . import guard as g
from .tables import FIXED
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
