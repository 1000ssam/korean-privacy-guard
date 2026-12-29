"""사람을 가리키는 말 목록(roles.py)과 그 말이 값으로 쓰인 표."""
import pytest, shapes as S
from stg import guard as G, roles, words as W
from stg.people import PEOPLE
from stg.service import call
from stg.tables import header_kind

ABROAD = ['레 티 호아', '마리아 산토스', '소피아 킴', '사라 존슨', '바트바야르']
def view(box, rows):
    p = S.book(box / 'a.xlsx', {'표': rows}); v, bad = call('view', {'path': str(p)}); assert not bad, v
    return G.check_file(str(p)).block, str(v)

@pytest.mark.parametrize('head', ['학습자', '아동명', '입주민', '탑승객 이름', '봉사자명', '세입자'])
def test_foreign_names_under_a_word_for_people(head, box):
    block, v = view(box, [[head, '국적', '출석']] + [[n, c, '%d/16' % i] for i, (n, c) in enumerate(zip(ABROAD, ['베트남', '필리핀', '우즈베키스탄', '캐나다', '몽골']), 10)])
    assert block and not [n for n in ABROAD if n in v] and '베트남' in v
@pytest.mark.parametrize('head, kind', [('조합원번호', '개인별 번호'), ('이용자 관리번호', '개인별 번호'), ('접수번호', None), ('접수일자', None), ('투자', None), ('종자', None), ('식별자', None)])
def test_numbers_of_people_and_other_words(head, kind): assert header_kind(head) == kind
def test_member_number_in_a_table_with_one_person(box):
    v = view(box, [['조합원번호', '예금주', '출자금 계좌번호', '납입 출자금액'], ['CD-40918', '윤가람', '351-0000-4428-93', '500,000원']])[1]
    assert not [x for x in ('CD-40918', '윤가람', '351-0000') if x in v] and '500,000원' in v
def test_companies_and_things_under_such_words_stay(box):
    assert not view(box, [['행사명', '장소', '참여대상']] + [['행사 %d' % i, '%d층 강당' % i, x] for i, x in enumerate(['초등학생', '전 연령', '일반 시민', '초등학생', '성인'], 1)])[0]
def test_people_across_keep_other_rows(box):
    v = view(box, [['항목', '1조 조교', '2조 조교', '3조 조교'], ['성명', '윤가람', '조은별', '마이클 첸'], ['연락처', '010-0000-1301', '010-0000-1302', '010-0000-1303'], ['담당 과목', '물리실험', '화학실험', '생명과학'], ['지급 예정액', '480,000원', '520,000원', '440,000원']])[1]
    assert not [x for x in ('윤가람', '조은별', '마이클 첸', '010-0000') if x in v] and all(x in v for x in ('물리실험', '화학실험', '생명과학', '440,000원'))
def test_list_is_tidy():
    assert not roles.ALL & PEOPLE and all(len(w) > 1 for w in roles.ALL)
    assert not {'일자', '이자', '투자', '종자', '단원', '국민', '화주', '이재민'} & W.WHO
