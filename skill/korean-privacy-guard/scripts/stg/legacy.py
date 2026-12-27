"""옛 엑셀(.xls), 옛 한셀(.cell), .xls 이름을 단 HTML·XML 표를 읽고, 읽은 내용을 새 xlsx로 옮긴다. 표준 라이브러리만 쓴다.
훅은 명령마다 돌므로 reader가 이런 파일을 만났을 때만 이 모듈을 부른다.
구조가 확실하지 않으면 추측하지 않고 Unreadable을 낸다. 일부만 읽고 넘어가면 학생 줄이 조용히 빠지기 때문이다.
근거: 엑셀은 Microsoft 공개 명세 [MS-CFB]·[MS-XLS], 옛 한셀은 공개 분석 문서(rcell, https://github.com/yoomin53/rcell, Apache-2.0)와 한셀이 저장한 공개 견본(Untack, https://github.com/LimePencil/untack, MIT)."""
import datetime, io, re, time
from struct import Struct, pack, unpack_from
from .reader import MAX_XML, Book, Sheet, Unreadable, _attr, _date, _tag, col_name, date_code, decode, digest, num, BUILTIN_DATE

BROKEN = '엑셀 파일이 아니거나 깨진 파일'
CUT = '내용이 중간에 끊긴 파일'
LOCKED = '암호나 보호가 걸린 파일'
LATE = '검사 시간 초과'
ODD = '확인되지 않은 구조가 든 한셀 파일'
_H, _I, _D, _HH = (Struct(x).unpack_from for x in ('<H', '<I', '<d', '<HH'))
_BAD = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]')

def clean(t):
    """xlsx에 넣을 수 없는 제어 글자를 없애고 줄 바꿈을 하나로 맞춘다."""
    if '\r' in t: t = t.replace('\r\n', '\n').replace('\r', '\n')
    return _BAD.sub('', t)

def read(path, b, kind, deadline=None, typed=False):
    """kind는 reader.sniff가 가린 실제 형식. typed면 칸의 자료형·표시 형식과 열 너비까지 모아 to_xlsx에 넘길 수 있게 한다."""
    if len(b) > MAX_XML: raise Unreadable('파일이 너무 큼')
    try:
        if kind == 'mht': raise Unreadable('웹 보관 파일(MHTML)')
        if kind == 'html': name, b1904, (sheets, enc) = 'html', False, _html(b, deadline)
        elif kind == 'xml': name, b1904, (sheets, enc) = 'xml', False, _xml(b, deadline)
        else: name, sheets, b1904, enc = _workbook(b, kind, deadline, typed)
    except Unreadable: raise
    except Exception: raise Unreadable(BROKEN)                     # 오류 원문에는 칸 값이 섞일 수 있어 버린다
    if all(s.note for s in sheets): raise Unreadable('표가 든 시트가 없음')
    book = Book(str(path), name, sheets, digest(b), enc); book.b1904 = b1904   # 글자가 깨져 있으면 enc가 'cp949?'이고 write가 멈춘다
    return book

# ---------- OLE 복합 문서 [MS-CFB] ----------
class Ole:
    """스트림과 폴더의 짜임만 읽는다. 끊긴 스트림은 채우지 않고 멈춘다."""
    def __init__(s, b):
        shift, mini = _HH(b, 30)
        if shift not in (9, 12) or mini != 6: raise Unreadable('암호가 걸렸거나 깨진 파일')
        s.b, s.shift, s.size = b, shift, 1 << shift; s.count = (len(b) + s.size - 1 >> shift) - 1
        s.cutoff, mfat, _, difat = unpack_from('<4I', b, 56)
        heads = list(unpack_from('<109I', b, 76)); seen = 0
        while difat < 0xFFFFFFFA:
            seen += 1
            if difat >= s.count or seen > s.count: raise Unreadable('암호가 걸렸거나 깨진 파일')
            more = unpack_from('<%dI' % (s.size // 4), s.sector(difat).ljust(s.size, b'\0')); heads += more[:-1]; difat = more[-1]
        fat = b''.join(s.sector(x) for x in heads if x < 0xFFFFFFFA); s.fat = unpack_from('<%dI' % (len(fat) // 4), fat)
        folder = s.chain(_I(b, 48)[0]); s.items = []
        for p in range(0, len(folder) - 127, 128):
            n, kind = _H(folder, p + 64)[0], folder[p + 66]
            s.items.append((folder[p:p + max(0, min(n, 64) - 2)].decode('utf-16-le', 'replace').lower(), kind, *unpack_from('<3I', folder, p + 68), *unpack_from('<2I', folder, p + 116)))
        if not s.items or s.items[0][1] != 5: raise Unreadable('암호가 걸렸거나 깨진 파일')
        root = s.items[0]; s.mini = s.chain(root[5], root[6]) if root[5] < 0xFFFFFFFA and root[6] else b''
        small = s.chain(mfat) if mfat < 0xFFFFFFFA else b''; s.minifat = unpack_from('<%dI' % (len(small) // 4), small)
        s.top = s.children(0)
    def sector(s, k): return s.b[k + 1 << s.shift:k + 2 << s.shift]
    def chain(s, k, size=None):
        out, n = [], 0
        while k < 0xFFFFFFFA and (size is None or n < size):
            if k >= s.count or k >= len(s.fat) or len(out) > s.count: raise Unreadable(CUT)
            x = s.sector(k); n += s.size
            if len(x) < s.size and (size is None or n - s.size + len(x) < size): raise Unreadable(CUT)
            out.append(x); k = s.fat[k]
        x = b''.join(out)
        if size is not None and len(x) < size: raise Unreadable(CUT)
        return x if size is None else x[:size]
    def children(s, k):
        """폴더 바로 아래의 것만. 문서 안에 끼워 넣은 다른 통합 문서와 헷갈리지 않는다."""
        out, todo, seen = {}, [s.items[k][4]], set()
        while todo:
            i = todo.pop()
            if i >= len(s.items) or i in seen: continue
            seen.add(i); todo += s.items[i][2:4]; out.setdefault(s.items[i][0], i)
        return out
    def stream(s, i):
        _, kind, _, _, _, k, size = s.items[i]
        if kind != 2: raise Unreadable(BROKEN)
        if size >= s.cutoff: return s.chain(k, size)
        out, n = [], 0
        while n < size:
            if k >= len(s.minifat) or len(out) > len(s.minifat): raise Unreadable(CUT)
            x = s.mini[k << 6:k + 1 << 6]; out.append(x); n += 64; k = s.minifat[k]
        x = b''.join(out)
        if len(x) < size: raise Unreadable(CUT)
        return x[:size]

# ---------- 엑셀 97-2003·5.0/95 [MS-XLS], 옛 한셀(Cell8) ----------
ERRORS = {0: '#NULL!', 7: '#DIV/0!', 15: '#VALUE!', 23: '#REF!', 29: '#NAME?', 36: '#NUM!', 42: '#N/A', 43: '#GETTING_DATA'}
CODEPAGE = {1200: 'utf-16-le', 0x8000: 'mac_roman', 10000: 'mac_roman', 0x8001: 'cp1252', 10003: 'cp949', 1361: 'johab'}
THIRD = ((0x0DBB, 0x07CC), (0x10D3, 0x07CC))                       # 엑셀이 아닌 프로그램(xlwt·PHPExcel, POI)이 적는 판 번호

CELLS = {0x0A, 0xFD, 0x27E, 0x203, 0x06, 0x206, 0x406, 0x205, 0xBD, 0xBE, 0x201, 0x204, 0xD6, 0x208}   # 칸이나 줄의 시작, 시트의 끝

class Globals: pass

def _records(s, p, cell8):
    """레코드를 (번호, 내용 자리, 길이)로 내놓는다. 끝 표시(EOF)를 만나기 전에 자료가 떨어지면 끊긴 파일이다."""
    end = len(s)
    while p + 4 <= end:
        i, n = _HH(s, p); p += 4
        if cell8 and n & 0x8000: n = n & 0x7FFF | _H(s, p)[0] << 15; p += 2   # 옛 한셀은 긴 레코드를 나누지 않고 길이를 늘려 적는다
        if p + n > end: raise Unreadable(CUT)
        yield i, p, n
        p += n
    raise Unreadable(CUT)

def _rk(v):
    f = float((v >> 2) - (v >> 31 << 30)) if v & 2 else unpack_from('<d', pack('<II', 0, v & 0xFFFFFFFC))[0]
    return f / 100 if v & 1 else f

def _joined(parts, k, p, count, wide):
    """CONTINUE로 나뉜 글자 count개: (글, 조각 번호, 자리). 글자 중간에서 나뉘면 다음 조각 맨 앞에 글자 폭 표시가 다시 온다."""
    out = []
    while True:
        b = parts[k]; n = min(count, len(b) - p >> wide); x = b[p:p + (n << wide)]; p += n << wide; count -= n
        out.append(x if wide else x.decode('latin-1').encode('utf-16-le'))
        if not count: return b''.join(out).decode('utf-16-le', 'replace'), k, p
        k += 1
        if k >= len(parts): raise Unreadable(CUT)
        wide = parts[k][0] & 1; p = 1

def _sst(parts, deadline):
    """BIFF8 공유 문자열 표."""
    out, k, p = [], 0, 8
    for i in range(_I(parts[0], 4)[0]):
        if deadline and i % 5000 == 0 and time.monotonic() > deadline: raise Unreadable(LATE)
        while p >= len(parts[k]):
            k += 1; p = 0
            if k >= len(parts): return out                         # 개수를 크게 적은 파일. 없는 번호를 쓰는 칸이 있으면 거기서 멈춘다
        b = parts[k]; n, f = _H(b, p)[0], b[p + 2]; p += 3; skip = 0
        if f & 8: skip = 4 * _H(b, p)[0]; p += 2
        if f & 4: skip += _I(b, p)[0]; p += 4
        end = p + (n << (f & 1))
        if end <= len(b): t = b[p:end].decode('utf-16-le' if f & 1 else 'latin-1', 'replace'); p = end
        else: t, k, p = _joined(parts, k, p, n, f & 1)
        while skip > len(parts[k]) - p:
            skip -= len(parts[k]) - p; k += 1; p = 0
            if k >= len(parts): raise Unreadable(CUT)
        p += skip; out.append(clean(t))
    return out

def _sst_cell8(b, deadline):
    """옛 한셀의 문자열 표: 글자는 늘 두 바이트이고, 서식 구간은 글자 뒤에 온다."""
    out, p = [], 8
    for i in range(_I(b, 4)[0]):
        if deadline and i % 5000 == 0 and time.monotonic() > deadline: raise Unreadable(LATE)
        n, f = _H(b, p)[0], b[p + 2]; p += 3
        if f & ~1: raise Unreadable(ODD)
        if p + 2 * n > len(b): raise Unreadable(CUT)
        out.append(clean(b[p:p + 2 * n].decode('utf-16-le', 'replace'))); p += 2 * n
        if f & 1: p += 2 + 4 * _H(b, p)[0]
    return out

def _codec(n):
    c = CODEPAGE.get(n, 'cp%d' % n)
    try: ''.encode(c); return c
    except LookupError: return None

def _codec8(s):
    """BIFF5의 한 바이트 글을 풀 글자 방식. 한글을 넣고도 서유럽 코드로 적거나 아무것도 적지 않은 파일이 있다.
    칸마다 따로 정하면 똠·쀼 같은 확장 한글이 든 칸만 깨지므로 파일 안의 글을 모두 모아 한 번에 정한다."""
    raw, p, told = [], 0, None
    while p + 4 <= len(s):
        i, n = _HH(s, p); p += 4
        if i == 0x42 and told is None and n > 1:
            told = _codec(_H(s, p)[0])
            if told not in (None, 'cp1252', 'mac_roman', 'utf-16-le'): return told
        elif i in (0x204, 0xD6) and n >= 8: raw.append(s[p + 8:p + 8 + _H(s, p + 6)[0]])
        elif i == 0x207 and n > 2: raw.append(s[p + 2:p + 2 + _H(s, p)[0]])
        elif i == 0x85 and n > 7: raw.append(s[p + 7:p + n])
        p += n
    raw = [x for x in raw if not x.isascii()]; told = None if told == 'utf-16-le' else told
    def fits(c):
        ok = 0
        for x in raw:
            try: x.decode(c); ok += 1
            except UnicodeDecodeError: pass
        return ok
    if not raw: return told
    if fits('utf-8') == len(raw): return 'utf-8'
    if fits('euc_kr') >= .5 * len(raw) and fits('cp949') >= .8 * len(raw): return 'cp949'   # 절반 이상이 보통 한글로 온전히 풀릴 때만. 서유럽 글은 이렇게 풀리지 않는다
    return told or 'cp949'

def _text8(b, g):
    try: return clean(b.decode(g.codec or 'cp949'))
    except UnicodeDecodeError: g.broken = True; return clean(b.decode(g.codec or 'cp949', 'replace'))

def _string(s, p, g, short=False):
    """길이가 앞에 적힌 글 하나(나뉘지 않은 것). short면 길이가 한 바이트다."""
    n, p = (s[p], p + 1) if short else (_H(s, p)[0], p + 2)
    if g.kind == 5: return _text8(s[p:p + n], g)
    wide = 1 if g.kind == 'cell' else s[p] & 1; x = s[p + 1:p + 1 + (n << wide)]
    if len(x) < n << wide: raise Unreadable(CUT)
    return clean(x.decode('utf-16-le' if wide else 'latin-1', 'replace'))

def _workbook(b, kind, deadline, typed):
    ole = None
    if kind == 'ole':
        ole = Ole(b); top = ole.top
        if 'encryptedpackage' in top or 'encryptioninfo' in top or 'hcellcrypto' in top: raise Unreadable(LOCKED)
        i = top.get('workbook', top.get('book'))
        if i is None: raise Unreadable('엑셀이 아닌 문서')
        b = ole.stream(i)
    if _H(b, 0)[0] != 0x0809: raise Unreadable('엑셀 4.0 이전의 아주 옛 형식')
    g = Globals(); _, n, ver, dt = unpack_from('<4H', b); g.kind = {0x0600: 8, 0x0500: 5, 0x1001: 'cell', 0: 5}.get(ver); g.codec = None; g.b1904 = False; g.sst = []; g.notes = []; g.zero = []; g.real = g.stale = g.broken = False; g.copied = 0
    if g.kind is None: raise Unreadable('확인되지 않은 엑셀 판')
    g.third = n >= 8 and unpack_from('<2H', b, 8) in THIRD; cell8 = g.kind == 'cell'; formats, xfs, sheets, parts = {}, [], [], None
    if dt == 0x0010: sheets.append((0, 0, '시트')); first = None     # 표 하나만 바로 적은 파일
    elif dt == 0x0005: first = 0
    else: raise Unreadable(BROKEN)
    if g.kind == 5: g.codec = _codec8(b)
    for i, p, n in _records(b, 0, cell8) if first == 0 else ():
        if i == 0x3C and parts is not None: parts.append(b[p:p + n]); continue
        if parts is not None: g.sst = _sst(parts, deadline); parts = None
        if i == 0x0A: break
        if i == 0x2F: raise Unreadable(LOCKED)
        if i == 0x85:
            at, state, typ = unpack_from('<IBB', b, p)
            if typ == 0: sheets.append((at, state & 3, _string(b, p + 6, g, True)))
        elif i == 0xFC:
            if cell8: g.sst = _sst_cell8(b[p:p + n], deadline)
            elif g.kind == 8: parts = [b[p:p + n]]
        elif i == 0xE0: xfs.append(_H(b, p + 2)[0])
        elif i == 0x41E: formats[_H(b, p)[0]] = _string(b, p + 2, g, g.kind == 5)
        elif i == 0x22: g.b1904 = _H(b, p)[0] == 1
        elif i == 0x5A and g.kind == 8: g.notes += _external(b, p, n, g)
    g.formats = [formats.get(x, x) for x in xfs]; g.dates = {k for k, f in enumerate(g.formats) if (date_code(f) if isinstance(f, str) else f in BUILTIN_DATE)}
    out = []
    for at, state, name in sheets:
        if _H(b, at)[0] != 0x0809: raise Unreadable(BROKEN)
        sh = Sheet(name, {}, state != 0); _sheet(b, at, sh, g, typed, deadline); out.append(sh)
    if not g.real and (g.third or g.stale):                        # 계산된 값이 하나도 없으면 엑셀이 계산한 적이 없는 파일이다. 0이나 빈칸은 진짜 값이 아니다
        for sh, at in g.zero: sh.pending.add(at)
    if ole and '_sx_db_cur' in ole.top and g.kind != 5: g.notes += _pivots(ole, g)
    if g.notes: out.append(Sheet('#메모·글상자', side=g.notes, note=True))
    return ('cell' if cell8 else 'xls'), out, g.b1904, 'cp949?' if g.broken else None

def _external(b, p, n, g):
    """다른 파일에서 가져와 남겨 둔 값 가운데 글(CRN)."""
    out = []; end = p + n; q = p + 4
    while q < end:
        t = b[q]; q += 1
        if t != 2: q += 8; continue
        k, f = _H(b, q)[0], b[q + 2] & 1
        if q + 3 + (k << f) > end: break
        out.append(_string(b, q, g)); q += 3 + (k << f)
    return [x for x in out if x.strip()]

def _pivots(ole, g):
    """피벗 표가 품고 있는 원본 사본의 글(SXString)."""
    out = []
    for i in ole.children(ole.top['_sx_db_cur']).values():
        if ole.items[i][1] != 2: continue
        s = ole.stream(i)
        for k, p, n in _records(s, 0, g.kind == 'cell'):
            if k == 0x0A: break
            if k == 0xCD and n > 3: out.append(_string(s, p, g))
    return [x for x in out if x.strip()]

def _choices(b, p, n, g):
    """드롭다운에 직접 적은 목록(DV). 다른 칸을 가리키는 목록은 그 칸을 따로 읽으므로 보지 않는다."""
    end = p + n; flags = _I(b, p)[0]; p += 4
    if flags & 15 != 3 or not flags & 0x80: return []
    for _ in range(4): k = _H(b, p)[0]; p += 3 + (k << (1 if g.kind == 'cell' else b[p + 2] & 1))
    p += 4
    if p >= end or b[p] != 0x17: return []
    n, p = (_H(b, p + 1)[0], p + 3) if g.kind == 'cell' else (b[p + 1], p + 2)
    wide = b[p] & 1; t = b[p + 1:p + 1 + (n << wide)].decode('utf-16-le' if wide else 'latin-1', 'replace')
    return [x.strip() for x in re.split('[\0,]', t) if x.strip()]

def _sheet(s, pos, sh, g, typed, deadline):
    cell8 = g.kind == 'cell'; h = 8 if cell8 else 6; cell = Struct('<IHH' if cell8 else '<HHH').unpack_from; area = Struct('<IIHH' if cell8 else '<4H')
    rows, sst, dates, b1904, formats = sh.rows, g.sst, g.dates, g.b1904, g.formats; depth = count = 0; wait = long = row = None
    if typed: sh.typed, sh.widths, sh.heights = {}, [], {}
    def put(r, c, x, t, v):
        if t == 's': shown = v.strip()
        elif t == 'n': shown = _date(v, b1904) if x in dates else num(v)
        else: shown = v
        if shown:
            rows.setdefault(r + 1, {})[c] = shown
            if typed: sh.typed.setdefault(r + 1, {})[c] = (t, v, formats[x] if t == 'n' and x < len(formats) else 0)
    for i, p, n in _records(s, pos, cell8):
        count += 1
        if deadline and count % 5000 == 0 and time.monotonic() > deadline: raise Unreadable(LATE)
        if i == 0x3C:
            if long:                                               # 긴 글의 나머지
                left, got, done = long; wide = s[p] & 1; k = min(left, n - 1 >> wide); x = s[p + 1:p + 1 + (k << wide)]
                got.append(x if wide else x.decode('latin-1').encode('utf-16-le')); long[0] -= k
                if not long[0]: long = None; done(clean(b''.join(got).decode('utf-16-le', 'replace')))
            continue
        if long:
            if long[2] is not g.notes.append: raise Unreadable(CUT)
            long = None
        if i == 0x0809: depth += 1; continue
        if wait and depth == 1 and i in CELLS: sh.pending.add((wait[0] + 1, wait[1])); wait = None   # 수식의 결과 글이 와야 할 자리에 없다. 빈칸으로 넘기지 않고 '계산되지 않은 수식'으로 알린다
        if i == 0x0A:
            depth -= 1
            if depth: continue
            break
        if depth != 1: continue                                    # 시트 안에 끼운 차트가 기억하는 값은 시트의 칸이 아니다
        if i == 0xFD: r, c, x = cell(s, p); put(r, c, x, 's', sst[_I(s, p + h)[0]])
        elif i == 0x27E: r, c, x = cell(s, p); put(r, c, x, 'n', _rk(_I(s, p + h)[0]))
        elif i == 0x203: r, c, x = cell(s, p); put(r, c, x, 'n', _D(s, p + h)[0])
        elif i in (0x06, 0x206, 0x406):                            # 뒤의 둘은 옛 번호를 그대로 쓴 파일
            r, c, x = cell(s, p); q = p + h; sh.formulas.add((r + 1, c)); wait = None
            if s[q + 6:q + 8] != b'\xff\xff':
                v = _D(s, q)[0]; put(r, c, x, 'n', v)
                if v: g.real = True
                else: g.zero.append((sh, (r + 1, c)))
            elif s[q] == 0: wait = r, c, x; g.real = True
            elif s[q] == 1: g.real = True; put(r, c, x, 'b', 'TRUE' if s[q + 2] else 'FALSE')
            elif s[q] == 2: put(r, c, x, 'e', ERRORS.get(s[q + 2], '#VALUE!'))
            else: g.zero.append((sh, (r + 1, c)))
        elif i == 0x207:
            if not wait: continue
            r, c, x = wait; wait = None
            if g.kind == 8:
                k, wide = _H(s, p)[0], s[p + 2] & 1 if n > 2 else 0; have = min(k, n - 3 >> wide)
                if have < k:
                    y = s[p + 3:p + 3 + (have << wide)]; long = [k - have, [y if wide else y.decode('latin-1').encode('utf-16-le')], lambda t, a=(r, c, x): put(*a, 's', t)]; continue
            put(r, c, x, 's', _string(s, p, g) if n > 2 else '')
        elif i == 0x205: r, c, x = cell(s, p); v, bad = s[p + h], s[p + h + 1]; put(r, c, x, 'e' if bad else 'b', ERRORS.get(v, '#VALUE!') if bad else 'TRUE' if v else 'FALSE')
        elif i == 0xBD:                                            # 옆으로 이어진 숫자 칸들
            r, c = unpack_from('<IH' if cell8 else '<HH', s, p); m = (n - h) // 6
            if (n - h) % 6 or _H(s, p + n - 2)[0] != c + m - 1: raise Unreadable(BROKEN)
            for k, q in enumerate(range(p + h - 2, p + n - 2, 6)): put(r, c + k, _H(s, q)[0], 'n', _rk(_I(s, q + 2)[0]))
        elif i in (0x204, 0xD6):
            if cell8: raise Unreadable(ODD)                        # 한셀이 저장한 공개 견본에서 보지 못한 꼴이라 넘겨짚지 않는다
            r, c, x = cell(s, p); put(r, c, x, 's', _string(s, p + 6, g))
        elif i == 0x208:
            row = _I(s, p)[0] if cell8 else _H(s, p)[0]
            if typed: tall, flags = _H(s, p + h)[0] & 0x7FFF, _I(s, p + h + 6)[0]; sh.heights[row + 1] = (tall / 20 if flags & 0x40 else None, bool(flags & 0x20))
        elif i == 0xE5:
            for k in range(_H(s, p)[0]): a, b, c, d = area.unpack_from(s, p + 2 + k * area.size); sh.merges.append((a + 1, c, b + 1, d))
        elif i == 0xB002 and cell8:                                # 옛 한셀의 줄 반복: 바로 앞에 적은 줄을 아래 줄들에 되풀이한다
            a, b = unpack_from('<II', s, p)
            if a != row or b < a: raise Unreadable(ODD)            # 바로 앞줄이 아닌 반복 표시는 한셀이 저장하지 않는다
            line, row = rows.get(a + 1), b
            g.copied += (b - a) * len(line or ())
            if g.copied > 300_000: raise Unreadable('파일이 너무 큼')   # 몇 KB짜리 파일이 칸 수백만 개로 불어날 수 있다
            for r in range(a + 2, b + 2) if line else ():
                rows[r] = dict(line)
                if typed: sh.typed[r] = sh.typed[a + 1]
            if line: sh.formulas |= {(r, c) for x, c in list(sh.formulas) if x == a + 1 for r in range(a + 2, b + 2)}
        elif i in (0x14, 0x15) and n > 1: sh.side.append(_string(s, p, g, g.kind == 5))
        elif i == 0x1B6:
            if cell8:
                if n > 12: g.notes.append(_string(s, p + 10, g))
            elif n >= 12 and _H(s, p + 10)[0]: long = [_H(s, p + 10)[0], [], g.notes.append]
        elif i == 0x1C and g.kind == 5: g.notes.append(_text8(s[p + 6:p + n], g))
        elif i == 0x1BE and g.kind != 5: sh.side += _choices(s, p, n, g)
        elif i == 0x5E: g.stale = True                               # 계산하지 않고 저장했다는 표시
        elif i in (0x7D, 0xB00E) and typed: a, b, w, _, flags = unpack_from('<5H', s, p); sh.widths.append((a, b, w / 256, bool(flags & 1)))
# ---------- 웹 문서(HTML) 표 ----------
def _html(b, deadline):
    """업무 시스템이 .xls 이름으로 내려 주는 HTML. 표마다 시트 하나로 본다."""
    from html.parser import HTMLParser
    t, enc = decode(b); tables, open_, side = [], [], []
    BLOCK = {'br', 'p', 'div', 'li'}; SKIP = {'script', 'style', 'title', 'xml'}
    class Grid:
        def __init__(s): s.r, s.c, s.rows, s.merges, s.hold, s.buf = 0, 0, {}, [], {}, None
        def end(s):
            if s.buf is None: return
            v = clean('\n'.join(x for x in (re.sub(r'[\s\xa0]+', ' ', x).strip() for x in ''.join(s.buf).split('\x01')) if x)); s.buf = None
            if v: s.rows.setdefault(s.r, {})[s.at] = v
        def row(s): s.end(); s.r += 1; s.c = 0; s.live = True
        def cell(s, a):
            s.end()
            if not s.r or not s.live: s.row()
            while s.hold.get(s.c, 0) >= s.r: s.c += 1              # 위 칸이 아래로 걸쳐 있는 자리
            def span(k, top):
                m = re.match(r'\s*(\d{1,6})', a.get(k) or ''); return max(1, min(int(m[1]), top)) if m else 1
            w, d = span('colspan', 1000), span('rowspan', 65000); s.at, s.buf = s.c, []
            while w > 1 and any(s.hold.get(x, 0) >= s.r for x in range(s.c, s.c + w)): w -= 1   # 겹친 병합은 엑셀이 '손상된 파일'로 본다
            if d > 1: s.hold.update({x: s.r + d - 1 for x in range(s.c, s.c + w)})
            if w > 1 or d > 1: s.merges.append((s.r, s.c, s.r + d - 1, s.c + w - 1))
            s.c += w
    class P(HTMLParser):
        mute = 0; lost = False
        def handle_starttag(s, tag, attrs):
            if tag == 'table': s.lost = s.lost or s.mute > 0; g = Grid(); g.live = False; tables.append(g); open_.append(g)
            elif tag in SKIP: s.mute += 1
            elif not open_: pass
            elif tag == 'tr': open_[-1].row()
            elif tag in ('td', 'th'): open_[-1].cell(dict(attrs))
            elif tag == 'input' and open_[-1].buf is not None: a = dict(attrs); open_[-1].buf.append(a.get('value') or '' if (a.get('type') or '').lower() != 'hidden' else '')   # 입력 칸에 든 값도 화면에 보이는 자료다
            elif tag in BLOCK and open_[-1].buf is not None: open_[-1].buf.append('\x01')
        def handle_startendtag(s, tag, attrs):
            if tag not in SKIP: s.handle_starttag(tag, attrs)
        def handle_endtag(s, tag):
            if tag in SKIP: s.mute = max(0, s.mute - 1)
            elif not open_: pass
            elif tag == 'table': open_.pop().end()
            elif tag in ('td', 'th'): open_[-1].end()
            elif tag == 'tr': open_[-1].end(); open_[-1].live = False
            elif tag in BLOCK and open_[-1].buf is not None: open_[-1].buf.append('\x01')
        def handle_data(s, d):
            if s.mute: return
            g = open_[-1] if open_ else None
            if g and g.buf is not None: g.buf.append(d)
            elif d.strip(): side.append(' '.join(d.split())[:300])
    p = P(convert_charrefs=True)
    for k in range(0, len(t), 200000):
        if deadline and time.monotonic() > deadline: raise Unreadable(LATE)
        p.feed(t[k:k + 200000])
    p.close()
    if open_ or p.lost: raise Unreadable(CUT)                                # 표가 닫히지 않았다. 뒤쪽 학생이 잘렸을 수 있다
    tables = [g for g in tables if g.rows]
    if not tables: raise Unreadable('표가 없거나 내용이 다른 파일에 나뉜 웹 문서')
    names = [x.strip() for x in re.findall(r'<x:Name>([^<]{1,60})</x:Name>', t[:200000], re.I)]
    if len(names) != len(tables) or len(set(names)) < len(names): names = ['표 %d' % (i + 1) for i in range(len(tables))]
    out = []
    for g, name in zip(tables, names):
        sh = Sheet(name, dict(sorted(g.rows.items())), merges=g.merges); sh.typed = _guess(sh); sh.widths, sh.heights = [], {}; out.append(sh)
    if side: out.append(Sheet('#메모·글상자', side=side[:2000], note=True))
    return out, enc

def _guess(sh):
    """글로만 적힌 표에서 다시 적어도 똑같이 보이는 숫자만 숫자로 본다. 앞자리 0이 있는 번호나 쉼표가 든 수는 글로 둔다."""
    return {r: {c: ('n', float(v), 0) if re.fullmatch(r'-?(?:0|[1-9]\d{0,14})(?:\.\d{1,9})?', v) and num(v) == v else ('s', v, 0) for c, v in l.items()} for r, l in sh.rows.items()}

# ---------- XML 스프레드시트 2003 ----------
NAMED = {'Short Date': 'yyyy-mm-dd', 'Long Date': 'yyyy-mm-dd', 'Medium Date': 'yyyy-mm-dd', 'General Date': 'yyyy-mm-dd hh:mm', 'Short Time': 'hh:mm', 'Medium Time': 'hh:mm', 'Long Time': 'hh:mm:ss',
         **dict.fromkeys(('General', 'General Number', 'Currency', 'Euro Currency', 'Fixed', 'Standard', 'Percent', 'Scientific', 'Yes/No', 'True/False', 'On/Off'), 0)}   # 이름으로 적은 표시 형식
def _xml(b, deadline):
    from xml.etree import ElementTree as ET
    t, enc = decode(b)
    if '<!DOCTYPE' in t[:4096] or '<!ENTITY' in t: raise Unreadable('엑셀 파일 구조가 특이함')
    t = re.sub(r'^\s*<\?xml[^>]*\?>', '', t.lstrip('\ufeff')); sheets, notes, sh, r, c, n, days, sid = [], [], None, 0, 0, 0, {}, None
    def at(e, k, was):
        v = _attr(e, k); return int(v) if v and v.isdigit() and 0 < int(v) < 1048577 else was
    for ev, e in ET.iterparse(io.BytesIO(t.encode('utf-8', 'replace')), events=('start', 'end')):
        k = _tag(e)
        if ev == 'start':
            if k == 'Style': sid = _attr(e, 'ID')
            elif k == 'NumberFormat':
                f = _attr(e, 'Format') or ''
                if f in NAMED or date_code(f): days[sid] = NAMED.get(f, f)
            elif k == 'Worksheet': sh = Sheet(clean(_attr(e, 'Name') or '')); sh.typed, sh.widths, sh.heights = {}, [], {}; sheets.append(sh); r = 0
            elif k == 'Row': r = at(e, 'Index', r + 1); c = -1
            continue
        if k == 'Cell' and sh is not None:
            c = at(e, 'Index', c + 2) - 1; n += 1; data = next((x for x in e if _tag(x) == 'Data'), None)
            if deadline and n % 5000 == 0 and time.monotonic() > deadline: raise Unreadable(LATE)
            if _attr(e, 'Formula'):
                sh.formulas.add((r, c))
                if data is None: sh.pending.add((r, c))
            for x in e:
                if _tag(x) == 'Comment': notes.append(clean(''.join(x.itertext())))
            if data is not None:
                v, typ, f = clean(''.join(data.itertext())), _attr(data, 'Type'), 0
                if typ == 'Number': v = float(v); f = days.get(_attr(e, 'StyleID'), 0); typ, shown = 'n', _date(v, False) if f else num(v)
                elif typ == 'DateTime':
                    d = datetime.datetime.fromisoformat(v.strip()[:19]); v = (d - datetime.datetime(1899, 12, 30)).total_seconds() / 86400 - (d < datetime.datetime(1900, 3, 1))
                    typ, shown = 'n', _date(v, False); f = 'hh:mm' if v < 1 else 'yyyy-mm-dd' if v == int(v) else 'yyyy-mm-dd hh:mm'
                elif typ == 'Boolean': typ, shown = 'b', 'TRUE' if v.strip() == '1' else 'FALSE'; v = shown
                else: typ, shown = 'e' if typ == 'Error' else 's', v.strip()
                if shown: sh.rows.setdefault(r, {})[c] = shown; sh.typed.setdefault(r, {})[c] = (typ, v, f)
            w, d = (int(x) if x and x.isdigit() else 0 for x in (_attr(e, 'MergeAcross'), _attr(e, 'MergeDown')))
            if w or d: sh.merges.append((r, c, r + d, c + w))
            c += w; e.clear()
        elif k == 'Row': r += at(e, 'Span', 0); e.clear()
        elif k == 'Visible' and sh is not None and (e.text or '').strip() in ('SheetHidden', 'SheetVeryHidden'): sh.hidden = True
    if notes: sheets.append(Sheet('#메모·글상자', side=notes, note=True))
    return sheets, enc

# ---------- 새 xlsx로 옮기기 ----------
def to_xlsx(book):
    """typed로 읽은 표를 새 xlsx로 만든다. 값·자료형·표시 형식·병합·열 너비·줄 높이·숨김만 옮긴다."""
    import zipfile
    esc = lambda t: t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'); attr = lambda t: esc(t).replace('"', '&quot;').replace('\n', '&#10;')
    fmt, names, parts = {0: 0}, [], []
    for sh in (x for x in book.sheets if not x.note):
        base = re.sub(r"[\[\]:*?/\\]|^'|'$", '_', sh.name)[:31] or '시트'; name, k = base, 1
        while name.lower() in (x[0].lower() for x in names): k += 1; name = '%s_%d' % (base[:27], k)
        names.append((name, sh.hidden)); x = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">']
        if sh.widths: x.append('<cols>%s</cols>' % ''.join('<col min="%d" max="%d" width="%.2f" customWidth="1"%s/>' % (a + 1, min(b, 16383) + 1, w, ' hidden="1"' if hid else '') for a, b, w, hid in _apart(sh.widths)))
        x.append('<sheetData>')
        end = max(sh.typed, default=0)
        for r in sorted(set(sh.typed) | {r for r, (tall, hid) in sh.heights.items() if (tall or hid) and r <= end}):
            tall, hid = sh.heights.get(r, (None, False)); x.append('<row r="%d"%s%s>' % (r, ' ht="%.2f" customHeight="1"' % tall if tall else '', ' hidden="1"' if hid else ''))
            for c, (t, v, f) in sorted(sh.typed.get(r, {}).items()):
                a = '%s%d' % (col_name(c), r)
                if t == 'n': x.append('<c r="%s"%s><v>%r</v></c>' % (a, ' s="%d"' % fmt.setdefault(f, len(fmt)) if f else '', v))
                elif t == 'b': x.append('<c r="%s" t="b"><v>%d</v></c>' % (a, v == 'TRUE'))
                elif t == 'e': x.append('<c r="%s" t="e"><v>%s</v></c>' % (a, esc(v)))
                elif len(v) > 32767: raise Unreadable('한 칸의 글이 너무 긴 파일')
                else: x.append('<c r="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (a, esc(v)))
            x.append('</row>')
        x.append('</sheetData>')
        if sh.merges: x.append('<mergeCells count="%d">%s</mergeCells>' % (len(sh.merges), ''.join('<mergeCell ref="%s%d:%s%d"/>' % (col_name(b), a, col_name(d), c) for a, b, c, d in sh.merges)))
        parts.append(''.join(x) + '</worksheet>')
    M = 'http://schemas.openxmlformats.org/'; X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; n = len(names); own = {f: 164 + i for i, f in enumerate(f for f in fmt if isinstance(f, str))}
    files = {'[Content_Types].xml': X + '<Types xmlns="%spackage/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>%s</Types>' % (M, ''.join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(n))),
             '_rels/.rels': X + '<Relationships xmlns="%spackage/2006/relationships"><Relationship Id="rId1" Type="%sofficeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>' % (M, M),
             'xl/workbook.xml': X + '<workbook xmlns="%sspreadsheetml/2006/main" xmlns:r="%sofficeDocument/2006/relationships">%s<bookViews><workbookView activeTab="%d"/></bookViews><sheets>%s</sheets></workbook>' % (M, M, '<workbookPr date1904="1"/>' if book.b1904 else '', next((i for i, (_, hid) in enumerate(names) if not hid), 0), ''.join('<sheet name="%s" sheetId="%d"%s r:id="rId%d"/>' % (attr(a), i + 1, ' state="hidden"' if hid else '', i + 1) for i, (a, hid) in enumerate(names))),
             'xl/_rels/workbook.xml.rels': X + '<Relationships xmlns="%spackage/2006/relationships">%s<Relationship Id="rId%d" Type="%sofficeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>' % (M, ''.join('<Relationship Id="rId%d" Type="%sofficeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, M, i + 1) for i in range(n)), n + 1, M),
             'xl/styles.xml': X + '<styleSheet xmlns="%sspreadsheetml/2006/main">%s<fonts count="1"><font><sz val="11"/><name val="맑은 고딕"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="%d">%s</cellXfs></styleSheet>' % (M, '<numFmts count="%d">%s</numFmts>' % (len(own), ''.join('<numFmt numFmtId="%d" formatCode="%s"/>' % (i, attr(f)) for f, i in own.items())) if own else '', len(fmt), ''.join('<xf numFmtId="%d" fontId="0" fillId="0" borderId="0" xfId="0"%s/>' % (own.get(f, f), ' applyNumberFormat="1"' if f else '') for f in fmt))}
    files.update({'xl/worksheets/sheet%d.xml' % (i + 1): p for i, p in enumerate(parts)}); buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items(): z.writestr(k, v.encode('utf-8'))
    return buf.getvalue()

def _apart(widths):
    """겹치는 열 너비는 엑셀이 '손상된 파일'로 보므로 겹친 것을 뺀다."""
    out, last = [], -1
    for a, b, w, hid in sorted(widths):
        a = max(a, last + 1)
        if a <= b and a < 16384: out.append((a, b, w, hid)); last = b
    return out
