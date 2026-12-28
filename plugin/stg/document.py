"""한글문서(hwpx)를 읽고, 표와 본문을 순서대로 가려서 보여 준다.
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

class _Reader:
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
    side = [v for k, v in doc.flow if k == '글']
    book = Book(str(path), 'hwpx', doc.sheets + ([Sheet(NOTE, side=side, note=True)] if side else []), digest(b)); book.flow, book.pictures = doc.flow, doc.pictures
    return book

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
    from . import grid as G, tables as T, titles, words as W
    n = re.sub(r'\s', '', v); lab = W.N(label)
    if ' ' in v.strip() and not 2 <= len(n) <= 4 or T._known(n) and W.name_grade(n) != 2 or n in titles.ALL or T._TITLE_END.search(n): return False
    if not any(lab.endswith(t) for t in titles.ALL) and not G._kind(label) and not G._who(label): return False
    return W.name_grade(n) == 2 and n not in T.VOC or T._surnamed(n)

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
            if t.problem == '열 이름을 찾지 못함' and not G.readable(sh, t) and len(sh.rows) > 2 and sh.width() > 1 and any(k in G._FOLK + ('학번',) for k in g.hide.values()) and not any(G._kind(sh.rows[r][c]) for r, c in g.labels): s.shut.add(i)   # 열 이름이 빠진 명단은 어느 열이 개인정보인지 몰라 넘기지 않는다
            for v in G.names(sh, g):
                for n in K._names(v): s.add(n)
        words = [v for k, v in book.flow if k == '글'] + [v for i, sh in enumerate(s.tables, 1) for r, l in sh.rows.items() for c, v in l.items() if (r, c) not in s.hidden.get(i, {})]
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
    def lines(s):
        out = []
        for k, v in s.book.flow: out += s.table(v) if k == '표' else [s.text(v)]
        return out

def judge(book):
    """문서를 직접 열어도 되는지: 가릴 것이 있으면 막는다."""
    from . import tables as T
    v, why = T.judge_book(book)
    if v == '막음' or not book.flow: return v, why
    m = Mask(book); why = sorted(m.kinds) + (['성명'] if m.shut else [])
    return ('막음', why) if why else (v, [] if v == '통과' else T.judge_book(book)[1])
