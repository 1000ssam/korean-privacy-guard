"""이름 뒤의 직함과 사람에게만 붙는 조사, 여권·면허·계좌 번호."""
import pytest, shapes as S
from stg import allow, guard as G
from stg.service import call
from stg.known import Known
from stg.tables import scrub, header_kind
OUT = Known([])
@pytest.mark.parametrize('text', ['윤가람 영양사께 전달', '윤가람 전문상담교사 면담', '윤가람 늘봄행정실무사 확인', '윤가람 서기관 결재', '윤가람 계장이 처리', '윤가람 기사님 방문', '윤가람에게 전달', '윤가람한테서 받음', '윤가람께서 말씀',
    '황보가람 님 방문', '윤가 님 방문'.replace('윤가', '윤현'), '가람 씨 방문', '메이링 씨 방문', 'John 님 방문'])
def test_strangers_with_a_mark_are_hidden(text): o = OUT.hide(text, set()); assert o.startswith('[타인]') and o != text, o
@pytest.mark.parametrize('text', ['담당자에게 전달', '신청인에게 안내', '단체에게 요청', '사모님 방문', '고객님 문의', '하나님', '대표적 사례', '정기적 대표 회의', '인사혁신처장 통보', '김해시장 방문', '이사회 개최', '주사기 구입', '감사합니다', '우수한 교사들이 참여', '수박 씨 제거', '윤가람이 방문', '윤가람 방문'])
def test_other_words_stay(text): assert OUT.hide(text, set()) == text
def test_common_word_names_with_person_particle(box):
    rows = [['성명', '점수', '내용'], ['박지원', 70, '지원에게 전달'], ['왕메이링', 71, '메이링이 방문'], ['허준', 72, '허준에게 전달'], ['윤가람', 73, '예산 지원에 필요함'], ['조은별', 74, '지원한테 물어봄']]
    v, bad = call('view', {'path': str(S.book(box / 'a.xlsx', {'표': rows}))}); assert not bad and [r[-1] for r in v['자료']] == ['[본인]에게 전달', '[본인]이 방문', '[본인]에게 전달', '예산 지원에 필요함', '[타인]한테 물어봄']
@pytest.mark.parametrize('text, want', [('여권 M12345678 확인', '여권 [여권번호] 확인'), ('M123A4567 확인', '[여권번호] 확인'), ('여권번호: S12345678', '여권번호: [여권번호]'), ('11-20-123456-01 갱신', '[면허번호] 갱신'), ('면허번호 112012345601', '면허번호 [면허번호]'),
    ('계좌 110-123-456789 입금', '계좌 [계좌] 입금'), ('문서 M20261227 참고', None), ('접수 99-20-123456-01', None), ('면허 취득 2020-01-02', None), ('계좌 개설 2026-12-27', None), ('모델 AM12345678', None)])
def test_numbers(text, want): assert scrub(text) == (want or text)
@pytest.mark.parametrize('head, val', [('여권번호', 'M1%02dA45%02d'), ('운전면허번호', '11-20-1234%02d-%02d')])
def test_fixed_numbers_stay_closed_even_when_allowed(head, val, box):
    p = S.book(box / 'a.xlsx', {'표': [['구역', head, '비고']] + [['가-%d' % i, val % (i, i), '확인함'] for i in range(10, 16)]}); d = G.check_file(str(p)); assert d.block and header_kind(head) in d.kinds
    ok, notes = allow.decide('원본 허용 a.xlsx\n보여 줘', str(box)); assert not ok and '허용해도' in notes[0]
    v, bad = call('view', {'path': str(p)}); assert not bad and '확인함' in str(v) and (val % (10, 10)) not in str(v)
def test_product_numbers_are_not_passports(box):
    p = S.book(box / 'a.xlsx', {'표': [['제품번호', '수량', '규격']] + [['M123456%02d' % i, i, '중형'] for i in range(10, 18)]}); assert not G.check_file(str(p)).block
