"""표의 개인정보 열에서 이미 찾은 이름·번호가 다른 칸에 적혀 있으면 [본인]·[타인]으로 바꾼다. 줄글에서는 뒤에 붙은 말(호칭, 직함, 조사)을 함께 본다.
맥락은 판단하지 않는다. '지원'처럼 일반 낱말이기도 한 이름은 호칭이나 '이가'처럼 사람임을 알려 주는 말이 붙을 때만 바꾼다."""
import re, unicodedata
from . import titles, words as W
from .grid import names, readable
from .people import COMMON, DAILY
from .tables import VOC, find_table
PERSON = ('성명', '이름으로 보이는 값', '이름이 든 칸', '보호자', '담당자 이름')
NUMBER = {'학번': 5, '개인별 번호': 5, '계좌': 8, '계정': 5, '여권번호': 7, '면허번호': 8}           # 이보다 짧은 번호는 점수나 횟수와 구별되지 않아 찾지 않는다
OWN = ('성명', '이름으로 보이는 값', '이름이 든 칸', '학번', '개인별 번호')
WORDS = VOC | COMMON | DAILY | W.NOT                                # 일반 낱말이기도 한 이름을 골라내는 목록
_JOSA = r'(?:이랑|에게서|에게|한테|께서|께|으로|로부터|부터|까지|보다|처럼|하고|이나|은|는|이|가|을|를|의|와|과|도|랑|만|로|나|야|아)(?:은|는|도|만)?'
_TAIL = re.compile(r'(?:학생|선생님|선생|어린이|님|씨|군|양)?(?:이(?=가|는|를|의|와|도|랑|네|에게|한테))?(?:%s)?' % _JOSA)
_BARE = re.compile(r'(?:%s)?' % _JOSA)                              # 조사만 붙었거나 아무것도 붙지 않음
_IJOSA = re.compile(r'이(?:가|는|를|의|와|도|랑|네|에게서|에게|한테|하고)(?:는|도|만)?')   # '민준이가', '지원이는'처럼 이름 뒤에만 오는 꼴
_HON = r'(?:씨|님|쌤|여사|선생님|선생|어르신|할머니|할아버지|어머니|아버지|어머님|아버님|고객님)'
_WHO = r'(?:에게서|에게|한테서|한테|께서|께)(?:는|도|만)?'                # 사람에게만 붙는 조사. 물건이나 일에는 '에'가 붙는다
_JOB = r'[가-힣]{0,8}?(?:%s)(?=님|들?[은는이가을를의와과도만에께한로라하였입인및랑]|[^가-힣]|$)' % '|'.join(sorted(titles.ALL, key=len, reverse=True))   # '늘봄행정실무사'처럼 앞말이 붙은 직함도 본다. '대표적', '주사기'는 직함이 아니다
_NIM = r'[가-힣]{0,8}?님(?!들)'                                       # '조합원님', '기사님'
_TITLE = re.compile(r'(?:\s?%s|\s%s|\s%s)(?!들|회(?![가-힣]))' % (_HON, _NIM, _JOB)); _NEAR = re.compile(r'(?:\s?(?:%s|군|양|학생|환자|회원|어린이)|\s%s|\s%s)(?!들|회(?![가-힣]))' % (_HON, _NIM, _JOB))   # 이름 열에 있는 이름은 더 넓게 본다
_CALL = re.compile(r'\s?(?:님|씨|쌤|선생님)(?=[은는이가을를의와과도께만랑]|에게|한테|하고|[^가-힣]|$)'); _SSI = re.compile(r'\s씨(?=[은는이가을를의와과도께만랑]|에게|한테|하고|[^가-힣]|$)')
_ABC = re.compile(r'(?<![A-Za-z])[A-Z][a-z]+(?: [A-Z][a-z]+){0,2}(?=\s?(?:님|씨)(?:[은는이가을를의와과도께만랑]|에게|한테|[^가-힣]|$))')
_CALLED = re.compile(r'\s?%s(?=[은는이가을를의와과도께만랑]|에게|한테|하고|[^가-힣]|$)' % _HON)
AUTHOR = re.compile(r'저자|역자|지은이|옮긴이|글쓴이|작가|author|translator'); _HINT = re.compile('|'.join(sorted({'씨', '님', '쌤', '여사', '선생', '어르신', '할머니', '할아버지', '어머니', '아버지', '에게', '한테', '께', *titles.ALL}, key=len, reverse=True)))   # 이 말이 하나도 없으면 자세히 볼 것도 없다
_KIN = set('도우미 돌보미 지킴이 길잡이 사모 도련 예수 하느 부처 할머 할아버 고인 유족 주인 고객 회원 장모 장인 조상'.split())   # '님'이 붙어도 이름이 아닌 말
_SPLIT = re.compile(r'(\s*[,/·;\n]\s*)')

def _key(v): return re.sub(r'\s', '', unicodedata.normalize('NFC', v)).lower()
def _names(v):
    """한 칸에 든 이름들. 앞뒤 번호·직함·괄호는 뗀다."""
    from . import glue
    for x in _SPLIT.split(glue.name(v))[::2]:
        x = re.sub(r'\s*\([^)]*\)\s*$', '', x).strip().lstrip('故').strip(); m = re.fullmatch(r'[\d\s학년반번.)\-_:]*(\D+)', x); x = W._JOBS.sub('', (m[1] if m else x).strip()).strip()
        if len(x) <= 30 and x not in VOC and x not in W.NOT and (re.fullmatch(r'[가-힣]{2,8}|[가-힣]{1,8}(?: [가-힣]{1,8}){1,4}', x) and len(_key(x)) >= 2 or re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*(?: [A-Za-z][A-Za-z.'\-]*){0,3}", x) and len(x) >= 4): yield x
def _given(n):
    """성을 뺀 이름. 외국 이름은 띄어 쓴 조각."""
    if n.isascii(): return []
    if ' ' in n: return [x for x in n.split() if len(x) >= 2]
    if len(n) == 4 and n[:2] in W.SUR2: return [n[2:]]
    if len(n) == 4 and n[0] in W.SUR: return [n[1:]]                 # '왕메이링' → '메이링'
    return [n[1:]] if len(n) == 3 and n[0] in W.SUR else []

def _cell(sh, top, r, c): return sh.rows.get(r, {}).get(c) or (sh.rows[top[r, c]][c] if (r, c) in top else '')
def _merged(sh): return {(r, b): a for a, b, c, _ in sh.merges if c > a and b in sh.rows.get(a, {}) for r in range(a, c + 1)}

def _word(w):
    """낱말이거나 '변경은', '봉사자'처럼 낱말에 조사나 '자'가 붙은 말인지"""
    return w in WORDS or w[:-1] in WORDS and bool(re.fullmatch(r'[은는이가을를의와과도만로자인한]', w[-1]))

def _stranger(w, after):
    """이름 열에 없는 사람의 이름 길이. 호칭·직함이나 사람에게만 붙는 조사가 있을 때만 이름으로 본다. 아니면 0."""
    for n in (4, 3):
        k, rest = w[:n], w[n:]
        if k in _KIN: return 0
        if n == 3 and len(k) == 3 and k[0] in W.SUR and _CALLED.match(rest + after) and not _word(k): return n   # 호칭이 뚜렷하면 드문 이름도 가린다
        if len(k) == n and (n == 3 or k[:2] in W.SUR2) and W.name_grade(k) == 2 and not _word(k) and (_TITLE.match(rest + after) or re.fullmatch(_WHO, rest)): return n
    k, rest = w[:2], w[2:]                                            # 두 글자는 '님', '씨'처럼 뚜렷한 호칭만 본다
    if _CALL.match(rest + after) and not _word(k) and k not in _KIN and (k[0] in W.SUR and k[1] in W.G2 or k[0] in W.G1 and k[1] in W.G2 and re.match(r'\s?씨', rest + after)): return 2
    return len(w) if len(w) <= 6 and _SSI.match(after) and not _word(w) else 0      # '메이링 씨', '응우옌 씨'

def told(sh, t):
    """개인정보 열이 없는 표라도 글 속에 '우정민 상담사', '원서현에게'처럼 사람임이 드러난 이름이 있는지. 책의 저자 열은 보지 않는다."""
    k = Known(()); skip = {x.c for x in t.columns if AUTHOR.search(W.N(x.raw))}; seen = set()
    for r, line in sh.rows.items():
        if r in t.header: continue
        for c, v in line.items():
            if c in skip or v in seen or not _HINT.search(v): continue
            seen.add(v)
            if k.hide(v, ()) != v: return True
    return False

class Known:
    def __init__(s, sheets, one=None):
        """one을 주면 [본인]·[타인] 대신 그 표시로 바꾼다. 서식이나 문서에는 줄마다의 '본인'이 없다."""
        s.names, s.given, s.numbers, phrases = set(), set(), set(), set(); s.one = one; s.whole = None; s.size = None
        for sh in sheets:
            t = find_table(sh)
            if t.problem:
                g = readable(sh, t)
                for v in names(sh, g) if g else ():
                    for n in _names(v):
                        s.names.add(_key(n)); s.given.update(map(_key, _given(n)))
                        if ' ' in n or n.isascii(): phrases.add(n)
                continue
            for x in t.columns:
                for r in t.data if x.kind in PERSON or x.kind in NUMBER else ():
                    v = sh.rows[r].get(x.c, '').strip()
                    if not v: continue
                    if x.kind in PERSON:
                        for n in _names(v):
                            s.names.add(_key(n)); s.given.update(map(_key, _given(n)))
                            if ' ' in n or n.isascii(): phrases.add(n)
                    elif len(v) >= NUMBER[x.kind] and not re.fullmatch(r'\d{1,4}', v): s.numbers.add(v)
        s.given -= s.names
        loose = lambda n: r'\s?'.join(map(re.escape, _key(n))) if not n.isascii() else re.escape(n)      # '쩐 반 남'은 띄어쓰기가 달라도 찾는다. 글 자체는 붙여 읽지 않는다
        s.phrase = re.compile(r'(?<![\w])(?:%s)(?![A-Za-z])(?=%s(?![가-힣])|\s?(?:%s))' % ('|'.join(sorted(map(loose, phrases), key=len, reverse=True)), _TAIL.pattern, _HON), re.I) if phrases and len(phrases) <= 3000 else None
        s.count = 0
    def own(s, sh, t):
        """{줄: 그 줄 사람의 이름과 번호}"""
        top = _merged(sh); cols = [x for x in t.columns if x.kind in OWN]; out = {}
        for r in t.data:
            k = out[r] = set()
            for x in cols:
                v = _cell(sh, top, r, x.c).strip(); k.add(v)
                if x.kind in PERSON:
                    for n in _names(v): k.add(_key(n)); k.update(map(_key, _given(n)))
        return out
    def _run(s, v, tag):
        """붙여 쓴 한글 덩어리마다 앞에서부터 이름을 찾고, 뒤에 붙은 말을 보고 정한다."""
        def f(m):
            w = m[0]; after = v[m.end():m.end() + 16]
            for n in range(min(8, len(w)), 1, -1):
                k, rest = w[:n], w[n:]; near = bool(_NEAR.match(rest + after))
                if k in s.names and (_TAIL.fullmatch(rest) or near or re.fullmatch(_WHO, rest)): return tag(k) + rest           # 이름 열에 있으면 두 글자여도, 낱말과 겹쳐도 가린다
                if k in s.given and (near or _IJOSA.fullmatch(rest) or re.fullmatch(_WHO, rest) or k not in WORDS and _BARE.fullmatch(rest)): return tag(k) + rest
            n = _stranger(w, after); return (s.one or '[타인]') + w[n:] if n else w
        return re.sub(r'[가-힣]{2,}', f, v)
    def hide(s, v, own):
        if not v: return v
        tag = lambda k: s.one or ('[본인]' if k in own else '[타인]')
        if v.strip() in s.numbers: new = tag(v.strip())
        elif re.fullmatch(r'[\d.,:%+\-]+', v): return v
        else:
            new = ''.join(x if i % 2 else tag(_key(x)) if x.strip() and _key(x) in s.names else x for i, x in enumerate(_SPLIT.split(v))) if len(v) <= 60 else v   # 칸이 이름만으로 되어 있으면 두 글자도 바꾼다
            if s.phrase: new = s.phrase.sub(lambda m: tag(_key(m[0])), new)
            new = _ABC.sub(s.one or '[타인]', s._run(new, tag))
            if s.numbers: new = re.sub(r'(?<![\w-])[\w-]{5,}', lambda m: tag(m[0]) if m[0] in s.numbers else m[0], new)
        if s.whole is None or s.size != (len(s.names), len(s.numbers)):     # 세 글자 이상 이름과 번호는 앞뒤에 무엇이 붙어도, 사이가 벌어져도 찾는다
            loose = lambda ks: '|'.join(r'\s*'.join(map(re.escape, k)) for k in sorted(ks, key=len, reverse=True)); ks = [k for k in s.names if len(k) >= 3 and re.fullmatch(r'[가-힣]+', k)]
            s.size = (len(s.names), len(s.numbers)); s.whole = [re.compile(loose(x)) if x and len(x) <= 3000 else False for x in (ks, s.numbers)]
        a, b = s.whole
        if a: new = a.sub(lambda m: tag(_key(m[0])), new)
        if b: new = b.sub(lambda m: tag(re.sub(r'\s', '', m[0])), new)
        s.count += new != v
        return new
