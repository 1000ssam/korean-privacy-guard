"""칸 안에서 줄이 나뉜 값: 원래 글, 붙인 글, 띄운 글을 모두 본다. 이름과 번호는 모두 지어낸 것이다."""
import json, pytest, shapes as S
from stg import glue, guard as G
from stg.service import call
from stg.tables import PAT, scrub

def look(box, rows):
    p = S.book(box / 'a.xlsx', {'표': rows}); v, bad = call('view', {'path': str(p)}); assert not bad, v
    return G.check_file(str(p)).block, v, json.dumps(v, ensure_ascii=False)

@pytest.mark.parametrize('head, mail', [('연락처', '이메일'), ('번호 안내', '회신처')])
def test_broken_numbers_and_mails(head, mail, box):
    block, v, text = look(box, [['부서', head, mail, '비고']] + [['%d팀' % i, '010-\n0000-\n120%d' % i, 'user%d@\nexample.com' % i, '확인\n완료'] for i in range(1, 5)])
    assert block and '0000' not in text and 'user' not in text and '확인\\n완료' in text
@pytest.mark.parametrize('name, seen', [('윤가\n람', '윤가람'), ('조\n은별', '조은별'), ('마이클\n존슨', '마이클 존슨'), ('PYO\nDAEHAN', 'PYO DAEHAN'), ('한도윤\n서지안', '서지안')])
def test_broken_names_are_found_in_other_cells(name, seen, box):
    _, v, text = look(box, [['성명', '연락처', '기록'], [name, '010-0000-1201', '접수함'], ['최보미', '010-0000-1202', seen + ' 자료를 전달하고 확인함']])
    assert seen not in text and '자료를 전달하고 확인함' in text
def test_name_broken_inside_a_sentence(box):
    _, v, text = look(box, [['성명', '연락처', '기록'], ['윤가람', '010-0000-1201', '접수함'], ['최보미', '010-0000-1202', '오후에 윤가\n람 자료를 전달함']]); assert '윤가' not in text and '자료를 전달함' in text
@pytest.mark.parametrize('text', ['총무팀\n기획팀', '2026-\n11-03', '수량 10\n단가 1111\n합계 11110', '1팀\n2026-11-03'])
def test_other_broken_text_stays(text): assert scrub(text) == text
def test_text_around_a_broken_number_stays(): assert scrub('담당 1팀\n010-0000-\n1201로 연락\n바람') == '담당 1팀\n[전화번호]로 연락\n바람' and scrub('garam@\nexample.com 문의') == '[이메일] 문의'
def test_two_numbers_in_one_cell(): assert scrub('010-0000-1201\n010-0000-1202') == '[전화번호]\n[전화번호]'
def test_marks_end(): assert glue.marks('가\n나', PAT) == '가\n나'
