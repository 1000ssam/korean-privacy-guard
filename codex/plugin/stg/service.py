"""도구 이름과 인자를 받아 결과 사전을 돌려준다. MCP 서버와 명령줄이 함께 쓴다. 예상하지 못한 오류의 원문은 밖으로 내보내지 않는다."""
import inspect, json, os
from . import original, runner, tools
CALLS = {'schema': tools.schema, 'view': tools.view, 'write': tools.write, 'run': runner.run, 'save_original': original.save_original}
SPEC = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools.json'), encoding='utf-8'))

def call(name, args):
    """(결과 사전, 잘못됐는지)"""
    f = CALLS.get(name)
    if not f: return {'멈춤': '그런 도구가 없습니다.'}, True
    args = {k: v for k, v in (args or {}).items() if v is not None}
    sig = inspect.signature(f)
    if not set(args) <= set(sig.parameters): return {'멈춤': '쓸 수 있는 인자: ' + ', '.join(sig.parameters)}, True
    lack = [k for k, p in sig.parameters.items() if p.default is p.empty and k not in args]
    if lack: return {'멈춤': '빠진 인자: ' + ', '.join(lack)}, True
    try: return f(**args), False
    except tools.Stop as e: return {'멈춤': str(e)}, True
    except Exception as e: return {'멈춤': '도구 안에서 오류(%s)가 나서 멈췄습니다. 자료 내용은 넘기지 않았습니다. 사용자에게 알리세요.' % type(e).__name__}, True
