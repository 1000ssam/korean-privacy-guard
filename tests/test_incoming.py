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
    assert claude('Bash', {'command': 'ls'}, {'stdout': ','.join(S.NAMES), 'stderr': ''}) is None and claude('mcp__plugin_korean-privacy-guard_table__view', {}, sheet) is None
    raw_hook({'hook_event_name': 'UserPromptSubmit', 'prompt': '원본 허용 클라우드\n보여 줘', 'session_id': 's', 'cwd': str(box)}); assert claude(name, {}, sheet) is None and claude(name, {}, sheet, 'other')

def test_antigravity_and_codex(box, tmp_path):
    text = json.dumps({'values': ROWS}, ensure_ascii=False); e = agy_event('call_mcp_tool', {'ServerName': 'gdrive', 'ToolName': 'read', 'Arguments': {}}, box); e.update(hookEventName='PostToolUse', result=text)
    o = json.loads(agy_raw(e).stdout); assert set(o) == {'overwriteResult'}; clean(o['overwriteResult']); assert json.loads(agy_raw({**e, 'lastUserInput': '원본 허용 클라우드'}).stdout) == {} and json.loads(agy_raw({**e, 'result': '안녕'}).stdout) == {}
    c = {'session_id': 'x', 'cwd': str(box), 'hook_event_name': 'PostToolUse', 'tool_name': 'mcp__sheets__get', 'tool_input': {}, 'tool_response': {'content': [{'type': 'text', 'text': text}]}}
    o = json.loads(cx_raw(c).stdout); assert o['decision'] == 'block'; clean(o['reason']); assert not cx_raw({**c, 'tool_response': {'content': []}}).stdout.strip()

# ---------- 진짜 구글·노션에서 받은 꼴(2026-12-27) ----------
REAL = [['신청인', '연락처', '구분', '점수', '내용'], ['윤가람', '010-0000-1234', '서류 접수', '72', '조은별과 함께 방문함'], ['조은별', '010-0000-5678', '상담', '81', '대신 접수함'], ['쩐 반 남', '010-0000-7890', '상담', '77', '통역을 요청함']]
def saved(t): return [l for l in t.splitlines() if l.endswith(('.csv', '.xlsx'))]
def test_cli_json_after_a_notice_is_one_table(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path))
    t = I.check({'stdout': 'Using keyring backend: file\n' + json.dumps({'majorDimension': 'ROWS', 'range': 'A1:E10', 'values': REAL}, ensure_ascii=False, indent=2)}); assert t and len(saved(t)) == 1
    v, bad = call('view', {'path': saved(t)[0]}); assert not bad and len(v['자료']) == 3 and set(v['열'].values()) == {'구분', '점수', '내용'}, v

def test_notion_rows_with_a_person_word_header(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path))
    rows = [{'url': 'https://app.notion.com/p/%d' % i, 'createdTime': '2026-12-27T04:54:00Z', '점수': r[3], '내용': r[4], '구분': r[2], '신청인': r[0]} for i, r in enumerate(REAL[1:])]
    t = I.check([{'type': 'text', 'text': json.dumps({'results': rows, 'has_more': False}, ensure_ascii=False)}]); assert t; v, bad = call('view', {'path': saved(t)[0]}); assert not bad and '신청인' not in v['열'].values() and len(v['자료']) == 3, v

FILES = {'files': [{'id': 'a%d' % i, 'title': t, 'mimeType': 'application/vnd.google-apps.spreadsheet', 'owner': 'someone@example.com', 'parentId': 'p', 'viewUrl': 'https://docs.google.com/x', 'modifiedTime': '2026-12-27T04:53:50Z'} for i, t in enumerate(['예산안', '접수 양식', '회의록'])]}
def test_file_list_is_not_blocked_by_its_owner():
    assert I.check(FILES) is None and I.check([{'type': 'text', 'text': json.dumps(FILES, ensure_ascii=False)}]) is None
    snip = json.loads(json.dumps(FILES)); snip['files'][0]['contentSnippet'] = '| ' + ' |\n| '.join(' | '.join(r) for r in REAL) + ' |'; assert I.check(snip)
def test_column_names_alone_pass(): assert I.check({'schema': [{'name': n} for n in REAL[0]]}) is None

@pytest.mark.parametrize('where', ['s/tool-results/x.txt', 'brain/a/.system_generated/steps/4/output.txt', 's/tool-results/x.json'])
def test_big_result_saved_by_the_agent_is_guarded(where, monkeypatch, tmp_path):
    from stg import guard as G
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path)); p = tmp_path / where; p.parent.mkdir(parents=True)
    p.write_text('Using keyring backend: file\n' + json.dumps({'values': REAL}, ensure_ascii=False, indent=2), encoding='utf-8'); d = G.check_file(str(p)); t = G.explain(d, {})
    assert d.block and len(saved(t)) == 1 and not call('view', {'path': saved(t)[0]})[1] and G.check_shell('cat "%s"' % p, str(tmp_path), 'cli.py', False).block; assert saved(G.explain(G.check_file(str(p)), {})) == saved(t)
    p.write_text('build ok\n' * 50, encoding='utf-8'); assert not G.check_file(str(p)).block; q = tmp_path / '설정.json'; q.write_text(json.dumps({'values': REAL}), encoding='utf-8'); assert not G.check_file(str(q)).block

def test_cut_output_keeps_whole_rows(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path)); s = 'notice\n' + json.dumps({'range': 'A1', 'values': REAL}, ensure_ascii=False, indent=2); t = I.check(s[:s.index('쩐 반 남') + 30])
    assert len(saved(t)) == 1; v, bad = call('view', {'path': saved(t)[0]}); assert not bad and len(v['자료']) == 2
def test_whole_output_is_read_from_the_saved_file(monkeypatch, tmp_path):
    s = 'notice\n' + json.dumps({'values': REAL}, ensure_ascii=False, indent=2); p = tmp_path / 'full.txt'; p.write_text(s, encoding='utf-8'); env = {**os.environ, 'HOME': str(tmp_path), 'USERPROFILE': str(tmp_path)}
    r = raw_hook({'hook_event_name': 'PostToolUse', 'tool_name': 'Bash', 'tool_input': {'command': 'gws sheets get'}, 'tool_response': {'stdout': s[:90], 'stderr': '', 'interrupted': False, 'persistedOutputPath': str(p)}, 'cwd': str(tmp_path), 'session_id': 't'}, env=env)
    t = json.loads(r.stdout)['hookSpecificOutput']['updatedToolOutput']['stdout']; assert len(saved(t)) == 1 and len(open(saved(t)[0], encoding='utf-8-sig').read().splitlines()) == 4 and '윤가람' not in t

def test_markdown_table_with_commas_is_one_table(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path))
    t = I.check('## Table\n| 신청인 | 이메일 | 금액 | 비고 |\n| :-: | :-: | :-: | :-: |\n| 윤가람 | ga\\_ram@example.com | 30,000 | 가\\|나 |\n| 조은별 | eun@example.com | 1,200,000 | |\n| 한도윤 | do@example.com | 20,000 | |\n\n### 끝\n')
    assert len(saved(t)) == 1; import csv; r = list(csv.reader(open(saved(t)[0], encoding='utf-8-sig'))); assert r[1] == ['윤가람', 'ga_ram@example.com', '30,000', '가|나'] and len(r) == 4

def test_notion_list_saves_single_csv(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path))
    t = I.check(SHAPES['노션 목록'](tmp_path)); assert t and len(saved(t)) == 1
    v, bad = call('view', {'path': saved(t)[0]}); assert not bad and v['자료 줄 수'] == 12, v

def test_middle_truncated_notion_json_is_blocked(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path))
    full = json.dumps({'object': 'list', 'results': [notion(r) for r in ROWS[1:]]}, ensure_ascii=False)
    cut = 'Command exited with code 0.\n\nCommand output:\n' + full[:600] + '\n<truncated 2000 of 3000 bytes from the middle of the output>\n' + full[-600:]
    t = I.check(cut); assert t and len(saved(t)) == 1; clean(t)
    # 단 1개 행의 properties 중간이 잘려 닫히지 않은 경우에도 막는다
    one = json.dumps({'object': 'list', 'results': [notion(ROWS[1])]}, ensure_ascii=False)
    t2 = I.check(one[:one.index('연락처') + 20]); assert t2; clean(t2)

def test_antigravity_truncated_output_reads_full_file(box, tmp_path):
    full = 'Command exited with code 0.\n\nCommand output:\n' + json.dumps({'object': 'list', 'results': [notion(r) for r in ROWS[1:]]}, ensure_ascii=False)
    out = tmp_path / 'brain' / 'c' / '.system_generated' / 'steps' / '174' / 'output.txt'; out.parent.mkdir(parents=True); out.write_text(full, encoding='utf-8')
    uri = out.as_uri()
    preview = f"The tool's output was truncated due to being too long. You can find the full output in a file at {uri}.\n\nHere is a preview with the middle of the output truncated:\n{full[:400]}\n<truncated 1000 of 2000 bytes from the middle of the output>\n{full[-400:]}"
    e = agy_event('run_command', {'CommandLine': 'node -e "notion.call()"'}, box); e.update(hookEventName='PostToolUse', result=preview)
    o = json.loads(agy_raw(e).stdout); assert set(o) == {'overwriteResult'}; clean(o['overwriteResult'])
    files = saved(o['overwriteResult']); assert len(files) == 1
    v, bad = call('view', {'path': files[0]}); assert not bad and v['자료 줄 수'] == 12, v

def test_truncated_google_sheets_rowdata_is_blocked(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path)); monkeypatch.setenv('USERPROFILE', str(tmp_path))
    full = json.dumps({'sheets': [{'properties': {'title': 'Sheet1'}, 'data': [{'rowData': [{'values': [{'formattedValue': c, 'userEnteredValue': {'stringValue': c}} for c in r]} for r in ROWS]}]}]}, ensure_ascii=False)
    for cut in (
        full[:int(len(full) * 0.45)],
        full[:900] + '\n<truncated 3000 bytes from the middle of the output>\n' + full[-900:],
        full[:full.index(S.SID[0]) + 3] + '\n<truncated 3000 bytes from the middle of the output>\n' + full[-900:],
    ):
        t = I.check(cut); assert t and len(saved(t)) == 1; clean(t)
    # 개인정보 없는 rowData 잘림은 여전히 통과
    fine = json.dumps({'sheets': [{'data': [{'rowData': [{'values': [{'formattedValue': c} for c in r]} for r in [['반', '국어'], ['1반', '71'], ['2반', '72'], ['3반', '73']]]}]}]}, ensure_ascii=False)
    assert I.check(fine[:len(fine) - 40]) is None
