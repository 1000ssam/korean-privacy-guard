"""인터넷에서 가져온 표를 AI에게 넘어가기 직전에 살핀다(구글 시트·드라이브, 노션 데이터베이스, 데이터베이스 조회 결과 등).
열기 전에는 안을 볼 수 없으므로 도구가 돌아온 뒤에 본다. 개인정보가 든 표면 내용을 넘기지 않고 내 컴퓨터에 저장한 뒤, 저장한 파일을 이 플러그인의 도구로 다루게 한다.
줄글 속 이름은 다른 곳과 같이 살피지 않는다. 표의 꼴을 갖춘 것만 본다."""
import base64, binascii, csv, hashlib, html, io, json, os, re, tempfile, time
from .reader import Book, Sheet, Unreadable, sniff
from .tables import judge, judge_path
from .tools import MARK, fresh

# 편지·대화·일정은 사람 이름이 없을 수 없어 살피지 않는다. 표를 가져오는 도구만 본다.
SKIP = re.compile(r'mail|slack|calendar|teams|discord|telegram|message|chat', re.I)
FETCH = re.compile(r'https?://|googleapis|\b(?:gws|gam|gcloud|gsutil|bq|rclone|gdown|gdrive|gsheets?|gspread|notion|ntn|curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod|httpie|psql|mysql|mariadb|mongosh?|sqlcmd|supabase|airtable|onedrive|az)\b', re.I)
def wanted(tool, command=None):
    """이 도구의 결과를 살필지. 명령은 인터넷이나 데이터베이스에서 가져오는 것만 본다."""
    return bool(FETCH.search(command)) if command is not None else not SKIP.search(tool)

META = re.compile(r'^(?:id|_id|url|href|type|object|color|annotations|has_more|next_cursor|created_time|last_edited_time|created_by|last_edited_by|parent|cover|icon|archived|in_trash|public_url|request_id|mimetype|kind|etag|link|bold|italic|strikethrough|underline|code|userenteredformat|effectiveformat|userenteredvalue|effectivevalue)$', re.I)
def _leaf(v, d=0):
    """한 칸의 값을 글로. 노션 속성처럼 여러 겹으로 싸인 값에서 사람이 보는 글만 모은다."""
    if v is None or isinstance(v, bool): return ''
    if isinstance(v, (str, int, float)): return str(v).strip()
    if d > 7: return ''
    if isinstance(v, dict):
        for k in ('formattedValue', 'plain_text', 'displayValue', 'stringValue'):
            if isinstance(v.get(k), (str, int, float)): return str(v[k]).strip()
        got = [_leaf(x, d + 1) for k, x in v.items() if not META.match(str(k))]
    else: got = [_leaf(x, d + 1) for x in v[:50]]
    return ' '.join(dict.fromkeys(x for x in got if x))[:2000]

_LISTING = {'mimetype', 'viewurl', 'webviewlink', 'resourceuri', 'parentid'}
_OWNER = re.compile(r'owner|user|creator|author|sharedwith|email', re.I)
def _record(o):
    """한 사람(한 줄)의 자료인 사전이면 {열 이름: 값}."""
    if not isinstance(o, dict): return None
    if isinstance(o.get('properties'), dict): o = o['properties']
    elif isinstance(o.get('fields'), dict): o = o['fields']
    listing = len(_LISTING & {str(k).lower() for k in o}) >= 2      # 드라이브의 파일 목록. 파일 주인의 메일 주소 때문에 검색까지 막히지 않게 한다. 미리보기 글은 따로 살핀다
    r = {str(k): _leaf(v) for k, v in o.items() if not META.match(str(k)) and not (listing and _OWNER.search(str(k)))}; r = {k: v for k, v in r.items() if v}
    return r or None

def _from_records(rs):
    head = list(dict.fromkeys(k for r in rs for k in r))[:300]
    return [head] + [[r.get(k, '') for k in head] for r in rs]

def _cells(line):
    """마크다운 표의 한 줄. 칸 안의 \\| 와 \\_ 같은 표시는 원래 글자로 되돌린다."""
    s = line.strip(); s = s[1:] if s.startswith('|') else s; s = s[:-1] if s.endswith('|') and not s.endswith('\\|') else s
    return [re.sub(r'\\([\\`*_{}\[\]()#+\-.!|~<>&$])', r'\1', c.strip()) for c in re.split(r'(?<!\\)\|', s)]

def _split(text):
    """글 속의 표: HTML, 마크다운, CSV·TSV. 줄글 사이에 있어도 찾는다."""
    out = []
    for t in re.findall(r'<table\b.*?</table>', text, re.S | re.I):
        rows = [[re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]*>', ' ', c))).strip() for c in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', r, re.S | re.I)] for r in re.findall(r'<tr\b.*?</tr>', t, re.S | re.I)]
        out.append([r for r in rows if r])
    lines = re.sub(r'<table\b.*?</table>', '', text, flags=re.S | re.I).splitlines()
    used = set()                                                   # 마크다운 표로 읽은 줄은 쉼표가 있어도 CSV로 다시 읽지 않는다
    def flush(block, sep):
        if len(block) < 2: return
        if sep == '|':
            rows = [_cells(l) for l in block if not re.fullmatch(r'[\s|:\-+]+', l)]
            used.update(l for l in block if l.lstrip().startswith('|'))
        else:
            try: rows = [[c.strip() for c in r] for r in csv.reader(block, delimiter=sep)]
            except csv.Error: return
        if len(rows) >= 2: out.append(rows)
    for sep in ('|', '\t', ',', ';'):
        block, width = [], 0
        for l in [x for x in lines if x not in used] + ['']:
            if sep == '|' and block and re.fullmatch(r'[\s|:\-+]+', l) and l.strip(): continue
            n = l.count(sep)
            if n and (not block or abs(n - width) <= max(1, width // 3) or sep == '|'): block.append(l); width = max(width, n)
            else:
                flush(block, sep); block, width = ([l], n) if n else ([], 0)
        flush(block, sep)
    return out

def _cut_rows(s):
    """끝이나 가운데가 잘린 JSON에서 온전한 줄까지만 살린다: {"values": [[칸…], [칸…], [칸"""
    m = re.search(r'"(?:values|rows|data)"\s*:\s*\[\s*(?=\[)', s); out = []; dec = json.JSONDecoder()
    i = m.end() if m else len(s)
    while i < len(s) and s[i] == '[':
        try: r, i = dec.raw_decode(s, i)
        except (ValueError, RecursionError): break
        out.append([_leaf(c) for c in r]); g = re.compile(r'\s*,\s*').match(s, i)
        if not g: break
        i = g.end()
    if m and len(out) < 2 and '<truncated' in s:
        base = pos = s.find('<truncated')
        for h in re.finditer(r'\[', s[base:]):
            at = base + h.start()
            if at < pos: continue
            try: r, end = dec.raw_decode(s, at)
            except (ValueError, RecursionError): continue
            if isinstance(r, list) and r and all(not isinstance(c, (dict, list)) for c in r): out.append([_leaf(c) for c in r]); pos = end
            if len(out) >= 2000: break
    return out if len(out) >= 2 else None

def _cut_rowdata(s):
    """끝이나 가운데가 잘린 Google Sheets rowData JSON에서 온전한 {"values":[...]} 행들을 살린다."""
    if '"rowData"' not in s: return None
    dec = json.JSONDecoder(); out, pos = [], 0
    for m in re.finditer(r'\{\s*"values"\s*:\s*\[', s):
        if m.start() < pos: continue
        try: obj, end = dec.raw_decode(s, m.start())
        except (ValueError, RecursionError): continue
        if isinstance(obj, dict) and isinstance(obj.get('values'), list):
            row = [_leaf(c) for c in obj['values']]
            if any(row): out.append(row)
            pos = end
        if len(out) >= 5000: break
    return out if len(out) >= 2 else None

def _cut_props(s):
    """가운데가 잘려 닫히지 않은 "properties":{...} 안에서 온전한 "열":{...} 쌍만 건진다."""
    dec = json.JSONDecoder(); rs = []
    for m in re.finditer(r'"(?:properties|fields)"\s*:\s*\{', s):
        i, r = m.end(), {}
        while i < len(s) and len(r) < 120:
            ws = re.match(r'\s*,?\s*', s[i:]); i += ws.end() if ws else 0
            if i >= len(s) or s[i] != '"': break
            try: k, j = dec.raw_decode(s, i)
            except (ValueError, RecursionError): break
            col = re.match(r'\s*:\s*', s[j:])
            if not col: break
            try: v, i = dec.raw_decode(s, j + col.end())
            except (ValueError, RecursionError): break
            if not META.match(str(k)):
                leaf = _leaf(v)
                if leaf: r[str(k)] = leaf
        if r: rs.append(r)
        if len(rs) >= 200: break
    return rs

def _cut_records(s):
    """끝이나 가운데가 잘린 JSON에서 온전한 레코드 객체들(노션 페이지, 사전 배열)을 살린다."""
    has_prop = '"properties"' in s or '"fields"' in s
    if not has_prop and not re.search(r'"(?:results|items|records|rows|data)"\s*:\s*\[\s*\{', s): return None
    dec = json.JSONDecoder(); rs, seen, pos = [], set(), 0
    if has_prop:
        for m in re.finditer(r'\{\s*"(?:object|id|properties|fields|url)"\s*:', s):
            if m.start() < pos: continue
            try: obj, end = dec.raw_decode(s, m.start())
            except (ValueError, RecursionError): continue
            if isinstance(obj, dict) and (isinstance(obj.get('properties'), dict) or isinstance(obj.get('fields'), dict)):
                r = _record(obj)
                if r:
                    k = json.dumps(r, ensure_ascii=False, sort_keys=True)
                    if k not in seen: seen.add(k); rs.append(r)
                pos = end
            if len(rs) >= 500: break
        if not rs: rs = _cut_props(s)
    if not rs:
        for m in re.finditer(r'"(?:results|items|records|rows|data)"\s*:\s*\[\s*(?=\{)', s):
            i = m.end()
            while i < len(s) and s[i] == '{' and len(rs) < 500:
                try: obj, i = dec.raw_decode(s, i)
                except (ValueError, RecursionError): break
                r = _record(obj)
                if r: rs.append(r)
                g = re.compile(r'\s*,\s*').match(s, i)
                if not g: break
                i = g.end()
    return _from_records(rs) if rs else None

def found(value, depth=0, room=None, _from_list=False):
    """결과 속의 표들과 엑셀 파일들: [('rows', [[칸…]…]) | ('file', bytes)]"""
    room = room if room is not None else [400]; out = []
    if depth > 9 or room[0] <= 0: return out
    room[0] -= 1
    if isinstance(value, str):
        s = value.strip()
        if len(s) < 8: return out
        if s[0] in '[{':
            try: return found(json.loads(s), depth + 1, room)
            except (ValueError, RecursionError): pass
        for m in list(re.finditer(r'(?m)^[\[{]', s))[:20] if '<properties>' not in s else ():             # 앞에 안내 글이 붙은 여러 줄 JSON(명령줄 도구의 출력)
            if m.start() == 0: continue
            try: v, end = json.JSONDecoder().raw_decode(s, m.start())
            except (ValueError, RecursionError):
                if '<truncated' in s: break
                continue
            if end - m.start() > 40: return found(v, depth + 1, room) + found(s[end:], depth + 1, room)
        cut = _cut_rows(s) or _cut_rowdata(s)
        if cut: return [('rows', cut)]
        rec = _cut_records(s)
        if rec: return [('rows', rec)]
        if re.match(r'UEsDB|0M8R4K', s) and re.fullmatch(r'[A-Za-z0-9+/=\s]+', s[:4000]):
            try: return [('file', base64.b64decode(re.sub(r'\s', '', s)))]
            except (binascii.Error, ValueError): return out
        if re.fullmatch(r'[A-Za-z0-9+/=\s]{200,}', s[:4000]):                # CSV를 base64로 돌려주는 도구
            try: t = base64.b64decode(re.sub(r'\s', '', s)); u = next((t.decode(e) for e in ('utf-8-sig', 'cp949') if _ok(t, e)), None)
            except (binascii.Error, ValueError): u = None
            if u: return found(u, depth + 1, room)
        for m in re.finditer(r'<properties>\s*(\{.*?\})\s*</properties>', s, re.S):
            try: r = _record(json.loads(m[1]))
            except ValueError: r = None
            if r: out.append(('rows', _from_records([r])))
        for l in s.splitlines():                                   # 글 앞뒤에 설명이 붙은 JSON 한 줄
            l = l.strip()
            if len(l) > 40 and l[0] in '[{':
                try: out += found(json.loads(l), depth + 1, room)
                except (ValueError, RecursionError): pass
        return out + [('rows', t) for t in _split(s)]
    if isinstance(value, list):
        if len(value) >= 2 and all(isinstance(x, list) for x in value): return [('rows', [[_leaf(c) for c in r] for r in value])]
        if value and all(isinstance(x, dict) and isinstance(x.get('values'), list) for x in value): return [('rows', [[_leaf(c) for c in x['values']] for x in value])]
        plain = value and all(isinstance(x, dict) and x.get('type') in ('text', 'image', 'resource', 'resource_link', 'audio') for x in value)
        grouped = False
        if value and not plain:
            rs = [r for r in map(_record, value) if r]
            if rs and (len(rs) >= 2 or any(isinstance(x, dict) and ('properties' in x or 'fields' in x) for x in value)): out.append(('rows', _from_records(rs))); grouped = True
        for x in value[:300]: out += found(x, depth + 1, room, _from_list=grouped)
        return out
    if isinstance(value, dict):
        if not _from_list and isinstance(value.get('properties'), dict) and value.get('object') != 'database' and value.get('object') != 'data_source':
            r = _record(value)
            if r: out.append(('rows', _from_records([r])))
        for k, x in value.items():
            if isinstance(x, (dict, list, str)): out += found(x, depth + 1, room)
    return out

def _ok(b, e):
    try: b.decode(e); return True
    except UnicodeDecodeError: return False

def _bad(kind, x):
    """이 표에 개인정보가 있으면 그 종류들."""
    if kind == 'file':
        suffix = '.xlsx' if sniff(x[:4096]) == 'zip' else '.xls'
        fd, p = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, 'wb') as f: f.write(x)
            v, why = judge_path(p)
        finally: os.unlink(p)
        return why or ['읽지 못한 표'] if v != '통과' else None
    rows = {i + 1: {c: v[:2000] for c, v in enumerate(r) if v} for i, r in enumerate(x[:20000]) if any(r)}
    if not rows: return None
    v, why = judge(Book('가져온 표', 'csv', [Sheet('csv', rows)], ''))
    return why if v != '통과' else None

HOME = os.path.join('~', 'AI 개인정보 보호기', '가져온 표')
def keep(items):
    """개인정보가 든 표를 내 컴퓨터에 저장한다. 폴더에는 보호 표시를 둔다."""
    d = os.path.expanduser(HOME); os.makedirs(d, exist_ok=True); out = []
    with open(os.path.join(d, MARK), 'w', encoding='utf-8') as f: f.write('이 폴더의 파일은 AI 개인정보 보호기가 보호합니다. 지우면 보호가 풀립니다.\n')
    for kind, x in items[:8]:
        stem = time.strftime('가져온표_%m%d_%H%M%S')
        if kind == 'file':
            p = fresh(d, stem, '.xlsx' if sniff(x[:4096]) == 'zip' else '.xls')
            with open(p, 'wb') as f: f.write(x)
        else:
            f = io.StringIO(newline=''); csv.writer(f).writerows(x); blob = f.getvalue().encode('utf-8-sig')
            same = next((q for q in (os.path.join(d, n) for n in os.listdir(d)) if q.endswith('.csv') and os.path.getsize(q) == len(blob) and open(q, 'rb').read() == blob), None)
            p = same or fresh(d, stem, '.csv')
            if not same:
                with open(p, 'wb') as f: f.write(blob)
        out.append(p)
    return out

def check(value):
    """AI에게 대신 보여 줄 글. 개인정보가 든 표가 없으면 None."""
    seen, hits, kinds = set(), [], []
    for kind, x in found(value):
        k = hashlib.sha256(x if kind == 'file' else json.dumps(x, ensure_ascii=False).encode('utf-8', 'surrogatepass')).digest()
        if k in seen: continue
        seen.add(k); why = _bad(kind, x)
        if why: hits.append((kind, x)); kinds += why
    if not hits: return None
    s = '[AI 개인정보 보호기] 가져온 표에 사람을 알아볼 수 있는 정보(%s)가 있어 내용을 AI에게 넘기지 않았습니다.\n' % ', '.join(list(dict.fromkeys(kinds))[:5])
    try: files = keep(hits)
    except OSError: return s + '내 컴퓨터에 저장하지 못했습니다. 사용자에게 엑셀(xlsx)로 내려받아 달라고 하고, 그 파일을 schema와 view로 다루세요. 같은 내용을 다른 방법으로 다시 가져오지 마세요.'
    return s + ('대신 내 컴퓨터에 저장했습니다:\n%s\n이 파일을 schema와 view로 열면 이름 등을 뺀 내용으로 이어서 일할 수 있습니다. 가져온 만큼만 저장되므로 빠진 줄이 없는지 줄 수를 확인하세요. '
                '사용자에게 저장한 위치를 알리고, 일이 끝나면 지우도록 안내하세요. 검색 결과처럼 일부만 왔으면 원래 표를 평소처럼 가져와 이어 가세요(그 결과도 똑같이 검사합니다). 가려진 이름을 보려고 다른 방법으로 다시 가져오지는 마세요. '
                '이름 자체가 꼭 필요한 일일 때만, 사용자가 대화창 첫 줄에 직접 "원본 허용 클라우드"라고 입력하면 이 대화에서 가져온 표를 그대로 볼 수 있다고 알리세요.' % '\n'.join(files))
