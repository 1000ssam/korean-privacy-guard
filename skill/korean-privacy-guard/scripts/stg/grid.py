"""열 이름이 위에 있는 명단이 아닌 표(신청서 같은 서식, 사람이 옆으로 놓인 표)에서 가릴 칸을 찾는다.
개인정보 항목 이름마다 오른쪽과 아래를 모두 보고, 다른 항목 이름이 아니라 값이 놓인 쪽을 가린다. 어느 쪽인지 모르면 양쪽 다 가린다."""
import re
from collections import Counter
from . import words as W
from .people import COMMON, DAILY
from .reader import Sheet

SURE = ('성명', '학번', '출석번호', '주민번호', '여권번호', '면허번호', '생년월일', '계좌', '보호자', '계정', '전화번호', '이메일', '주소', '개인별 번호')
_FOLK = ('성명', '이름', '보호자', '담당자 이름', '이름으로 보이는 값', '이름이 든 칸')
_BIRTH = re.compile(r'(?:19|20)?\d{2}\s?[-./년]\s?\d{1,2}\s?[-./월]\s?\d{1,2}|(?:19|20)\d{6}|\d{6}')

class Grid:
    """hide: {(줄, 열): 종류}, labels: 항목 이름으로 본 칸, people: 가린 칸에서 찾은 이름, sure: 개인정보 항목에 값이 있는 짝의 종류"""
    def __init__(s): s.hide, s.labels, s.sure, s.turned = {}, set(), [], False

def turn(sh):
    """줄과 열을 바꾼 시트. 열에 쓰는 규칙을 줄에도 그대로 쓰기 위한 것이다."""
    rows = {}
    for r, line in sh.rows.items():
        for c, v in line.items(): rows.setdefault(c + 1, {})[r - 1] = v
    out = Sheet(sh.name, rows, merges=[(b + 1, a - 1, d + 1, c - 1) for a, b, c, d in sh.merges]); out.opened = sh.opened
    return out

def _kind(v):
    """칸의 글이 개인정보 항목의 이름이면 그 종류. '?'가 붙은 종류는 옆 칸의 값도 보고 정한다."""
    from . import tables as T
    v = re.sub(r'^\s*(?:[①-⑳○●◦▪■□※*·\-]|\d{1,2}[.)])\s*|\s*[:：*]\s*$', '', v)
    if not v or len(v) > 30 or W.N(v) == '인적사항' or T._sentence(v) or T._personal(v): return None   # '인적사항'은 항목이 아니라 묶음 제목이다
    k = T.header_kind(v)
    return None if k in ('저자', '번호?') or k == '성명' and T._strong(v) else k

def _value(v):
    """항목 이름일 수 없는 칸: 숫자, 날짜, 번호, 문장, 사람 이름"""
    from . import tables as T
    return bool(T._NUMB.fullmatch(v) or re.fullmatch(r'(?=.*\d)[\x21-\x7e]+', v) or T._DAY.fullmatch(v) or T._sentence(v) or T._personal(v) or len(v) > 40)

def _wordy(v):
    """개인정보 항목이 아니어도 항목 이름으로 보이는 칸"""
    from . import tables as T
    return not _value(v) and len(v) <= 30 and (not W.name_grade(v) or v in T.BASE) and (T._known(v) or bool(T._TITLE_END.search(v)))

def _fits(k, v):
    """그 종류의 값다운지"""
    from . import tables as T
    k = k.rstrip('?')
    if k in ('성명', '보호자', '교직원'): return bool(T._names_in(v)) or k != '교직원' and T._person_like(v)
    if k == '생년월일': return bool(_BIRTH.match(v.strip()))
    if k == '주소': return bool(W.HOME.search(v) or T._ROAD.search(v) or re.search(r'[시군구읍면동리로길]\s', v))
    if k == '계좌': return bool(W.ACCNO.search(v))
    if k == '전화번호': return bool(re.search(r'\d{3,4}[-. )]?\d{4}', v))
    if k == '이메일': return '@' in v
    return bool(re.search(r'\d', v))

class _Map:
    """병합된 칸까지 펼친 자리 지도"""
    def __init__(s, sh):
        s.rows = sh.rows; s.span = {}; s.at = {}
        for a, b, c, d in sh.merges:
            if b in sh.rows.get(a, {}): s.span[a, b] = (c, d)
        for r, line in sh.rows.items():
            for c in line:
                x, y = s.span.get((r, c), (r, c))
                if (x - r + 1) * (y - c + 1) > 20000: x, y = r, c
                for i in range(r, x + 1):
                    for j in range(c, y + 1): s.at.setdefault((i, j), (r, c))
        s.high = max(sh.rows, default=0); s.wide = max((c for _, c in s.at), default=-1)
    def text(s, p): return s.rows[p[0]][p[1]]
    def right(s, p):
        """같은 줄에서 오른쪽으로 놓인 칸들(여러 줄에 걸친 항목이면 걸친 줄 모두)"""
        x, y = s.span.get(p, p); seen = []
        for i in range(p[0], x + 1):
            for j in range(y + 1, s.wide + 1):
                q = s.at.get((i, j))
                if q and q != p and q not in seen: seen.append(q); yield i, q
    def below(s, p):
        x, y = s.span.get(p, p); seen = []
        for i in range(x + 1, s.high + 1):
            for j in range(p[1], y + 1):
                q = s.at.get((i, j))
                if q and q != p and q not in seen: seen.append(q); yield q

def _who(v):
    """사람을 가리키는 말로 끝나는 항목 이름. 낱말은 정부 표준용어에서 뽑은 PEOPLE, 직접 적은 roles.ALL, 법령에서 옮긴 직함을 쓴다. 옆의 값이 사람 이름일 때만 쓴다."""
    from . import tables as T, titles
    full = W.N(re.sub(r'\([^)]*\)', '', v)); n = re.sub(r'(?:성명|이름|명)$', '', full)
    if not n or len(v) > 16 or re.search(r'\d', v) or T._sentence(v) or T.THING.search(W.N(v)): return ''
    if W.person_word(full) or any(n.endswith(t) for t in titles.ALL if len(t) > 1): return '성명?'
    return '이름?' if n != full and not T._strong(full) else ''
def _named(v):
    """사람을 가리키는 항목 옆에 있을 때 이름으로 볼 값: 이름 꼴, 띄어 쓴 외국 이름 꼴, '별이(윤가람)'"""
    from . import tables as T
    v = v.strip(); inner = re.fullmatch(r'[^()]{1,12}\(([^()]{2,20})\)', v)
    if inner and _name(inner[1]): return True
    if re.fullmatch(r"[A-ZÀ-Þ][\w'’\-]*(?:[ /][A-ZÀ-Þ][\w'’\-]*){1,3}", v) and not all(x.lower() in T.EN for x in re.split(r'[ /]', v)): return True
    return _name(v) or _abroad(v) or T._surnamed(v) and not T._known(v)
def _pair(k, v):
    """항목 이름과 그 옆 칸이 '성명 | 윤가람'처럼 짝을 이루면 그 종류"""
    from . import tables as T
    a = _kind(k); w = _who(k)
    if a and _fits(a, v) and not _kind(v) and (not a.endswith('?') or T._names_in(v) or _named(v)): return a
    return w if w and _named(v) and not _who(v) else None
def _name(v):
    """칸 전체가 사람 이름인지. 낱말 목록에 있는 말은 이름으로 보지 않는다."""
    from . import tables as T
    v = re.sub(r'\s*\([^()]{1,12}\)\s*$', '', v.strip())
    return T._strong(v) and not T._known(v) or bool(W.roman_name(v))
def _abroad(v):
    """'레 민 뚜언', '사토 하루카'처럼 띄어 쓴 외국 이름 꼴. 사람을 가리키는 항목 옆에서만 쓴다."""
    from . import tables as T
    p = v.split(); return 2 <= len(p) <= 4 and all(re.fullmatch(r'[가-힣]{1,6}', x) and (len(x) == 1 or x not in T.VOC and x not in W.NOT) for x in p) and any(len(x) > 1 for x in p)

def scan(sh):
    from . import glue
    g = _scan(sh)
    if not glue.split(sh): return g
    for by in ('', ' '):
        h = _scan(glue.sheet(sh, by))
        for q, k in h.hide.items():
            if q not in g.hide and '\n' in sh.rows[q[0]][q[1]]: g.hide[q] = k; g.labels.discard(q)
        g.sure += [x for x in h.sure if x not in g.sure]
    return g
def _scan(sh):
    """가릴 칸을 모두 찾는다."""
    from . import tables as T
    g = Grid(); m = _Map(sh); kind, plain = {}, set()
    for r, line in sh.rows.items():
        for c, v in line.items():
            k = _kind(v)
            if k: kind[r, c] = k
            elif _wordy(v): plain.add((r, c))
    for r, line in sh.rows.items():                                 # 낱말 목록에 없는 '매수인', '청소년명'은 바로 옆이나 아래가 이름일 때만 항목 이름이다
        for c, v in line.items():
            if (r, c) in kind and not kind[r, c].endswith('?') or not _who(v): continue
            near = [next((q for _, q in m.right((r, c))), None), next(m.below((r, c)), None)]
            clear = _who(v) == '성명?' and re.search(r'(?:명|성명|이름)$', W.N(re.sub(r'\([^)]*\)', '', v)))                 # '조합원명', '입소자명'이면 두 글자 이름이나 드문 성도 이름으로 본다
            if any(q and (q not in kind or kind[q].endswith('?')) and (_named(m.text(q)) or clear and re.fullmatch(r'[가-힣]{2,7}', m.text(q)) and m.text(q) not in T.BASE and not _kind(m.text(q)) and not T._TITLE_END.search(m.text(q))) and not _who(m.text(q)) for q in near): kind.setdefault((r, c), _who(v)); plain.discard((r, c))
    label = set(kind) | plain
    col = {}; row = {}
    for r, line in sh.rows.items():
        for c in line: col.setdefault(c, []).append((r, c)); row.setdefault(r, []).append((r, c))
    cn = {c: sum(q in label for q in v) for c, v in col.items()}; rn = {r: sum(q in label for q in v) for r, v in row.items()}
    def cs(p): return (cn[p[1]] - (p in label)) / (len(col[p[1]]) - 1) if len(col[p[1]]) > 1 else 0      # 같은 열의 다른 칸 가운데 항목 이름의 비율
    def rs(p): return (rn[p[0]] - (p in label)) / (len(row[p[0]]) - 1) if len(row[p[0]]) > 1 else 0
    for r, line in row.items():                                     # '참여대상 | 초등학생', '항목 | 1조 조교'처럼 항목 이름이 줄지은 열의 바로 오른쪽 칸은 사람을 가리키는 말이어도 값이다
        lead = False
        for a, q in zip(line, line[1:]):
            lead = kind.get(q, '').endswith('?') and cs(q) < .5 and (lead or a in label and cs(a) >= .5 and len(col[a[1]]) > 2)
            if lead: del kind[q]; label.discard(q)
    def fits(k, v):
        if k in ('성명?', '이름?', '교직원?'): return _named(v) or bool(T._names_in(v)) or k == '성명?' and T._person_like(v) and not T._known(v) and not T._TITLE_END.search(v)
        return _fits(k, v) or k.rstrip('?') in ('성명', '이름', '보호자', '교직원') and _named(v)
    def stop(q, first, k):
        """오른쪽으로 가다가 만난 칸이 다음 항목 이름인지"""
        if q in kind and not kind[q].endswith('?'): return True
        v = m.text(q)
        if first: return q in kind and not (fits(k, v) and _name(v))
        if _value(v) or fits(k, v) and k.rstrip('?') != '성명': return False
        after = next((x for _, x in m.right(q)), None)
        if v in T.BASE and after and after not in kind and not (_named(m.text(after)) or T._names_in(m.text(after))): return True      # '성명 | 윤가람 | 부서 | 총무팀'의 부서. '지원'처럼 이름일 수 있는 말은 뒤에도 이름이 이어진다
        return q in label and (cs(q) >= .5 or len(col[q[1]]) == 1) or cs(q) >= .6 and len(v) <= 20 and not T._strong(v)
    def look(p, k):
        """항목 이름 p의 오른쪽과 아래가 값일 가능성: (오른쪽 칸, 점수), (아래 칸, 점수)"""
        def word(q):
            """값일 수 없는 항목 이름인지. 이름 옆의 '지원'처럼 이름이기도 한 낱말은 값일 수 있다"""
            v = m.text(q); return q in plain and (not fits(k, v) or k.rstrip('?') in _FOLK) and (k.rstrip('?') not in _FOLK or ' ' in v or len(v) > 4 or bool(T._TITLE_END.search(v)) or v not in COMMON and v not in DAILY)
        weak = k.endswith('?'); r1 = next((q for _, q in m.right(p)), None); d1 = next(m.below(p), None)
        rv = r1 is not None and not stop(r1, True, k) and not word(r1); dv = d1 is not None and not word(d1) and not (d1 in kind and not (weak or kind[d1].endswith('?') and fits(k, m.text(d1))))
        if weak: rv = rv and fits(k, m.text(r1)); dv = dv and fits(k, m.text(d1)) and d1 not in kind
        a = 2 * fits(k, m.text(r1)) + (r1 not in label) + 2 * cs(p) if rv else None; b = 2 * fits(k, m.text(d1)) + (d1 not in label) + 2 * rs(p) if dv else None
        return r1, a, d1, b
    seen = {p: look(p, k) for p, k in kind.items()}
    lean = sum((a or 0) > (b or 0) + 1 for _, a, _, b in seen.values()) - sum((b or 0) > (a or 0) + 1 for _, a, _, b in seen.values())   # 표 전체가 어느 쪽인지
    def mark(p, k, near):
        r1, a, d1, b = near
        if a is None and b is None: return
        if a is not None and lean > 0: a += 1
        if b is not None and lean < 0: b += 1
        right = a is not None and (b is None or a >= b - .75); down = b is not None and (a is None or b >= a - .75)
        if right:
            line = None; done = set()
            for i, q in m.right(p):
                if i in done: continue
                first = line != i; line = i
                if stop(q, first, k): done.add(i); continue
                g.hide.setdefault(q, k.rstrip('?')); g.labels.add(p)
            g.sure.append((k, m.text(r1), m.text(p)))
        if down:
            y0 = m.span.get(p, p)[1]
            for q in m.below(p):
                if q in kind and not kind[q].endswith('?') or q[1] < p[1] and m.span.get(q, q)[1] > y0: break
                g.hide.setdefault(q, k.rstrip('?')); g.labels.add(p)
            g.sure.append((k, m.text(d1), m.text(p)))
        for q, s in ((r1, a), (d1, b)):                             # 고르지 않은 쪽도 바로 옆 칸이 이름이면 가린다
            if s is not None and k in ('성명?', '이름?') and _named(m.text(q)): g.hide.setdefault(q, k.rstrip('?'))
    for p, k in kind.items(): mark(p, k, seen[p])
    # 열에 쓰는 규칙을 줄에도 쓴다: 사람이 옆으로 놓인 표
    first = {r: min(line) for r, line in sh.rows.items()}; lead = [m.text((r, c)) for r, c in first.items() if len(sh.rows[r]) > 1]
    sided = bool(lead) and len(set(lead)) == len(lead) and sum((r, c) in label for r, c in first.items() if len(sh.rows[r]) > 1) >= .5 * len(lead)   # 왼쪽 끝이 서로 다른 항목 이름일 때만 옆으로 놓인 표로 본다
    rest = [(r, c) for r, line in sh.rows.items() for c in line if c != first[r]]
    t = T.find_table(turn(sh), False) if rest and sided and sum(q in label for q in rest) < .25 * len(rest) else None
    if t and not t.problem and len(t.data) >= 2 and t.columns:
        for x in t.columns:
            at = [(x.c + 1, d - 1) for d in t.data if d - 1 in sh.rows.get(x.c + 1, {})]
            if x.kind and x.kind != '출석번호' and at:
                for q in at: g.hide.setdefault(q, x.kind)
                g.turned = True; g.sure.append((x.kind, m.text(at[0]), x.raw))
    for line in (row, col):                                         # 항목 이름이 없어도 이름이나 학번이 줄지은 줄과 열
        for cells in line.values():
            vals = [m.text(q) for q in cells if q not in label]; k = T.value_kind(vals) if len(vals) >= 4 else None
            if k in ('이름으로 보이는 값', '학번'):
                for q in cells:
                    if q not in label: g.hide.setdefault(q, '이름' if k != '학번' else k)
    for r, line in sh.rows.items():                                 # 칸 전체가 사람 이름
        for c, v in line.items():
            if (r, c) not in label and (r, c) not in g.hide and _name(v) and not _who(v): g.hide[r, c] = '이름'
    if any(k in _FOLK + ('이름',) for k in g.hide.values()):         # 사람이 있는 표에서는 '차트번호', '조합원ID'도 그 사람의 번호로 본다
        for r, line in sh.rows.items():
            for c, v in line.items():
                n = W.N(re.sub(r'\([^)]*\)', '', v)); near = [next((q for _, q in m.right((r, c))), None), next(m.below((r, c)), None)]
                if (r, c) not in kind and (r, c) not in g.hide and len(v) <= 20 and re.search(r'동호|세대|호수|호실', n) and any(q and re.fullmatch(r'\d{3,4}\s?(?:동|-)\s?\d{3,4}\s?호?', m.text(q)) for q in near): kind[r, c] = '주소'; mark((r, c), '주소', look((r, c), '주소')); continue   # 명단의 '세대 동호' 열과 같은 규칙
                if (r, c) in kind or (r, c) in g.hide or len(v) > 20 or not re.search(r'.(?:번호|사번|no|id|코드)$', n) or T._THING_ID.search(n) or re.search(r'문항|좌석|순번|연번|호실|차시|사건', n): continue
                kind[r, c] = '개인별 번호'; mark((r, c), '개인별 번호', look((r, c), '개인별 번호'))
    for q in list(g.hide):
        if q in kind and not kind[q].endswith('?') and not _fits(g.hide[q], m.text(q)): del g.hide[q]
    g.labels |= label - set(g.hide); g.kind = kind
    return g

def names(sh, g):
    """가린 칸에 든 사람 이름의 원문들"""
    return [sh.rows[r][c] for (r, c), k in g.hide.items() if k in _FOLK]

def misread(sh, header, data):
    """열 이름 줄로 본 줄이 사실은 서식의 첫 줄인지: 항목 이름의 바로 옆에 그 값이 있고, 그 값의 위에는 열 이름이 없다."""
    from . import tables as T
    rows = sh.rows; h = header[0]
    if len(header) != 1 or len(data) > 200: return False
    def word(v): return bool(_kind(v)) or _wordy(v)
    top = rows[h]; cells = sorted(top); pairs = 0
    for c, d in zip(cells, cells[1:]):                              # 첫 줄 안에서: '성명 | 윤가람', '연락처 | 010-…'
        k = _pair(top[c], top[d]); v = top[d]
        if not k or T._known(v) and not _value(v): continue
        under = [rows[q][c] for q in data if c in rows[q]]
        if sum((_fits(k, x) or _named(x)) and not word(x) for x in under) >= .5 * max(len(under), 1) and (len(under) > 1 or _named(under[0])): continue   # 아래에 그 값이 줄지어 있으면 진짜 열 이름이다
        pairs += 1
        if not k.endswith('?') and _value(v) or sum(map(word, under)) >= .5 * max(1, len(under)) and len(set(under)) == len(under) and not any(re.search(r'\d', x) for x in under): return True
    for at in (0, 1):                                               # '항목 | 값 | 항목 | 값'이 번갈아 놓인 첫 줄
        odd, even = [top[c] for c in cells[at + 1::2]], [top[c] for c in cells[at::2]]
        if pairs and len(odd) > 1 and len(data) <= 40 and all(word(x) or _who(x) for x in even) and not any(map(word, odd)) and sum(bool(_value(x) or _pair(y, x)) for y, x in zip(even, odd)) >= .5 * len(odd): return True
    body = [v for r in data[:60] for v in rows[r].values()]
    if body and all(map(word, body)) and any(_kind(v) and not _kind(v).endswith('?') for v in body) and any(_kind(v) for v in top.values()): return True   # 항목 이름만 있는 빈 서식
    if pairs and not data and not all(word(top[c]) or _who(top[c]) for c in cells): return True
    if pairs >= 2 and pairs * 2 >= .7 * len(cells) and len(data) <= 12: return True
    def led(c):                                                     # 그 열이 서로 다른 항목 이름으로 이어지는지
        xs = [rows[q][c] for q in data if c in rows[q]]; return len(set(xs)) == len(xs) and sum(word(x) or _who(x) == '성명?' for x in xs) >= .5 * len(xs)
    for r in data[:60]:                                             # 아래 줄에서: 왼쪽 끝이 항목 이름이고 그 값 위에 열 이름이 없다
        line = rows[r]; cs = sorted(line)
        for i, (c, d) in enumerate(zip(cs, cs[1:])):
            up, left = top.get(d, ''), top.get(c, '')
            if not up or word(up) and (_kind(up) or not re.search(r'\d', up)) or left and not word(left) or i and not left: continue
            if not led(c): continue
            if (word(line[c]) or _who(line[c])) and _pair(line[c], line[d]): return True
            if _value(up) and _kind(line[c]) and not _kind(line[c]).endswith('?') and not word(line[d]): return True
    return False

READABLE = ('세로로 적은 서식', '이름이 가로로 놓임')
def readable(sh, t):
    """칸마다 가려서 보여 줄 수 있는 표면 Grid, 짜임을 알 수 없으면 None. 열 이름 줄이 없는 명단은 항목 이름이 없어 여기 들지 않는다."""
    if t.problem not in READABLE + ('열 이름을 찾지 못함',) or sum(map(len, sh.rows.values())) > 20000: return None      # 서식은 작다. 아주 큰 표는 전처럼 멈춘다
    g = scan(sh)
    if t.problem in READABLE: return g if g.hide or g.labels else None
    if g.turned: return g
    first = [(r, next((c for c in sorted(line)[:2] if (r, c) in g.labels), min(line))) for r, line in sh.rows.items() if len(line) > 1]; words = [sh.rows[r][c] for r, c in first if (r, c) in g.labels]   # 왼쪽 끝 칸(묶음 제목이 있으면 그다음 칸)이 대개 서로 다른 항목 이름이어야 서식이다
    from . import tables as T
    if not g.sure and (any(k == '이름' for k in g.hide.values()) or any(T._personal(v) for line in sh.rows.values() for v in line.values())): return None   # 이름은 있는데 항목 이름과 짝이 없으면 열 이름이 빠진 명단일 수 있다
    if len(first) <= 3 and any(k in ('성명', '성명?', '보호자') and _named(v) for k, v, _ in g.sure): return g
    return g if first and len(set(words)) == len(words) >= .6 * len(first) else None

def blank(sh, t):
    """항목 이름만 있고 값을 적지 않은 빈 서식인지"""
    g = readable(sh, t); return bool(g) and not g.hide and bool(g.labels)

def grid_kinds(sh, t):
    """원본 열기를 막을 근거: 서식이나 옆으로 놓인 표에서 개인정보 항목과 그 값이 짝지어진 것"""
    from . import tables as T
    g = readable(sh, t); out = []
    def sure(k, v, lab):
        if k == '성명': return T._person_like(v)
        if k == '보호자': return bool(T._names_in(v))
        if k == '성명?' and _who(lab): return _named(v) or bool(re.fullmatch(r'[가-힣]{2,7}', v)) and not T._known(v) and not T._TITLE_END.search(v)
        if k == '이름?': return T._strong(v)                         # 모르는 '…명' 항목이라도 view가 이름으로 가리는 값이면 원본도 막는다
        if k in ('성명?', '교직원?'): return _name(v) or _abroad(v)
        if k == '전화번호': return bool(W.MOB.search(v))
        if k == '이메일': return '@' in v and not W.OFFICE.match(v)
        if k == '주소': return bool(W.HOME.search(v))
        return k in T.STRONG and k != '출석번호' and _fits(k, v)
    return sorted({k.rstrip('?') for k, v, lab in g.sure if sure(k, v, lab)}) if g else []

_INLINE = re.compile(r'([가-힣A-Za-z][가-힣A-Za-z ·()]{0,18}?)(\s?[:：]\s?)([^\n:：]{1,60}?)(?=\s{2,}|\n|\t|\s[/|]\s|,\s*[가-힣 ]{2,12}\s?[:：]|\s[가-힣]{2,8}\s?[:：]|$)')
def inline(v):
    """한 칸이나 한 줄에 '성명: 윤가람'처럼 항목 이름과 값이 함께 적힌 곳의 값을 가린다."""
    def f(m):
        k = _kind(m[1].strip()) or _kind(m[1].split()[-1])
        if not k or m[3].startswith('[') or k.endswith('?') and not _fits(k, m[3].strip()): return m[0]
        return m[1] + m[2] + '[' + k.rstrip('?') + ']'
    return _INLINE.sub(f, v) if ':' in v or '：' in v else v

def address(v):
    from . import tables as T
    m = T._ROAD.match(v)
    return '[주소]' if m or len(v) <= 60 and W.HOME.search(v) and re.search(r'[시군구읍면동리]\s', v) and not T._sentence(v) else v

def shown(sh, g, known):
    """가린 뒤의 칸들: {줄: {열: 글}}"""
    from . import tables as T
    out = {}
    for r, line in sorted(sh.rows.items()):
        for c, v in sorted(line.items()):
            if (r, c) in g.hide: x = '[' + g.hide[r, c] + ']'
            elif (r, c) in g.labels: x = known.hide(v, ())
            else: x = known.hide(T.scrub(inline(address(v))), ())
            out.setdefault(r, {})[c] = x
    return out
