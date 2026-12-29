import json, os, subprocess, sys
from pathlib import Path
import pytest
PLUGIN = Path(__file__).resolve().parents[1] / 'plugin'
sys.path.insert(0, str(PLUGIN)); sys.dont_write_bytecode = True

@pytest.fixture(autouse=True)
def state(tmp_path_factory, monkeypatch):
    monkeypatch.setenv('STG_STATE_DIR', str(tmp_path_factory.mktemp('state'))); monkeypatch.setenv('KOREAN_PRIVACY_GUARD_NO_UPDATE_CHECK', '1')      # 시험 중에는 인터넷에 접속하지 않는다

@pytest.fixture
def box(tmp_path):
    """한글과 공백이 든 작업 폴더"""
    d = tmp_path / '2학년 3반 자료'; d.mkdir(); return d

def raw_hook(payload, **kw):
    return subprocess.run([sys.executable, str(PLUGIN / 'adapters' / 'claude_hook.py')], input=payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode(), capture_output=True, timeout=90, **kw)

def hook(tool, inp, cwd, event='PreToolUse', **more):
    """훅을 실제 프로세스로 돌린다: (막았는지, 안내문)"""
    p = raw_hook({'hook_event_name': event, 'tool_name': tool, 'tool_input': inp, 'cwd': str(cwd), 'session_id': 't', **more})
    assert p.returncode == 0, p.stderr.decode()
    if not p.stdout.strip(): return False, ''
    o = json.loads(p.stdout)
    if event == 'UserPromptSubmit': return o['decision'] == 'block', o['reason']
    o = o['hookSpecificOutput']; assert o['hookEventName'] == event and o['permissionDecision'] == 'deny'
    return True, o['permissionDecisionReason']
