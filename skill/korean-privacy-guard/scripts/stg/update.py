"""새 판이 나왔는지 하루에 한 번 확인하고 사용자에게 한 줄로 알린다. 스스로 설치하지는 않는다.
저장소에 공개된 plugin.json을 내려받아 버전 번호만 읽는다. 표, 파일 이름, 사용자나 컴퓨터를 알아볼 수 있는 값은 보내지 않는다.
받은 글은 숫자와 점으로 된 번호일 때만 쓰고, 나머지는 버린다. 확인하지 못하면 조용히 넘어간다."""
import json, os, re, threading, time
from . import VERSION
URL = 'https://raw.githubusercontent.com/1000ssam/korean-privacy-guard/main/plugin/plugin.json'
DAY = 86400
OFF = 'KOREAN_PRIVACY_GUARD_NO_UPDATE_CHECK'                        # 이 환경 변수가 있거나, 홈 폴더의 상태 폴더에 no-update-check 파일이 있으면 확인하지 않는다

def _path(name):
    from .tools import _state
    return os.path.join(_state(), name)
def _load(name):
    try:
        with open(_path(name), encoding='utf-8') as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}
def _save(name, d):
    p = _path(name); q = '%s.%d' % (p, os.getpid())
    with open(q, 'w', encoding='utf-8') as f: json.dump(d, f)
    os.replace(q, p)

def off():
    from .tools import STATE
    return bool(os.environ.get(OFF)) or os.path.exists(os.path.join(os.path.expanduser('~'), STATE, 'no-update-check'))
def number(v):
    """'0.4.0' → (0, 4, 0). 번호가 아니면 None."""
    return tuple(map(int, v.split('.'))) if isinstance(v, str) and re.fullmatch(r'\d{1,4}(?:\.\d{1,4}){1,2}', v, re.A) else None
def fetch():
    from urllib.request import Request, urlopen
    with urlopen(Request(URL, headers={'User-Agent': 'korean-privacy-guard'}), timeout=5) as r: return json.loads(r.read(20000).decode('utf-8')).get('version')

def check():
    """하루가 지났을 때만 확인한다. 실패해도 하루 뒤에 다시 한다."""
    try:
        old = _load('update.json')
        if off() or 0 <= time.time() - old.get('checked', 0) < DAY: return
        _save('update.json', {**old, 'checked': int(time.time())}); v = fetch()
        if number(v): _save('update.json', {'checked': int(time.time()), 'latest': v})
    except Exception: pass
def start(): threading.Thread(target=check, daemon=True).start()     # 도구가 뜨는 것을 늦추지 않는다

def newer():
    """지금보다 새 판의 번호. 없으면 None."""
    if off(): return None
    v = _load('update.json').get('latest'); n = number(v)
    return v if n and n > number(VERSION) else None
def notice():
    """사용자에게 보일 한 줄. 하루에 한 번만 돌려주고, 알릴 것이 없으면 ''."""
    try:
        v = newer()
        if not v or 0 <= time.time() - _load('update-told.json').get('told', 0) < DAY: return ''
        _save('update-told.json', {'told': int(time.time())})
        return '[AI 개인정보 보호기] 새 판(%s)이 나왔습니다. 지금은 %s입니다. "개인정보 보호기 업데이트해 줘"라고 말하면 바꿀 수 있습니다.' % (v, VERSION)
    except Exception: return ''
