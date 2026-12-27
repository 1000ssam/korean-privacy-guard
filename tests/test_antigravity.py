"""안티그래비티 연결부. 입력 모양은 2026-12-26에 agy 1.6.4가 실제로 보낸 것을 따랐다."""
import json, os, shutil, subprocess, sys, pytest
import shapes as S
from conftest import PLUGIN
from test_hook import BLOCK, PASS, desk
HOOK = PLUGIN / 'adapters' / 'antigravity_hook.py'
OWN = 'school-privacy-guard_table'

def event(tool, args, cwd): return {'conversationId': 'c', 'cwd': str(cwd), 'hookEventName': 'PreToolUse', 'lastUserInput': '정리해 줘', 'modelName': 'm', 'rootConversationId': 'c', 'stepIdx': 2, 'toolCall': {'id': 'call_1', 'name': tool, 'args': args}, 'workspacePaths': [str(cwd)]}
def raw(payload): return subprocess.run([sys.executable, str(HOOK)], input=payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode(), capture_output=True, timeout=90)
def hook(tool, args, cwd):
    p = raw(event(tool, args, cwd)); assert p.returncode == 0, p.stderr.decode(); o = json.loads(p.stdout)
    if not o: return False, ''
    assert set(o) == {'decision', 'reason'} and o['decision'] == 'deny'; return True, o['reason']
def sh(cmd): return {'CommandLine': cmd, 'WaitMsBeforeAsync': 5000, 'toolSummary': '명령 실행'}

@pytest.mark.parametrize('cmd', BLOCK)
def test_command_block(cmd, desk):
    b, t = hook('run_command', sh(cmd), desk); assert b, cmd
    assert not [x for x in S.NAMES + S.PH + S.SID if x in t and x not in cmd] and 'mcp__plugin' not in t

@pytest.mark.parametrize('cmd', PASS)
def test_command_pass(cmd, desk): assert hook('run_command', sh(cmd), desk) == (False, ''), cmd

def test_files(desk):
    for f in ('명렬표.xlsx', '성적.csv'):
        b, t = hook('read_file', {'Path': str(desk / f)}, desk); assert b and OWN in t and '직접 열도록' in t
        assert hook('read_file', {'Path': f}, desk)[0] and 'write로 새 사본' in hook('edit_file', {'Path': f, 'Target': 'a', 'Replacement': 'b'}, desk)[1]
    assert not hook('read_file', {'Path': str(desk / '학급평균.csv')}, desk)[0] and not hook('write_file', {'Path': str(desk / '새.csv'), 'Content': '성명\n'}, desk)[0]

def test_other_tools(desk):
    p = str(desk / '성적.csv')
    for k in ('schema', 'view', 'run', 'write', 'save_original'): assert not hook('call_mcp_tool', {'ServerName': OWN, 'ToolName': k, 'Arguments': {'path': p}}, desk)[0] and not hook('mcp_%s_%s' % (OWN, k), {'path': p}, desk)[0]
    assert hook('call_mcp_tool', {'ServerName': 'files', 'ToolName': 'read', 'Arguments': {'path': p}}, desk)[0] and hook('call_mcp_tool', {'ServerName': 'x', 'ToolName': 'view', 'Arguments': {'path': p}}, desk)[0]
    assert hook('앞으로_생길_도구', {'Path': p}, desk)[0] and not hook('invoke_subagent', {'Subagents': [{'Prompt': '성적.csv를 정리해'}]}, desk)[0]

@pytest.mark.parametrize('bad', [b'', b'{', b'{}', b'{"toolCall": {"name": "run_command", "args": {}}}', b'{"toolCall": {"name": "read_file", "args": {"Path": 3}}}'])
def test_broken_input_is_denied(bad): p = raw(bad); assert p.returncode == 0 and json.loads(p.stdout)['decision'] == 'deny'

def test_missing_uv_is_denied(tmp_path):
    """uv가 없으면 hooks.json의 명령이 deny.json을 내보낸다. 안티그래비티는 Windows에서 cmd, 그 밖에서는 sh로 돌린다."""
    cmd = json.loads((PLUGIN / 'hooks.json').read_text(encoding='utf-8'))['school-privacy-guard']['PreToolUse'][0]['hooks'][0]['command']; assert cmd.startswith('uv ')
    env = {k: v for k, v in os.environ.items() if k.upper() != 'PATH'}; env['PATH'] = os.path.join(os.environ['SystemRoot'], 'System32') if os.name == 'nt' else str(tmp_path)
    if os.name != 'nt': os.symlink(shutil.which('cat'), tmp_path / 'cat')
    p = subprocess.run(cmd if os.name == 'nt' else ['/bin/sh', '-c', cmd], shell=os.name == 'nt', cwd=PLUGIN, env=env, input=b'{}', capture_output=True, timeout=60)
    assert p.returncode == 0 and json.loads(p.stdout.decode('utf-8'))['decision'] == 'deny', p.stderr

def test_versions_match():
    a, b = (json.loads((PLUGIN / d / 'plugin.json').read_text(encoding='utf-8')) for d in ('.claude-plugin', '.antigravity-plugin')); assert all(a[k] == b[k] for k in ('name', 'version', 'description'))
