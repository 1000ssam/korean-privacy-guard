"""열 허용: 규칙이 잘못 가린 열 하나만 사용자가 연다. 그리고 사전에 없는 열 이름을 보여 주는 조건."""
import io, json, os, subprocess, sys, pytest, shapes as S
from conftest import PLUGIN
from stg import allow, guard as G
from stg.service import call
ISLE = [['섬이름', '면적', '관리자 연락처', '비고'], ['은빛도', 12.3, '010-0000-1201', '선착장 있음'], ['솔바람도', 3.1, '010-0000-1202', '등대 있음'], ['하늘섬', 8.8, '010-0000-1203', '무인도'], ['구름도', 1.2, '010-0000-1204', '선착장 있음']]
@pytest.fixture
def home(tmp_path, monkeypatch): h = tmp_path / '집'; h.mkdir(); monkeypatch.setenv('HOME', str(h)); monkeypatch.setenv('USERPROFILE', str(h)); return h
@pytest.fixture
def isle(box, home): return str(S.book(box / '섬현황.xlsx', {'표': ISLE}))
def see(p): v, bad = call('view', {'path': p}); assert not bad, v; return json.dumps(v, ensure_ascii=False)
def permit(session, say, box):
    p, cols, notes = allow.decide_columns(say, str(box))
    if cols: allow.remember_columns(session, p, cols)
    return cols, notes

def test_only_that_column_opens_and_only_in_that_conversation(isle, box):
    assert '은빛도' not in see(isle) and '섬이름' in json.dumps(call('schema', {'path': isle})[0], ensure_ascii=False)
    cols, notes = permit('가', '열 허용 섬현황.xlsx 섬이름\n면적 순으로 보여 줘', box); assert cols and '볼 수 있습니다' in notes[0] and '은빛도' not in see(isle)
    allow.grant(allow.columns_of('가'), {'path': isle}, str(box)); t = see(isle); assert '은빛도' in t and '010-0000' not in t
    allow.grant(allow.columns_of('나'), {'path': isle}, str(box)); assert '은빛도' not in see(isle)
    assert G.check_file(isle).block
def test_permission_follows_results_of_the_same_file(isle, box):
    permit('가', '열 허용 섬현황.xlsx 섬이름', box); d = box / '섬현황_결과'; d.mkdir(); q = str(S.book(d / '정렬.xlsx', {'표': ISLE})); w = str(S.book(box / '섬현황_작성본.xlsx', {'표': ISLE})); o = str(S.book(box / '다른파일.xlsx', {'표': ISLE}))
    for p, seen in ((q, True), (w, True), (o, False)): allow.grant(allow.columns_of('가'), {'path': p}, str(box)); assert ('은빛도' in see(p)) == seen, p
def test_expired_grant_is_ignored(isle, box, monkeypatch):
    permit('가', '열 허용 섬현황.xlsx 섬이름', box); allow.grant(allow.columns_of('가'), {'path': isle}, str(box)); now = allow.time.time(); monkeypatch.setattr(allow.time, 'time', lambda: now + 200); assert '은빛도' not in see(isle)
@pytest.mark.parametrize('say, word', [('열 허용 섬현황.xlsx 없는열', '찾지 못했습니다'), ('열 허용 섬현황.xlsx', '찾지 못했습니다'), ('열 허용 없는파일.xlsx 섬이름', '찾지 못했습니다')])
def test_wrong_requests_say_why(isle, box, say, word): cols, notes = permit('가', say, box); assert not cols and word in notes[0]
def test_phrase_counts_only_on_the_first_line(isle, box): assert allow.decide_columns('정리해 줘\n열 허용 섬현황.xlsx 섬이름', str(box)) == (None, [], [])
def test_fixed_numbers_never_open(box, home):
    p = str(S.book(box / 'a.xlsx', {'표': [['성명', '여권번호', '구역']] + [[n, 'M1%d2A45%d1' % (i, i), '가'] for i, n in enumerate(['윤가람', '조은별', '한도윤', '서지안'])]})); cols, notes = permit('가', '열 허용 a.xlsx 여권번호', box); assert not cols and '열지 않습니다' in notes[0]
def test_claude_hook_end_to_end(isle, box, tmp_path):
    env = {**os.environ, 'STG_STATE_DIR': str(tmp_path / '상태')}; (tmp_path / '상태').mkdir()
    def hook(d): r = subprocess.run([sys.executable, str(PLUGIN / 'adapters/claude_hook.py')], input=json.dumps({'cwd': str(box), 'session_id': 's1', **d}).encode(), capture_output=True, env=env); assert r.returncode == 0; return r.stdout.decode()
    assert '열 보기를 허용' in json.loads(hook({'hook_event_name': 'UserPromptSubmit', 'prompt': '열 허용 섬현황.xlsx 섬이름\n보여 줘'}))['hookSpecificOutput']['additionalContext']
    hook({'hook_event_name': 'PreToolUse', 'tool_name': 'mcp__plugin_korean-privacy-guard_table__view', 'tool_input': {'path': isle}}); assert '은빛도' in see(isle)

@pytest.mark.parametrize('head, shown', [('정비등급구분', True), ('아이템코드', True), ('섬이름', True), ('윤가람 관찰', False), ('조은별점수', False), ('010-0000-1234', False), ('Maria Lopez', False)])
def test_unknown_titles(head, shown, box):
    rows = [['성명', '점수', head, '비고']] + [[n, 70 + i, 'x%d' % i, '확인함'] for i, n in enumerate(['한도윤', '서지안', '문태오', '배수아'])]; t = json.dumps(call('schema', {'path': str(S.book(box / 'a.xlsx', {'표': rows}))})[0], ensure_ascii=False); assert (head in t) == shown

@pytest.mark.parametrize('say, ok', [('섬이름 허용', True), ('섬이름 허용해 줘', True), ('섬이름 열 허용', True), ('열 허용 섬이름', True), ('섬이름은 허용', True), ('섬이름 허용\n면적 순으로 보여 줘', True),
    ('섬이름 허용하지 마', False), ('섬이름 허용 여부 열을 추가해 줘', False), ('이름 허용', False), ('면적 허용', False), ('허용', False), ('보여 줘\n섬이름 허용', False)])
def test_short_phrase(isle, box, say, ok):
    assert allow.decide_columns(say, str(box), '가')[1] == []           # 이 대화에서 연 파일이 없으면 알아듣지 않는다
    allow.seen('가', {'path': isle}, str(box)); p, cols, _ = allow.decide_columns(say, str(box), '가'); assert bool(cols) == ok and (p == isle if ok else True)
    assert allow.decide_columns(say, str(box), '나')[1] == []
def test_short_phrase_opens_two_columns(isle, box): allow.seen('가', {'path': isle}, str(box)); assert len(allow.decide_columns('섬이름, 관리자 연락처 허용', str(box), '가')[1]) == 2
@pytest.mark.parametrize('title, shown', [('섬이름', '섬이름'), ('부두이름', '부두이름'), ('선박 번호', '선박 번호'), ('윤가람이름', '모르는 이름'), ('김이름', '모르는 이름'), ('윤가람', '모르는 이름'), ('윤가람 번호', '□ 번호')])
def test_column_titles_shown_to_ai(title, shown):
    from stg.tables import title_label
    assert title_label(title)[0] == shown
