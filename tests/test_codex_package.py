"""Codex용 폴더 만들기, 훅 등록 명령, MCP 등록 명령, 예시 설정. 설치는 하지 않고 적힌 명령을 그대로 돌려 본다."""
import json, os, re, shutil, subprocess, sys, tomllib, pytest
import shapes as S
from conftest import PLUGIN
from test_codex_hook import event
CODEX = PLUGIN.parent / 'codex'
sys.path.insert(0, str(CODEX))
import make_plugin
posix = pytest.mark.skipif(os.name == 'nt', reason='셸 문법을 쓰는 명령은 Mac·Linux·WSL용')
os.environ['UV_PYTHON_DOWNLOADS'] = 'never'                        # 시험이 사용자 폴더에 파이썬을 설치하지 않게 한다. 다른 곳의 파이썬은 UV_PYTHON_INSTALL_DIR로 알려 준다
ready = bool(shutil.which('uv')) and subprocess.run(['uv', 'python', 'find', '--no-project', '--managed-python', '3.12'], capture_output=True).returncode == 0
uv = pytest.mark.skipif(not ready, reason='uv와 uv로 받은 파이썬 3.12 필요')

@pytest.fixture
def out(tmp_path): d = tmp_path / '받은 폴더'; make_plugin.make(d); return d
@pytest.fixture
def root(out): return out / 'plugins' / 'school-privacy-guard'
load = lambda p: json.loads(p.read_text(encoding='utf-8'))
handler = lambda root: load(root / 'hooks' / 'hooks.json')['hooks']['PreToolUse'][0]

def test_layout(out, root):
    m = load(out / '.agents/plugins/marketplace.json'); e = m['plugins'][0]; assert (out / e['source']['path']).resolve() == root and e['source']['path'].startswith('./') and {'installation', 'authentication'} <= set(e['policy']) and e['category']
    p = load(root / 'plugin.json'); assert p['name'] == e['name'] and (root / p['extensions']['com.openai']['hooks']).is_file()
    from stg import VERSION
    assert p['version'] == load(PLUGIN / '.claude-plugin/plugin.json')['version'] and p['version'].startswith(VERSION)
    for f in ('server.py', 'cli.py', 'tools.json', 'stg/guard.py', 'stg/legacy.py', 'adapters/codex_hook.py', 'mcp.json'): assert (root / f).is_file(), f
    assert not list(root.rglob('claude_hook.py')) and not list(root.rglob('__pycache__')) and not (root / '.claude-plugin').exists()
    for f in ('plugin.json', 'mcp.json', 'hooks/hooks.json', 'skills/read-school-excel-csv/SKILL.md'): assert 'claude' not in (root / f).read_text(encoding='utf-8').lower(), f
    with pytest.raises(SystemExit): make_plugin.make(out)

def test_only_documented_hook_fields(root):
    h = load(root / 'hooks/hooks.json'); assert set(h) == {'description', 'hooks'} and set(h['hooks']) == {'PreToolUse', 'UserPromptSubmit', 'PostToolUse'}
    g = handler(root); assert set(g) == {'matcher', 'hooks'} and set(g['hooks'][0]) == {'type', 'command', 'commandWindows', 'timeout', 'statusMessage'}
    import codex_hook
    assert codex_hook.LIMIT < g['hooks'][0]['timeout']
    for n, want in (('Bash', 1), ('apply_patch', 1), ('mcp__fs__read', 1), ('update_plan', 0), ('spawn_agent', 0)): assert bool(re.search(g['matcher'], n)) == bool(want)

def fire(root, cmd, cwd, **env):
    e = {**os.environ, 'PLUGIN_ROOT': str(root), **env}
    return subprocess.run(['/bin/sh', '-c', handler(root)['hooks'][0]['command']], input=json.dumps(event('Bash', {'command': cmd}, cwd)).encode(), capture_output=True, timeout=120, env=e, cwd=cwd)

@posix
@uv
def test_registered_command(root, box):
    S.cp949(box); r = fire(root, 'cat 성적.csv', box); assert r.returncode == 0 and json.loads(r.stdout)['hookSpecificOutput']['permissionDecision'] == 'deny'
    r = fire(root, 'ls', box); assert (r.returncode, r.stdout) == (0, b'')

@posix
def test_missing_uv_blocks(root, box, tmp_path):
    """uv가 없거나 검사 파일이 깨지면 종료 코드 2와 까닭(표준 오류)으로 막는다."""
    r = fire(root, 'ls', box, PATH=str(tmp_path / '없음')); assert r.returncode == 2 and '막았습니다' in r.stderr.decode() and not r.stdout

@posix
@uv
def test_broken_hook_blocks(root, box):
    (root / 'adapters/codex_hook.py').write_text('def (', encoding='utf-8'); assert fire(root, 'ls', box).returncode == 2
    (root / 'adapters/codex_hook.py').unlink(); assert fire(root, 'ls', box).returncode == 2

@uv
def test_registered_mcp_server(root, box, tmp_path):
    S.cp949(box); m = load(root / 'mcp.json')['mcpServers']; assert list(m) == ['school_privacy']; c = m['school_privacy']; assert c['type'] == 'stdio'
    fill = lambda s: s.replace('${PLUGIN_ROOT}', str(root)).replace('${PLUGIN_DATA}', str(tmp_path / '자료'))
    msgs = [{'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'codex', 'version': '0'}}}, {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
            {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'view', 'arguments': {'path': str(box / '성적.csv')}}}]
    r = subprocess.run([c['command']] + [fill(a) for a in c['args']], input='\n'.join(json.dumps(x, ensure_ascii=False) for x in msgs).encode(), capture_output=True, timeout=120, env={**os.environ, **{k: fill(v) for k, v in c['env'].items()}}, cwd=root)
    a = [json.loads(x)['result'] for x in r.stdout.decode('utf-8').splitlines()]; import codex_hook
    assert {t['name'] for t in a[1]['tools']} == {'schema', 'view', 'run', 'write', 'save_original'} and all(codex_hook.OWN.fullmatch('mcp__school_privacy__' + t['name']) for t in a[1]['tools'])
    text = a[2]['content'][0]['text']; assert not a[2]['isError'] and '판본' in text and not any(n in text for n in S.NAMES + S.SID)

def test_windows_command(root):
    """Windows의 Codex는 훅을 PowerShell로 돌리고 ${PLUGIN_ROOT}를 바꿔 준다(2026-12-26 데스크톱 앱에 든 엔진 0.180.0-alpha로 확인). 검사가 못 돌면 종료 번호 2로 막는다."""
    h = load(root / 'hooks/hooks.json')['hooks']
    for ev in ('PreToolUse', 'PostToolUse'): w = h[ev][0]['hooks'][0]['commandWindows']; assert w.startswith('try { uv ') and '"${PLUGIN_ROOT}/adapters/codex_hook.py"' in w and 'exit 2 }' in w and '||' not in w and '%' not in w
