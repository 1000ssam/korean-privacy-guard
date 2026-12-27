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

@pytest.mark.parametrize('head, vals', [('직번', ['F2003-11%d' % i for i in range(10, 15)]), ('모임 ID', ['ga_ram7', 'eunbyul.c', '@doyoon', 'jian_s', 'taeo99']), ('Passenger Name', ['YOON/GARAM', 'TANAKA/HARU MR', 'CHO/EUNBYEOL', 'HAN/DOYUN', 'SEO/JIAN']),
    ('점검한 쪽', ['담당 윤가람', '담당 조은별', '담당 한도윤', '담당 서지안', '담당 배수아']), ('타는 곳', ['경기 가상시 나래구 하늘로 %d 정문' % i for i in range(11, 16)])])
def test_less_common_columns_are_dropped(head, vals, box):
    rows = [['성명', head, '구역']] + [[n, v, '가-%d' % i] for i, (n, v) in enumerate(zip(['윤가람', '조은별', '한도윤', '서지안', '배수아'], vals))]
    v, bad = call('view', {'path': str(S.book(box / 'a.xlsx', {'표': rows}))}); assert not bad and not [x for x in vals if x in str(v)] and '가-1' in str(v)
@pytest.mark.parametrize('rows', [[['센서 ID', '값']] + [['temp_%d' % i, i] for i in range(6)], [['장비명', '서버 ID', '용량']] + [['저장장치%d' % i, 'node-%d' % i, i] for i in range(6)], [['점검 상태', '수량']] + [['확인 완료', i] for i in range(6)], [['시설', '주소']] + [['가상도서관%d' % i, '경기 가상시 나래구 하늘로 %d' % i] for i in range(10, 16)]])
def test_tables_about_things_stay_open(rows, box): assert not G.check_file(str(S.book(box / 'a.xlsx', {'표': rows}))).block

@pytest.mark.parametrize('head, vals', [('차주', ['가순옥', '라은비', '형준기', '감동혁', '두예지']), ('별칭(실명)', ['별이(윤가람)', '콩이(조은별)', '토리(한도윤)', '달이(서지안)', '솔이(배수아)']), ('맡은 직원 사번', ['S20417', 'S20417', 'S20418', 'S20418', 'S20417']), ('세대 동호', ['201-1203', '202-0504', '203-1701', '201-0302', '202-1105']), ('맡은 이', ['윤가람 T', '조은별 T', '한도윤 T', '서지안 T', '배수아 T'])])
def test_name_shaped_columns_in_people_tables(head, vals, box):
    rows = [['성명', '연락처', head, '구역']] + [[n, '010-0000-%d' % (1300 + i), v, '가-%d' % i] for i, (n, v) in enumerate(zip(['윤서진', '조하늘', '한보람', '서유림', '배나래'], vals))]
    v, bad = call('view', {'path': str(S.book(box / 'a.xlsx', {'표': rows}))}); assert not bad and not [x for x in vals if x in str(v)] and '가-1' in str(v)
@pytest.mark.parametrize('head, vals', [('세목', ['양도세', '상속세', '증여세', '취득세', '재산세']), ('직급', ['소방경', '소방위', '소방장', '소방교', '소방경'])])
def test_other_three_letter_columns_stay(head, vals, box):
    rows = [['성명', '연락처', head]] + [[n, '010-0000-%d' % (1300 + i), v] for i, (n, v) in enumerate(zip(['윤서진', '조하늘', '한보람', '서유림', '배나래'], vals))]
    v, bad = call('view', {'path': str(S.book(box / 'a.xlsx', {'표': rows}))}); assert not bad and vals[0] in str(v['자료'])

def test_names_of_the_dead_and_due_dates(box):
    p = S.book(box / '상속.xlsx', {'S': [['피상속인', '관계', '비고'], ['故 윤가람', '장남', '윤가람 명의 토지'], ['故 조은별', '차녀', '서류 보완'], ['故 한도윤', '장남', '조은별 씨 통장']]})
    v, bad = call('view', {'path': str(p)}); assert not bad and not any(n in str(v) for n in ('윤가람', '조은별', '한도윤')), v
    assert header_kind('출산예정일') == '생년월일' and header_kind('출하예정일') is None
