"""안티그래비티(Antigravity) 연결부. PreToolUse 훅 입력(JSON)을 공통 핵심에 넘기고, 막을 때는 {"decision": "deny"}로 답한다.
안티그래비티는 훅이 실패하거나 시간을 넘기면 그냥 통과시킨다(공식 문서 Hooks의 "fail open"). 그래서 여기서 난 오류와 너무 오래 걸리는 검사는
스스로 '막음'으로 답하고, 파이썬이 시작조차 못 한 경우는 hooks.json의 명령 끝에서 deny.json을 대신 내보낸다."""
import json, os, re, sys, threading
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True           # 설치된 플러그인 폴더는 읽기 전용이다
LIMIT = 45                                                         # 초. hooks.json의 timeout(60)보다 먼저 스스로 막는다
SERVER = 'korean-privacy-guard_table'                               # 플러그인 이름_서버 이름
TOOLS = ('schema', 'view', 'run', 'write', 'save_original', 'open_columns')
NAMES = {k: 'MCP 서버 %s의 %s' % (SERVER, k) for k in TOOLS if k != 'open_columns'}
# 파일 이름이 글 속에 나올 뿐 표를 읽지 않는 도구
TALK = ('search_web', 'manage_task', 'schedule', 'invoke_subagent', 'define_subagent', 'send_message', 'manage_subagents', 'ask_question', 'list_resources', 'write_file')
_once = threading.Lock()

def deny(text):
    """답은 한 번만 낸다."""
    if not _once.acquire(blocking=False): return False
    sys.stdout.buffer.write(json.dumps({'decision': 'deny', 'reason': text}, ensure_ascii=True).encode('ascii')); sys.stdout.flush(); return True

def own(tool, inp):
    if tool == 'call_mcp_tool': return inp.get('ServerName') == SERVER and inp.get('ToolName') in TOOLS
    return tool in ['mcp_%s_%s' % (SERVER, k) for k in TOOLS]

def decide(d):
    from stg import guard as g
    c = d['toolCall']; tool, inp = c['name'], c.get('args') or {}; cwd = d.get('cwd') or (d.get('workspacePaths') or [None])[0] or os.getcwd()
    if own(tool, inp): columns(d, inp, cwd); return g.Decision()
    if tool in TALK: return g.Decision()
    if tool in ('read_file', 'edit_file'):
        if not isinstance(inp['Path'], str): raise TypeError
        p = g.local(inp['Path']); r = g.check_file(p if os.path.isabs(p) else os.path.join(cwd, p)); r.edit = tool == 'edit_file'; return r
    if tool == 'run_command':
        cmd = inp['CommandLine']; here = inp.get('Cwd') or cwd
        if not isinstance(cmd, str): raise TypeError
        for ps in ((True, False) if os.name == 'nt' else (False,)):   # Windows에서는 어느 셸이 돌리는지 입력에 없어 두 문법으로 본다
            if ps and '<<' in cmd: continue
            r = g.check_shell(cmd, here, os.path.join(ROOT, 'cli.py'), ps)
            if r.block: return r
        return g.Decision()
    return g.check_strings(inp, cwd, tool=tool)                    # 다른 MCP, 브라우저, 앞으로 생길 도구

def said(d):
    """이 대화에서 사람이 입력한 글들. 하위 에이전트의 대화에서는 AI가 쓴 지시가 사람의 글처럼 보이므로 쓰지 않는다."""
    if not d.get('conversationId') or d.get('conversationId') != d.get('rootConversationId'): return []
    out = []
    try:
        for l in open(d.get('transcriptPath') or '', encoding='utf-8'):
            if '허용' not in l or 'USER_EXPLICIT' not in l: continue
            j = json.loads(l)
            if j.get('source') == 'USER_EXPLICIT' and j.get('type') == 'USER_INPUT':
                m = re.search(r'<USER_REQUEST>\n?(.*?)\n?</USER_REQUEST>', str(j.get('content')), re.S); out.append(m[1] if m else '')
    except (OSError, ValueError): pass
    return out + [d.get('lastUserInput') or '']

def columns(d, inp, cwd):
    """사용자가 '열 허용'으로 연 열을 MCP 도구에게 알려 준다."""
    from stg import allow
    a = inp.get('Arguments', inp); a = json.loads(a) if isinstance(a, str) else a; a = a if isinstance(a, dict) else {}; got = {}; who = str(d.get('conversationId') or ''); allow.seen(who, a, cwd)
    if str(inp.get('ToolName') or d['toolCall']['name']).endswith('open_columns'): allow.asking(who, a, cwd)
    for p in dict.fromkeys(said(d)):
        path, cols, _ = allow.decide_columns(p, cwd, who)
        if cols: got.setdefault(allow.key(path), []).extend(cols)
    for k, v in allow.columns_of(who).items(): got.setdefault(k, []).extend(v)
    allow.grant(got, a, cwd)

def opened(d):
    """사용자가 '원본 허용'으로 연 파일을 반영한다: (하나라도 있는지, 알릴 말)"""
    from stg import allow, guard as g
    cwd = d.get('cwd') or (d.get('workspacePaths') or [None])[0] or os.getcwd(); notes = []
    for p in dict.fromkeys(said(d)):
        ok, n = allow.decide(p, cwd)
        if ok: g.ALLOWED.update({allow.key(x): 1 for x in ok})
        if ok is not None: notes += [x for x in n if not x.endswith('수 있습니다')]
    return bool(g.ALLOWED), notes

def late():
    if deny('[AI 개인정보 보호기] 파일 검사가 너무 오래 걸려 안전하게 막았습니다. 파일 이름을 하나씩 적어 명령을 나누어 다시 시도하고, 계속되면 사용자에게 알리세요.'): os._exit(0)

def _full_output(res):
    """안티그래비티가 긴 출력을 잘라 파일에 남겼으면 그 전체 파일을 읽어 검사한다."""
    if not isinstance(res, str) or 'output.txt' not in res: return res
    m = re.search(r'file://([^\s\'"<>]+[/\\]\.system_generated[/\\]steps[/\\]\d+[/\\]output\.txt)\b', res)
    if not m: return res
    from urllib.parse import unquote
    p = unquote(m[1])
    if os.name == 'nt' and re.match(r'^/[A-Za-z]:', p): p = p[1:]
    try:
        if os.path.isfile(p) and os.path.getsize(p) < 50_000_000: return open(p, encoding='utf-8', errors='replace').read()
    except OSError: pass
    return res

def after(d):
    """도구가 돌아온 뒤: 인터넷이나 데이터베이스에서 가져온 표에 개인정보가 있으면 바꿔 끼울 글을 돌려준다."""
    c = d.get('toolCall') or {}; tool, inp = c.get('name') or '', c.get('args') or {}
    from stg import incoming
    if own(tool, inp) or tool in TALK or tool in ('read_file', 'edit_file'): return None
    name = '%s %s' % (inp.get('ServerName', ''), inp.get('ToolName', '')) if tool == 'call_mcp_tool' else tool
    if not incoming.wanted(name, str(inp.get('CommandLine') or '') if tool == 'run_command' else None): return None
    try: text = incoming.check(_full_output(d.get('result') or ''))
    except Exception as e: return '[AI 개인정보 보호기] 가져온 결과를 검사하다가 오류(%s)가 나서 내용을 넘기지 않았습니다. 사용자에게 엑셀로 내려받아 달라고 하거나, 범위를 줄여 다시 시도하세요.' % type(e).__name__
    if not text: return None
    from stg import allow, guard as g
    opened(d); return None if allow.CLOUD in g.ALLOWED else text

def main():
    t = threading.Timer(LIMIT, late); t.daemon = True; t.start()
    try:
        d = json.loads(sys.stdin.buffer.read().decode('utf-8'))
        if d.get('hookEventName') == 'PostToolUse':
            text = after(d)
            if _once.acquire(blocking=False): sys.stdout.buffer.write(json.dumps({'overwriteResult': text} if text else {}, ensure_ascii=True).encode('ascii')); sys.stdout.flush()
            return
        r = decide(d); notes = []
        if r.block:                                                 # 막힐 때만 사용자가 허용했는지 찾는다. 평소 속도에는 영향이 없다
            any_, notes = opened(d)
            if any_: r = decide(d)
        if not r.block:
            if _once.acquire(blocking=False): sys.stdout.write('{}')
            return
        from stg.guard import explain
        deny(explain(r, NAMES, allow=True) + (' 사용자가 허용한 파일 가운데 열지 못한 것: %s. 사용자에게 알리세요.' % ' / '.join(notes) if notes else '') + (' 이 파일을 직접 고치지 말고 write로 새 사본에 쓰세요.' if getattr(r, 'edit', False) else ''))
    except BaseException as e:
        deny('[AI 개인정보 보호기] 파일을 검사하다가 오류(%s)가 나서 안전하게 막았습니다. 개인정보와 관계없는 작업이라면 명령을 짧게 나누어 다시 시도하고, 계속되면 사용자에게 알리세요.' % type(e).__name__)
    finally: t.cancel()

if __name__ == '__main__':
    main(); sys.exit(0)
