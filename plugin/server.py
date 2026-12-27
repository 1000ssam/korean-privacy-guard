"""MCP 서버(표준 입출력). 외부 라이브러리 없이 필요한 부분만 구현했다."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_c = os.environ.get('STG_STATE_DIR') or os.environ.get('CLAUDE_PLUGIN_DATA')
if _c and '$' not in _c: sys.pycache_prefix = os.path.join(_c, 'pycache')   # 플러그인 폴더에는 쓰지 않고, 다음 실행을 빠르게 한다
else: sys.dont_write_bytecode = True
from stg import VERSION
from stg.service import SPEC, call
PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05')

def answer(m):
    k, i = m.get('method'), m.get('id')
    if i is None: return None
    if k == 'initialize':
        v = (m.get('params') or {}).get('protocolVersion')
        r = {'protocolVersion': v if v in PROTOCOLS else PROTOCOLS[0], 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'korean-privacy-guard', 'version': VERSION},
             'instructions': '개인정보가 든 표 파일(xlsx·xls·cell·csv)은 직접 읽지 말고 schema → view → (run) → write 차례로 다룹니다. 결과는 새 파일로 남기고, 사용자가 원본에 저장하라고 한 때에만 save_original을 씁니다.'}
    elif k == 'ping': r = {}
    elif k == 'tools/list': r = {'tools': SPEC}
    elif k == 'tools/call':
        p = m.get('params') or {}; out, bad = call(p.get('name'), p.get('arguments'))
        r = {'content': [{'type': 'text', 'text': json.dumps(out, ensure_ascii=False)}], 'isError': bad}
    else: return {'jsonrpc': '2.0', 'id': i, 'error': {'code': -32601, 'message': 'method not found'}}
    return {'jsonrpc': '2.0', 'id': i, 'result': r}

def main():
    out = sys.stdout.buffer; sys.stdout = sys.stderr                # 실수로 찍은 글이 통신을 깨지 않게 한다
    for line in sys.stdin.buffer:
        if not line.strip(): continue
        try: m = json.loads(line.decode('utf-8'))
        except ValueError: r = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'parse error'}}
        else: r = answer(m) if isinstance(m, dict) else {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32600, 'message': 'invalid request'}}
        if r is not None: out.write((json.dumps(r, ensure_ascii=False) + '\n').encode('utf-8')); out.flush()

if __name__ == '__main__': main()
