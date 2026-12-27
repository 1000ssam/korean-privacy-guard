"""표의 개인정보 열에서 이미 찾은 이름·번호가 다른 칸에 그대로 적혀 있으면 [본인]·[타인]으로 바꾼다. 새로 짐작하지 않고 같은 값만 찾는다."""
import re, unicodedata
from . import words as W
from .tables import VOC, find_table
PERSON = ('성명', '이름으로 보이는 값', '이름이 든 칸', '보호자', '담당자 이름')
NUMBER = {'학번': 5, '개인별 번호': 5, '계좌': 8, '계정': 5}           # 이보다 짧은 번호는 점수나 횟수와 구별되지 않아 찾지 않는다
OWN = ('성명', '이름으로 보이는 값', '이름이 든 칸', '학번', '개인별 번호')
_TAIL = re.compile(r'(?:학생|선생님|선생|어린이|님|씨|군|양)?(?:이랑|이가|이는|이의|이와|이를|이도|에게서|에게|한테|께서|께|으로|부터|까지|보다|처럼|이나|이|가|은|는|을|를|의|와|과|도|랑|만|로|나|야|아)?(?:은|는|도|만)?')
_SPLIT = re.compile(r'(\s*[,/·;\n]\s*)')

def _key(v): return re.sub(r'\s', '', unicodedata.normalize('NFC', v)).lower()
def _names(v):
    """한 칸에 든 이름들. 앞뒤 번호·직함·괄호는 뗀다."""
    for x in _SPLIT.split(v)[::2]:
        x = re.sub(r'\s*\([^)]*\)\s*$', '', x).strip(); m = re.fullmatch(r'[\d\s학년반번.)\-_:]*(\D+)', x); x = W._JOBS.sub('', (m[1] if m else x).strip()).strip()
        if len(x) <= 30 and x not in VOC and x not in W.NOT and (re.fullmatch(r'[가-힣]{2,8}(?: [가-힣]{1,8}){0,2}', x) or re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*(?: [A-Za-z][A-Za-z.'\-]*){0,3}", x) and len(x) >= 4): yield x

def _cell(sh, top, r, c): return sh.rows.get(r, {}).get(c) or (sh.rows[top[r, c]][c] if (r, c) in top else '')
def _merged(sh): return {(r, b): a for a, b, c, _ in sh.merges if c > a and b in sh.rows.get(a, {}) for r in range(a, c + 1)}

class Known:
    def __init__(s, sheets):
        s.names, s.numbers, phrases = set(), set(), set()
        for sh in sheets:
            t = find_table(sh)
            if t.problem: continue
            for x in t.columns:
                for r in t.data if x.kind in PERSON or x.kind in NUMBER else ():
                    v = sh.rows[r].get(x.c, '').strip()
                    if not v: continue
                    if x.kind in PERSON:
                        for n in _names(v):
                            s.names.add(_key(n))
                            if ' ' in n or n.isascii(): phrases.add(n)
                    elif len(v) >= NUMBER[x.kind] and not re.fullmatch(r'\d{1,4}', v): s.numbers.add(v)
        s.phrase = re.compile(r'(?<![\w])(?:%s)(?![A-Za-z])' % '|'.join(sorted(map(re.escape, phrases), key=len, reverse=True)), re.I) if phrases and len(phrases) <= 3000 else None
        s.count = 0
    def own(s, sh, t):
        """{줄: 그 줄 사람의 이름과 번호}"""
        top = _merged(sh); cols = [x for x in t.columns if x.kind in OWN]; out = {}
        for r in t.data:
            k = out[r] = set()
            for x in cols:
                v = _cell(sh, top, r, x.c).strip(); k.add(v)
                if x.kind in PERSON: k.update(map(_key, _names(v)))
        return out
    def hide(s, v, own):
        if not v or not (s.names or s.numbers): return v
        tag = lambda k: '[본인]' if k in own else '[타인]'
        if v.strip() in s.numbers: new = tag(v.strip())
        elif re.fullmatch(r'[\d.,:%+\-]+', v): return v
        else:
            def run(m):
                w = m[0]
                for n in range(min(8, len(w)), 2, -1):              # 문장 속에서는 세 글자 이상만 찾는다. 두 글자는 다른 낱말일 수 있다
                    if w[:n] in s.names and _TAIL.fullmatch(w[n:]): return tag(w[:n]) + w[n:]
                return w
            new = ''.join(x if i % 2 else tag(_key(x)) if x.strip() and _key(x) in s.names else x for i, x in enumerate(_SPLIT.split(v))) if len(v) <= 60 else v   # 칸이 이름만으로 되어 있으면 두 글자도 바꾼다
            if s.phrase: new = s.phrase.sub(lambda m: tag(_key(m[0])), new)
            new = re.sub(r'[가-힣]{3,}', run, new)
            if s.numbers: new = re.sub(r'(?<![\w-])[\w-]{5,}', lambda m: tag(m[0]) if m[0] in s.numbers else m[0], new)
        s.count += new != v
        return new
