"""사람 이름이나 연락처가 든 표는 학교 자료든 아니든, 역할이 무엇이든 막는다. 책의 저자만 통과한다."""
import json, pytest
from openpyxl import Workbook
from stg import guard as G
from stg.service import call
N = ['김가람', '이도현', '박서윤', '최은우', '정하린', '강민서', '조유찬', '윤채원', '장시우', '임나연']
PH = ['010-1234-%04d' % (1000 + i) for i in range(10)]
def pick(xs): return [xs[i % len(xs)] for i in range(10)]
BLOCK = {
    '교직원': (['연번', '부서', '직위', '성명', '휴대전화'], range(1, 11), pick(['교무부', '연구부']), pick(['부장', '교사']), N, PH),
    '시간표': (['교사명', '과목', '시수'], N, pick(['국어', '수학', '영어']), pick([15, 16])),
    '강사': (['강좌명', '강사명', '운영 요일'], pick(['바둑반', '코딩반']), N, pick(['월요일', '화요일'])),
    '담임': (['반', '담임', '교실'], range(1, 11), N, pick(['본관', '별관'])),
    '학부모': (['학부모 성함', '연락처', '관계'], N, PH, pick(['모', '부'])),
    '위원': (['구분', '위원명', '소속'], pick(['내부', '외부']), N, pick(['본교', '교육청'])),
    '비품 담당자': (['품명', '수량', '설치장소', '담당자'], pick(['노트북', '프린터']), range(1, 11), pick(['교무실', '행정실']), N),
    '직함 붙은 담당자': (['업체명', '품목', '담당자'], ['가나상사%d' % i for i in range(10)], pick(['사무용품', '인쇄물']), [n + ' ' + j for n, j in zip(N, pick(['과장', '대리', '실장']))]),
    '교사 시간표': (['교시', '월', '화', '수'], range(1, 11), ['수학\n' + n for n in N], ['영어(%s)' % n for n in N[::-1]], ['국어/' + n for n in N]),
    '고객': (['고객명', '등급', '최근 구매일'], N, pick(['일반', '우수']), ['2026-11-%02d' % i for i in range(1, 11)]),
    '배송': (['주문번호', '받는 분', '상품', '배송지'], range(9001, 9011), N, pick(['의자', '책상']), ['경기도 구리시 인창동 %d-%d' % (i, i) for i in range(10, 20)]),
    '거래처': (['업체명', '대표자', '휴대전화'], ['가나상사%d' % i for i in range(10)], N, PH),
    '회의 참석자': (['회의일', '참석자', '안건'], ['2026-10-%02d' % i for i in range(1, 11)], N, pick(['예산', '행사'])),
    '급여': (['사번', '사원명', '기본급'], ['A%03d' % i for i in range(10)], N, range(3000000, 3000010)),
    '영문 고객': (['Customer Name', 'Email', 'Plan'], ['Mina Kim', 'James Lee', 'Sora Park', 'Alex Choi', 'Yuna Jung', 'Tom Kang', 'Ella Cho', 'Ryan Yoon', 'Luna Jang', 'Noah Lim'], ['user%d@gmail.com' % i for i in range(10)], pick(['Free', 'Pro'])),
    '방문자': (['방문일', '방문자', '방문 목적'], ['2026-12-%02d' % i for i in range(1, 11)], N, pick(['상담', '점검']))}
PASS = {
    '도서': (['도서명', '저자', '출판사'], pick(['한국사 이야기', '수학의 역사']), N, pick(['가나출판', '다라출판'])),
    '섞인 칸': (['교시', '월', '화'], range(1, 11), pick(['국어(1반)', '수학(2반)', '영어(3반)']), pick(['체육\n운동장', '음악\n음악실'])),
    '매출': (['월', '지점', '매출액'], range(1, 11), pick(['강남점', '구리점', '이천점']), range(500, 510)),
    '지명': (['시도', '시군구', '인구'], pick(['경기도', '강원도']), pick(['구리시', '이천시', '고성군']), range(1000, 1010)),
    '제품': (['제품명', '색상', '재고'], pick(['이동식 책상', '정수기', '노트북']), pick(['하양', '검정', '남색']), range(10)),
    '예산': (['항목', '예산액', '집행액'], pick(['소모품비', '수리비']), range(100, 110), range(50, 60))}
def make(d, head, *cols):
    w = Workbook(); w.active.append(head)
    for r in zip(*cols): w.active.append(list(r))
    p = d / '표.xlsx'; w.save(p); return p

@pytest.mark.parametrize('k', BLOCK)
def test_people_tables_are_blocked(k, box):
    p = make(box, *BLOCK[k]); d = G.check_file(str(p)); assert d.block, k
    o, bad = call('view', {'path': str(p)}); t = json.dumps(o, ensure_ascii=False); assert not bad, o
    assert not [x for x in N + PH if x in t], t

@pytest.mark.parametrize('k', PASS)
def test_things_still_open(k, box):
    p = make(box, *PASS[k]); assert not G.check_file(str(p)).block, k

def test_timetable_keeps_subjects(box):
    t = json.dumps(call('view', {'path': str(make(box, *BLOCK['교사 시간표']))})[0], ensure_ascii=False); assert '영어([이름])' in t and '국어/[이름]' in t and '수학' in t

def test_authors_stay_visible(box):
    t = json.dumps(call('view', {'path': str(make(box, *PASS['도서']))})[0], ensure_ascii=False); assert N[0] in t

def test_old_marker_still_protects(box):
    d = box / '가상_결과'; d.mkdir(); (d / '.student-table-guard').write_text(''); (d / '메모.md').write_text('x'); assert G.check_file(str(d / '메모.md')).block
