"""고르는 창(MCP elicitation): 문구는 플러그인이 정하고, 고른 열만 그 대화에서 열린다."""
import json, os, subprocess, sys, pytest, shapes as S
from conftest import PLUGIN
from stg import allow
from test_columns import ISLE, home, isle, see
class App:
    """MCP를 쓰는 앱 흉내. 질문이 오면 reply가 답한다."""
    def __init__(s, reply, caps={'elicitation': {'form': {}}}):
        s.p = subprocess.Popen([sys.executable, str(PLUGIN / 'server.py')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=dict(os.environ)); s.reply, s.asked, s.n = reply, [], 0
        s.req('initialize', {'protocolVersion': '2025-11-25', 'capabilities': caps, 'clientInfo': {'name': 'x', 'version': '0'}})
    def put(s, m): s.p.stdin.write((json.dumps({'jsonrpc': '2.0', **m}, ensure_ascii=False) + '\n').encode()); s.p.stdin.flush()
    def req(s, method, params):
        s.n += 1; me = s.n; s.put({'id': me, 'method': method, 'params': params})
        while True:
            m = json.loads(s.p.stdout.readline())
            if m.get('method') == 'elicitation/create':
                s.asked.append(m['params']); s.put({'id': 900, 'method': 'ping'}); assert json.loads(s.p.stdout.readline()) == {'jsonrpc': '2.0', 'id': 900, 'result': {}}   # 기다리는 동안에도 다른 요청에 답한다
                s.put({'id': m['id'], **s.reply}); continue
            if m.get('id') == me: return m['result']
    def tool(s, name, **a): r = s.req('tools/call', {'name': name, 'arguments': a}); return json.loads(r['content'][0]['text'])
    def close(s): s.p.stdin.close(); s.p.wait(10); s.p.stdout.close()
def ask(isle, box, reply, columns=('섬이름',), session='가', **k):
    if session: allow.asking(session, {'path': isle}, str(box))
    a = App(reply, **k)
    try: return a.tool('open_columns', path=isle, columns=list(columns)), a.asked
    finally: a.close()
yes = lambda **c: {'result': {'action': 'accept', 'content': c}}
def after(isle, box, session): allow.grant(allow.columns_of(session), {'path': isle}, str(box)); return see(isle)

def test_chosen_column_opens_only_here(isle, box):
    r, asked = ask(isle, box, yes(column_1='show', column_2='hide'), ['섬이름', '관리자 연락처']); assert r['열림'] == ['섬이름'] and r['계속 가림'] == ['관리자 연락처'] and '다시 묻지 말고' in r['안내']; t = after(isle, box, '가'); assert '은빛도' in t and '010-0000' not in t and '은빛도' not in after(isle, box, '나')
    q = asked[0]; assert '섬현황.xlsx' in q['message'] and 'AI 서비스로 전송' in q['message'] and '보여 줄 열을 골라' in q['message'] and all(sum(2 if ord(ch) > 0x1100 else 1 for ch in l) <= 80 for l in q['message'].splitlines()) and '계속 가리기로 두세요' in q['message'] and q['message'].count('\n') == 2 and '은빛도' not in json.dumps(q, ensure_ascii=False)
    f = q['requestedSchema']['properties']; assert [x['title'] for x in f.values()] == ['섬이름', '관리자 연락처'] and all(x['default'] == 'hide' and [o['title'] for o in x['oneOf']] == ['계속 가리기', 'AI에게 보여 주기'] for x in f.values()) and '실제 개인정보로' in f['column_2']['description'] and '아닐 때만' in f['column_1']['description']
@pytest.mark.parametrize('reply', [yes(), yes(column_1='hide'), yes(column_1=True), {'result': {'action': 'decline'}}, {'result': {'action': 'cancel'}}, {'error': {'code': -1, 'message': 'x'}}, {'result': {'action': 'accept'}}])
def test_anything_but_a_choice_keeps_it_closed(isle, box, reply): r, _ = ask(isle, box, reply); assert '열림' not in r and '은빛도' not in after(isle, box, '가')
def test_app_without_forms_gets_fixed_words(isle, box): r, asked = ask(isle, box, yes(column_1='show'), caps={}); assert not asked and "'섬이름 허용'" in r['사용자에게 그대로 전할 말'] and 'AI 서비스로 전송' in r['사용자에게 그대로 전할 말']
def test_unknown_conversation_stays_closed(isle, box): r, _ = ask(isle, box, yes(column_1='show'), session=None); assert '열림' not in r
@pytest.mark.parametrize('columns', [['면적'], ['없는 열'], []])
def test_only_hidden_columns_can_be_asked(isle, box, columns): r, asked = ask(isle, box, yes(column_1='show'), columns); assert '멈춤' in r and not asked
def test_ai_cannot_pass_its_own_answer(isle, box):
    from stg.service import call
    r, bad = call('open_columns', {'path': isle, 'columns': ['섬이름'], 'elicit': 'x'}); assert bad and '열림' not in r
def test_place_is_told(box, home):
    from stg import ask as A
    a = str(S.book(box / '섬.xlsx', {'섬목록': ISLE, '빈 시트': [['메모'], ['없음']]})); p, items, sheet = A.candidates(a, ['섬이름']); assert "요청하신 작업에 섬.xlsx '섬목록' 시트의 아래 열이 필요할 수 있습니다" in A.message(p, sheet) and '시트:' not in items[0][2]
    other = [['부두이름', '길이', '관리자 연락처']] + [['가온부두%d' % i, i, '010-0000-13%02d' % i] for i in range(10, 15)]; b = str(S.book(box / '둘.xlsx', {'섬목록': ISLE, '부두': other})); p, items, sheet = A.candidates(b, ['섬이름', '부두이름']); assert not sheet and '시트: 섬목록' in items[0][2] and '시트: 부두' in items[1][2] and '둘.xlsx의 아래 열' in A.message(p, sheet)
    c = box / '섬.csv'; c.write_text('\n'.join(','.join(map(str, r)) for r in ISLE), encoding='utf-8-sig'); p, items, sheet = A.candidates(str(c), ['섬이름']); assert '섬.csv의 아래 열' in A.message(p, sheet) and '시트' not in A.message(p, sheet) + items[0][2]
