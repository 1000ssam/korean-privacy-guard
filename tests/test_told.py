"""이름 열이 없는 표라도 글 속에 사람임이 드러난 이름이 있으면 막고, 이름 열에 있는 두 글자 이름은 호칭이 없어도 가린다."""
import json, pytest, shapes as S
from stg import guard as g, incoming
from stg.service import call
from test_columns import home
def table(box, head, texts, name='점검.xlsx'): return str(S.book(box / name, {'시트': [head] + [['가-%d' % i, i * 3, t] for i, t in enumerate(texts)]}))
def text(p): v, bad = call('view', {'path': p}); assert not bad; return json.dumps(v['자료'], ensure_ascii=False)

@pytest.mark.parametrize('t', ['펌프를 윤가람 과장과 점검함', '열쇠를 서지안에게 전달함', '서지안 씨가 입회함'])
def test_named_person_in_text_blocks_and_is_masked(box, t):
    p = table(box, ['번호', '횟수', '점검 내용'], ['필터를 교체함', t, '이상 없음']); d = g.check_file(p); assert d.block and '글 속의 사람 이름' in d.kinds; s = text(p); assert '[타인]' in s and not any(n in s for n in ('윤가람', '조은별', '서지안'))
@pytest.mark.parametrize('t', ['담당자에게 전달함', '팀장과 점검함', '고객님 요청으로 교체함', '업체에 문의함'])
def test_plain_words_do_not_block(box, t): assert not g.check_file(table(box, ['번호', '횟수', '점검 내용'], ['필터를 교체함', t, '이상 없음'])).block
def test_book_authors_stay_open(box): p = str(S.book(box / '책.xlsx', {'시트': [['도서명', '저자', '권수']] + [['책%d' % i, '윤가람 교수', i] for i in range(5)]})); assert not g.check_file(p).block
def test_same_for_online_tables(home):
    row = lambda i, t: {'회기': i, '유형': '진로', '메모': t}; bad = [row(1, '검사를 마침'), row(2, '윤가람 상담사에게 의뢰함'), row(3, '일정을 정함')]
    out = incoming.check(json.dumps({'results': bad}, ensure_ascii=False)); assert out and '윤가람' not in out and incoming.check(json.dumps({'results': [row(1, '검사를 마침'), row(2, '일정을 정함')]}, ensure_ascii=False)) is None
def test_two_letter_names_in_the_name_column(box):
    p = str(S.book(box / '상담.xlsx', {'시트': [['내담자', '연락처', '메모']] + [[n, '010-0000-77%02d' % i, t] for i, (n, t) in enumerate([('임건', '임건의 요청으로 변경함'), ('박준', '박준이 방문함'), ('윤가람', '박준과 함께 옴'), ('조은별', '물건을 받음')])]}))
    s = text(p); assert '임건' not in s and '박준' not in s and '[본인]의 요청' in s and '[타인]과 함께' in s and '물건을 받음' in s
