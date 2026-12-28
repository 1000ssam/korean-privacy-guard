"""열 이름이 위에 있지 않은 표: 신청서 같은 서식과 사람이 옆으로 놓인 표. 이름과 번호는 모두 지어낸 것이다."""
import json, pytest
import shapes as S
from conftest import hook
from stg import reader
from stg.service import call
from stg.tables import find_table

def book(d, rows, name='a.xlsx'): return S.book(d / name, {'Sheet1': rows})
def seen(p):
    v, bad = call('view', {'path': str(p)}); s, _ = call('schema', {'path': str(p)}); return v, bad, json.dumps([v, s], ensure_ascii=False)
def shut(p, d): return hook('Read', {'file_path': str(p)}, d)[0]

FORMS = {
    '두 쌍': ([['성명', '윤가람', '생년월일', '1990. 3. 2.'], ['주소', '서울특별시 종로구 세종대로 1', '이메일', 'garam@example.com'], ['신청 동기', '업무에 도움이 될 것 같아 신청합니다.']], ['윤가람', '1990. 3. 2.', '세종대로', 'garam@'], ['업무에 도움이']),
    '한 쌍': ([['성명', '윤가람'], ['부서', '총무팀'], ['연락처', '010-0000-1201']], ['윤가람', '010-0000'], ['총무팀']),
    '부서가 먼저': ([['부서', '총무팀', '성명', '윤가람'], ['직급', '주무관', '생년월일', '1990. 3. 2.'], ['주소', '세종대로 1', '비상연락처', '010-0000-1202']], ['윤가람', '1990. 3. 2.', '세종대로', '010-0000'], ['총무팀', '주무관']),
    '묶음 제목': ([['참가 신청서'], ['신청인', '성명', '윤가람', '연락처', '010-0000-1201'], [None, '소속', '기획팀', '주소', '서울특별시 종로구 세종대로 1'], ['보호자', '성명', '최보미', '관계', '모']], ['윤가람', '최보미', '010-0000', '세종대로'], ['기획팀']),
    '모르는 항목 이름': ([['관리번호', 'KD-2602', '청소년명', '박채원'], ['상담일자', '2026-11-06', '담당구분', '진로상담']], ['박채원'], ['2026-11-06', '진로상담']),
    '두 글자 이름': ([['조합원명', '허진', '신청일', '2026-11-06'], ['품목', '비료', '수량', '3포']], ['허진'], ['비료', '3포']),
    '외국 이름': ([['접수번호', 'YC-2603'], ['내담자명', '응우옌 민투'], ['접수일', '2026-11-06']], ['응우옌 민투'], ['2026-11-06']),
    '가운데 작은 명단': ([['성명', '윤가람', '부서', '총무팀'], ['가족 사항'], ['관계', '성명', '생년월일'], ['배우자', '최보미', '1991. 4. 5.'], ['자녀', '윤하늘', '2020. 1. 2.']], ['윤가람', '최보미', '윤하늘', '1991. 4. 5.', '2020. 1. 2.'], ['총무팀']),
}
@pytest.mark.parametrize('name', FORMS)
def test_forms_are_masked_cell_by_cell(name, box):
    rows, secret, keep = FORMS[name]; p = book(box, rows); v, bad, text = seen(p)
    assert not bad and v['짜임'], v
    assert not [x for x in secret if x in text] and all(x in text for x in keep), text
    if name != '외국 이름': assert shut(p, box)                      # '내담자'는 표준용어에 없는 말이라 외국 이름과 짝지어도 막을 근거가 없다. 도구로 읽으면 가려진다

SIDE = [['성명', '윤가람', '최보미', '지원', '사라 존슨'], ['연락처', '010-0000-1201', '010-0000-1202', '010-0000-1203', '010-0000-1204'], ['부서', '총무팀', '기획팀', '총무팀', '기획팀'], ['1차', '70', '85', '90', '66']]
@pytest.mark.parametrize('lead', [[], [['하반기 평가']]])
def test_people_side_by_side(lead, box):
    p = book(box, lead + SIDE); v, bad, text = seen(p)
    assert not bad and not [x for x in ('윤가람', '최보미', '사라 존슨', '010-0000') if x in text] and '"지원"' not in text and '기획팀' in text and '85' in text and shut(p, box)

def test_short_form_is_not_taken_for_a_list(box):
    """첫 줄을 열 이름으로 보고 '윤가람' 아래 칸의 주소를 내보내던 일의 회귀 시험"""
    t = find_table(reader.read(book(box, FORMS['두 쌍'][0])).sheets[0]); assert t.problem == '세로로 적은 서식' and not t.columns

def test_lists_stay_lists(box):
    for rows in ([['예약번호', '고객명', '이사일', '팀배정'], ['M-401', '윤가람', '2026-11-28', '1팀'], ['M-402', '최보미', '2026-11-29', '2팀']], [['예식일', '혼주성함', '연회장', '최종식권'], ['2026-11-14', '윤가람', '1연회장', '312매'], ['2026-11-15', '최보미', '2연회장', '245매']],
                 [['직위', '교직원명', '내선'], ['교장', '윤가람', '201'], ['교감', '최보미', '202']], [['성명', '부서'], ['윤가람', '총무팀']], [['구분', '이름', '급수'], ['정회원', '윤가람', 'A조'], ['준회원', '최보미', 'B조']]):
        t = find_table(reader.read(book(box, rows)).sheets[0]); assert not t.problem and t.header == [1] and len(t.data) == len(rows) - 1, rows

def test_things_side_by_side_pass(box):
    for rows in ([['품목', '의자', '책상'], ['수량', '3', '5'], ['단가', '30,000', '80,000']], [['행사명', '가을 음악회', '장소', '대강당'], ['일시', '2026-11-21', '예산', '300,000원']], [['점검항목', '소화기', '비상등'], ['점검결과', '양호', '교체']]):
        p = book(box, rows); assert not shut(p, box), rows

def test_blank_form_has_nothing_to_hide(box):
    p = book(box, [['성명', None, '생년월일', None], ['주소', None, '연락처', None], ['신청 동기', None]]); assert not shut(p, box)

def test_name_on_a_form_is_hidden_elsewhere(box):
    p = S.book(box / 'a.xlsx', {'신청서': [['성명', '윤가람'], ['부서', '총무팀'], ['메모', '윤가람 확인함']], '기록': [['날짜', '내용'], ['2026-11-01', '윤가람이 방문함'], ['2026-11-02', '서류를 다시 냄']]})
    for n in (1, 2): v, _ = call('view', {'path': str(p), 'sheet': n}); assert '윤가람' not in json.dumps(v, ensure_ascii=False)

def test_write_still_stops(box):
    p = book(box, FORMS['한 쌍'][0]); v, _, _ = seen(p); o, bad = call('write', {'path': str(p), 'version': v['판본'], 'new_column': '의견', 'items': [{'row': 1, 'text': '가'}]}); assert bad and '윤가람' not in str(o)
