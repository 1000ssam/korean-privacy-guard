"""인터넷에서 가져온 표: 구글 시트·드라이브·노션·데이터베이스 결과 꼴마다 이름이 AI에게 가지 않고, 관계없는 결과는 그대로 둔다."""
import base64, json, os, pytest
import shapes as S
from conftest import raw_hook
from stg import incoming as I
from stg.service import call
from test_antigravity import raw as agy_raw, event as agy_event
from test_codex_hook import raw as cx_raw
ROWS = [['학번', '성명', '점수', '기록']] + [[a, b, str(60 + i), '토론에서 근거를 들어 말함'] for i, (a, b) in enumerate(zip(S.SID, S.NAMES))]
DICTS = [dict(zip(ROWS[0], r)) for r in ROWS[1:]]
def notion(r): return {'object': 'page', 'id': 'x', 'url': 'https://notion.so/x', 'properties': {'성명': {'id': 'title', 'type': 'title', 'title': [{'type': 'text', 'text': {'content': r[1]}, 'plain_text': r[1]}]}, '점수': {'type': 'number', 'number': int(r[2])}, '연락처': {'type': 'phone_number', 'phone_number': '010-1234-5678'}}}
def xlsx(box): p, *_ = S.plain(box); return base64.b64encode(p.read_bytes()).decode()
SHAPES = {
    '시트 값': lambda b: {'range': 'A1:D13', 'majorDimension': 'ROWS', 'values': ROWS},
    '시트 칸 자료': lambda b: {'sheets': [{'data': [{'rowData': [{'values': [{'formattedValue': c} for c in r]} for r in ROWS]}]}]},
    'MCP 글': lambda b: [{'type': 'text', 'text': json.dumps({'values': ROWS}, ensure_ascii=False)}],
    '노션 목록': lambda b: json.dumps({'object': 'list', 'results': [notion(r) for r in ROWS[1:]]}, ensure_ascii=False),
    '노션 한 쪽': lambda b: '<page url="u">\n<properties>\n{"성명":"%s","학번":"20301","연락처":"010-1234-5678"}\n</properties>\n본문</page>' % S.NAMES[0],
    '사전 목록': lambda b: {'rows': DICTS}, 'CSV': lambda b: '파일 내용:\n' + '\n'.join(','.join(r) for r in ROWS), '탭': lambda b: '\n'.join('\t'.join(r) for r in ROWS),
    '마크다운': lambda b: '아래 표입니다.\n\n| ' + ' |\n| '.join([' | '.join(ROWS[0]), '---|---|---|---'] + [' | '.join(r) for r in ROWS[1:]]) + ' |\n\n끝',
    'HTML': lambda b: '<p>표</p><table><tr>' + '</tr><tr>'.join(''.join('<td>%s</td>' % c for c in r) for r in ROWS) + '</tr></table>',
    'CSV base64': lambda b: {'content': base64.b64encode('\r\n'.join(','.join(r) for r in ROWS).encode('cp949')).decode(), 'mimeType': 'text/csv'},
    '엑셀 파일': lambda b: {'content': xlsx(b), 'title': '명단.xlsx'},
    'psql': lambda b: ' 학번 | 성명 | 점수\n------+------+----\n' + '\n'.join(' %s | %s | %s' % tuple(r[:3]) for r in ROWS[1:]) + '\n(12 rows)'}
FINE = {'평균': {'values': [['반', '국어'], ['1반', '71'], ['2반', '72'], ['3반', '73']]}, '글': '회의는 3시입니다. 김민준이 발표합니다.', '코드': 'const a = [1, 2, 3];\nif (a, b) { return; }\nfoo(a, b, c);', '검색': [{'type': 'text', 'text': json.dumps({'results': [{'title': '회의록', 'url': 'u1'}, {'title': '예산안', 'url': 'u2'}]}, ensure_ascii=False)}],
        '제품': json.dumps([{'품명': '노트북', '수량': 3}, {'품명': '프린터', '수량': 2}], ensure_ascii=False), '빈 값': '', '없음': None, '숫자': 7}

@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch): monkeypatch.setenv('HOME', str(tmp_path / 'home')); monkeypatch.setenv('USERPROFILE', str(tmp_path / 'home')); return tmp_path / 'home'

def clean(t): assert not [x for x in S.NAMES + S.SID + S.PH if x in t], t

@pytest.mark.parametrize('k', SHAPES)
def test_people_do_not_pass_and_work_goes_on(k, box, home):
    t = I.check(SHAPES[k](box)); assert t, k; clean(t); f = [l for l in t.splitlines() if l.startswith(str(home))]; assert f
    o, bad = call('view', {'path': f[0]}); assert not bad or k == '노션 한 쪽', o; clean(json.dumps(o, ensure_ascii=False))
    if k in ('시트 값', 'MCP 글', '사전 목록', 'CSV', '마크다운', 'HTML', '탭', 'CSV base64', '시트 칸 자료'): assert o['자료 줄 수'] == 12 and '토론에서' in json.dumps(o, ensure_ascii=False)

@pytest.mark.parametrize('k', FINE)
def test_others_untouched(k, home): assert I.check(FINE[k]) is None and not home.exists()

def test_what_is_looked_at():
    assert I.wanted('mcp__claude_ai_Google_Sheets__get_values') and I.wanted('mcp__claude_ai_Notion__notion-query') and not I.wanted('mcp__claude_ai_Gmail__search') and not I.wanted('mcp__slack__read')
    assert I.wanted('Bash', 'gws sheets get') and I.wanted('Bash', 'curl https://x/y.csv') and not I.wanted('Bash', 'git log') and not I.wanted('Bash', 'npm test')

def claude(tool, inp, res, sid='s', cwd='/tmp'):
    p = raw_hook({'hook_event_name': 'PostToolUse', 'tool_name': tool, 'tool_input': inp, 'tool_response': res, 'session_id': sid, 'cwd': cwd}); assert p.returncode == 0, p.stderr.decode()
    return json.loads(p.stdout)['hookSpecificOutput']['updatedToolOutput'] if p.stdout.strip() else None

def test_claude_keeps_shape_and_allows(box):
    sheet = [{'type': 'text', 'text': json.dumps({'values': ROWS}, ensure_ascii=False)}]; name = 'mcp__claude_ai_Google_Sheets__get_values'
    o = claude(name, {}, sheet); assert o[0]['type'] == 'text'; clean(json.dumps(o, ensure_ascii=False))
    b = claude('Bash', {'command': 'curl https://a/b.csv'}, {'stdout': '\n'.join(','.join(r) for r in ROWS), 'stderr': '', 'interrupted': False, 'isImage': False}); assert set(b) == {'stdout', 'stderr', 'interrupted', 'isImage'}; clean(b['stdout'])
    assert claude('Bash', {'command': 'ls'}, {'stdout': ','.join(S.NAMES), 'stderr': ''}) is None and claude('mcp__plugin_school-privacy-guard_table__view', {}, sheet) is None
    raw_hook({'hook_event_name': 'UserPromptSubmit', 'prompt': '원본 허용 클라우드\n보여 줘', 'session_id': 's', 'cwd': str(box)}); assert claude(name, {}, sheet) is None and claude(name, {}, sheet, 'other')

def test_antigravity_and_codex(box, tmp_path):
    text = json.dumps({'values': ROWS}, ensure_ascii=False); e = agy_event('call_mcp_tool', {'ServerName': 'gdrive', 'ToolName': 'read', 'Arguments': {}}, box); e.update(hookEventName='PostToolUse', result=text)
    o = json.loads(agy_raw(e).stdout); assert set(o) == {'overwriteResult'}; clean(o['overwriteResult']); assert json.loads(agy_raw({**e, 'lastUserInput': '원본 허용 클라우드'}).stdout) == {} and json.loads(agy_raw({**e, 'result': '안녕'}).stdout) == {}
    c = {'session_id': 'x', 'cwd': str(box), 'hook_event_name': 'PostToolUse', 'tool_name': 'mcp__sheets__get', 'tool_input': {}, 'tool_response': {'content': [{'type': 'text', 'text': text}]}}
    o = json.loads(cx_raw(c).stdout); assert o['decision'] == 'block'; clean(o['reason']); assert not cx_raw({**c, 'tool_response': {'content': []}}).stdout.strip()
