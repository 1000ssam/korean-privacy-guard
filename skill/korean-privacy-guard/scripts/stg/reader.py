"""표 파일(xlsx·xlsm·xls·한셀 cell·csv·tsv)과 문서(hwpx·hwp·docx·doc·pdf·md)를 칸 단위로 읽는다. 형식은 확장자가 아니라 내용으로 가린다.
읽지 못하면 까닭 이름만 담은 Unreadable을 낸다(칸 값은 오류에 넣지 않는다)."""
import csv, datetime, hashlib, io, itertools, os, re, time

def _load():
    """엑셀을 읽을 때만 필요한 모듈. 훅은 명령마다 돌므로 미리 불러오지 않는다."""
    global ET, zipfile, html
    import html, zipfile
    from xml.etree import ElementTree as ET

XLSX = ('.xlsx', '.xlsm', '.xltx', '.xltm')
TEXT = ('.csv', '.tsv', '.tab')
LEGACY = ('.xls', '.cell')                                         # 속이 여러 가지다: 옛 엑셀·한셀 이진 파일, xlsx와 같은 zip, HTML·XML·CSV 글
DOC = ('.hwpx', '.hwp', '.docx', '.docm', '.dotx', '.doc', '.pdf')  # 문서. 표마다 시트 하나로 보고 본문은 따로 둔다(document.py)
MD = ('.md', '.markdown')                                          # 어느 폴더에나 많은 글이라 직접 가리킨 파일만 본다
UNSUPPORTED = ('.xlsb', '.ods', '.numbers', '.nxl', '.hcdt')       # 표 파일이지만 이번 판에서는 읽지 못한다(nxl: 넥셀, hcdt: 한셀 서식)
RAW = LEGACY + ('.nxl', '.hcdt', '.doc')                                   # 이진이어도 압축되지 않아 원문을 쏟아 내면 번호가 보일 수 있다
MAYBE = MD + ('.txt', '.dat', '.psv', '', '.bak', '.old', '.orig', '.tmp', '.out')   # 표가 들어 있을 수도 있는 글 파일(확장자를 떼거나 바꾼 사본 포함)
SHEET = XLSX + TEXT + LEGACY + UNSUPPORTED
TABLE = SHEET + DOC
MAX_XML = 700 * 1024 * 1024
csv.field_size_limit(2 ** 31 - 1)

class Unreadable(Exception):
    """메시지는 언제나 아래 고정 문구 가운데 하나다."""

class Sheet:
    __slots__ = ('name', 'hidden', 'rows', 'merges', 'side', 'part', 'formulas', 'pending', 'typed', 'widths', 'heights', 'note', 'opened')   # typed·widths·heights는 legacy가 xlsx로 옮길 때만 채운다
    def __init__(s, name, rows=None, hidden=False, merges=(), side=(), part=None, note=False):
        s.name, s.rows, s.hidden, s.merges, s.side, s.part, s.note = name, rows or {}, hidden, list(merges), list(side), part, note   # note: 진짜 시트가 아니라 메모·글상자 글을 모아 둔 자리
        s.opened = ()                                              # 사용자가 '열 허용'으로 연 열 이름(다듬은 꼴)
        s.formulas = set()                                         # 수식이 든 칸 (행, 열)
        s.pending = set()                                          # 그 가운데 계산된 값이 저장되지 않아 비어 보이는 칸
    def width(s): return max((max(r) + 1 for r in s.rows.values() if r), default=0)

class Book:
    __slots__ = ('path', 'kind', 'sheets', 'version', 'encoding', 'delimiter', 'newline', 'b1904', 'flow', 'pictures', 'cut')   # kind: csv | xlsx(xlsm·한셀 cell 포함) | xls | cell(옛 한셀) | html | xml | hwpx | hwp | docx | doc | pdf | md
    def __init__(s, path, kind, sheets, version, encoding=None, delimiter=None, newline=None):
        s.flow, s.pictures, s.cut = [], 0, False                   # 문서에서만 채운다: 글과 표가 나온 차례, 그림 수(PDF는 글자가 없는 쪽 수), 다 읽지 못했는지
        s.path, s.kind, s.sheets, s.version, s.encoding, s.delimiter, s.newline = path, kind, sheets, version, encoding, delimiter, newline

def ext(path):
    a, e = os.path.splitext(str(path)); e = e.lower(); inner = os.path.splitext(a)[1].lower()
    return inner if e in ('.bak', '.old', '.orig', '.tmp') and inner in TABLE else e   # 성적.csv.bak은 csv로 본다
def digest(data): return hashlib.sha256(data).hexdigest()[:16]

def num(v):
    """숫자 표시를 엑셀 화면에 가깝게 다듬는다."""
    try: f = float(v)
    except ValueError: return v
    if f == int(f) and abs(f) < 1e15: return str(int(f))
    return repr(round(f, 10))

def col_name(c):
    s = ''
    c += 1
    while c: c, k = divmod(c - 1, 26); s = chr(65 + k) + s
    return s

def col_index(name):
    n = 0
    for ch in name.upper():
        if not 'A' <= ch <= 'Z': raise ValueError
        n = n * 26 + ord(ch) - 64
    return n - 1

# ---------- CSV ----------
def decode(b):
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        try: return b.decode('utf-16'), 'utf-16'
        except UnicodeDecodeError: raise Unreadable('글자 방식을 알 수 없음')
    if b[:3] == b'\xef\xbb\xbf':
        try: return b.decode('utf-8-sig'), 'utf-8-sig'
        except UnicodeDecodeError: pass
    for enc in ('utf-8', 'cp949'):
        try: return b.decode(enc), enc
        except UnicodeDecodeError: pass
    t = b.decode('cp949', errors='replace')
    if t.count('\ufffd') > max(3, len(t) // 200): raise Unreadable('글자 방식을 알 수 없음')
    return t, 'cp949?'                                             # 깨진 글자가 조금 있다. 읽기만 하고 쓰지는 않는다

def sniff_delimiter(t):
    lines = [x for x in t[:20000].splitlines() if x.strip()][:40]
    best, score = ',', 0
    for d in ',\t;|':
        n = [x.count(d) for x in lines]
        s = sum(1 for x in n if x) * 1000 + min(sum(n), 900)
        if sum(n) and s > score: best, score = d, s
    return best if score else ','

def read_csv(path, data=None):
    b = data if data is not None else open(path, 'rb').read()
    if len(b) > MAX_XML: raise Unreadable('파일이 너무 큼')
    if b'\0' in b[:4000] and b[:2] not in (b'\xff\xfe', b'\xfe\xff'): raise Unreadable('글 파일이 아님')
    t, enc = decode(b)
    d = '\t' if ext(path) in ('.tsv', '.tab') and '\t' in t[:20000] else sniff_delimiter(t)
    nl = '\r\n' if '\r\n' in t[:20000] else '\n'
    rows = {}
    try:
        for i, r in enumerate(csv.reader(io.StringIO(t, newline=''), delimiter=d), 1):
            cells = {c: v.strip() for c, v in enumerate(r) if v.strip()}
            if cells: rows[i] = cells
    except csv.Error: raise Unreadable('CSV 형식이 깨짐')
    return Book(str(path), 'csv', [Sheet('csv', rows)], digest(b), enc, d, nl)

# ---------- XLSX ----------
def _tag(e): return e.tag.rsplit('}', 1)[-1]
def _attr(e, name):
    for k, v in e.attrib.items():
        if k.rsplit('}', 1)[-1] == name: return v
    return None
_REF = re.compile(r'([A-Z]+)(\d+)$')
_DATEFMT = re.compile(r'(?<![\\"])[ymdhs]', re.I)
BUILTIN_DATE = set(range(14, 23)) | set(range(27, 37)) | set(range(45, 48)) | set(range(50, 59))

def date_code(code): return bool(_DATEFMT.search(re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', '', (code or '')[:500])))

def _parse(z, name):
    head = z.open(name).read(4096)
    if b'<!DOCTYPE' in head or b'<!ENTITY' in head: raise Unreadable('엑셀 파일 구조가 특이함')
    return ET.iterparse(z.open(name), events=('start', 'end'))

def _si_text(e):
    out = []
    for ch in e:
        t = _tag(ch)
        if t == 't': out.append(ch.text or '')
        elif t == 'r': out += [x.text or '' for x in ch if _tag(x) == 't']
    return ''.join(out)

def _shared(z, names):
    n = next((x for x in names if x.lower() == 'xl/sharedstrings.xml'), None)
    out = []
    if n:
        for ev, e in _parse(z, n):
            if ev == 'end' and _tag(e) == 'si': out.append(_si_text(e)); e.clear()
    return out

def _date_styles(z, names):
    n = next((x for x in names if x.lower() == 'xl/styles.xml'), None)
    if not n: return set()
    root = ET.fromstring(z.read(n)); custom, dates = set(), set()
    for e in root.iter():
        if _tag(e) == 'numFmt' and date_code(e.get('formatCode')): custom.add(e.get('numFmtId'))
    for e in root:
        if _tag(e) == 'cellXfs':
            for i, x in enumerate(e):
                if _tag(x) != 'xf': x = next((y for y in x.iter() if _tag(y) == 'xf'), x)   # 한셀은 한컴 서식을 묶음(AlternateContent)으로 감싼다. 묶음 하나가 서식 하나다
                f = x.get('numFmtId') or '0'
                if f in custom or (f.isdigit() and int(f) in BUILTIN_DATE): dates.add(str(i))
    return dates

def _date(v, base1904):
    try: f = float(v)
    except ValueError: return v
    if not 0 <= f < 2958465: return num(v)
    if f < 1: s = round(f * 86400); return '%02d:%02d' % (s // 3600, s % 3600 // 60)
    d = (datetime.datetime(1904, 1, 1) if base1904 else datetime.datetime(1899, 12, 30)) + datetime.timedelta(days=f)
    d += datetime.timedelta(microseconds=500000)
    return d.strftime('%Y-%m-%d') if abs(f - round(f)) < 1e-6 else d.strftime('%Y-%m-%d %H:%M')

def sheet_parts(z):
    """[(시트 이름, 숨김 여부, 시트 XML 경로)], 1904 날짜 방식 여부"""
    names = z.namelist(); low = {n.lower(): n for n in names}
    wbn = low.get('xl/workbook.xml')
    if not wbn:
        rel = low.get('_rels/.rels')
        m = re.search(rb'Target="/?([^"]*workbook[^"]*\.xml)"', z.read(rel)) if rel else None
        wbn = low.get(m[1].decode().lower()) if m else None
        if not wbn: raise Unreadable('엑셀 파일 구조가 특이함')
    folder = wbn.rsplit('/', 1)[0] if '/' in wbn else ''
    reln = low.get((folder + '/_rels/' + wbn.rsplit('/', 1)[-1] + '.rels').lstrip('/').lower())
    rels = {e.get('Id'): (e.get('Type') or '', e.get('Target') or '') for e in ET.fromstring(z.read(reln))} if reln else {}
    root = ET.fromstring(z.read(wbn)); out = []; b1904 = False
    for e in root.iter():
        if _tag(e) == 'workbookPr': b1904 = e.get('date1904') in ('1', 'true')
        if _tag(e) != 'sheet': continue
        typ, target = rels.get(_attr(e, 'id'), ('', ''))
        if 'worksheet' not in typ: continue
        p = target.lstrip('/') if target.startswith('/') else os.path.normpath(folder + '/' + target).replace('\\', '/')
        if p.lower() not in low: raise Unreadable('엑셀 파일 구조가 특이함')
        out.append((e.get('name') or '', (e.get('state') or 'visible') != 'visible', low[p.lower()]))
    return out, b1904

_T = re.compile(r'<(?:\w+:)?t(?:\s[^>]*)?>([^<]*)</(?:\w+:)?t>')
def side_text(z):
    """칸이 아닌 자리의 글: 메모, 글상자, 머리글, 드롭다운 목록, 피벗·외부 연결에 남은 사본."""
    out = []; un = html.unescape
    for n in z.namelist():
        if not n.endswith('.xml') or z.getinfo(n).file_size > 50_000_000: continue
        if re.match(r'xl/(comments|threadedComments|drawings)', n):
            for m in re.split(r'</(?:\w+:)?(?:comment|p|threadedComment)>', z.read(n).decode('utf-8', 'replace')):
                t = un(''.join(_T.findall(m))).strip() or un(' '.join(re.findall(r'<text[^>]*>([^<]*)</text>', m))).strip()
                if t: out.append(t)
        elif re.match(r'xl/(pivotCache/pivotCacheDefinition|externalLinks/externalLink)', n):
            x = z.read(n).decode('utf-8', 'replace')
            out += [un(m) for m in re.findall(r'<s v="([^"]+)"', x) + re.findall(r'<v>([^<]*[가-힣][^<]*)</v>', x)]
    return out

def read_xlsx(path, deadline=None, data=None):
    _load(); b = data if data is not None else open(path, 'rb').read()
    if b[:2] != b'PK': raise Unreadable('엑셀 파일이 아니거나 깨진 파일')
    try:
        z = zipfile.ZipFile(io.BytesIO(b)); names = z.namelist()
        if 'xl/workbook.bin' in names: raise Unreadable('이 판에서 읽지 못하는 이진 통합 문서(xlsb와 같은 짜임)')
        if sum(i.file_size for i in z.infolist() if i.filename.endswith('.xml')) > MAX_XML: raise Unreadable('파일이 너무 큼')
        parts, b1904 = sheet_parts(z); shared = _shared(z, names); dates = _date_styles(z, names); sheets = []
        for name, hidden, part in parts:
            sh = Sheet(name, {}, hidden, part=part); r = 0; c = -1; count = 0; cur = None
            for ev, e in _parse(z, part):
                t = _tag(e)
                if ev == 'start':
                    if t == 'row': r = int(e.get('r') or r + 1); c = -1; cur = {}
                    continue
                if t == 'c':
                    m = _REF.match(e.get('r') or '')
                    c = col_index(m[1]) if m else c + 1
                    typ, v, fx = e.get('t') or 'n', None, False
                    for ch in e:
                        k = _tag(ch)
                        if k == 'v': v = ch.text
                        elif k == 'is': v = _si_text(ch)
                        elif k == 'f': sh.formulas.add((r, c)); fx = True
                    if fx and not v and typ != 'str': sh.pending.add((r, c))
                    if v is not None:
                        if typ == 's': v = shared[int(v)] if v.strip().isdigit() and int(v) < len(shared) else ''
                        elif typ == 'b': v = 'TRUE' if v == '1' else 'FALSE'
                        elif typ == 'n': v = _date(v, b1904) if e.get('s') in dates else num(v)
                        v = v.strip()
                        if v and cur is not None: cur[c] = v
                    e.clear(); count += 1
                    if deadline and count % 5000 == 0 and time.monotonic() > deadline: raise Unreadable('검사 시간 초과')
                elif t == 'row':
                    if cur: sh.rows[r] = cur
                    e.clear()
                elif t == 'mergeCell':
                    m = re.match(r'([A-Z]+)(\d+):([A-Z]+)(\d+)$', e.get('ref') or '')
                    if m: sh.merges.append((int(m[2]), col_index(m[1]), int(m[4]), col_index(m[3])))
                elif t in ('oddHeader', 'evenHeader', 'firstHeader', 'oddFooter', 'evenFooter', 'firstFooter') and e.text: sh.side.append(e.text)
                elif t == 'formula1' and (e.text or '').startswith('"'): sh.side += [x.strip() for x in e.text.strip('"').split(',')]
            sheets.append(sh)
        side = side_text(z)
        if side: sheets.append(Sheet('#메모·글상자', side=side, note=True))
    except Unreadable: raise
    except Exception: raise Unreadable('엑셀 파일이 아니거나 깨진 파일')
    if not parts: raise Unreadable('엑셀 파일 구조가 특이함')
    return Book(str(path), 'xlsx', sheets, digest(b))

# ---------- 형식 가리기 ----------
_TAGS = re.compile(rb'<(?:table|tr|td|th|html|frameset)[\s>]', re.I)
def _binary(b):
    """이진 파일의 첫머리. 글로 된 파일이면 None."""
    if b[:4] in (b'PK\x03\x04', b'PK\x05\x06'): return 'zip'
    if b[:4] == b'\xd0\xcf\x11\xe0': return 'ole'
    if b[:5] == b'%PDF-': return 'pdf'
    if b[:1] == b'\x09' and b[1:2] in (b'\x00', b'\x02', b'\x04', b'\x08') and b[2:4] in (b'\x04\0', b'\x06\0', b'\x08\0', b'\x10\0'): return 'biff'
    return None

def sniff(b):
    """내용으로 실제 형식을 가린다: zip | ole | biff | xml | mht | html | markup(표가 없는 <표시> 글) | mixed(글로 시작하지만 표 표시가 든 글) | text
    훅이 명령마다 부르므로 정규식은 모두 글 길이에 비례하는 시간에 끝나는 것만 쓴다(겹친 되풀이를 쓰지 않는다)."""
    k = _binary(b)
    if k: return k
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): b = b[:len(b) & ~1].decode('utf-16', 'replace').encode('utf-8')
    head = b[:4096].removeprefix(b'\xef\xbb\xbf').lstrip()
    if re.match(rb'[\w-]+:', head) and re.search(rb'^MIME-Version:', head, re.I | re.M) and b'multipart/related' in head.lower(): return 'mht'
    tags = bool(_TAGS.search(b))
    if not re.match(rb'<[!?/a-z]', head, re.I): return 'mixed' if tags else 'text'
    if b'urn:schemas-microsoft-com:office:spreadsheet' in head and re.search(rb'<(?:\w{1,20}:)?Workbook\b', head): return 'xml'
    return 'html' if tags else 'markup'

def printable(path):
    """검색이나 붙이기로 내용이 글자 그대로 새어 나올 수 있는 표 파일인지. 이름만 xls·xlsx인 HTML·XML·CSV가 여기 든다."""
    e = ext(path)
    if e in TEXT + MAYBE: return True
    if e not in TABLE: return False
    try:
        with open(path, 'rb') as f: return not _binary(f.read(8))
    except OSError: return False

def _even(t, d):
    """구분 글자로 나눈 칸 수가 줄마다 고른지. 제목 줄이 있거나 표가 둘인 파일도 있어, 칸이 둘 이상인 줄이 이웃 줄과 칸 수가 같은지를 본다."""
    n = [len(x) for x in itertools.islice(csv.reader(io.StringIO(t[:2_000_000], newline=''), delimiter=d), 500) if x]; m = [x for x in n if x > 1]
    if len(m) < 2: return False
    return d == '\t' or len(m) >= .5 * len(n) and sum(x in m[max(0, i - 1):i] + m[i + 1:i + 2] for i, x in enumerate(m)) >= .7 * len(m)

def _surely_csv(b, book):
    """xls·cell 이름을 단 글이 정말 CSV·TSV인지. 확실하지 않으면 거짓이다: 못 알아본 꼴을 CSV로 넘겨짚으면 학생 정보가 '통과'로 새어 나간다."""
    t = decode(b)[0].lstrip('\ufeff').strip()
    return not t or t[0] != '{' and not (t[0] == '[' and t[-1] == ']') and _even(t, book.delimiter)

def read(path, deadline=None, typed=False):
    """확장자가 아니라 내용에 맞춰 읽는다. typed는 xlsx로 옮길 때만 쓴다(legacy.to_xlsx).
    표 확장자인데 무엇인지 확실하지 않으면 Unreadable을 낸다(훅은 막고, 도구는 까닭을 알린다)."""
    e = ext(path)
    if e in UNSUPPORTED: raise Unreadable('이 판에서 읽지 못하는 형식(' + e + ')')
    with open(path, 'rb') as f: b = f.read()
    k = sniff(b); sheetlike = e in LEGACY + XLSX
    if e == '.pdf' and b'%PDF-' in b[:1024]: k = 'pdf'             # 앞에 다른 글이 조금 붙은 PDF도 있다
    if k == 'zip':
        _load(); z = None
        try: z = zipfile.ZipFile(io.BytesIO(b))
        except Exception: pass
        from . import document
        if z and document.is_hwpx(z): return document.read_hwpx(path, b, z)
        if z and document.is_docx(z): return document.read_docx(path, b, z)
        if e in DOC: raise Unreadable('문서가 아니거나 깨진 파일')
        return read_xlsx(path, deadline, b)
    if k == 'pdf':
        from . import pdf
        return pdf.read_pdf(path, b, 'judge', max(3, min(18, deadline - time.monotonic()))) if deadline else pdf.read_pdf(path, b)
    if k == 'ole' and e in DOC:
        from . import document, legacy
        try: top = legacy.Ole(b).top
        except Exception: raise Unreadable('암호가 걸렸거나 깨진 파일')
        if 'fileheader' in top: return document.read_hwp(path, b)
        if 'worddocument' in top: return document.read_doc(path, b)
        if 'encryptedpackage' in top: raise Unreadable('암호가 걸린 문서')
    if b[:20].startswith(b'HWP Document File V'): raise Unreadable('아주 옛 한글문서(3.0 이하)')
    if e in DOC and k not in ('html', 'mixed', 'xml'): raise Unreadable('서식 있는 글(rtf)' if b[:5] == b'{\\rtf' else '문서가 아니거나 깨진 파일')
    if e in MD:
        from . import document
        return document.read_md(path, b)
    if k == 'mixed':                                               # 제목 글이 표보다 먼저 나오는 웹 문서이거나, 칸 안에 표시가 든 CSV
        t = '' if sheetlike else decode(b)[0]; k = 'text' if t and _even(t, sniff_delimiter(t)) else 'html'
    if k == 'markup' and sheetlike: raise Unreadable('표가 없는 글 문서')
    if k not in ('text', 'markup'):
        from . import legacy
        return legacy.read(path, b, k, deadline, typed)
    if e in XLSX: raise Unreadable('엑셀 파일이 아니거나 깨진 파일')
    book = read_csv(path, b)
    if e in LEGACY and not _surely_csv(b, book): raise Unreadable('표인지 확실하지 않은 글 문서')
    return book
