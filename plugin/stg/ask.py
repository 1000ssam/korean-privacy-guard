"""가려진 열을 볼지 사용자에게 직접 묻는다. 문구는 여기서 정하고 답도 여기서 받는다. AI는 후보 열만 고르고 문구나 답에 끼어들지 못한다."""
import os
from . import allow, words as W
from .tables import FIXED, find_table
from .tools import Stop, open_book

SURE = ('전화번호', '이메일', '생년월일', '계좌', '주소', '보호자', '학번', '개인별 번호', '계정')
def candidates(path, columns):
    """(경로, [(보여 줄 열 이름, 다듬은 이름, 설명)], 시트 이름). 가려진 열만 고를 수 있다. 열이 여러 시트에 걸치면 시트 이름은 열마다 붙이고 마지막 값은 빈 글이다."""
    p, book = open_book(path); cols = [(x, sh.name) for sh in book.sheets for x in find_table(sh).columns if x.kind]; out, where = [], []
    if not isinstance(columns, list) or not columns: raise Stop('columns에 보려는 열 이름을 목록으로 적으세요.')
    for c in dict.fromkeys(str(c).strip() for c in columns):
        got = [(x, s) for x, s in cols if W.N(c) and W.N(c) in (W.N(x.raw), W.N(x.raw.split(' / ')[-1]))]; hit = [x for x, _ in got]
        if not hit: raise Stop("'%s'은 가려진 열이 아닙니다. schema에 나온 열 이름을 그대로 적으세요." % c[:40])
        if any(x.kind in FIXED for x in hit): raise Stop("'%s' 열에는 주민등록번호나 여권번호, 운전면허번호가 있어 허용할 수 없습니다." % c)
        real = any(x.kind in SURE for x in hit) or W.person_word(W.N(hit[0].raw)) or W.L_SURE.search(W.N(hit[0].raw))
        where.append([] if book.kind == 'csv' else list(dict.fromkeys(s for _, s in got)))
        out.append((c, W.N(c), '실제 개인정보로 보입니다. 계속 가리기를 권합니다' if real else "사람 이름이 아닐 때만 'AI에게 보여 주기'로 바꾸세요"))
    one = where[0][0] if where[0] and all(w == where[0] and len(w) == 1 for w in where) else ''
    if not one: out = [(c, n, why + (' (시트: %s)' % ', '.join(w) if w else '')) for (c, n, why), w in zip(out, where)]
    return p, out, one

def _short(s, n): return s if len(s) <= n else s[:n - 9] + '…' + s[-8:]
def place(path, sheet): return _short(os.path.basename(path), 24) + (" '%s' 시트" % _short(sheet, 12) if sheet else '')
def message(path, sheet=''):
    """세 줄, 줄마다 80칸 안쪽. Claude Code는 창에서 네 번째 줄부터 접고 긴 줄은 끝을 자른다."""
    return ('[AI 개인정보 보호기] 가려 둔 열 가운데 AI에게 보여 줄 열을 골라 주세요.\n'
            '요청하신 작업에 %s의 아래 열이 필요할 수 있습니다.\n'
            '고른 열의 내용은 AI 서비스로 전송됩니다. 개인정보면 계속 가리기로 두세요.') % place(path, sheet)

PICK = [{'const': 'hide', 'title': '계속 가리기'}, {'const': 'show', 'title': 'AI에게 보여 주기'}]
def form(items):
    """열마다 둘 중 하나를 고르는 칸. 처음에는 모두 '계속 가리기'다. 여러 개를 한꺼번에 고르는 목록은 Codex가 띄우지 못하고, 참·거짓 칸은 Codex에서 True/False로 나와 뜻을 알기 어렵다."""
    return {'type': 'object', 'properties': {'column_%d' % i: {'type': 'string', 'title': c, 'description': why, 'oneOf': PICK, 'default': 'hide'} for i, (c, _, why) in enumerate(items, 1)}}

def by_hand(items, where=''):
    """고르는 창을 띄울 수 없을 때 AI가 그대로 옮길 말."""
    return {'열리지 않음': '고르는 창을 띄우지 못했습니다.', '사용자에게 그대로 전할 말': "요청하신 작업에 %s의 %s 열이 필요할 수 있습니다. 개인정보일 수 있어 가려 두었습니다. 사람 이름이나 연락처가 아니면 '%s 허용'이라고 입력해 주세요. AI가 그 열을 보고 작업을 이어 갑니다. 맞거나 잘 모르겠으면 그대로 두셔도 됩니다. 허용한 열의 내용은 AI 서비스로 전송되며, 이 대화에서만 적용됩니다."
            % (where, ', '.join("'%s'" % c for c, _, _ in items), ', '.join(c for c, _, _ in items))}

def open_columns(path, columns, elicit=None):
    p, items, sheet = candidates(path, columns); r = elicit(message(p, sheet), form(items)) if elicit else None
    if not isinstance(r, dict): return by_hand(items, place(p, sheet))
    if r.get('action') != 'accept': return {'열리지 않음': '사용자가 허용하지 않았습니다. 같은 열을 다시 묻지 말고, 가려진 채로 할 수 있는 일을 이어 가세요.'} if r.get('action') == 'decline' else by_hand(items, place(p, sheet))
    got = r.get('content') if isinstance(r.get('content'), dict) else {}; yes = [(c, n) for i, (c, n, _) in enumerate(items, 1) if got.get('column_%d' % i) == 'show']
    if not yes: return {'열리지 않음': '사용자가 고른 열이 없습니다. 같은 열을 다시 묻지 말고, 가려진 채로 할 수 있는 일을 이어 가세요.'}
    who = allow.asker(p)
    if not who: return {'열리지 않음': '어느 대화의 요청인지 확인하지 못해 열지 않았습니다. 훅이 돌고 있는지 확인하도록 사용자에게 알리세요.'}
    allow.remember_columns(who, p, [n for _, n in yes]); 
    shut = [c for c, n, _ in items if (c, n) not in yes]; out = {'열림': [c for c, _ in yes], '안내': '이 대화에서 view로 볼 수 있습니다. view를 다시 부르세요.'}
    if shut: out['계속 가림'] = shut; out['안내'] += " '계속 가림'에 든 열은 사용자가 창에서 보고 가려 두기로 정한 것입니다. 다시 묻지 말고, 답에는 가려 두었다고만 적으세요."
    return out
