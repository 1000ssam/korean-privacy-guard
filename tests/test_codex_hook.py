"""Codex 연결부: 공식 문서(learn.chatgpt.com/docs/hooks)의 PreToolUse 입력 모양을 표준 입력에 넣고 답을 본다."""
import json, os, subprocess, sys, pytest
import shapes as S
from conftest import PLUGIN
from test_hook import BLOCK, PASS, desk
HOOK = PLUGIN / 'adapters' / 'codex_hook.py'
sys.path.insert(0, str(PLUGIN / 'adapters'))

def event(tool, inp, cwd, **more):
    return {'session_id': 'thr_1', 'transcript_path': None, 'cwd': str(cwd), 'hook_event_name': 'PreToolUse', 'model': 'gpt-x', 'permission_mode': 'default', 'turn_id': 't1', 'tool_name': tool, 'tool_use_id': 'c1', 'tool_input': inp, **more}

def raw(payload, *cmd):
    return subprocess.run(cmd or [sys.executable, str(HOOK)], input=payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode(), capture_output=True, timeout=90)

def read(p):
    """답의 모양까지 확인한다. 문서에 없는 칸이 섞이면 Codex가 훅 실패로 보고 통과시킨다."""
    assert p.returncode == 0, p.stderr.decode()
    if not p.stdout.strip(): return False, ''
    o = json.loads(p.stdout); assert set(o) == {'hookSpecificOutput'}; h = o['hookSpecificOutput']
    assert set(h) == {'hookEventName', 'permissionDecision', 'permissionDecisionReason'} and h['hookEventName'] == 'PreToolUse' and h['permissionDecision'] == 'deny' and h['permissionDecisionReason'].strip()
    return True, h['permissionDecisionReason']

def hook(tool, inp, cwd): return read(raw(event(tool, inp, cwd)))

@pytest.mark.parametrize('cmd', BLOCK)
def test_bash_block(cmd, desk):
    b, text = hook('Bash', {'command': cmd}, desk); assert b, cmd
    assert not [x for x in S.NAMES + S.PH + S.SID if x in text and x not in cmd] and 'mcp__plugin' not in text

@pytest.mark.parametrize('cmd', PASS)
def test_bash_pass(cmd, desk): assert hook('Bash', {'command': cmd}, desk) == (False, ''), cmd

def test_reason_names_codex_tools(desk):
    t = hook('Bash', {'command': 'cat 성적.csv'}, desk)[1]; assert all('school_privacy의 ' + k in t for k in ('schema', 'view', 'run', 'write'))

def both(cmd, cwd):
    """Windows의 Codex: 도구 이름은 Bash인데 명령은 PowerShell일 수 있어 두 문법으로 본다."""
    import codex_hook as h
    from stg import guard
    return h.shell(guard, cmd, str(cwd), (True, False)).block

@pytest.mark.parametrize('cmd,want', [('Get-Content .\\성적.csv', True), ('Import-Csv "성적.csv" | Select-Object -First 3', True), ('Get-ChildItem *.csv | ForEach-Object { Get-Content $_ }', True), ('Select-String 김 *.csv', True), ('cat 성적.csv', True), ('python -c "import pandas as pd; print(pd.read_excel(\'명렬표.xlsx\'))"', True),
                                      ('Copy-Item 명렬표.xlsx 하위', False), ('Get-ChildItem -Recurse', False), ('Invoke-Item 명렬표.xlsx', False), ('Get-Content 메모.txt', False)])
def test_windows_powershell_as_bash(cmd, want, desk): assert both(cmd, desk) is want, cmd

def test_windows_mode_keeps_daily_work(desk): assert [c for c in PASS if both(c, desk)] == []

P = lambda *body: '\n'.join(('*** Begin Patch',) + body + ('*** End Patch',))
@pytest.mark.parametrize('text,want', [
    (P('*** Update File: 성적.csv', '@@', '-a', '+b'), True), (P('*** Update File: 메모.txt', '@@', '-회의는 3시', '+회의는 4시'), False), (P('*** Update File: 메모.txt', '@@', '-a', '+b', '*** Update File: 하위/복사.csv', '@@', '-a', '+b'), True),
    (P('*** Update File: 성적.csv', '*** Move to: 성적.md', '@@', '-a', '+b'), True), (P('*** Update File: 학급평균.csv', '@@', '-a', '+b'), False), (P('*** Add File: 새 표.csv', '+가,나'), False), (P('*** Delete File: 성적.csv'), False),
    (P('*** Add File: 읽기.py', '+import pandas as pd', "+print(pd.read_excel('명렬표.xlsx'))"), False), (P('*** Update File: ok.py', '@@', '-print("안녕")', "+print(open('성적.csv').read())"), False), (P('*** Add File: 메모.md', '+*** Update File: 성적.csv'), False), ('', False)])
def test_apply_patch(text, want, desk):
    b, t = hook('apply_patch', {'command': text}, desk); assert b is want, text
    if b: assert 'write로 새 사본' in t and not any(n in t for n in S.NAMES)

def test_apply_patch_full_path(desk): assert hook('apply_patch', {'command': P('*** Update File: %s' % (desk / '성적.csv'), '@@', '-a', '+b')}, '/')[0]

def test_apply_patch_inside_shell(desk):
    """셸 명령에 heredoc으로 넣은 apply_patch: 코드를 쓰는 것은 통과, 학생 표를 고치거나 뒤에서 읽으면 막음."""
    f = lambda body, before='', after='': hook('Bash', {'command': before + "apply_patch <<'EOF'\n" + body + '\nEOF' + after}, desk)[0]
    code = P('*** Add File: r.py', '+import pandas as pd', "+print(pd.read_excel('명렬표.xlsx'))")
    assert not f(code) and not f(code, 'cd 하위 && ') and f(code, after='\ncat 성적.csv') and f(P('*** Update File: 성적.csv', '@@', '-a', '+b'))
    assert f(P('*** Update File: 복사.csv', '@@', '-a', '+b'), 'cd 하위 && ')

def test_mcp_names(desk):
    f = lambda n: str(desk / n)
    for tool, inp, want in (('mcp__school_privacy__view', {'path': f('명렬표.xlsx')}, False), ('mcp__school_privacy__run', {'paths': [f('성적.csv')], 'code': 'x'}, False), ('mcp__school-privacy-guard_school_privacy__schema', {'path': f('명렬표.xlsx')}, False),
                            ('mcp__school_privacy__delete', {'path': f('명렬표.xlsx')}, True), ('mcp__fs__view', {'path': f('명렬표.xlsx')}, True), ('mcp__fs__write', {'path': f('성적.csv')}, True), ('mcp__filesystem__read_file', {'path': '성적.csv'}, True), ('mcp__fs__read', {'paths': [f('메모.txt'), f('성적.csv')]}, True), ('mcp__fs__read', {'path': f('메모.txt')}, False), ('mcp__docs__search', {'query': '생활기록부'}, False)):
        assert hook(tool, inp, desk)[0] is want, (tool, inp)

def test_other_local_tools_are_left_alone(desk):
    for tool, inp in (('update_plan', {'plan': [{'step': '성적.csv 정리', 'status': 'pending'}]}), ('spawn_agent', {'message': '성적.csv를 schema로 확인'}), ('view_image', {'path': str(desk / '사진.png')})): assert not hook(tool, inp, desk)[0]

def test_failures_block(desk):
    ev = lambda **k: json.dumps({**event('Bash', {'command': 'ls'}, desk), **k}).encode()
    for bad in (b'', b'{', b'\xff\xfe', b'[]', b'{}', ev(tool_name=None), ev(tool_input=None), ev(tool_input={}), ev(tool_input={'command': ['cat', 'x']}), ev(tool_name='apply_patch', tool_input={'command': 5})): assert read(raw(bad))[0], bad

def test_other_events_say_nothing(desk): assert read(raw({**event('Bash', {'command': 'cat 성적.csv'}, desk), 'hook_event_name': 'PostToolUse'})) == (False, '')

def test_slow_check_blocks_itself(desk):
    """Codex는 시간 초과를 통과시키므로 그 전에 스스로 막는다."""
    code = 'import sys, time; sys.path.insert(0, %r); import codex_hook as h; h.LIMIT = 0.3; h.decide = lambda d: time.sleep(40); h.main()' % str(HOOK.parent)
    b, t = read(raw(event('Bash', {'command': 'ls'}, desk), sys.executable, '-c', code)); assert b and '오래 걸려' in t

def test_state_goes_to_plugin_data(desk, tmp_path, monkeypatch):
    monkeypatch.delenv('STG_STATE_DIR'); monkeypatch.setenv('PLUGIN_DATA', str(tmp_path / '자료')); assert hook('Bash', {'command': 'cat 성적.csv'}, desk)[0]
    saved = (tmp_path / '자료' / 'judged.json').read_text(encoding='utf-8'); assert '성적' not in saved and not any(n in saved for n in S.NAMES)
