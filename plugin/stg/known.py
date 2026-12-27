"""표의 개인정보 열에서 이미 찾은 이름·번호가 다른 칸에 적혀 있으면 [본인]·[타인]으로 바꾼다. 줄글에서는 뒤에 붙은 말(호칭, 직함, 조사)을 함께 본다.
맥락은 판단하지 않는다. '지원'처럼 일반 낱말이기도 한 이름은 호칭이나 '이가'처럼 사람임을 알려 주는 말이 붙을 때만 바꾼다."""
import re, unicodedata
from . import words as W
from .people import COMMON, DAILY
from .tables import VOC, find_table
PERSON = ('성명', '이름으로 보이는 값', '이름이 든 칸', '보호자', '담당자 이름')
NUMBER = {'학번': 5, '개인별 번호': 5, '계좌': 8, '계정': 5}           # 이보다 짧은 번호는 점수나 횟수와 구별되지 않아 찾지 않는다
OWN = ('성명', '이름으로 보이는 값', '이름이 든 칸', '학번', '개인별 번호')
WORDS = VOC | COMMON | DAILY | W.NOT                                # 일반 낱말이기도 한 이름을 골라내는 목록
_JOSA = r'(?:이랑|에게서|에게|한테|께서|께|으로|로부터|부터|까지|보다|처럼|하고|이나|은|는|이|가|을|를|의|와|과|도|랑|만|로|나|야|아)(?:은|는|도|만)?'
_TAIL = re.compile(r'(?:학생|선생님|선생|어린이|님|씨|군|양)?(?:이(?=가|는|를|의|와|도|랑|네|에게|한테))?(?:%s)?' % _JOSA)
_BARE = re.compile(r'(?:%s)?' % _JOSA)                              # 조사만 붙었거나 아무것도 붙지 않음
_IJOSA = re.compile(r'이(?:가|는|를|의|와|도|랑|네|에게서|에게|한테|하고)(?:는|도|만)?')   # '민준이가', '지원이는'처럼 이름 뒤에만 오는 꼴
_HON = r'(?:씨|님|쌤|여사|선생님|선생|어르신|할머니|할아버지|어머니|아버지|어머님|아버님|고객님)'
_JOB = r'(?:팀장|과장|부장|차장|대리|주임|실장|국장|센터장|원장|소장|관장|반장|교수|변호사|사회복지사|복지사|상담사|간호사|주무관|코치|트레이너|매니저|사서|총무|간사|이사)'   # 아무 말에나 붙는 '직원', '의사', '환자', '학생'은 넣지 않는다
_TITLE = re.compile(r'(?:\s?%s|\s%s)(?!들|회(?![가-힣]))' % (_HON, _JOB)); _NEAR = re.compile(r'(?:\s?(?:%s|군|양|학생|환자|회원|어린이)|\s?%s)(?!들|회(?![가-힣]))' % (_HON, _JOB))   # 명단에 있는 이름은 더 넓게 본다
_SPLIT = re.compile(r'(\s*[,/·;\n]\s*)')

def _key(v): return re.sub(r'\s', '', unicodedata.normalize('NFC', v)).lower()
def _names(v):
    """한 칸에 든 이름들. 앞뒤 번호·직함·괄호는 뗀다."""
    for x in _SPLIT.split(v)[::2]:
        x = re.sub(r'\s*\([^)]*\)\s*$', '', x).strip(); m = re.fullmatch(r'[\d\s학년반번.)\-_:]*(\D+)', x); x = W._JOBS.sub('', (m[1] if m else x).strip()).strip()
        if len(x) <= 30 and x not in VOC and x not in W.NOT and (re.fullmatch(r'[가-힣]{2,8}|[가-힣]{1,8}(?: [가-힣]{1,8}){1,4}', x) and len(_key(x)) >= 2 or re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*(?: [A-Za-z][A-Za-z.'\-]*){0,3}", x) and len(x) >= 4): yield x
def _given(n):
    """성을 뺀 이름. 외국 이름은 띄어 쓴 조각."""
    if n.isascii(): return []
    if ' ' in n: return [x for x in n.split() if len(x) >= 2]
    if len(n) == 4 and n[:2] in W.SUR2: return [n[2:]]
    return [n[1:]] if len(n) == 3 and n[0] in W.SUR else []

def _cell(sh, top, r, c): return sh.rows.get(r, {}).get(c) or (sh.rows[top[r, c]][c] if (r, c) in top else '')
def _merged(sh): return {(r, b): a for a, b, c, _ in sh.merges if c > a and b in sh.rows.get(a, {}) for r in range(a, c + 1)}

def _word(w):
    """낱말이거나 '변경은', '봉사자'처럼 낱말에 조사나 '자'가 붙은 말인지"""
    return w in WORDS or w[:-1] in WORDS and bool(re.fullmatch(r'[은는이가을를의와과도만로자인한]', w[-1]))

class Known:
    def __init__(s, sheets):
        s.names, s.given, s.numbers, phrases = set(), set(), set(), set()
        for sh in sheets:
            t = find_table(sh)
            if t.problem: continue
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
            w = m[0]; after = v[m.end():m.end() + 8]
            for n in range(min(8, len(w)), 1, -1):
                k, rest = w[:n], w[n:]; near = bool(_NEAR.match(rest + after))
                if k in s.names and (n > 2 and _TAIL.fullmatch(rest) or near): return tag(k) + rest           # 두 글자 이름은 호칭이 있을 때만
                if k in s.given and (near or _IJOSA.fullmatch(rest) or k not in WORDS and _BARE.fullmatch(rest)): return tag(k) + rest
            if len(w) >= 3 and _TITLE.match(w[3:] + after) and W.name_grade(w[:3]) == 2 and not _word(w[:3]): return '[타인]' + w[3:]   # 명단에 없는 사람은 호칭·직함이 붙을 때만
            return w
        return re.sub(r'[가-힣]{2,}', f, v)
    def hide(s, v, own):
        if not v: return v
        tag = lambda k: '[본인]' if k in own else '[타인]'
        if v.strip() in s.numbers: new = tag(v.strip())
        elif re.fullmatch(r'[\d.,:%+\-]+', v): return v
        else:
            new = ''.join(x if i % 2 else tag(_key(x)) if x.strip() and _key(x) in s.names else x for i, x in enumerate(_SPLIT.split(v))) if len(v) <= 60 else v   # 칸이 이름만으로 되어 있으면 두 글자도 바꾼다
            if s.phrase: new = s.phrase.sub(lambda m: tag(_key(m[0])), new)
            new = s._run(new, tag)
            if s.numbers: new = re.sub(r'(?<![\w-])[\w-]{5,}', lambda m: tag(m[0]) if m[0] in s.numbers else m[0], new)
        s.count += new != v
        return new
