"""Codex 연결부. PreToolUse 훅 입력(JSON)을 공통 핵심에 넘기고, 막을 때는 Codex 공식 문서의 거부 형식으로 답한다.
Codex에는 '훅이 실패하면 막기' 설정이 없다. 그래서 여기서 난 오류와 너무 오래 걸리는 검사는 스스로 '막음'으로 답하고,
파이썬이 시작조차 못 한 경우는 hooks/codex.json의 명령 끝에 붙인 '|| exit 2'가 맡는다. 근거 문서는 docs/agents.md에 있다."""
import json, os, re, sys, threading
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
if os.environ.get('PLUGIN_DATA'): os.environ.setdefault('STG_STATE_DIR', os.environ['PLUGIN_DATA'])
_c = os.environ.get('STG_STATE_DIR')
if _c and '$' not in _c: sys.pycache_prefix = os.path.join(_c, 'pycache')
else: sys.dont_write_bytecode = True
LIMIT = 45                                                         # 초. hooks.json의 timeout(60)보다 먼저 스스로 막는다
SERVER = 'privacy_table'
NAMES = {k: SERVER + '의 ' + k for k in ('schema', 'view', 'run', 'write', 'save_original')}
# 문서의 이름 모양은 mcp__서버__도구. 플러그인으로 넣으면 앞에 무엇이 더 붙는지는 문서에 없어 앞부분은 열어 둔다.
OWN = re.compile(r'mcp__(?:[\w-]+_)?' + SERVER + r'__(?:schema|view|run|write|save_original|open_columns)')
SHELLS = (True, False) if os.name == 'nt' else (False,)            # Windows에서도 도구 이름은 Bash라서 PowerShell 문법으로도 본다
UPDATE = re.compile(r'^\*\*\* Update File: (.+?)\s*$', re.M)
HEREDOC = re.compile(r'''(?:^|(?<=[\n;&|]))[ \t]*apply_patch[ \t]+<<-?[ \t]*(["']?)(\w+)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)''', re.S)
CD = re.compile(r'''^\s*cd\s+(?:"([^"]+)"|'([^']+)'|([^\s;&|]+))\s*(?:&&|;|\n)''')
_once = threading.Lock()

def deny(text):
    """답은 한 번만 낸다. PreToolUse에서 지원하지 않는 칸(continue, stopReason 등)을 넣으면 Codex가 훅 실패로 보고 통과시키므로 넣지 않는다."""
    if not _once.acquire(blocking=False): return False
    o = {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': text}}
    sys.stdout.buffer.write(json.dumps(o, ensure_ascii=True).encode('ascii')); sys.stdout.flush(); return True

def under(g, p, cwd):
    p = g.local(p); return p if os.path.isabs(p) else os.path.join(cwd, p)

def patch(g, text, cwd):
    """있던 파일을 고치는 것만 본다. 새 파일·지우기는 내용을 읽지 않고, 패치 본문에 표 파일 이름이 나오는 것은 코드 작성일 뿐이다."""
    for m in UPDATE.finditer(text):
        d = g.check_file(under(g, m[1], cwd))
        if d.block: d.edit = True; return d
    return g.Decision()

def shell(g, cmd, cwd, kinds=SHELLS):
    here = cwd; m = CD.match(cmd)
    if m:
        p = under(g, m[1] or m[2] or m[3], cwd)
        if os.path.isdir(p): here = p
    for m in HEREDOC.finditer(cmd):
        d = patch(g, m[3], here)
        if d.block: return d
    rest = HEREDOC.sub(' true', cmd)
    for ps in kinds:
        if ps and '<<' in rest: continue                           # PowerShell에는 heredoc이 없다. bash 문법으로만 본다
        d = g.check_shell(rest, cwd, os.path.join(ROOT, 'cli.py'), ps)
        if d.block: return d
    return g.Decision()

def decide(d):
    from stg import guard as g
    tool, inp, cwd = d['tool_name'], d.get('tool_input'), d.get('cwd') or os.getcwd()
    if OWN.fullmatch(tool):
        from stg import allow
        a = inp if isinstance(inp, dict) else {}; who = d.get('session_id') or ''; allow.seen(who, a, cwd); tool.endswith('__open_columns') and allow.asking(who, a, cwd); allow.grant(allow.columns_of(who), a, cwd); return g.Decision()
    if tool in ('Bash', 'apply_patch'):
        c = inp['command']
        if not isinstance(c, str): raise TypeError
        return (shell if tool == 'Bash' else patch)(g, c, cwd)
    if tool.startswith('mcp__'): return g.check_strings(inp, cwd)
    return g.Decision()                                            # update_plan·spawn_agent 같은 도구는 파일 이름을 적을 뿐이다

def allowed(d):
    """사용자가 첫 줄에 적은 '원본 허용 파일이름'을 이 대화에 기억한다. 하위 에이전트에게 AI가 쓴 지시는 보지 않는다.
    여기서 난 오류는 조용히 넘긴다. 허용이 기록되지 않으므로 파일은 계속 막힌다."""
    try:
        from stg import allow
        who = d.get('session_id') or ''
        if d.get('agent_id') or not who: return
        ok, notes = allow.decide(d.get('prompt') or '', d.get('cwd') or os.getcwd())
        if ok: allow.remember(who, ok)
        p, cols, said = allow.decide_columns(d.get('prompt') or '', d.get('cwd') or os.getcwd(), who)
        if cols: allow.remember_columns(who, p, cols)
        if said and _once.acquire(blocking=False):
            sys.stdout.buffer.write(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': allow.COLUMN_NOTE % ' / '.join(said)}}, ensure_ascii=True).encode('ascii')); sys.stdout.flush(); return
        if notes and _once.acquire(blocking=False):
            o = {'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': '[AI 개인정보 보호기] 사용자가 원본 열기를 허용했습니다. ' + ' / '.join(notes) + '. 열 수 있다고 적힌 파일은 셸 명령(cat 등)으로 바로 읽으세요. 막히지 않습니다. privacy_table 도구는 허용한 파일에서도 이름을 빼고 보여 주므로 이 파일에는 쓰지 마세요. 이름 등 개인정보가 들어 있으니 필요한 만큼만 쓰세요. 허용되지 않은 파일이 있으면 사용자에게 까닭을 알리세요.'}}
            sys.stdout.buffer.write(json.dumps(o, ensure_ascii=True).encode('ascii')); sys.stdout.flush()
        from stg import update
        new = '' if _once.locked() else update.notice()
        if new and _once.acquire(blocking=False): sys.stdout.buffer.write(json.dumps({'systemMessage': new}, ensure_ascii=True).encode('ascii')); sys.stdout.flush()      # 사용자 화면에만 보인다
    except Exception: pass

def after(d):
    """도구가 돌아온 뒤: 인터넷이나 데이터베이스에서 가져온 표에 개인정보가 있으면 결과를 안내문으로 바꾼다."""
    tool, inp = d.get('tool_name') or '', d.get('tool_input') or {}
    if OWN.fullmatch(tool): return
    from stg import incoming
    if not incoming.wanted(tool, str(inp.get('command') or '') if tool in ('Bash', 'apply_patch') else None): return
    from stg import allow, guard as g
    allow.recall(d.get('session_id') or '')
    if allow.CLOUD in g.ALLOWED: return
    try: text = incoming.check(d.get('tool_response'))
    except Exception as e: text = '[AI 개인정보 보호기] 가져온 결과를 검사하다가 오류(%s)가 나서 내용을 넘기지 않았습니다. 사용자에게 엑셀로 내려받아 달라고 하거나, 범위를 줄여 다시 시도하세요.' % type(e).__name__
    if text and _once.acquire(blocking=False): sys.stdout.buffer.write(json.dumps({'decision': 'block', 'reason': text}, ensure_ascii=True).encode('ascii')); sys.stdout.flush()

def late():
    if deny('[AI 개인정보 보호기] 파일 검사가 너무 오래 걸려 안전하게 막았습니다. 파일 이름을 하나씩 적어 명령을 나누어 다시 시도하고, 계속되면 사용자에게 알리세요.'): os._exit(0)

def main():
    t = threading.Timer(LIMIT, late); t.daemon = True; t.start()
    try:
        d = json.loads(sys.stdin.buffer.read().decode('utf-8'))
        event = d.get('hook_event_name', 'PreToolUse')
        if event == 'UserPromptSubmit': return allowed(d)
        if event == 'PostToolUse': return after(d)
        if event != 'PreToolUse': return
        from stg import allow
        allow.recall(d.get('session_id') or ''); r = decide(d)
        if not r.block: return
        from stg.guard import explain
        deny(explain(r, NAMES, allow=True) + (' 이 파일을 직접 고치지 말고 write로 새 사본에 쓰세요.' if getattr(r, 'edit', False) else ''))
    except BaseException as e:
        deny('[AI 개인정보 보호기] 파일을 검사하다가 오류(%s)가 나서 안전하게 막았습니다. 개인정보와 관계없는 작업이라면 명령을 짧게 나누어 다시 시도하고, 계속되면 사용자에게 알리세요.' % type(e).__name__)
    finally: t.cancel()

if __name__ == '__main__':
    main(); sys.exit(0)
