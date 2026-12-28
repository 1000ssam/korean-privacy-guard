"""에이전트가 부르는 도구: schema, view, write, run(runner.py), save_original(original.py). 돌려주는 값에는 식별 열의 값이 들어가지 않는다."""
import csv, hashlib, io, json, os, re, unicodedata
from collections import Counter
from . import words as W
from .reader import Unreadable, DOC, LEGACY, MD, XLSX, TEXT, col_index, col_name, digest, ext, read, read_xlsx, read_csv, sniff
from .grid import readable, shown
from .tables import find_table, safe_label, scrub, judge_path, mixed_names, _swap

OLD_MARKS = ('.student-table-guard', '.school-privacy-guard')       # 이름을 바꾸기 전 판이 만든 결과 폴더도 계속 보호한다
MARK = '.korean-privacy-guard'                                      # 이 파일이 있는 폴더의 결과물은 훅이 보호한다
STATE = '.korean-privacy-guard-state'                               # 판정 기억과 사본 기록을 두는 폴더. 보호 표시 파일과 이름이 달라야 한다
PAGE = 15000                                                       # 한 번에 돌려주는 글자 수

class Stop(Exception):
    """에이전트에게 그대로 보여도 되는 문장만 담는다."""

def local(path):
    """Windows 경로와 WSL 경로를 지금 돌고 있는 환경에 맞춘다."""
    p = os.path.expanduser(str(path).strip().strip('"\''))
    if os.name == 'nt':
        m = re.match(r'^/(?:mnt/)?([a-zA-Z])/(.*)', p)
        return m[1] + ':\\' + m[2].replace('/', '\\') if m else p
    m = re.match(r'^([a-zA-Z]):[\\/](.*)', p)
    if m: return '/mnt/' + m[1].lower() + '/' + m[2].replace('\\', '/')
    m = re.match(r'^\\\\wsl(?:\.localhost|\$)\\[^\\]+(.*)', p)
    return m[1].replace('\\', '/') if m else p

def open_book(path):
    p = os.path.abspath(local(path))
    if not os.path.isfile(p): raise Stop('파일을 찾지 못했습니다. 전체 경로가 맞는지 확인하세요.')
    if ext(p) not in XLSX + TEXT + LEGACY + DOC + MD + ('.txt',): raise Stop('표(xlsx·xlsm·xls·cell·csv·tsv)와 문서(hwpx·hwp·docx·doc·pdf·md)만 다룹니다. 다른 형식은 엑셀이나 한셀에서 xlsx로 다시 저장해야 합니다.')
    from .allow import granted
    try:
        book = read(p); names = granted(p)
        for sh in book.sheets: sh.opened = names
        return p, book
    except Unreadable as e: raise Stop(_unreadable(p, e))
    except PermissionError: raise Stop('파일을 열 권한이 없거나 다른 프로그램이 잡고 있습니다. 엑셀에서 파일을 닫았는지 확인하세요.')
    except OSError: raise Stop('파일을 읽지 못했습니다.')

def _unreadable(p, e):
    if ext(p) in DOC: return '문서를 읽지 못했습니다: %s. %s 뒤 그 파일로 시도하도록 사용자에게 안내하세요.' % (e, 'PDF에 걸린 암호를 풀거나 원래 문서(한글·워드)로 받은' if ext(p) == '.pdf' else '%s에서 열어 암호를 풀고 %s로 다시 저장한' % (('한글', 'hwpx') if ext(p) in ('.hwp', '.hwpx') else ('워드', 'docx')))
    app = '한셀' if ext(p) == '.cell' else '엑셀'
    return '파일을 읽지 못했습니다: %s. %s에서 열어 암호나 보호가 있으면 풀고, "다른 이름으로 저장"에서 xlsx를 골라 저장한 뒤 그 파일로 시도하도록 사용자에게 안내하세요.' % (e, app)

# ---------- xls·cell ----------
MOVED = {'xls': '옛 엑셀 형식(xls)', 'cell': '옛 한셀 형식', 'html': '웹 문서(HTML) 표', 'xml': 'XML 스프레드시트'}   # 그대로 고쳐 쓰지 않고 새 xlsx로 옮겨 다루는 것
def _origin(book):
    """겉 이름과 속이 다르거나 사본의 형식이 바뀌는 파일이면 그 사정."""
    e = ext(book.path)
    if book.kind in MOVED:
        out = '%s입니다. run에는 값을 옮긴 xlsx 사본이 넘어가고, write도 새 xlsx 사본을 만듭니다.' % MOVED[book.kind]
        if book.kind == 'html': out += ' 표마다 시트 하나로 보았고, 줄 번호는 표 안에서 센 것입니다.' + (' 표 밖의 글은 보여 주지 않습니다.' if any(s.note for s in book.sheets) else '')
        return out + (' 깨진 글자가 섞여 있어 write는 하지 않습니다.' if book.encoding == 'cp949?' else '')
    if book.kind == 'xlsx' and e in LEGACY: return '한셀 파일입니다. run에는 같은 내용의 xlsx 사본이 넘어가고, write는 .cell 사본을 만듭니다.' if e == '.cell' else '이름은 .xls이지만 속은 xlsx입니다. run과 write의 사본은 xlsx로 만듭니다.'
    if book.kind == 'csv' and e in LEGACY: return '이름은 %s이지만 속은 CSV 글입니다. run과 write의 사본은 csv로 만듭니다.' % e
    return None

def _suffix(book, data):
    """사본의 확장자. 겉 이름이 속과 다르면 속에 맞춘다."""
    e = ext(book.path)
    if book.kind in MOVED: return '.xlsx'
    if book.kind == 'csv': return '.csv' if e in LEGACY + XLSX else e
    if e in XLSX + ('.cell',): return e
    import zipfile
    return '.xlsm' if b'macroEnabled' in zipfile.ZipFile(io.BytesIO(data)).read('[Content_Types].xml') else '.xlsx'

def moved(path, version=None):
    """옛 형식을 새 xlsx로 옮긴다. 다시 읽어 모든 칸이 같을 때만 내준다."""
    from . import legacy
    try: old = read(path, typed=True); data = legacy.to_xlsx(old)
    except Unreadable as e: raise Stop(_unreadable(path, e))
    if version and old.version != version: raise Stop('판본이 다릅니다. 그 사이 원본이 바뀌었습니다. schema부터 다시 하세요.')
    new = read_xlsx(path, data=data); a, b = _sheets(old), _sheets(new)
    if len(a) != len(b) or any(x.rows != y.rows or x.hidden != y.hidden or sorted(x.merges) != sorted(y.merges) for x, y in zip(a, b)): raise Stop('xlsx로 옮긴 사본이 원본과 달라 멈췄습니다. 사용자에게 엑셀이나 한셀에서 xlsx로 다시 저장한 파일을 달라고 하세요.')
    return data

_ALT = re.compile(rb'<(\w{1,20}):AlternateContent\b[^<>]*>')
def _unwrap(s):
    """묶음(AlternateContent)마다 표준판(Fallback), 없으면 확장판(Choice)의 내용만 남긴다. 묶음 하나는 서식 하나로 남아야 번호가 맞는다."""
    out, p = [], 0
    for m in _ALT.finditer(s):
        end = b'</%s:AlternateContent>' % m[1]; q = s.find(end, m.end())
        if m.start() < p: continue
        if q < 0: break
        body = s[m.end():q]; k = next((x for x in (b'Fallback', b'Choice') if b'<%s:%s' % (m[1], x) in body), None); a = body.find(b'<%s:%s' % (m[1], k)) if k else -1
        out += [s[p:m.start()], body[body.find(b'>', a) + 1:body.find(b'</%s:%s>' % (m[1], k), a)] if k else body]; p = q + len(end)
    return b''.join(out + [s[p:]])
def _plain_styles(data):
    """한셀이 저장한 서식 묶음을 표준 서식으로 푼다. openpyxl은 묶음을 건너뛰어 그 뒤의 서식 번호가 밀린다(날짜가 숫자로 읽힘)."""
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(data)); n = next((x for x in z.namelist() if x.lower() == 'xl/styles.xml'), None); s = z.read(n) if n else b''
    if b'AlternateContent' not in s: return data
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as o:
        for i in z.infolist(): o.writestr(i, _unwrap(s) if i.filename == n else z.read(i.filename), compress_type=i.compress_type)
    return buf.getvalue()

def for_code(path):
    """run의 코드에 넘길 (파일 이름, 내용). pandas·openpyxl은 xls·cell을 열지 못하므로 읽을 수 있는 이름과 꼴로 바꾼다. 원본 그대로면 내용은 None."""
    name = os.path.basename(path); stem, e = os.path.splitext(name)[0], ext(path)
    with open(path, 'rb') as f: data = f.read()
    k = sniff(data)
    if e in LEGACY:                                                # 읽을 수 없는 파일은 코드에 넘기기 전에 까닭을 알린다
        try: read(path)
        except Unreadable as x: raise Stop(_unreadable(path, x))
    if k == 'zip' and e in XLSX + LEGACY:
        try: out = _plain_styles(data)
        except Exception: out = data                               # 깨진 파일은 코드가 열다가 멈춘다
        return (name if e in XLSX else stem + '.xlsx'), out if out is not data or e in LEGACY else None
    if k == 'text' and e in LEGACY: return stem + '.csv', data
    if k == 'text' or e not in LEGACY + XLSX + TEXT: return name, None
    return stem + '.xlsx', moved(path)

def _sheets(book): return [s for s in book.sheets if not s.note]

def _sheet(book, n):
    s = _sheets(book)
    if n is None:
        full = [i for i, x in enumerate(s, 1) if x.rows]
        if len(full) != 1: raise Stop('시트가 여러 개입니다. schema로 확인한 뒤 sheet에 시트 번호를 적으세요.')
        n = full[0]
    try: n = int(n)
    except (TypeError, ValueError): raise Stop('sheet에는 시트 번호(1, 2, …)를 적으세요.')
    if not 1 <= n <= len(s): raise Stop('그 번호의 시트가 없습니다. 시트는 %d개입니다.' % len(s))
    return n, s[n - 1]

HELP = {'이름이 가로로 놓임': '사용자에게 표 모양을 확인한 뒤, run으로 사람이 한 줄에 한 명씩 놓이게 바꾼 새 파일을 만들어 다시 시도하세요.',
        '여러 단으로 나뉜 표': 'run으로 한 단으로 이어 붙인 새 파일을 만든 뒤 다시 시도하세요.',
        '한 시트에 표가 여러 개': 'run으로 표를 시트별로 나눈 새 파일을 만든 뒤 다시 시도하세요.',
        '세로로 적은 서식': '한 사람의 정보를 줄마다 적은 서식입니다. 사용자에게 필요한 항목을 물어보거나 run으로 표로 바꾸세요.',
        '열 이름을 찾지 못함': '첫 줄이 열 이름인지 자료인지, 열마다 무엇이 들었는지 사용자에게 물어보세요. 열 이름이 없는 표라면 schema가 주는 "코드 예시"에서 열 이름만 고쳐 run으로 돌리고, 새 파일을 schema로 열어 자료 줄 수가 원본과 같은지 확인한 뒤 이어 가세요. pandas는 첫 줄을 열 이름으로 여기므로 header=None을 빼면 첫 사람이 사라집니다.',
        '자료 줄이 없음': '빈 양식이거나 표의 짜임을 잘못 본 것일 수 있습니다. 사용자에게 자료가 몇 번째 줄부터 있는지 확인하세요.',
        '빈 시트': ''}

def schema(path):
    """시트·열 이름·자료형만 돌려준다."""
    p, book = open_book(path); out = []
    if book.flow: return _doc_schema(book)
    for i, sh in enumerate(_sheets(book), 1):
        name, ok = safe_label(sh.name)
        d = {'시트': i, '시트 이름': '(CSV)' if book.kind == 'csv' else name if ok else '(이름 가림)'}
        if sh.hidden: d['숨긴 시트'] = True
        t = find_table(sh)
        if t.problem:
            d['멈춤'] = t.problem
            if t.detail: d['설명'] = t.detail
            if HELP[t.problem]: d['다음 할 일'] = HELP[t.problem]
            if readable(sh, t): d['짜임'] = d.pop('멈춤'); d['다음 할 일'] = '명단이 아니라 칸마다 가려서 보여 주는 표입니다. view로 읽으세요.'; d.pop('설명', None); out.append(d); continue
        if t.header: d['열 이름 줄'] = t.header
        if t.data: d['자료 줄'] = '%d~%d번째 줄, %d줄' % (t.data[0], t.data[-1], len(t.data))
        if t.columns:
            cols = []
            for x in t.columns:
                c = '%s열: %s, %s' % (col_name(x.c), x.label if x.raw else '이름 없는 열', x.type)
                if x.kind: c += ' [식별 열: %s, view에서 뺌]' % x.kind
                cols.append(c)
            d['열'] = cols
        if t.shape: d['열마다의 꼴'] = _shape(t); d['코드 예시'] = _headless_code(book, i, t)
        elif book.kind == 'csv' and t.header and not t.problem: d['run에서 읽는 법'] = _csv_load(book, t)
        d.update({k: '%s번째 줄' % _ranges(v) for k, v in _left_out(t)})
        if sh.pending: d['계산되지 않은 수식'] = '%s열. 엑셀에서 열어 저장하기 전에는 비어 있거나 0으로 보이고, 줄이 빠질 수 있습니다.' % ', '.join(col_name(c) for c in sorted({c for _, c in sh.pending}))
        out.append(d)
    return {'판본': book.version, **({'형식': _origin(book)} if _origin(book) else {}), '시트 목록': out, '안내': '□와 "모르는 이름"은 사전에 없는 낱말이라 가린 것입니다. 뜻이 필요하면 사용자에게 물어보세요.' + (" 뺀 열이 이 일에 꼭 필요한데 열 이름으로 보아 사람과 관계없으면(예: 섬이름) open_columns로 사용자에게 물어보세요." if any('[식별 열: 성명' in c or '[식별 열: 이름' in c for d in out for c in d.get('열', [])) else '')}

# ---------- 사람 연결 ----------
# 다른 사람에게 글이 붙는 것이 가장 나쁜 실수다. 확실하지 않으면 연결하지 않고 줄 번호와 까닭만 알린다.
NAMEY = ('성명', '이름으로 보이는 값', '이름이 든 칸')
ROLE = re.compile(r'모둠장|조장|팀장|반장|회장|평가자|평가한|추천|상담자|관찰자|기록자|교사|담임|짝|멘토|친구|동료')
PLAIN = ('성명', '이름', '학생명', '학생이름', '학생성명', '성함', '학생', 'name')
_SEQ = re.compile(r'연번|순번|일련|^순$|^no$|^num$|접수|관리|문항')
def _lab(x): return W.N(x.raw.split(' / ')[-1])
def _nm(v): return re.sub(r'\s', '', unicodedata.normalize('NFC', v)).lower()   # 뒤에 붙은 A·B, '양', 괄호를 떼면 다른 학생과 같아질 수 있어 그대로 둔다
def _loose(v): return re.sub(r'^[*·\-]+|\*+$|\((?:남|여|전입|전출|전학|휴학|반장|부반장)\)$', '', v)
def _z(v): return (v or '').lstrip('0')

def _seat(v):
    """'20301', '2-3-1', '2학년 3반 1번'을 (학년, 반, 번호)로 푼다."""
    for rx in (r'([1-3])(\d\d)(\d\d)', r'([1-3])\s*[-.]\s*(\d{1,2})\s*[-.]\s*(\d{1,2})', r'(?:([1-3])\s*학년\s*)?(\d{1,2})\s*반\s*(\d{1,2})\s*번?', r'([1-3])([1-9])(\d\d)'):
        m = re.fullmatch(rx, v.strip())
        if m: return tuple(map(_z, m.groups()))
    return None

def _class(v):
    v = v.strip(); m = re.fullmatch(r'([1-3])\s*(?:-|\.|학년)\s*(\d{1,2})\s*반?', v) or re.fullmatch(r'([1-3])(\d\d)\s*반?', v)
    if m: return m[1], _z(m[2])
    m = re.fullmatch(r'(\d{1,2})\s*반?', v)
    return None, _z(m[1]) if m else _nm(v)

def _joined(v):
    """'20301 김민준', '2학년 3반 1번 김민준', '3. 김민준', '김민준(2-3)'처럼 한 칸에 든 것을 나눈다: (알아낸 것, 이름)"""
    v = v.strip()
    m = re.fullmatch(r'\(?([1-3]\d{4}|\d{7,10})\)?\s*[.)\-_:/]?\s*(\D.*)', v)
    if m: return {'학번': m[1]}, m[2]
    m = re.fullmatch(r'(?:([1-3])\s*학년)?\s*(?:(\d{1,2})\s*반)?\s*(?:(\d{1,2})\s*번)?\s*(\D.*)', v)
    if m and (m[2] or m[3]): return {k: _z(x) for k, x in zip(('학년', '반', '번호'), m.groups()) if x}, m[4]
    m = re.fullmatch(r'\(?(\d{1,2})\)?\s*(?:[.)\-_:]|\s)\s*(\D.*)', v)
    if m: return {'번호': _z(m[1])}, m[2]
    m = re.fullmatch(r'([^\d()]+?)\s*\(\s*(?:([1-3])\s*-\s*(\d{1,2})|([1-3]\d{4}))\s*\)', v)
    if m: return ({'학번': m[4]} if m[4] else {'학년': m[2], '반': _z(m[3])}), m[1]
    return {}, v

class Unsure(Exception):
    """어느 열이 글을 쓸 학생인지 정할 수 없음"""

def _person_columns(t, person=None):
    """(학번 열, 이름 열, 출석번호 열). 이름 열이나 학번 열이 둘 이상이면 고르지 않는다."""
    names = [x for x in t.columns if x.kind in NAMEY]; nums = [x for x in t.columns if x.kind == '출석번호' and not _SEQ.search(_lab(x))]
    sids = [x for x in t.columns if x.kind == '학번'] or [x for x in t.columns if x.kind == '개인별 번호'] or [x for x in nums if '학년반번' in _lab(x)]; nums = [x for x in nums if x not in sids]
    best = [x for x in nums if _lab(x) in ('출석번호', '학급번호', '반번호')] or nums; num = best[0] if len(best) == 1 else None
    if person:
        try: x = next((x for x in names + sids if x.c == col_index(str(person).strip())), None)
        except ValueError: x = None
        if x is None: raise Stop('person_column에는 이름이나 학번·사번이 든 식별 열의 글자를 적으세요. 고를 수 있는 열: %s' % (_list(names + sids) or '없음'))
        if x in sids: return x, names[0] if len(names) == len(sids) == 1 else None, None
        mine = len(names) == 1 or _lab(x) in PLAIN                 # 열 이름이 그냥 '성명'일 때만 학번·번호도 그 학생의 것으로 본다
        return sids[0] if mine and len(sids) == 1 and not ROLE.search(sids[0].raw) else None, x, num if mine else None
    if len(names) > 1 or len(sids) > 1 or names and ROLE.search(names[0].raw): raise Unsure(_list(names + (sids if len(sids) > 1 else [])))
    return sids[0] if sids else None, names[0] if names else None, num

def _list(cols): return ', '.join('%s열(%s)' % (col_name(x.c), x.label) for x in cols)
def _which(e, arg): return '기준으로 삼을 사람 열을 정하지 못했습니다: %s. 글을 쓸 사람이 어느 열인지 사용자에게 묻고 %s에 그 열 글자를 적어 다시 부르세요.' % (e, arg)

def people(sh, t, fill=False, person=None, ignore_number=False):
    """자료 줄마다 학생을 가리는 사실을 모은다: {줄: {'학번', '학년', '반', '번호', '이름'}}. 로컬에서만 쓴다."""
    top = {}
    for a, b, c, d in sh.merges:
        if c > a and b in sh.rows.get(a, {}):
            for r in range(a, c + 1): top[r, b] = (a, b)
    sid, name, num = _person_columns(t, person); lab = {_lab(x): x for x in reversed(t.columns)}; cls, grd = lab.get('반') or lab.get('학급') or lab.get('학년반'), lab.get('학년')
    def val(r, x):
        if x is None: return ''
        return sh.rows[r].get(x.c) or (sh.rows[top[r, x.c][0]][x.c] if (r, x.c) in top else '')
    if num is not None:                                            # 줄 순서대로 매긴 번호는 출석번호가 아니다
        n = [val(r, num) for r in t.data]; who = [_nm(val(r, name)) for r in t.data if val(r, name)]
        if ignore_number or n == [str(i + 1) for i in range(len(n))] and who and len(who) - len(set(who)) >= .3 * len(who): num = None
    out, last, blank = {}, {}, []
    for r in t.data:
        k = {}; s = val(r, sid).strip(); more, nm = _joined(val(r, name)) if name is not None and val(r, name) else ({}, '')
        if num is not None and re.sub(r'\D', '', val(r, num)): k['번호'] = _z(re.sub(r'\D', '', val(r, num)))
        if cls is not None and val(r, cls): g, k['반'] = _class(val(r, cls)); k.update({'학년': g} if g else {})
        if grd is not None and re.sub(r'\D', '', val(r, grd)): k['학년'] = re.sub(r'\D', '', val(r, grd))
        for f, v in more.items(): k.setdefault(f, v)
        if s: k['학번'] = re.sub(r'\s', '', s)
        if k.get('학번'):
            seat = _seat(k['학번'] if not s else s) if sid is None or sid.kind != '개인별 번호' else None
            if seat:
                for f, v in zip(('학년', '반', '번호'), seat):
                    if v: k[f] = v
                if len(k['학번']) != 5 or not k['학번'].isdigit(): k['학번'] = '%s%02d%02d' % (seat[0], int(seat[1]), int(seat[2])) if seat[0] else ''
        if nm: k['이름'] = _nm(nm)
        k = {f: v for f, v in k.items() if v}
        if not (k.get('학번') or k.get('이름') or k.get('반') and k.get('번호')) and (sid is not None or name is not None):
            if fill and last: k = dict(last)
            else: blank.append(r); k = {}
        elif name is not None and (r, name.c) in top: k['칸'] = top[r, name.c]
        if k: last = k
        out[r] = k
    return out, blank

def _compare(a, b):
    """두 줄의 사실을 견준다: (True 같은 학생 | False 다른 학생 | None 알 수 없음 | 'conflict' 서로 어긋남, 맞은 사실들)"""
    yes, no = [], []
    if a.get('학번') and b.get('학번') and (a['학번'] == b['학번'] or not (a.get('반') and b.get('반'))): (yes if a['학번'] == b['학번'] else no).append('학번')
    for f in ('학년', '반', '번호'):
        if a.get(f) and b.get(f): (yes if a[f] == b[f] else no).append(f)
    if a.get('이름') and b.get('이름'):
        if a['이름'] == b['이름']: yes.append('이름')
        elif _loose(a['이름']) == _loose(b['이름']): yes.append('이름~')
        else: no.append('이름')
    strong = '학번' in yes or '반' in yes and '번호' in yes
    if no: return ('conflict' if strong or '이름' in yes or '이름~' in yes else False), yes
    if '이름~' in yes and '학번' not in yes and not {'학년', '반', '번호'} <= set(yes): return None, yes   # '이서연*'와 '이서연'은 학번이나 학년·반·번호가 모두 맞을 때만 같은 학생
    return (True if strong or '이름' in yes else None), yes

def _index(facts):
    idx = {}
    for r, k in facts.items():
        for f in _keys(k): idx.setdefault(f, []).append(r)
    return idx
def _keys(k): return [x for x in (('학번', k.get('학번')), ('자리', (k.get('반'), k.get('번호'))) if k.get('반') and k.get('번호') else None, ('이름', _loose(k['이름'])) if k.get('이름') else None) if x and x[1]]

def _groups(facts):
    """한 표 안에서 같은 학생의 줄을 묶는다: ({줄: 그 학생의 첫 줄 또는 None}, {까닭: [줄…]})"""
    out, bad, groups, idx = {}, {}, [], {}
    order = sorted((r for r in facts if facts[r]), key=lambda r: (0 if facts[r].get('학번') else 1 if facts[r].get('반') and facts[r].get('번호') else 2 if facts[r].get('번호') else 3 if facts[r].get('반') else 4, r))
    for r in order:
        k = facts[r]; near = {g for f in _keys(k) for g in idx.get(f, [])}; yes, clash = [], []
        for g in near:
            v, facts_ok = _compare(k, groups[g][0])
            if v is True: yes.append(g)
            elif v == 'conflict' and ('학번' in facts_ok or '반' in facts_ok and '번호' in facts_ok): clash.append(g)   # 번호는 같은데 이름이 다름
        if len(yes) == 1 and not clash:
            groups[yes[0]][1].append(r); have = groups[yes[0]][0]
            for f in k: have.setdefault(f, k[f])                    # 새로 안 사실을 더해, 뒤에 오는 다른 반의 같은 이름과 섞이지 않게 한다
            continue
        if len(yes) > 1: bad.setdefault('같은 이름이 여러 명', []).append(r); out[r] = None; continue
        groups.append((dict(k), [r])); g = len(groups) - 1
        for f in _keys(k): idx.setdefault(f, []).append(g)
        for x in clash: groups[x][1].append(None); groups[g][1].append(None)
    for k, rows in groups:
        real = [r for r in rows if r is not None]
        if None in rows: bad.setdefault('학번·번호는 같은데 이름이 다름', []).extend(real)
        for r in real: out[r] = None if None in rows else min(real)
    return {r: out.get(r) for r in facts}, bad

def link(src, base):
    """src의 줄마다 base에서 같은 학생의 줄을 찾는다: ({줄: 줄}, {까닭: [줄…]}, [이름만 견주어 연결한 줄])"""
    idx, (home, _) = _index(base), _groups(base); out, bad, thin = {}, {}, []
    for r, k in src.items():
        near = {q: _compare(k, base[q]) for f in _keys(k) for q in idx.get(f, [])}; yes = sorted(q for q, v in near.items() if v[0] is True); clash = [q for q, v in near.items() if v[0] == 'conflict']
        if len(yes) > 1:
            first = base[yes[0]]; one = len({home[q] for q in yes}) == 1 and home[yes[0]] and (first.get('학번') or first.get('학년') and first.get('반') and first.get('번호') and first.get('이름') and len({base[q].get('이름') for q in yes}) == 1) or first.get('칸') and len({base[q].get('칸') for q in yes}) == 1
            if one: yes = [min(yes)]
        if len(yes) == 1:
            out[r] = yes[0]
            fit = set(near[yes[0]][1])
            if '학번' not in fit and not ('이름' in fit and fit & {'반', '번호'}) and not {'학년', '반', '번호'} <= fit: thin.append(r)   # 이름만, 또는 학년 없이 반·번호만 맞음
        elif yes: bad.setdefault('같은 이름이 여러 명', []).append(r)
        elif clash: bad.setdefault('학번·반·번호와 이름이 서로 맞지 않음', []).append(r)
        elif not k: bad.setdefault('식별 칸이 빈 줄', []).append(r)
        else: bad.setdefault('기준 표에 없음', []).append(r)
    return out, bad, thin

def _ready(sh):
    t = find_table(sh)
    if t.problem: raise Stop('%s. %s 추측하지 않고 멈췄습니다. %s' % (t.problem, t.detail, HELP[t.problem]))
    who = {x.c for x in t.columns if x.kind}; lost = sorted({r for r, c in sh.pending if c in who or r not in sh.rows and not any(c in sh.rows[q] for q in t.data)})
    if lost: raise Stop('엑셀이 아직 계산하지 않은 수식 때문에 이름 칸이나 줄 전체가 비어 보입니다(%s번째 줄). 사람이 빠질 수 있어 멈췄습니다. 사용자에게 엑셀에서 파일을 열어 저장한 뒤 다시 해 달라고 하세요.' % _ranges(lost))
    return t

def _left_out(t):
    """자료에서 뺀 줄을 빠짐없이 알린다."""
    return [(k, v) for k, v in (('열 이름 위의 줄(제목·안내로 봄)', t.above), ('합계·평균 줄', t.totals), ('표 밖 글', t.notes), ('되풀이된 열 이름 줄', t.repeats)) if v]

def _shape(t):
    return ['%s열: %s%s' % (col_name(c), ty, ', %s 꼴' % k if k else '') for c, k, ty in t.shape['cols']]

def _csv_load(book, t):
    """한국 엑셀이 저장한 CSV는 CP949가 많아 pandas 기본값으로는 열리지 않는다. 글자 방식·구분 기호·열 이름 줄을 맞춘 코드를 준다."""
    k = t.header[-1] - 1
    return 'pd.read_csv(INPUTS[0], sep=%r, encoding=%r%s%s)' % (book.delimiter, book.encoding.rstrip('?'), ", encoding_errors='replace'" if book.encoding.endswith('?') else '', ', header=%d, skip_blank_lines=False' % k if k else '')

def _headless_code(book, sheet, t):
    """열 이름이 없는 표에 열 이름 줄을 붙이는 코드. 첫 학생을 잃지 않도록 header=None으로 읽고 줄 수를 대조한다."""
    s = t.shape; kinds = {c: k for c, k, _ in s['cols']}; names, seen = [], Counter()
    for c in range(s['width']):
        k = kinds.get(c); n = {'이름으로 보이는 값': '성명', '이름이 든 칸': '성명'}.get(k, k) or col_name(c) + '열 뜻'
        seen[n] += 1; names.append(n if seen[n] == 1 else '%s %d' % (n, seen[n]))
    if book.kind == 'csv': load = 'pd.read_csv(INPUTS[0], header=None, names=range(%d), dtype=str, sep=%r, encoding=%r, skip_blank_lines=False)' % (s['width'], book.delimiter, book.encoding.rstrip('?'))
    else: load = 'pd.read_excel(INPUTS[0], sheet_name=%d, header=None, names=range(%d), dtype=str)' % (sheet - 1, s['width'])
    return '\n'.join(['import pandas as pd', 'df = ' + load, "df = df.iloc[%d:].dropna(how='all')" % (s['first'] - 1), 'assert len(df) == %d  # 원본에서 내용이 있는 줄 수' % s['count'], 'df.columns = %r' % names, "df.to_excel('열이름_붙임.xlsx', index=False)"])

DOCS = {'hwpx': '한글문서(hwpx)', 'hwp': '한글문서(hwp)', 'docx': '워드(docx)', 'doc': '옛 워드(doc)', 'pdf': 'PDF', 'md': '마크다운'}
def _doc_schema(book):
    """문서: 표마다 크기와 열 이름만 알려 준다. 한 줄이나 한 칸짜리 표는 꾸미기용이라 뺀다."""
    out = []
    for i, sh in enumerate(_sheets(book), 1):
        if len(sh.rows) < 2 or sh.width() < 2: continue
        t = find_table(sh); d = {'표': i, '크기': '%d줄 %d칸' % (max(sh.rows), sh.width())}
        if not t.problem: d['열'] = ['%s열: %s%s' % (col_name(x.c), x.label if x.raw else '이름 없는 열', ' [가림: %s]' % x.kind if x.kind else '') for x in t.columns]
        out.append(d)
    return {'판본': book.version, '형식': DOCS[book.kind], '본문': '%d문단' % sum(k != '표' for k, _ in book.flow), '표 목록': out, '안내': 'view(path)로 부르면 본문과 표를 차례대로, 개인정보를 가려서 보여 줍니다. 표 하나만 줄 번호와 함께 보려면 sheet에 표 번호를 적으세요.'}

def _doc_view(book, start=None):
    """문서 전체를 나온 차례대로 가려서 보여 준다."""
    from .document import Mask
    m = Mask(book); rows = m.lines(); a = max(1, int(start or 1)); out, size, more = [], 0, None
    for i, x in enumerate(rows[a - 1:], a):
        size += len(x) + 4
        if out and size > PAGE: more = i; break
        out.append(x)
    notes = ['[이름], [성명], [주소]처럼 적힌 곳은 원본에 값이 있지만 가린 것입니다. 이 표시를 글에 옮겨 쓰지 마세요.', '호칭이나 항목 이름 없이 본문에만 적힌 이름은 남아 있을 수 있습니다. 보여도 옮겨 적지 마세요.', '문서에는 write로 글을 넣을 수 없습니다. 결과는 답으로 주거나 새 파일로 만드세요.']
    if book.kind == 'pdf' and book.pictures: notes.append('글자가 없는 쪽이 %d쪽 있습니다(스캔한 그림일 수 있음). 그 쪽은 읽지 못했습니다.' % book.pictures)
    elif book.kind != 'pdf' and book.pictures: notes.append('그림이 %d개 있습니다. 그림 속 글자는 읽지 못했습니다.' % book.pictures)
    if book.cut: notes.append('문서가 길어 끝까지 읽지 못했습니다. 뒤쪽 내용이 빠져 있습니다.')
    if m.shut: notes.append('짜임을 알 수 없는 명단 %d개는 내용을 넘기지 않았습니다. 필요하면 사용자에게 엑셀로 옮긴 파일을 달라고 하세요.' % len(m.shut))
    res = {'판본': book.version, '형식': DOCS[book.kind], '내용': out, '알림': notes}
    if more: res['다음'] = '아직 남았습니다. start_row=%d로 이어서 부르세요.' % more
    return res

def _grid_view(book, n, sh, g, start_row=None):
    """명단이 아닌 표: 열을 빼지 않고 칸마다 가려서 보여 준다."""
    from .known import Known
    known = Known(_sheets(book), '[이름]'); out, size, more = {}, 0, None
    for r, line in shown(sh, g, known).items():
        if start_row and r < int(start_row): continue
        size += sum(len(v) + 8 for v in line.values())
        if out and size > PAGE: more = r; break
        out[str(r)] = {col_name(c): v for c, v in line.items()}
    res = {'판본': book.version, '시트': n, '짜임': '사람이 옆으로 놓인 표' if g.turned else '항목 옆에 값을 적은 서식', '자료': out, '알림': ['열을 빼지 않고 칸마다 가렸습니다. [성명], [주소]처럼 적힌 칸은 원본에 값이 있지만 가린 것입니다. 이 표시를 글에 옮겨 쓰지 마세요.', '이 표에는 write로 글을 넣을 수 없습니다. 값을 바꾸거나 표로 옮겨야 하면 run을 쓰세요.']}
    if more: res['다음'] = '아직 남았습니다. start_row=%d로 이어서 부르세요.' % more
    if sh.pending: res['알림'].append('계산된 값이 없는 수식 칸이 있는 열: %s.' % ', '.join(col_name(c) for c in sorted({c for _, c in sh.pending})))
    return res

def view(path, sheet=None, start_row=None, columns=None, link_path=None, link_sheet=None, fill_down=False, person_column=None, link_person_column=None, ignore_number=False):
    """식별 열을 뺀 나머지 열과 줄 번호를 돌려준다."""
    p, book = open_book(path)
    if book.flow and sheet is None and not (link_path or link_sheet): return _doc_view(book, start_row)
    n, sh = _sheet(book, sheet)
    if not (link_path or link_sheet):
        g = readable(sh, find_table(sh))
        if g: return _grid_view(book, n, sh, g, start_row)
    t = _ready(sh); notes = []
    show = [x for x in t.columns if not x.kind and x.type != '빈칸']
    if columns:
        want = {str(c).strip().upper() for c in columns}; gone = [col_name(x.c) for x in t.columns if x.kind and col_name(x.c) in want]
        if gone: notes.append('%s열은 식별 열이라 보여 주지 않습니다.' % ', '.join(gone))
        show = [x for x in show if col_name(x.c) in want]
    head = ['줄']; same = None; who = None; linking = link_path or link_sheet
    try: keys, blank = people(sh, t, fill_down, person_column, ignore_number)
    except Unsure as e:
        if linking: raise Stop(_which(e, 'person_column'))
        keys, blank = {}, []; notes.append(_which(e, 'person_column') + ' 그때까지는 같은 사람의 줄을 묶지 않습니다.')
    if linking:
        p2, b2 = open_book(link_path) if link_path else (p, book); n2, sh2 = _sheet(b2, link_sheet); t2 = _ready(sh2)
        try: base, _ = people(sh2, t2, False, link_person_column)
        except Unsure as e: raise Stop('기준 표에서 ' + _which(e, 'link_person_column'))
        if not any(base.values()): raise Stop('기준 표에 사람을 구별할 수 있는 열(성명, 학번, 사번 등)이 없어 연결하지 못했습니다.')
        if not any(keys.values()): raise Stop('이 표에 사람을 구별할 수 있는 열(성명, 학번, 사번 등)이 없어 연결하지 못했습니다.')
        same, bad, thin = link(keys, base); who = '기준 표의 줄'; head.append(who)
        notes.append('기준 표의 줄 = 기준 파일(판본 %s, 시트 %d)에서 같은 사람이 있는 줄. 연결된 줄 %d개.' % (b2.version, n2, len(same)))
        for k, v in bad.items(): notes.append('연결하지 못한 줄(%s): %s' % (k, _ranges(v)))
        off = bad.get('학번·반·번호와 이름이 서로 맞지 않음', [])
        if len(off) >= max(2, .5 * len(keys)) and any(k.get('번호') for k in keys.values()): notes.append('번호 열이 출석번호가 아니라 줄 순서일 수 있습니다. 사용자가 그렇다고 확인하면 ignore_number=true로 다시 부르세요.')
        if thin: notes.append('이름만, 또는 학년 없이 반·번호만 견주어 연결한 줄 %d개. 다른 반이나 다른 부서 사람이 섞인 기록인지 사용자에게 확인하세요.' % len(thin))
        seen = set(same.values()); left = [r for r in t2.data if r not in seen and base.get(r)]
        if left: notes.append('이 표에 기록이 없는 기준 표의 줄: %s' % _ranges(left))
    else:
        g, bad = _groups(keys)
        if bad or any(v and v != r for r, v in g.items()):
            same = g; who = '같은 사람의 첫 줄'; head.append(who)
            for k, v in bad.items(): notes.append('같은 사람인지 정하지 못해 묶지 않은 줄(%s): %s. 사용자에게 확인하세요.' % (k, _ranges(v)))
            if not any(k.get('학번') or k.get('번호') for k in keys.values()): notes.append('학번이나 사번이 없어 이름이 같은 줄을 한 사람으로 묶었습니다. 이름이 같은 사람이 둘 이상이면 섞일 수 있으니 사용자에게 확인하세요.')
    if blank and not fill_down: notes.append('식별 칸이 빈 줄: %s. 바로 위 사람의 이어진 기록인지 사용자에게 확인하고, 맞으면 fill_down=true로 다시 부르세요.' % _ranges(blank))
    hide = mixed_names([sh.rows[r].get(x.c, '') for r in t.data for x in show])
    if hide: notes.append('과목과 교사처럼 다른 말과 한 칸에 섞인 이름은 [이름]으로 바꿔 보여 줍니다. 원본은 그대로입니다.')
    from .known import Known
    known = Known(_sheets(book) + (_sheets(b2) if linking and link_path else [])); mine = known.own(sh, t)
    out, size, more = [], 0, None
    for r in t.data:
        if start_row and r < int(start_row): continue
        line = [r] + ([same.get(r)] if who else []) + [(lambda v: _swap(v, 1) if hide else v)(known.hide(scrub(sh.rows[r].get(x.c, '')), mine.get(r, ()))) if not x.opened else sh.rows[r].get(x.c, '') for x in show]
        size += sum(len(str(v)) + 3 for v in line)
        if out and size > PAGE: more = r; break
        out.append(line)
    res = {'판본': book.version, '시트': n, '열 이름 줄': t.header, '자료 줄 수': len(t.data), '열': {col_name(x.c): x.label for x in show}, '뺀 열': {col_name(x.c): x.kind for x in t.columns if x.kind}, '차례': head + [col_name(x.c) for x in show], '자료': out}
    if more: res['다음'] = '아직 남았습니다. start_row=%d로 이어서 부르세요.' % more
    if sh.pending: notes.append('계산된 값이 없는 수식 칸이 있는 열: %s. 비어 보이면 엑셀에서 파일을 열어 저장한 뒤 다시 하세요.' % ', '.join(col_name(c) for c in sorted({c for _, c in sh.pending})))
    for k, v in _left_out(t): notes.append('자료에서 뺀 줄 - %s: %s번째 줄. 명단 자료가 섞였다면 사용자에게 확인하세요.' % (k, _ranges(v)))
    if known.count: notes.append('사람 이름이나 개인정보 열의 번호가 적힌 칸 %d개는 그 부분을 [본인], [타인]으로 바꿔 보여 줍니다. 원본은 그대로입니다. 이 표시를 글에 옮겨 쓰지 마세요.' % known.count)
    if notes: res['알림'] = notes
    return res

def _ranges(rows):
    rows = sorted(rows); out = []; i = 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[j + 1] == rows[j] + 1: j += 1
        out.append(str(rows[i]) if i == j else '%d~%d' % (rows[i], rows[j])); i = j + 1
    return ', '.join(out[:60]) + (' 등' if len(out) > 60 else '')

# ---------- write ----------
def _state(): 
    d = os.environ.get('STG_STATE_DIR') or os.environ.get('CLAUDE_PLUGIN_DATA') or os.path.join(os.path.expanduser('~'), STATE)
    if '${' in d: d = os.path.join(os.path.expanduser('~'), STATE)
    os.makedirs(d, exist_ok=True); return d

def _book_state(path): return os.path.join(_state(), 'copy-' + hashlib.sha256(os.path.normcase(os.path.realpath(path)).encode('utf-8', 'surrogatepass')).hexdigest()[:24] + '.json')

def fresh(folder, stem, suffix):
    for i in range(1, 1000):
        q = os.path.join(folder, stem + ('' if i == 1 else '_%d' % i) + suffix)
        if not os.path.exists(q): return q
    raise Stop('결과 파일 이름을 정하지 못했습니다.')

def write(path, version, items, sheet=None, column=None, new_column=None, append_to=None, overwrite=False):
    """줄 번호별 글을 새 사본의 그 줄에 넣는다. 원본은 고치지 않는다."""
    import shutil, tempfile
    p, book = open_book(path)
    if book.flow: raise Stop('문서(%s)에는 글을 넣을 수 없습니다. 원본은 그대로입니다. 결과를 답으로 주거나, 표만 xlsx로 옮긴 새 파일을 만들어 이어 가세요.' % DOCS[book.kind])
    if str(version) != book.version: raise Stop('판본이 다릅니다. 내용을 본 뒤에 원본이 바뀌었거나 다른 파일입니다. 줄이 밀렸을 수 있으므로 쓰지 않았습니다. schema와 view부터 다시 하세요.')
    if bool(column) == bool(new_column): raise Stop('column(기존 열 글자)과 new_column(새 열 이름) 가운데 하나만 적으세요.')
    n, sh = _sheet(book, sheet); t = _ready(sh); todo = {}; fresh_xlsx = None
    if book.encoding == 'cp949?': raise Stop('원본에 깨진 글자가 있어 사본을 만들지 않았습니다. 엑셀에서 xlsx로 다시 저장한 뒤 시도하세요.')
    for it in items or []:
        try: r, s = int(it['row']), str(it['text'])
        except (KeyError, TypeError, ValueError): raise Stop('items에는 {"row": 줄 번호, "text": "글"}만 넣으세요.')
        if r in todo: raise Stop('%d번째 줄이 두 번 들어 있습니다. 쓰지 않았습니다.' % r)
        todo[r] = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]', '', s).replace('\r\n', '\n').replace('\r', '\n')
        if len(todo[r]) > 32000: raise Stop('%d번째 줄의 글이 한 칸에 들어갈 길이를 넘습니다.' % r)
    if not todo: raise Stop('넣을 글이 없습니다.')
    wrong = [r for r in todo if r not in t.data]
    if wrong: raise Stop('자료 줄이 아닌 번호가 있습니다: %s. 쓰지 않았습니다.' % _ranges(wrong))
    if column:
        try: c = col_index(str(column).strip())
        except ValueError: raise Stop('column에는 열 글자(예: F)를 적으세요.')
        x = next((x for x in t.columns if x.c == c), None)
        if x is None: raise Stop('표에 그 열이 없습니다. 새 열이 필요하면 new_column에 열 이름을 적으세요.')
        if x.kind: raise Stop('%s열은 식별 열이라 쓰지 않습니다.' % col_name(c))
    else:
        c = max(sh.width(), max((d + 1 for _, _, _, d in sh.merges), default=0))
        if not str(new_column).strip() or len(str(new_column)) > 60: raise Stop('new_column에는 새 열의 이름을 짧게 적으세요.')
    held = {}
    for a, b, d2, e in sh.merges:                                   # 병합된 칸은 왼쪽 위 칸의 글만 보인다
        if b <= c <= e:
            for r in range(a, d2 + 1): held[r] = a if b == c else None
    lost = [r for r in todo if held.get(r, r) != r]
    if lost: raise Stop('병합된 칸의 둘째 줄부터는 글을 넣어도 보이지 않습니다. 쓰지 않았습니다. %s' % ', '.join('%d번째 줄 → %s' % (r, '%d번째 줄에 쓰세요' % held[r] if held[r] else '이 열에는 쓸 수 없습니다') for r in lost[:20]))
    src, dst = p, None
    if append_to:                                                  # 앞서 만든 사본에 이어 쓰기
        dst = os.path.abspath(local(append_to)); st = _book_state(dst)
        try: info = json.load(open(st, encoding='utf-8'))
        except (OSError, ValueError): info = {}
        if not os.path.isfile(dst) or info.get('src') != book.version or info.get('sheet') != n: raise Stop('append_to는 이 원본으로 write가 만든 사본이어야 합니다.')
        if digest(open(dst, 'rb').read()) != info.get('out'): raise Stop('사본이 그 사이 바뀌었습니다. 사용자가 고친 내용을 지우지 않도록 멈췄습니다. append_to 없이 새 사본을 만드세요.')
        src = dst
        if new_column:
            if info.get('new') != str(new_column).strip(): raise Stop('앞서 만든 사본의 새 열 이름과 다릅니다. 같은 new_column을 적으세요.')
            c = info['col']
        book2 = read(dst); sh2 = _sheets(book2)[n - 1]
    elif book.kind in MOVED: fresh_xlsx = moved(p, book.version); book2 = read_xlsx(p, data=fresh_xlsx); sh2 = _sheets(book2)[n - 1]
    else: book2, sh2 = book, sh
    full = [r for r in todo if sh2.rows.get(r, {}).get(c)]
    if full and not overwrite: raise Stop('이미 글이 있는 칸입니다(줄 %s). 쓰지 않았습니다. 사용자가 바꾸기를 원하면 overwrite=true로 다시 부르세요.' % _ranges(full))
    if any((r, c) in sh2.formulas or (r, c) in sh.formulas for r in todo): raise Stop('수식이 든 칸이라 쓰지 않았습니다. 다른 열을 고르세요.')
    cells = {(r, c): v for r, v in todo.items()}
    if new_column and not append_to: cells[t.header[0], c] = str(new_column).strip()
    data = fresh_xlsx or open(src, 'rb').read()
    if book2.kind == 'csv': blob, enc = _csv_write(book2, data, cells)
    else: blob = _xlsx_write(data, sh2.part, cells, new=c if new_column and not append_to else None); enc = None
    # 넣은 칸 말고는 달라진 것이 없는지 다시 읽어 확인한다
    again = read_csv(src, blob) if book2.kind == 'csv' else read_xlsx(src, data=blob)
    for a, b in zip(book2.sheets, again.sheets):
        want = {r: dict(v) for r, v in a.rows.items()}
        if a is sh2:
            for (r, k), v in cells.items():
                want.setdefault(r, {}).pop(k, None)
                if v.strip(): want[r][k] = v.strip()
        if {r: v for r, v in want.items() if v} != b.rows: raise Stop('사본을 다시 읽어 보니 원본과 다른 칸이 있어 저장하지 않았습니다.')
    if len(book2.sheets) != len(again.sheets): raise Stop('사본을 다시 읽어 보니 원본과 달라 저장하지 않았습니다.')
    out = dst or fresh(os.path.dirname(p), os.path.splitext(os.path.basename(p))[0] + '_작성본', _suffix(book, data))
    try:
        fd, tmp = tempfile.mkstemp(prefix='.stg-', dir=os.path.dirname(out))
        with os.fdopen(fd, 'wb') as f: f.write(blob)
        if not dst:
            if os.path.exists(out): os.unlink(tmp); raise Stop('같은 이름의 파일이 생겨 저장하지 않았습니다. 다시 시도하세요.')
            shutil.copymode(p, tmp)
        os.replace(tmp, out)
    except OSError: raise Stop('사본을 저장하지 못했습니다. 폴더에 쓸 수 있는지, 엑셀에서 사본을 닫았는지 확인하세요.')
    if digest(open(p, 'rb').read()) != book.version: raise Stop('쓰는 동안 원본이 바뀌었습니다. 사본을 버리고 처음부터 다시 하세요.')
    with open(_book_state(out), 'w', encoding='utf-8') as f: json.dump({'src': book.version, 'made': True, 'out': digest(blob), 'sheet': n, 'col': c, 'new': str(new_column).strip() if new_column else None}, f)
    res = {'결과': '%d줄에 글을 넣은 사본을 저장했습니다. 원본은 그대로입니다.' % len(todo), '사본': out, '넣은 열': col_name(c), '넣은 줄': _ranges(todo)}
    empty = [r for r in t.data if held.get(r, r) == r and not again.sheets[book2.sheets.index(sh2)].rows.get(r, {}).get(c)]
    if empty: res['아직 빈 줄'] = _ranges(empty); res['이어 쓰기'] = '남은 줄은 같은 path·version에 append_to로 이 사본 경로를 적어 이어서 넣으세요.'
    if book.kind in MOVED: enc = '원본이 %s이라 사본은 새 xlsx로 만들었습니다. 값·날짜 표시·병합·열 너비·숨긴 시트는 옮겼고, 글꼴·색·테두리·그림·차트·메모·매크로·인쇄 설정은 옮기지 않았습니다.%s 원본의 모양이 필요하면 사본의 %s열을 복사해 원본의 같은 줄에 붙여 넣으면 된다고 사용자에게 알리세요.' % (MOVED[book.kind], ' 수식 %d칸은 계산된 값만 넣었습니다.' % sum(len(x.formulas) for x in _sheets(book)) if any(x.formulas for x in book.sheets) else '', col_name(c))
    elif not dst and _suffix(book, data) != ext(p): enc = ' '.join(x for x in (_origin(book), enc) if x)
    marks = [r for r, v in todo.items() if re.search(r'\[(?:본인|타인|이름|전화번호|주민번호|여권번호|면허번호|이메일|계좌)\]', v)]
    if marks: enc = ' '.join(x for x in (enc, '넣은 글에 [본인], [타인] 같은 가림 표시가 남아 있습니다(%s번째 줄). 고칠지 사용자에게 확인하세요.' % _ranges(marks)) if x)
    if enc: res['알림'] = enc
    return res

def _csv_write(book, data, cells):
    t = data.decode(book.encoding); rows = list(csv.reader(io.StringIO(t, newline=''), delimiter=book.delimiter))
    for (r, c), v in cells.items():
        line = rows[r - 1]; line += [''] * (c + 1 - len(line)); line[c] = v
    f = io.StringIO(newline=''); csv.writer(f, delimiter=book.delimiter, lineterminator=book.newline).writerows(rows); s = f.getvalue()
    if not t.endswith(('\n', '\r')): s = s[:-len(book.newline)]
    enc = 'utf-8' if book.encoding == 'utf-8' and not data.startswith(b'\xef\xbb\xbf') else book.encoding
    try: return s.encode(enc), None
    except UnicodeEncodeError: return s.encode('utf-8-sig'), '원래 글자 방식(CP949)에 없는 글자가 있어 사본은 UTF-8로 저장했습니다. 엑셀에서 그대로 열립니다.'

_XE = {'&': '&amp;', '<': '&lt;', '>': '&gt;'}
def _xlsx_write(blob, part, cells, new=None):
    """시트 XML에서 해당 칸만 바꿔 끼운다. 서식·그림·다른 시트는 손대지 않는다."""
    import zipfile
    from xml.parsers import expat
    z = zipfile.ZipFile(io.BytesIO(blob)); x = z.read(part)
    if x[:2] in (b'\xff\xfe', b'\xfe\xff'): raise Stop('이 엑셀 파일의 구조에서는 쓰기를 지원하지 않습니다. 엑셀에서 다시 저장한 뒤 시도하세요.')
    want = {}
    for (r, c), v in cells.items(): want.setdefault(r, {})[c] = v
    P = expat.ParserCreate(); found, stack = {}, []
    def close(i): return x.index(b'>', i) + 1
    def after(start, i): return close(start) if x[close(start) - 2:close(start)] == b'/>' else close(i)   # <c/>처럼 스스로 닫힌 칸
    def on(tag, at):
        k = tag.rsplit(':', 1)[-1]
        if k == 'row' and at.get('r', '').isdigit() and int(at['r']) in want: stack.append(('row', int(at['r']))); found[int(at['r'])] = {'s': P.CurrentByteIndex, 'body': close(P.CurrentByteIndex), 'cells': [], 'tag': tag}
        elif k == 'c' and stack and stack[-1][0] == 'row':
            m = re.match(r'([A-Z]+)\d+$', at.get('r', ''))
            if not m: raise Stop('이 엑셀 파일의 구조에서는 쓰기를 지원하지 않습니다. 엑셀에서 다시 저장한 뒤 시도하세요.')
            found[stack[-1][1]]['cells'].append([col_index(m[1]), P.CurrentByteIndex, None, at.get('s'), tag])
    def off(tag):
        k = tag.rsplit(':', 1)[-1]
        if not stack: return
        f = found[stack[-1][1]]
        if k == 'c': f['cells'][-1][2] = after(f['cells'][-1][1], P.CurrentByteIndex)
        elif k == 'row': f['e'] = P.CurrentByteIndex; f['end'] = close(P.CurrentByteIndex); stack.pop()
    P.StartElementHandler, P.EndElementHandler = on, off; P.Parse(x, True)
    if set(found) != set(want): raise Stop('이 엑셀 파일의 구조에서는 쓰기를 지원하지 않습니다. 엑셀에서 다시 저장한 뒤 시도하세요.')
    out, pos = [], 0
    for r in sorted(want, key=lambda r: found[r]['s']):
        f = found[r]; pre = f['tag'][:-3]; edits = []
        for c, v in sorted(want[r].items()):
            old = next((k for k in f['cells'] if k[0] == c), None); left = [k for k in f['cells'] if k[0] < c]
            style = old[3] if old else (left[-1][3] if left else None)
            xml = '<%sc r="%s%d"%s t="inlineStr"><%sis><%st xml:space="preserve">%s</%st></%sis></%sc>' % (pre, col_name(c), r, ' s="%s"' % style if style else '', pre, pre, re.sub('[&<>]', lambda m: _XE[m[0]], v), pre, pre, pre)
            at = (old[1], old[2]) if old else (left[-1][2],) * 2 if left else (f['body'],) * 2
            edits.append((at, xml.encode('utf-8')))
        head = re.sub(rb'\sspans="[^"]*"', b'', x[f['s']:f['body']]); out.append(x[pos:f['s']]); out.append(head); pos = f['body']
        for (a, b), xml in edits: out += [x[pos:a], xml]; pos = b
    x2 = b''.join(out + [x[pos:]])
    if new is not None:
        def wider(m):
            a, _, b = m[2].partition(b':'); e = re.match(rb'([A-Z]+)(\d+)', b or a)
            return m[1] + a + b':' + col_name(max(new, col_index(e[1].decode()))).encode() + e[2] + b'"' if e else m[0]
        x2 = re.sub(rb'(<(?:\w+:)?dimension ref=")([^"]*)"', wider, x2, count=1)
        m = re.search(rb'</((?:\w+:)?)cols>', x2)
        if m and all(int(v) <= new for v in re.findall(rb'<(?:\w+:)?col [^>]*?max="(\d+)"', x2[:m.start()])): x2 = x2[:m.start()] + b'<%scol min="%d" max="%d" width="60" customWidth="1"/>' % (m[1], new + 1, new + 1) + x2[m.start():]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as o:
        for i in z.infolist(): o.writestr(i, x2 if i.filename == part else z.read(i.filename), compress_type=i.compress_type)
    return buf.getvalue()
