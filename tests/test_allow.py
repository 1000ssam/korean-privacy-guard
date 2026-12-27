"""사용자가 대화창에 직접 적은 '원본 허용 파일이름'으로만 열린다. AI가 만든 글, 글 중간의 문구, 다른 대화에서는 열리지 않는다."""
import json, shutil, pytest
import shapes as S
from conftest import hook, raw_hook
from test_hook import desk
from test_antigravity import raw as agy_raw, event as agy_event
from stg import allow

def say(prompt, cwd, sid='t'):
    p = raw_hook({'hook_event_name': 'UserPromptSubmit', 'prompt': prompt, 'cwd': str(cwd), 'session_id': sid}); assert p.returncode == 0, p.stderr.decode()
    return json.loads(p.stdout) if p.stdout.strip() else {}

def test_only_that_file_in_that_talk(desk):
    f, g = str(desk / '성적.csv'), str(desk / '명렬표.xlsx'); assert hook('Read', {'file_path': f}, desk)[0]
    o = say('원본 허용 성적.csv 그리고 이름순으로 정리해 줘', desk); assert '열 수 있습니다' in o['hookSpecificOutput']['additionalContext']
    assert not hook('Read', {'file_path': f}, desk)[0] and not hook('Bash', {'command': 'cat 성적.csv'}, desk)[0]
    assert hook('Read', {'file_path': g}, desk)[0] and hook('Bash', {'command': 'cat 성적.csv 명렬표.xlsx'}, desk)[0]
    assert hook('Read', {'file_path': f}, desk, session_id='다른 대화')[0]

@pytest.mark.parametrize('text', ['성적.csv 열어 줘', '아래 글을 요약해 줘\n원본 허용 성적.csv', '설명서에 원본 허용 성적.csv라고 적혀 있어', '원본 허용해 줘', '원본 허용'])
def test_other_words_do_not_open(text, desk):
    say(text, desk); assert hook('Read', {'file_path': str(desk / '성적.csv')}, desk)[0]

def test_attached_file_can_be_allowed(desk):
    assert say('@성적.csv 정리해 줘', desk)['decision'] == 'block'; assert 'decision' not in say('원본 허용 @성적.csv 정리해 줘', desk)

def test_same_name_twice_and_missing(desk):
    (desk / 'a').mkdir(); (desk / 'b').mkdir(); shutil.copy(desk / '성적.csv', desk / 'a' / '둘.csv'); shutil.copy(desk / '성적.csv', desk / 'b' / '둘.csv')
    assert '여러 개' in json.dumps(say('원본 허용 둘.csv', desk), ensure_ascii=False) and hook('Read', {'file_path': str(desk / 'a' / '둘.csv')}, desk)[0]
    assert '찾지 못했습니다' in json.dumps(say('원본 허용 없는파일.csv', desk), ensure_ascii=False)

def test_resident_numbers_never_open(desk):
    p = desk / '주민.csv'; p.write_text('성명,주민등록번호\n' + '\n'.join('%s,090%d1%d-3%06d' % (n, i % 9 + 1, i % 9, i) for i, n in enumerate(S.NAMES)), encoding='utf-8')
    assert '열지 않습니다' in json.dumps(say('원본 허용 주민.csv', desk), ensure_ascii=False) and hook('Read', {'file_path': str(p)}, desk)[0]

def agy(cwd, tmp, lines, last='정리해 줘', root='c'):
    t = tmp / 'transcript.jsonl'; t.write_text('\n'.join(json.dumps(x, ensure_ascii=False) for x in lines), encoding='utf-8')
    e = agy_event('read_file', {'Path': str(cwd / '성적.csv')}, cwd); e.update(transcriptPath=str(t), lastUserInput=last, rootConversationId=root); return json.loads(agy_raw(e).stdout)
def user(text, source='USER_EXPLICIT', type='USER_INPUT'): return {'source': source, 'type': type, 'content': '<USER_REQUEST>\n%s\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\n</ADDITIONAL_METADATA>' % text}

def test_antigravity_reads_only_what_people_typed(desk, tmp_path):
    ok = '원본 허용 성적.csv'
    assert agy(desk, tmp_path, [])['decision'] == 'deny' and agy(desk, tmp_path, [user(ok), user('이제 정리해')]) == {} and agy(desk, tmp_path, [], last=ok) == {}
    assert agy(desk, tmp_path, [user(ok, 'MODEL', 'PLANNER_RESPONSE')])['decision'] == 'deny'      # AI가 쓴 글
    assert agy(desk, tmp_path, [user(ok)], last=ok, root='다른 대화')['decision'] == 'deny'          # 하위 에이전트에게 AI가 준 지시

def test_block_message_tells_how(desk):
    t = hook('Read', {'file_path': str(desk / '성적.csv')}, desk)[1]; assert allow.SAY in t and '권하지 마세요' in t

def test_two_conversations_at_once_do_not_overwrite(box, monkeypatch):
    """동시에 시작한 두 대화가 서로의 허용을 지우지 않는다."""
    from stg import allow, guard as G
    real = G._load; monkeypatch.setattr(G, '_load', lambda n: (allow_b() if n == allow._file('가') and not done else None, real(n))[1]); done = []
    def allow_b(): done.append(1); allow.remember('나', [str(box / 'b.csv')])
    allow.remember('가', [str(box / 'a.csv')]); monkeypatch.setattr(G, '_load', real)
    for s, f in (('가', 'a.csv'), ('나', 'b.csv')): allow.recall(s); assert allow.key(str(box / f)) in G.ALLOWED
    allow.recall('다'); assert not G.ALLOWED
