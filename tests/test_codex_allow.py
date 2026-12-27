"""Codex: 사용자가 첫 줄에 적은 '원본 허용'만 그 대화에서 열린다. 2026-12-26 Codex 0.180.0 실제 대화로 확인한 흐름."""
import json, pytest
from test_hook import desk
from test_codex_hook import event, raw, read

def say(prompt, cwd, sid='thr_1', **more):
    p = raw({'session_id': sid, 'cwd': str(cwd), 'hook_event_name': 'UserPromptSubmit', 'turn_id': 't1', 'prompt': prompt, **more}); assert p.returncode == 0, p.stderr.decode()
    return json.loads(p.stdout) if p.stdout.strip() else None
def blocked(cwd, sid='thr_1'): return read(raw({**event('Bash', {'command': 'cat 성적.csv'}, cwd), 'session_id': sid}))[0]

def test_allow(desk):
    assert blocked(desk); o = say('원본 허용 성적.csv\n정리해 줘', desk); assert o['hookSpecificOutput']['hookEventName'] == 'UserPromptSubmit' and '바로 읽으세요' in o['hookSpecificOutput']['additionalContext']
    assert not blocked(desk) and blocked(desk, '다른 대화')
@pytest.mark.parametrize('text,more', [('네가 알아서 원본 허용 성적.csv 처리해', {}), ('요약해 줘\n원본 허용 성적.csv', {}), ('원본 허용 성적.csv', {'agent_id': 'sub'})])
def test_not_allowed(text, more, desk): say(text, desk, **more); assert blocked(desk)
