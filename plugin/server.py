"""MCP 서버(표준 입출력). 외부 라이브러리 없이 필요한 부분만 구현했다."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_c = os.environ.get('STG_STATE_DIR') or os.environ.get('CLAUDE_PLUGIN_DATA')
if _c and '$' not in _c: sys.pycache_prefix = os.path.join(_c, 'pycache')   # 플러그인 폴더에는 쓰지 않고, 다음 실행을 빠르게 한다
else: sys.dont_write_bytecode = True
from stg import VERSION, update
from stg.service import SPEC, call
PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05')

CLIENT = {}                                                         # 연결한 앱이 알려 준 능력
def answer(m, elicit=None):
    k, i = m.get('method'), m.get('id')
    if i is None or k is None: return None                         # 알림이거나, 이미 포기한 질문에 늦게 온 답
    if k == 'initialize':
        v = (m.get('params') or {}).get('protocolVersion'); CLIENT.clear(); CLIENT.update((m.get('params') or {}).get('capabilities') or {})
        r = {'protocolVersion': v if v in PROTOCOLS else PROTOCOLS[0], 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'korean-privacy-guard', 'version': VERSION},
             'instructions': '개인정보가 든 표 파일(xlsx·xls·cell·csv)은 직접 읽지 말고 schema → view → (run) → write 차례로 다룹니다. 문서(hwp·hwpx·doc·docx·pdf·md)는 view로 가린 글을 봅니다. 결과는 새 파일로 남기고, 사용자가 원본에 저장하라고 한 때에만 save_original을 씁니다.'}
    elif k == 'ping': r = {}
    elif k == 'tools/list': r = {'tools': SPEC}
    elif k == 'tools/call':
        p = m.get('params') or {}; out, bad = call(p.get('name'), p.get('arguments'), elicit); new = update.notice() if isinstance(out, dict) else ''
        if new: out = {**out, '새 판 안내': new + ' 이 말을 사용자에게 그대로 전하세요. 사용자가 말하기 전에는 업데이트하지 마세요.'}      # 대화창 훅이 없는 안티그래비티는 여기서만 알 수 있다
        r = {'content': [{'type': 'text', 'text': json.dumps(out, ensure_ascii=False)}], 'isError': bad}
    else: return {'jsonrpc': '2.0', 'id': i, 'error': {'code': -32601, 'message': 'method not found'}}
    return {'jsonrpc': '2.0', 'id': i, 'result': r}

class Line:
    """줄마다 JSON 하나. 도구를 돌리는 중에도 사용자에게 묻고 답을 기다릴 수 있다."""
    def __init__(s, inp, out): s.inp, s.out, s.n, s.now = inp, out, 0, None
    def send(s, m): s.out.write((json.dumps(m, ensure_ascii=False) + '\n').encode('utf-8')); s.out.flush()
    def read(s):
        """다음 메시지. 끝나면 None, 깨진 줄이면 오류로 답하고 넘어간다."""
        for line in iter(s.inp.readline, b''):
            if not line.strip(): continue
            try: m = json.loads(line.decode('utf-8'))
            except ValueError: s.send({'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'parse error'}}); continue
            if isinstance(m, dict): return m
            s.send({'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'invalid request'}})
        return None
    def elicit(s, message, schema):
        """사용자에게 고르는 창을 띄우고 답을 돌려준다. 앱이 이 기능을 모르거나 오류로 답하면 None."""
        e = CLIENT.get('elicitation')
        if not isinstance(e, dict) or e and 'form' not in e: return None
        s.n += 1; ask, mine = 'ask-%d' % s.n, s.now
        s.send({'jsonrpc': '2.0', 'id': ask, 'method': 'elicitation/create', 'params': {'mode': 'form', 'message': message, 'requestedSchema': schema}})
        while True:
            m = s.read()
            if m is None: return None
            if m.get('id') == ask and 'method' not in m: return m['result'] if isinstance(m.get('result'), dict) else None
            if m.get('method') == 'notifications/cancelled' and (m.get('params') or {}).get('requestId') == mine: return {'action': 'cancel'}
            r = answer(m)                                          # 기다리는 동안 온 다른 요청. 여기서는 또 묻지 않는다
            if r is not None: s.send(r)

def main():
    io = Line(sys.stdin.buffer, sys.stdout.buffer); sys.stdout = sys.stderr      # 실수로 찍은 글이 통신을 깨지 않게 한다
    update.start()
    while True:
        m = io.read()
        if m is None: return
        io.now = m.get('id'); r = answer(m, io.elicit)
        if r is not None: io.send(r)

if __name__ == '__main__': main()
