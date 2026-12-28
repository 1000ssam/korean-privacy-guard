"""한글문서(hwpx·hwp), 워드(docx·doc), PDF(pdf.py), 마크다운을 읽고, 표와 본문을 순서대로 가려서 보여 준다.
표에는 엑셀과 같은 규칙(tables.py, grid.py)을 쓰고, 본문에는 낱말 규칙과 정규식, 표에서 찾은 이름을 쓴다."""
import io, re, zipfile
from xml.etree import ElementTree as ET
from .reader import Book, Sheet, Unreadable, digest, MAX_XML

NOTE = '#본문'
_BREAK = {'lineBreak': '\n', 'tab': '\t', 'nbSpace': ' ', 'fwSpace': ' ', 'hyphen': '-'}
def _tag(e): return e.tag.rsplit('}', 1)[-1] if isinstance(e.tag, str) else ''

def is_hwpx(z):
    names = z.namelist()
    return 'Contents/content.hpf' in names or any(re.fullmatch(r'Contents/section\d+\.xml', n) for n in names)

class _Reader:                                                      # hwpx
    def __init__(s): s.sheets, s.flow, s.pictures = [], [], 0      # flow: 문서에 나온 차례. ('글', 글) 또는 ('표', 번호)
    def paragraphs(s, box, out):
        """box 안의 문단을 차례로 읽는다. out이 있으면(칸 안) 글을 거기 모은다."""
        for p in box:
            if _tag(p) == 'p': s.paragraph(p, out)
    def paragraph(s, p, out):
        text, late = [], []
        for run in p:
            if _tag(run) != 'run': continue
            for x in run:
                k = _tag(x)
                if k == 't':
                    text.append(x.text or '')
                    for y in x: text += [_BREAK.get(_tag(y), y.text or ''), y.tail or '']
                elif k == 'tbl': late.append(('표', x))
                elif k != 'secPr' or x.find('.//') is not None: late.append(('', x))
        t = ''.join(text).strip()
        if t: (out.append(t) if out is not None else s.flow.append(('글', t)))
        for k, x in late: s.table(x) if k else s.other(x)
    def other(s, x):
        """글상자, 머리말, 각주, 숨은 설명, 묶음 개체 속의 글과 표. 어디에 있든 빠뜨리지 않는다."""
        if _tag(x) == 'pic': s.pictures += 1
        for y in x:
            k = _tag(y)
            if k == 'subList': s.paragraphs(y, None)
            elif k == 'tbl': s.table(y)
            elif k == 'p': s.paragraph(y, None)
            elif k == 'script' and (y.text or '').strip(): s.flow.append(('글', y.text.strip()))
            else: s.other(y)
    def table(s, tbl):
        n = len(s.sheets) + 1; sh = Sheet('표 %d' % n, part=n); s.sheets.append(sh); s.flow.append(('표', n))
        for y in tbl:
            if _tag(y) == 'caption':
                for z in y: _tag(z) == 'subList' and s.paragraphs(z, None)
        r0 = 0
        for tr in (x for x in tbl if _tag(x) == 'tr'):
            r0 += 1; c0 = 0
            for tc in (x for x in tr if _tag(x) == 'tc'):
                at = next((x for x in tc if _tag(x) == 'cellAddr'), None); span = next((x for x in tc if _tag(x) == 'cellSpan'), None)
                r, c = (int(at.get('rowAddr') or 0) + 1, int(at.get('colAddr') or 0)) if at is not None else (r0, c0)
                h, w = (max(1, int(span.get(k) or 1)) for k in ('rowSpan', 'colSpan')) if span is not None else (1, 1); c0 = c + w
                cell = []
                for sub in tc:
                    if _tag(sub) == 'subList': s.paragraphs(sub, cell)
                v = '\n'.join(cell).strip()
                if v: sh.rows.setdefault(r, {})[c] = v
                if h > 1 or w > 1: sh.merges.append((r, c, r + h - 1, c + w - 1))

def read_hwpx(path, b, z=None):
    try:
        z = z or zipfile.ZipFile(io.BytesIO(b)); names = z.namelist()
        if sum(i.file_size for i in z.infolist() if i.filename.endswith('.xml')) > MAX_XML // 4: raise Unreadable('파일이 너무 큼')
        if 'META-INF/manifest.xml' in names and b'encryption-data' in z.read('META-INF/manifest.xml'): raise Unreadable('암호가 걸린 문서')
        parts = sorted((n for n in names if re.fullmatch(r'Contents/(?:section|masterpage)\d+\.xml', n, re.I)), key=lambda n: ('master' in n, int(re.search(r'\d+', n)[0])))
        if not parts: raise Unreadable('한글문서 구조가 특이함')
        doc = _Reader()
        for n in parts:
            x = z.read(n)
            if b'<!DOCTYPE' in x[:4096] or b'<!ENTITY' in x[:4096]: raise Unreadable('한글문서 구조가 특이함')
            root = ET.fromstring(x)
            for p in root: doc.paragraph(p, None) if _tag(p) == 'p' else doc.other(p)
    except Unreadable: raise
    except Exception: raise Unreadable('한글문서가 아니거나 깨진 파일')
    return _book(path, 'hwpx', doc, b)

def _book(path, kind, doc, b):
    side = [t for k, v in doc.flow if k != '표' for t in ([v] if k == '글' else v)]
    book = Book(str(path), kind, doc.sheets + ([Sheet(NOTE, side=side, note=True)] if side else []), digest(b)); book.flow, book.pictures = doc.flow, doc.pictures
    return book

class _Doc:
    """표와 글을 나온 차례로 모은다."""
    def __init__(s): s.sheets, s.flow, s.pictures = [], [], 0
    def say(s, t, out):
        t = t.strip()
        if t: (out.append(t) if out is not None else s.flow.append(('글', t)))
    def open(s): sh = Sheet('표 %d' % (len(s.sheets) + 1), part=len(s.sheets) + 1); s.sheets.append(sh); s.flow.append(('표', sh.part)); return sh

# ---------- 한글문서 hwp 5.0 ----------
def read_hwp(path, b):
    """syhwp(MIT)로 기록을 풀고 짜임을 읽는다. 표 안의 표는 따로 떼어 표 하나로 본다."""
    from .legacy import Ole
    from .vendor.syhwp import _hwp5 as H
    from .vendor.syhwp.exceptions import EncryptedDocumentError
    try:
        ole = Ole(b)
        if 'fileheader' not in ole.top: raise Unreadable('한글문서가 아니거나 깨진 파일')
        head = ole.stream(ole.top['fileheader'])
        if not head.startswith(H._SIGNATURE): raise Unreadable('한글문서가 아니거나 깨진 파일')
        flags = int.from_bytes(head[36:40], 'little')
        if flags & H._FLAG_PASSWORD: raise Unreadable('암호가 걸린 문서')
        spread = bool(flags & H._FLAG_DISTRIBUTION); folder = ole.top.get('viewtext' if spread else 'bodytext')
        if folder is None: raise Unreadable('한글문서 구조가 특이함')
        doc = _Doc(); inside = ole.children(folder); total = 0
        for name in sorted((n for n in inside if n.startswith('section')), key=H._section_no):
            raw = ole.stream(inside[name]); raw = H._open_distributed(raw) if spread else raw; data = H._inflate(raw) if flags & H._FLAG_COMPRESSED else raw; total += len(data)
            if total > MAX_XML // 4: raise Unreadable('파일이 너무 큼')
            for node in H._build_tree(list(H.iter_records(data))).children:
                if node.tag == H.HWPTAG_PARA_HEADER: _hwp_para(H, node, doc, None, 0)
    except Unreadable: raise
    except Exception: raise Unreadable('한글문서가 아니거나 깨진 파일')
    return _book(path, 'hwp', doc, b)

def _hwp_para(H, para, doc, out, depth):
    if depth > 40: raise Unreadable('한글문서 구조가 특이함')
    doc.say(''.join(H.decode_para_text(c.payload) for c in para.children if c.tag == H.HWPTAG_PARA_TEXT), out)
    for c in para.children:
        if c.tag == H.HWPTAG_CTRL_HEADER: _hwp_control(H, c, doc, depth + 1)

def _hwp_control(H, ctrl, doc, depth):
    kids = ctrl.children; kind = ctrl.payload[:4]; at = next((i for i, c in enumerate(kids) if c.tag == H.HWPTAG_TABLE), None)
    if kind == H._CTRL_ID_TABLE and at is not None:
        for c in kids[:at]:
            if c.tag == H.HWPTAG_PARA_HEADER: _hwp_para(H, c, doc, None, depth)      # 표 제목
        sh = doc.open(); cell = None; box = []
        def close():
            if cell and box: sh.rows.setdefault(cell[0], {})[cell[1]] = '\n'.join(box)
        for c in kids[at + 1:]:
            if c.tag == H.HWPTAG_LIST_HEADER and len(c.payload) >= 16:
                close(); _, col, row, w, h = H.cell_address(c.payload); cell, box = (row + 1, col), []
                if w > 1 or h > 1: sh.merges.append((row + 1, col, row + max(1, h), col + max(1, w) - 1))
            elif c.tag == H.HWPTAG_PARA_HEADER: _hwp_para(H, c, doc, box, depth)
        close(); return
    if kind == H._CTRL_ID_EQUATION: doc.say(H._equation_script(ctrl), None)
    if kind == H._CTRL_ID_GSO: doc.pictures += 1
    _hwp_rest(H, ctrl, doc, depth)

def _hwp_rest(H, node, doc, depth):
    """글상자, 각주, 머리말, 숨은 설명 속의 글과 표"""
    if depth > 40: raise Unreadable('한글문서 구조가 특이함')
    for c in node.children:
        if c.tag == H.HWPTAG_PARA_HEADER: _hwp_para(H, c, doc, None, depth + 1)
        elif c.tag == H.HWPTAG_CTRL_HEADER: _hwp_control(H, c, doc, depth + 1)
        else: _hwp_rest(H, c, doc, depth + 1)

# ---------- 워드 docx·doc ----------
def is_docx(z): return any(n.lower() == 'word/document.xml' for n in z.namelist())

def read_docx(path, b, z=None, kind='docx'):
    try:
        z = z or zipfile.ZipFile(io.BytesIO(b)); names = z.namelist()
        if sum(i.file_size for i in z.infolist() if i.filename.endswith('.xml')) > MAX_XML // 4: raise Unreadable('파일이 너무 큼')
        parts = [n for n in names if n.lower() == 'word/document.xml'] + sorted(n for n in names if re.fullmatch(r'word/(?:header\d*|footer\d*|footnotes|endnotes|comments)\.xml', n, re.I))
        doc = _Doc()
        for n in parts:
            x = z.read(n)
            if b'<!DOCTYPE' in x[:4096] or b'<!ENTITY' in x[:4096]: raise Unreadable('워드 문서 구조가 특이함')
            _docx_box(ET.fromstring(x), doc, None, 0)
        doc.pictures = sum(n.lower().startswith('word/media/') for n in names)
    except Unreadable: raise
    except Exception: raise Unreadable('워드 문서가 아니거나 깨진 파일')
    return _book(path, kind, doc, b)

def _docx_box(box, doc, out, depth):
    if depth > 60: raise Unreadable('워드 문서 구조가 특이함')
    for x in box:
        k = _tag(x)
        if k == 'p': _docx_para(x, doc, out, depth + 1)
        elif k == 'tbl': _docx_table(x, doc, depth + 1)
        elif k not in ('sectPr', 'tblPr', 'tcPr', 'Fallback'): _docx_box(x, doc, out, depth + 1)       # 양식 컨트롤(sdt), 각주 묶음 같은 겉껍질

def _docx_para(p, doc, out, depth):
    text, late = [], []
    def walk(e):
        for x in e:
            k = _tag(x)
            if k in ('t', 'delText', 'instrText'): text.append(x.text or '' if k != 'instrText' else '')
            elif k in ('br', 'cr'): text.append('\n')
            elif k == 'tab': text.append('\t')
            elif k == 'noBreakHyphen': text.append('-')
            elif k == 'txbxContent': late.append(x)
            elif k not in ('pPr', 'rPr', 'Fallback'): walk(x)      # 글상자는 새 꼴(Choice)과 옛 꼴(Fallback)로 두 번 들어 있어 하나만 읽는다
    walk(p); doc.say(''.join(text), out)
    for x in late: _docx_box(x, doc, None, depth + 1)

def _docx_table(tbl, doc, depth):
    sh = doc.open(); open_ = {}; r = 0
    def rows(e):
        for x in e:
            if _tag(x) == 'tr': yield x
            elif _tag(x) in ('sdt', 'sdtContent', 'ins', 'customXml'): yield from rows(x)
    def cells(e):
        for x in e:
            if _tag(x) == 'tc': yield x
            elif _tag(x) in ('sdt', 'sdtContent', 'ins', 'customXml'): yield from cells(x)
    def val(pr, name, default=None):
        e = next((x for x in pr if _tag(x) == name), None) if pr is not None else None
        return default if e is None else next((v for k, v in e.attrib.items() if k.rsplit('}', 1)[-1] == 'val'), '')
    for tr in rows(tbl):
        r += 1; c = int(val(next((x for x in tr if _tag(x) == 'trPr'), None), 'gridBefore', 0) or 0)
        for tc in cells(tr):
            pr = next((x for x in tc if _tag(x) == 'tcPr'), None); w = max(1, int(val(pr, 'gridSpan', 1) or 1)); v = val(pr, 'vMerge')
            box = []; _docx_box([x for x in tc if _tag(x) != 'tcPr'], doc, box, depth + 1); t = '\n'.join(box)
            if v is not None and v != 'restart' and c in open_:     # 위 칸에서 이어진 칸
                open_[c][2] = r
                if t: sh.rows.setdefault(r, {})[c] = t
            else:
                m = [r, c, r, c + w - 1]; open_.pop(c, None)
                if v == 'restart': open_[c] = m
                if v == 'restart' or w > 1: sh.merges.append(m)
                if t: sh.rows.setdefault(r, {})[c] = t
            c += w
    sh.merges = [tuple(m) for m in sh.merges if m[2] > m[0] or m[3] > m[1]]

def read_doc(path, b):
    """옛 워드(97~2003)는 msdoc2docx(MIT)로 docx로 옮겨 읽는다."""
    import os, sys, tempfile
    whl = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vendor', 'msdoc2docx-0.36.7-py3-none-any.whl')
    if whl not in sys.path: sys.path.append(whl)
    try:
        from doc2docx import convert
        with tempfile.TemporaryDirectory(prefix='stg-doc-') as d:
            a, c = os.path.join(d, 'a.doc'), os.path.join(d, 'a.docx')
            with open(a, 'wb') as f: f.write(b)
            convert(a, c)
            with open(c, 'rb') as f: x = f.read()
    except Exception as e: raise Unreadable('암호가 걸린 문서' if 'ncrypt' in type(e).__name__ + str(e) else '옛 워드 문서를 읽지 못함')
    book = read_docx(path, x, kind='doc'); book.version = digest(b)
    return book

# ---------- 마크다운 ----------
_RULE = re.compile(r'\s*\|?\s*:?-{1,}:?\s*(?:\|\s*:?-{1,}:?\s*)*\|?\s*$')
def _pipes(line):
    """'| 가 | 나 |' 한 줄을 칸으로. 칸 안의 \\|와 코드 속 |는 나누지 않는다."""
    s = line.strip(); s = s[1:] if s.startswith('|') else s; s = s[:-1] if s.endswith('|') and not s.endswith('\\|') else s; out, cur, code = [], '', False
    for i, ch in enumerate(s):
        if ch == '`': code = not code
        if ch == '|' and not code and s[i - 1:i] != '\\': out.append(cur); cur = ''
        else: cur += ch
    return [re.sub(r'\*\*|__|`', '', x.replace('\\|', '|')).replace('<br>', '\n').replace('<br/>', '\n').strip() for x in out + [cur]]

def read_md(path, b):
    from .reader import decode
    lines = decode(b)[0].lstrip('\ufeff').replace('\r\n', '\n').split('\n'); doc = _Doc(); i = 0; text = []
    def flush():
        doc.say('\n'.join(text), None); text.clear()
    while i < len(lines):
        x = lines[i]
        if '|' in x and i + 1 < len(lines) and '|' in lines[i + 1] and '-' in lines[i + 1] and _RULE.match(lines[i + 1]) and len(_pipes(x)) == len(_pipes(lines[i + 1])):
            flush(); sh = doc.open(); j = i; r = 0
            while j < len(lines) and lines[j].strip() and '|' in lines[j]:
                if j != i + 1:
                    r += 1; row = {c: v for c, v in enumerate(_pipes(lines[j])) if v}
                    if row: sh.rows[r] = row
                j += 1
            i = j; continue
        if re.match(r'\s*<table[\s>]', x, re.I):                     # 마크다운 안의 HTML 표
            j = i
            while j < len(lines) and '</table' not in lines[j].lower(): j += 1
            from .legacy import _html
            try: got = _html('\n'.join(lines[i:j + 1]).encode('utf-8'), None)[0]
            except Exception: got = []
            if got:
                flush()
                for q in got:
                    if q.rows: sh = doc.open(); sh.rows, sh.merges = q.rows, q.merges
                i = j + 1; continue
        if x.strip(): text.append(x)
        else: flush()
        i += 1
    flush(); return _book(path, 'md', doc, b)

# ---------- 본문 속 사람 이름 ----------
def _patterns():
    global _BEFORE
    from . import titles
    if '_BEFORE' not in globals():
        jobs = '|'.join(sorted(map(re.escape, titles.ALL), key=len, reverse=True))
        _BEFORE = re.compile(r'(?<![가-힣])((?:[가-힣]{0,8}(?:%s)|[가-힣]{1,6}(?:인|자|생|원|주)|성\s*명|이\s*름|성함|대표|고객|회원|학생|환자|보호자)\s{1,12})([가-힣]{3,4}|[가-힣](?:\s{1,3}[가-힣]){1,3})(?=\s*(?:$|[\n\t(),.·/|]|\[|\s))' % jobs)
    return _BEFORE

def _person(label, v):
    """'주무관 배시우', '신청인 윤가람'처럼 직함이나 사람을 가리키는 말 뒤의 이름인지"""
    from . import grid as G, known as K, tables as T, titles, words as W
    n = re.sub(r'\s', '', v); lab = W.N(label)
    if ' ' in v.strip() and not 2 <= len(n) <= 4 or T._known(n) and W.name_grade(n) != 2 or n in titles.ALL or T._TITLE_END.search(n): return False
    if not any(lab.endswith(t) for t in titles.ALL) and not G._kind(label) and not G._who(label): return False
    return W.name_grade(n) == 2 and n not in T.VOC and not K._word(n)   # '지원을', '인증은'처럼 낱말에 조사가 붙은 것은 이름이 아니다

def told(text):
    """본문 한 문단에서 사람임이 드러난 이름들"""
    from . import grid as G, known as K, tables as T
    out = [re.sub(r'\s', '', m[2]) for m in _patterns().finditer(text) if _person(m[1].strip(), m[2])]
    for m in G._INLINE.finditer(text):
        k = G._kind(m[1].strip()) or G._kind(m[1].split()[-1])
        if k and k.rstrip('?') in ('성명', '보호자', '교직원'): out += [n for n in K._names(re.sub(r'(?<=[가-힣]) (?=[가-힣](?:\s|$))', '', m[3])) if T._person_like(n) and G._fits('성명', n) and (not k.endswith('?') or G._named(n))]
    for m in re.finditer(r'[가-힣]{2,}', text):
        n = K._stranger(m[0], text[m.end():m.end() + 16])
        if n: out.append(m[0][:n])
    return [n for n in out if len(n) >= 2]

class Mask:
    """문서 하나를 가리는 데 쓰는 것: 표에서 찾은 이름과 본문에서 찾은 이름을 문서 전체에 쓴다."""
    def __init__(s, book):
        from . import grid as G, known as K, tables as T
        s.book = book; s.tables = [x for x in book.sheets if not x.note]; s.known = K.Known(s.tables, '[이름]'); s.hidden = {}; s.shut = set(); s.kinds = set()
        for i, sh in enumerate(s.tables, 1):
            if not sh.rows: s.hidden[i] = {}; continue
            t = T.find_table(sh)
            if not t.problem: s.hidden[i] = {(r, x.c): x.kind for x in t.columns if x.kind for r in t.data if x.c in sh.rows[r]}; continue
            if sum(map(len, sh.rows.values())) > 20000: s.shut.add(i); continue
            g = G.scan(sh); s.hidden[i] = g.hide
            if g.hide and t.problem == '열 이름을 찾지 못함' and not G.readable(sh, t) and len(sh.rows) > 2 and sh.width() > 1 and any(k in G._FOLK + ('학번',) for k in g.hide.values()) and not any(G._kind(sh.rows[r][c]) for r, c in g.labels): s.shut.add(i)   # 열 이름이 빠진 명단은 어느 열이 개인정보인지 몰라 넘기지 않는다
            for v in G.names(sh, g):
                for n in K._names(v): s.add(n)
        words = [t for k, v in book.flow if k != '표' for t in ([v] if k == '글' else v)] + [v for i, sh in enumerate(s.tables, 1) for r, l in sh.rows.items() for c, v in l.items() if (r, c) not in s.hidden.get(i, {})]
        for v in words:
            for n in told(v): s.add(n); s.kinds.add('글 속의 사람 이름')
            for m in G._INLINE.finditer(v):
                k = G._kind(m[1].strip()) or G._kind(m[1].split()[-1])
                if k and not k.endswith('?') and k not in ('성명', '보호자', '전화번호', '이메일') and G._fits(k, m[3]): s.kinds.add(k)
    def add(s, n):
        from . import known as K
        s.known.names.add(K._key(n)); s.known.given.update(map(K._key, K._given(n))); s.known.given -= s.known.names
    def text(s, v):
        from . import grid as G, tables as T
        v = G.inline(v); v = _patterns().sub(lambda m: m[1] + '[이름]' if _person(m[1].strip(), m[2]) else m[0], v)
        return s.known.hide(T.scrub(v), ())
    def cell(s, i, r, c):
        k = s.hidden[i].get((r, c)); v = s.tables[i - 1].rows[r][c]
        if k: return '[' + k + ']'
        from . import grid as G
        return s.text(G.address(v))
    def table(s, i):
        """표 하나를 줄마다의 글로"""
        sh = s.tables[i - 1]
        if not sh.rows: return ['[표 %d: 빈 표]' % i]
        if i in s.shut: return ['[표 %d: 열 이름이 없는 명단으로 보여 내용을 넘기지 않았습니다. %d줄]' % (i, len(sh.rows))]
        w = sh.width()
        if len(sh.rows) == 1 and w == 1: return [s.cell(i, *next((r, c) for r, l in sh.rows.items() for c in l))]     # 제목 상자처럼 한 칸짜리 표
        return ['[표 %d]' % i] + ['%d | ' % r + ' | '.join(s.cell(i, r, c).replace('\n', ' / ') if c in sh.rows[r] else '' for c in range(w)) for r in sorted(sh.rows)]
    def loose(s, rows):
        """선이 없어 칸을 나누지 못한 표(PDF): 가릴 것이 보이면 어느 칸이 누구의 것인지 몰라 통째로 넘기지 않는다."""
        from . import grid as G, tables as T
        words = [w for t in rows for w in re.split(r'\s{3,}', t)]
        if any(G._kind(w) or G._name(w) or T._personal(w) for w in words): return ['[선이 없는 표 %d줄: 칸을 나누지 못해 넘기지 않았습니다]' % len(rows)]
        return [s.text(t) for t in rows]
    def lines(s):
        out = []
        for k, v in s.book.flow: out += s.table(v) if k == '표' else [s.text(v)] if k == '글' else s.loose(v)
        return out

KINDS = ('hwpx', 'hwp', 'docx', 'doc', 'pdf', 'md')
NUMBERS = ('주민번호', '여권번호', '면허번호', '계좌', '생년월일', '주소')
def judge(book):
    """문서를 직접 열어도 되는지. 한글문서와 워드는 가릴 것이 하나라도 있으면 막는다.
    PDF는 논문이나 설명서가 많아 본문의 직함 붙은 이름과 메일만으로는 막지 않고, 마크다운은 표만 본다."""
    from . import tables as T
    if book.kind == 'md':
        only = Book(book.path, 'md', [x for x in book.sheets if not x.note], book.version)
        return T.judge_book(only) if only.sheets else ('통과', [])
    v, why = T.judge_book(book)
    if book.kind == 'pdf' and set(why) <= {'이메일'}: v, why = '통과', []
    if book.kind == 'pdf' and v == '모름': v, why = '통과', []
    if v == '막음' or not book.flow: return v, why
    m = Mask(book); more = sorted(k for k in m.kinds if book.kind != 'pdf' or k in NUMBERS) + (['성명'] if m.shut else [])
    if book.kind == 'pdf' and any(k == '선 없는 표' and m.loose(x)[0].startswith('[선이 없는') for k, x in book.flow): more.append('선 없는 명단')
    return ('막음', more) if more else (v, why)
