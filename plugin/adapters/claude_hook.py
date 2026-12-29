"""Claude Code 연결부. 훅 입력(JSON)을 공통 핵심에 넘기고, 막을 때는 공식 문서의 거부 형식으로 답한다.
스스로 난 오류는 모두 '막음'으로 끝낸다. 파이썬이 시작조차 못 한 경우는 hooks.json의 onFailure: block이 맡는다."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_c = os.environ.get('STG_STATE_DIR') or os.environ.get('CLAUDE_PLUGIN_DATA')
if _c and '$' not in _c: sys.pycache_prefix = os.path.join(_c, 'pycache')   # 플러그인 폴더에는 쓰지 않고, 다음 실행을 빠르게 한다
else: sys.dont_write_bytecode = True
T = 'mcp__plugin_korean-privacy-guard_table__'
NAMES = {k: T + k for k in ('schema', 'view', 'run', 'write', 'save_original')}

SAID = []
def say(obj):
    SAID.append(1)
    sys.stdout.buffer.write(json.dumps(obj, ensure_ascii=True).encode('ascii')); sys.stdout.flush()

def deny(event, text):
    if event == 'UserPromptSubmit': say({'decision': 'block', 'reason': text})
    else: say({'hookSpecificOutput': {'hookEventName': event, 'permissionDecision': 'deny', 'permissionDecisionReason': text}})

def decide(d):
    from stg import guard as g
    tool, inp, cwd = d.get('tool_name') or '', d.get('tool_input') or {}, d.get('cwd') or os.getcwd()
    cli = os.path.join(ROOT, 'cli.py')
    from stg import allow
    who = d.get('session_id') or ''
    if d.get('hook_event_name') == 'UserPromptSubmit':
        ok, notes = allow.decide(d.get('prompt') or '', cwd)
        if ok and who: allow.remember(who, ok)
        allow.recall(who); r = g.check_prompt(d.get('prompt') or '', cwd); p, cols, said = allow.decide_columns(d.get('prompt') or '', cwd, who)
        if cols and who: allow.remember_columns(who, p, cols)
        if said and not r.block: say({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': allow.COLUMN_NOTE % ' / '.join(said)}}); return r
        if notes and not r.block: say({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': '[AI 개인정보 보호기] 사용자가 원본 열기를 허용했습니다. ' + ' / '.join(notes) + '. 열 수 있다고 적힌 파일은 막히지 않으니 셸 명령이나 읽기 도구로 바로 읽으세요. 이름 등 개인정보가 들어 있으니 필요한 만큼만 쓰세요. 허용되지 않은 파일이 있으면 사용자에게 까닭을 알리세요.'}})
        return r
    allow.recall(who)
    if tool.startswith(T): allow.seen(who, inp, cwd); tool.endswith('__open_columns') and allow.asking(who, inp, cwd); allow.grant(allow.columns_of(who), inp, cwd); return g.Decision()
    if tool in ('Read', 'Edit', 'NotebookEdit'):
        p = inp.get('file_path') or inp.get('notebook_path')
        if not isinstance(p, str): raise TypeError
        p = g.local(p); return g.check_file(p if os.path.isabs(p) else os.path.join(cwd, p))
    if tool == 'Grep': return g.check_grep(inp.get('path'), inp.get('glob'), inp.get('output_mode'), cwd, inp.get('type'), inp.get('pattern'))
    if tool in ('Bash', 'PowerShell', 'Monitor') or 'command' in inp and isinstance(inp['command'], str): return g.check_shell(inp.get('command') or '', cwd, cli, tool == 'PowerShell')
    return g.check_strings(inp, cwd, tool=tool)

FAIL = '[AI 개인정보 보호기] 가져온 결과를 검사하다가 오류(%s)가 나서 내용을 넘기지 않았습니다. 사용자에게 엑셀로 내려받아 달라고 하거나, 범위를 줄여 다시 시도하세요.'
def shaped(old, text):
    """바꿔 끼우는 값은 원래 결과와 같은 꼴이어야 한다."""
    if isinstance(old, dict) and 'stdout' in old: return {**{k: v for k, v in old.items() if isinstance(v, bool)}, 'stdout': text, 'stderr': ''}
    if isinstance(old, list): return [{'type': 'text', 'text': text}]
    if isinstance(old, dict) and 'content' in old: return {'content': [{'type': 'text', 'text': text}]}
    return text

def after(d):
    """도구가 돌아온 뒤: 인터넷이나 데이터베이스에서 가져온 표에 개인정보가 있으면 AI에게 넘기기 전에 바꾼다."""
    tool, inp, old = d.get('tool_name') or '', d.get('tool_input') or {}, d.get('tool_response')
    if tool.startswith(T): return
    from stg import incoming
    if not incoming.wanted(tool, inp.get('command') or '' if tool in ('Bash', 'PowerShell') else None): return
    from stg import allow, guard as g
    allow.recall(d.get('session_id') or '')
    if allow.CLOUD in g.ALLOWED: return
    full = old.get('persistedOutputPath') if isinstance(old, dict) else None      # 결과가 크면 앞부분만 오고 전체는 파일에 있다
    try:
        if full and os.path.isfile(full) and os.path.getsize(full) < 50_000_000: old = {**old, 'stdout': open(full, encoding='utf-8', errors='replace').read()}
        text = incoming.check(old)
    except Exception as e: text = FAIL % type(e).__name__
    if text: say({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'updatedToolOutput': shaped(old, text)}})

def main():
    event, prompt = 'PreToolUse', ''
    try:
        d = json.loads(sys.stdin.buffer.read().decode('utf-8')); event = d.get('hook_event_name') or event; prompt = d.get('prompt') or ''
        if event == 'PostToolUse': return after(d)
        r = decide(d)
        if not r.block:
            if event == 'UserPromptSubmit' and not SAID: news()
            return
        if event == 'UserPromptSubmit':
            deny(event, '[AI 개인정보 보호기] @로 붙인 파일은 %s. @로 붙이면 파일 내용이 통째로 AI에게 넘어갑니다. @를 지우고 파일 이름이나 경로만 적어 다시 보내 주세요. 이름까지 든 원본을 꼭 넘겨야 하면 첫 줄에 "원본 허용 파일이름"이라고 적으세요.' % r.why.replace('입니다', '로 보입니다' if r.why.endswith('표입니다') else '입니다'))
            return
        from stg.guard import explain
        text = explain(r, NAMES, allow=True)
        if tool_is_edit(d): text += ' 이 파일을 직접 고치지 말고 write로 새 사본에 쓰세요.'
        deny(event, text)
    except BaseException as e:
        if event == 'UserPromptSubmit' and '@' not in prompt: return   # 허용은 기록되지 않으므로 계속 막힌다.   # 파일을 붙이지 않은 대화까지 멈추지 않는다
        deny(event, '[AI 개인정보 보호기] 파일을 검사하다가 오류(%s)가 나서 안전하게 막았습니다. 개인정보와 관계없는 작업이라면 명령을 짧게 나누어 다시 시도하고, 계속되면 사용자에게 알리세요.' % type(e).__name__)

def news():
    """새 판이 나왔으면 사용자 화면에만 한 줄 보인다. AI에게는 넘기지 않는다."""
    from stg import update
    text = update.notice()
    if text: say({'systemMessage': text})

def tool_is_edit(d): return d.get('tool_name') in ('Edit', 'NotebookEdit')

if __name__ == '__main__':
    main(); sys.exit(0)
