"""줄이 나뉜 칸을 붙여서 한 번 더 보기 위한 것. 원래 글은 바꾸지 않는다."""
import re
from .reader import Book, Sheet
_NL = re.compile(r'[ \t]*\n\s*')
def split(sh): return not sh.note and any('\n' in v for line in sh.rows.values() for v in line.values())
def sheet(sh, by=''):
    out = Sheet(sh.name, {r: {c: _NL.sub(by, v) for c, v in line.items()} for r, line in sh.rows.items()}, sh.hidden, sh.merges, sh.side, sh.part, sh.note); out.opened = sh.opened
    return out
def book(b, by=''): return Book(b.path, b.kind, [sheet(x, by) if split(x) else x for x in b.sheets], b.version)
def name(v):
    """이름 칸: '윤가/람'은 붙이고 '마이클/존슨'은 띄운다. '윤가람/조은별'은 두 사람이라 그대로 둔다."""
    from . import words as W
    if '\n' not in v or any(W.name_grade(x) == 2 for x in v.split('\n')): return v
    near, far = _NL.sub('', v), _NL.sub(' ', v)
    return near if W.name_grade(near) == 2 else far
def marks(v, pats):
    """줄을 붙여야 번호나 메일이 되는 곳을 원래 글에서 가린다."""
    for k, p in pats:
        while '\n' in v:
            at = []; last = 0
            for m in _NL.finditer(v): at += range(last, m.start()); last = m.end()
            at += range(last, len(v)); j = ''.join(v[i] for i in at); hit = None
            for m in p.finditer(j):
                a, b = m.start(), m.end(); g = m.groupdict().get('k'); a += len(g or '')
                if k == '이메일': b = a + len(re.match(r'[\x21-\x7e]+', j[a:b])[0]) if j[a].isascii() else b
                if b > a and '\n' in v[at[a]:at[b - 1] + 1]: hit = (at[a], at[b - 1] + 1); break
            if not hit: break
            v = v[:hit[0]] + '[' + k + ']' + v[hit[1]:]
    return v
