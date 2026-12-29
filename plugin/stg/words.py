"""학교 표에서 이름·학번·연락처 열을 알아보는 낱말과 규칙. 앞선 감지 실험(exp-detect)의 규칙을 바탕으로 고쳤다."""
import re
from collections import Counter
from .people import PEOPLE
from .roles import ALL as ROLES
from . import titles

SUR = set('김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허유남심노하곽성차주우구민나진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용예경봉사부')
SUR2 = ('남궁', '황보', '제갈', '선우', '독고', '사공', '서문', '동방')
SUR_ALL = SUR | set('라' '가간갈감강개견경계고곡곤골공곽관교구국군굴궁궉권근금기길김나난낙남낭내노뇌누다단담당대도돈동두등류마막만매맹명모목묘묵문미민박반방배백범변보복봉부분비빈빙사삼상새색서석선설섭성소손송수숙순승시신심십아안애야양어언엄여연염엽영예오옥온옹왕요용우운웅원위유육윤은음이인임자장저전점정제조존종좌주준증지진차창채척천초총최추춘쾌탁탄태파판팽편평포표풍피필하학한함해허헌현형호홍화환황후훈흥')   # 가나다순 한국 성씨 목록의 한 글자 성 전체. 흔한 낱말의 첫 글자이기도 해서 사람 표 안에서만 쓴다
G1 = set('가강건경관광교규근금기길나남다단담대도동두라래려령로리마명모무문미민범별병보봄빈사상새서석선설성세소솔송수숙순슬승시신아안애양언여연영예오온용우운원유윤율은의이인일자재정제종주준중지진찬창채천철청초춘충치태하학한해향혁현형혜호홍화환효훈휘희')
G2 = set('강건결겸경곤관광교구국권규균근금기길나남녀늘단담덕도돈동두라란람랑래량련령록루룬름리린림만명모무문미민배범별병복봄빈빛산삼상서석선설섭성세솔수숙순슬승식신실아안애양언연열영예오옥온완용우욱운웅원월유윤율은을음의이인일임자재전정제조종주준중지직진찬창채천철춘출태택특필하학한해향헌혁현형혜호홍화환회효훈휘흠희')
NOT = set('''이동식 정수기 한국사 세계사 이차시 정보실 전자제 주제명 이용자 신청자 담당자 지도자 강의실 정규직 방송부 도서부 축구부 유리창 고정비 조리실 양호실 전시회 연구부 교무부 기획부 정보부 학생부 진로부 인문부 과학부 예체능 이수증 방학식 개학식 입학식 졸업식 성취도 만족도 선택형 서술형 주관식 객관식 한국어 이해도
한국 이상 이하 이용 이름 이번 이동 이후 이전 이수 이론 전체 전공 전화 전자 정원 정상 정답 정보 정기 정책 정리 주제 주소 주의 주간 주차 주요 조사 조건 조례 조퇴 지각 지원 지도 지역 지리 지구 지급 지출 지침 진로 진도 진행 진학 장소 장구 장비 장기 장미 강당 강사 강의 강동 강서 강남 강릉 고구려 고려 고급 고정 고사 고등 고등어 공사 공공 공기 공동 공통 공개 공지 공급 공문 공책 구분 구성 구입 구매 구역 구로 금액 금요일 금연 기타 기관 기간 기록 기본 기준 기술 기말 기안 기계 기념 남자 남부 남양주 노트 노트북 노원 도서 도구 도시 도덕 도움 도착 동작 동백 동부 동문 동계 명단 명칭 명절 모둠 모형 모집 문제 문서 문의 문학 문항 문화 문법 미술 민원 민속 반장 반영 방법 방송 방학 방과후 배점 배치 배구 배부 변경 변환 복도 부서 부장 부록 부품 부산 북부 사물함 사회 사용 사업 사유 사진 사항 상태 상담 상장 서울 서명 서류 서술 서초 서부 석식 선택 선정 선생 설명 설치 설문 성별 성명 성적 성취 성과 성격 성남 성북 성동 소계 소속 소화기 소설 소고 소고기 손실 송파 수학 수업 수량 수행 수정 수시 수국 수요일 시간 시작 시험 식단 신규 신청 신발장 신라 심화 안내 안전 안산 안양 양식 양호 양천 어휘 여부 여학생 연도 연수 연락 연구 연습 연필 연간 영어 영화 영역 예산 예정 예비 예절 예술 오전 오후 오류 오이무침 옥상 온풍기 완료 용도 용인 용지 용품 우수 우유 우천 운영 운동 운동장 원가 원인 원본 원격 위치 위원 유의 유형 유효 유채 유지 은평 은행 음악 의견 의자 인원 인쇄 인천 인문 인사 인성 일반 일시 일정 일자 임시 임대 임원 자료 전기 전시 전입 전출 전통 제목 제출 제작 제한 제주 조명 조별 조치 종류 종합 주말 주문 주무 중간 중식 중학 중부 증감 지우개 지진 직업 진단 진주 차시 차례 차량 참고 참석 참여 창문 창체 채점 책상 책임 천안 청소 체육 총계 최고 최저 최종 최대 최소 추가 추천 추이 축구 축제 출석 출결 출력 출판 치료 태도 토의 통계 통합 편성 평균 평가 표지 표준 품명 품목 프린터 하계 하남 학교 학급 학기 학년 학번 학생 한문 한계 한복 한식 한지 함께 합계 합격 해당 해설 행사 현황 현미밥 현미경 홍보 화면 화학 확인 확대 활동 황사 회의 회계 회차 효과 휴식 희망 국어 국사 국화 국내 국립 국밥 인물 모두 주관 주당 주문처 전년도 전학년 이월액 이용률 정정 정산액 정산 전용 전달 전년 이관 이자 명시 고장 고시 양면 유선 무선 방문 방수 도색 도장 석면 선로 하수 우편 원예 원고 조경 조도 조립 조회 조식 조리 주방 주전자 정전 정화조 공유기 전열기 제습기 가습기 선풍기 온도계 전구 마이크 가위 가스 가정 가구 구두 구강 신장 신체 심리 심폐 안과 안경 치과 황토 임야 임금 임차 경제 경기 경주 경비 경로 경력 경쟁 차이 차단 차장 천장 천문 변동 변수 변형 강수량 강좌명 강좌 단원명 지명 지하 지상 지붕 지문 지식 지질 지표 진열장 진공 진술 하천 하위 상위 하단 상단 국제 국가 국민 금관악기 금속 기온 기압 기후 기부 기호 기구 기능 기사 도형 도로 도표 도면 도자기 동사 명사 부사 조사 형용사 관형사 감탄사 수사 대명사 문단 문장 문맥 문체 민주 민주주의 민족 신문 신화 신석기 구석기 우주 우리 유전 유물 유적 유교 유럽 인도 인구 인권 인체 원소 원자 원리 표면 표현 표본 함수 함량 현대 현장 현금 허용 홍수 황산 황제 주몽 온조 양반 양민 노비 안건 안대 전선 전류 전압 전투 전쟁 전략 전술 정치 정부 정당 정의 제도 제국 조선 조약 조직 조세 지주 지대 지형'''.split())
WHO = PEOPLE | ROLES                                               # 사람을 가리키는 말 모두
ROLE_WORDS = {w for w in ROLES if len(w) > 2 or w[0] not in SUR}    # '지인', '원아'처럼 두 글자 이름일 수도 있는 말은 이름이 아니라고 못 박지 않는다
NOT |= ROLE_WORDS
NOT |= PEOPLE                                                      # '신청인', '기안자'처럼 사람을 뜻하는 말은 사람 이름이 아니다
TAIL_BAD = set('률액량값별용품함실증서표회관장식률도법론학과')   # 낱말 끝에 흔한 글자(이름 끝에는 드묾)
_NUM = re.compile(r'^\s*(?:(?:\d{1,2}\s*[월/.]\s*)?\d{1,2}일?\s+|\(?\d{1,5}\)?\s*[.)\-_:]?\s*)')
_END = re.compile(r'(?:\s*(?:\((?:남|여|M|F|\d+|전입|전출|반장|부반장|[A-D])\)|학생|님|군|양|\*+|[A-D])|\s+(?:모|부|어머니|아버지|엄마|아빠|학부모|보호자|할머니|할아버지|선생님))$')
_SP = re.compile(r'^([가-힣]{1,2})\s+([가-힣]{1,3})$')

def name_grade(s):
    """'김종민(원고)'처럼 뒤에 괄호가 붙은 것은 괄호 앞만 본다."""
    s = s.strip().lstrip('故').strip(); m = re.fullmatch(r'([^()]{1,20}?)\s*\(([^()]{1,30})\)', s)
    if m: return _name_grade(m[1])                                 # '윤가람(원고)', '윤가람(NH20731)'
    return _name_grade(re.sub(r'(?<=[가-힣]{3})\s+[A-Z]$', '', s))                                      # '윤가람 T'
def _name_grade(s):
    """0: 이름 아님, 1: 이름일 수 있음, 2: 이름 꼴이 뚜렷함. '김하양'처럼 끝 글자가 이름의 일부일 수 있어 떼기 전후를 모두 본다."""
    s = _LEAD.sub('', _ROLE.sub('', s.strip())); s = _LEAD.sub('', _JOBS.sub('', _JOBS.sub('', _NUM.sub('', s.strip()).strip())).strip()); cut = _END.sub('', s).strip()
    return max(_grade(s), _grade(cut)) if cut != s else _grade(s)

# 이름 앞뒤의 직함과 도장 표시: '반정환 실장', '교장 나재윤', '표민서 (인)'
_JOB = r'(?:대표이사|대표|이사장|이사|본부장|부장|차장|과장|실장|팀장|계장|대리|주임|사원|매니저|소장|원장|관장|점장|교장|교감|교사|교수|강사|주무관|선생님|선생|씨|님|귀하)'
_ROLE = re.compile(r'^(?:담당|확인|접수|작성|처리|검토|결재|승인|점검|상담)\s*[:：]?\s+(?=[가-힣]{3}$)')   # '담당 윤가람'
_LEAD = re.compile(r'^(?:%s)\s+(?=[가-힣]{2,4}$)' % '|'.join(sorted(titles.ALL, key=len, reverse=True)))   # '소방교 윤가람', '사무관 조은별'
_JOBS = re.compile(r'^%s\s+|\s+%s$|(?<=[가-힣]{3})(?:선생님|님|씨)$|\s*\(인\)$' % (_JOB, _JOB))
def _grade(s):
    m = _SP.match(s)
    if m and (m[1] in SUR2 or m[1] in SUR): s = m[1] + m[2]
    if re.fullmatch(r'(?:[가-힣]\s){2,3}[가-힣]', s): s = s.replace(' ', '')
    if not re.fullmatch(r'[가-힣]{2,5}', s) or s in NOT: return 0
    if s[:2] in SUR2 and len(s) in (3, 4): return 2
    if s[0] not in SUR: return 0
    if len(s) == 3:
        if s[1] in G1 and s[2] in G2: return 1 if s[2] in TAIL_BAD else 2
        return 0
    if len(s) == 2: return 1 if s[1] in G2 or s[1] in G1 else 0
    if len(s) == 4: return 1 if all(c in G1 or c in G2 for c in s[1:]) else 0
    return 0
_ROMAN = re.compile(r"^[A-Z][a-z]+(?:[ -][A-Z]?[a-z]+){1,3}$")
ROSUR = set('kim lee park choi jung jeong kang cho yoon jang lim im han oh seo shin kwon hwang ahn song ryu jeon hong ko moon yang son bae baek heo yoo nam shim noh nguyen tran wang li zhang chen'.split())
def roman_name(s):
    s = re.sub(r'\s+(?:MR|MS|MRS|MISS|MSTR)\.?$', '', s.strip(), flags=re.I).replace('/', ' ')      # 항공권식 표기: HONG/SEOJIN MR
    if s.isupper(): s = s.title()                                  # KIM YOUNGSU
    return bool(_ROMAN.match(s)) and any(w.lower() in ROSUR for w in re.split(r'[ -]', s))

def N(s): return re.sub(r'[\s()（）*:：·.\-_/\[\]]+', '', s).lower()
L_NAME = re.compile(r'^(?:학생|아동|자녀|본인|신청|참가|참여|대상|수상|수강|응시|제출|대출|대여|결석|보호|피해|가해|조원|모둠원|팀원|부원|회원|대표|이용|예약|작성|발표|상담|추천|응답|수험|입학|졸업|전입|전출)?(?:학생|자|생|인)?(?:성명|이름|성함|명|명단)(?:한글|영문|국문)?$|^(?:학생|자녀|신청자|참가자|참여자|대상자|대상학생|수상자|수강생|응시자|제출자|대출자|대여자|결석자|결석생|조원|모둠원|팀원|부원|회원|학생명|피상담자|내담자|수험생|졸업생|전입생|전출생|반장|부반장|회장|부회장|명단|보호자|보호자명|학부모|학부모명|부|모|부모|형제|관찰대상|발표자|예약자|민원인|인적사항|응급연락처|이름성별)$|^(?:full|first|last|student|child|parent|guardian)?_?name$|^student(?:name)?$|^번호이름$|^이름번호$|^반번호이름$')
L_AUTHOR = re.compile(r'^(?:저자|저자명|지은이|글쓴이|작가|작가명|옮긴이|역자|편저자|author|authors)$')   # 책에 딸린 이름만 개인정보로 보지 않는다
L_PERSON = re.compile(r'^(?:고객|환자|직원|사원|회원|수령|수취|구매|주문|계약|임차|임대|세대|가입|방문|참석|근무|입주|문의|의뢰|청구|납부|피보험|보험계약|후원|기부|수급|입사|퇴사|대리|받는|보내는|보낸|거래|선수|임직원|팀)(?:자|인|주|분|사람|원)?(?:성명|이름|명)?$|^(?:customer|client|employee|member|patient|contact|recipient|buyer|user)(?:name)?$')
L_PERSON2 = re.compile(r'^(?:친구|짝|짝꿍|멤버|구성원|닉네임|별명|별칭|실명|본명|대화명|참고인|증인|감정인|용의자|고소인|신고인)(?:성명|이름|명)?$|(?:한|할|는|은|온)?사람(?:이름)?$')   # 표준용어에 없는 일상어와 수사·민원 용어
def person_word(n):
    """'민원인', '피신고자명', '거래처 담당자 이름'처럼 사람을 뜻하는 말로 끝나는 열 이름인지. 값도 함께 보고 정한다."""
    s = re.sub(r'(?:성명|이름|명)$', '', n)
    return bool(L_PERSON2.search(n)) or any(s[i:] in WHO for i in range(len(s) - 1))
def person_number(n):
    """'직원번호', '수급자 관리번호', '사번'처럼 사람마다 다른 번호인지."""
    m = re.fullmatch(r'(.+?)(?:관리|식별|일련|등록|고유)?(?:번호|코드|no|id|아이디)', n)
    return bool(re.search(r'(?:사번|직번|군번|교번)$', n)) or bool(re.fullmatch(r'(?:employee|member|customer|patient|user)(?:id|no)', n)) or bool(m) and (m[1] in ('고객', '사원', '공무원', '교원', '학생') or bool(re.search(r'(?<![발재위후고인])생$', m[1])) or any(m[1][i:] in WHO for i in range(len(m[1]) - 1)))
L_SNS = re.compile(r'^(?:인스타|인스타그램|카톡|카카오톡|디스코드|트위터|페이스북|페북|텔레그램|sns|sns계정|instagram|discord|telegram)$')
L_STAFF = re.compile(r'담당|교사|선생|강사|교직원|직원|부장|결재|관리자|책임자|인솔|감독|위원|대표자|사회자|점검자|확인자|기안|teacher|담임|교감|교장|업체|주무관|작성자|처리자|등록자')
L_PUBLIC = re.compile(r'^(?:인물|인물명|위인|작가|저자|왕|왕명|화가|음악가|작곡가|과학자|배우|가수|독립운동가|선수)$')
L_SID = re.compile(r'^(?:학번|학적번호|수험번호|개인번호|학생번호|학생코드|학생id|studentid|sid|학번이름|학번성명|학년반번호)$')
L_SURE = re.compile(r'(?<![속독특])성명|학생명|학생이름|성함|보호자명|학부모명|studentname|fullname')   # 사람 말고는 쓰지 않는 열 이름
L_PHONE = re.compile(r'연락|전화|휴대|핸드폰|폰번호|^h\.?p|phone|mobile|^tel|^비상$|^긴급$')
L_BIRTH = re.compile(r'생년월일|출산(?:예정)?일|(?<![발재])생일|출생|태어난|생년$|^생년|birth|^dob$|주민(?:등록)?번호|^주민(?:등록)?$')
L_ADDR = re.compile(r'주소|거주(?!자|인)|사는곳|address|집$')
L_MAIL = re.compile(r'이메일|메일|mail')
ORG = re.compile(r'(?:학교|고등|중학|초등|기관|업체|상호|회사|상사|센터|교육청|병원|주식|거래처|공급|대표전화|교육지원청|도서관|박물관|지점|업소|매장|식당)')
STU = re.compile(r'학생|학번|학년|학급|\d\s*반|보호자|학부모|출결|결석|지각|조퇴|성적|상담|수강|생활기록|수행평가|담임|모둠|동아리|전입|전출|가정|자녀|명렬|출석|봉사|체험학습')
STAFFCTX = re.compile(r'보직|직위|직급|부서|내선|교직원|업무분장|담당자|교원|호봉|시수|연수|강사|위원|복무|당직|부장|결재|출장')
ITEM = re.compile(r'문항|배점|정답|품목|품명|물품|제품|규격|단가|수량|도서|서명|출판|식단|메뉴|교시|파일|과목명|항목|코드|시설|장비|기관|업체|용량|재고')

RRN = re.compile(r'(?<![\d-])\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\s?-?\s?[1-8](?:\d{6}|\*{6})(?![\d-])')
MOB = re.compile(r'(?<![\d-])(?:\+?82[- .]?1|01)[016789][-. )]*\d{3,4}[-. ]*\d{4}(?!\d)')
TEL = re.compile(r'(?<![\d-])\(?0(?:2|[3-6][1-5]|70)\)?[-. ]\s*\d{3,4}[-. ]\d{4}(?!\d)')
MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')
ACC = re.compile(r'(?:국민|농협|축협|신한|우리|하나|기업|제일|씨티|대구|부산|경남|광주|전북|제주|수협|신협|산업|새마을(?:금고)?|우체국|카카오(?:뱅크)?|케이(?:뱅크)?|토스(?:뱅크)?|KB|NH|IBK|SC|MG)(?:은행|뱅크)?\s*[:)]?\s*\d(?:-?\d){9,15}(?!\d)', re.I)   # 은행 이름이 붙은 계좌번호
ACC2 = re.compile(r'(?P<k>계좌(?:번호)?[^\d\n가-힣]{0,4}(?:[가-힣A-Za-z]{1,8}[^\d\n가-힣]{0,3})?)\d(?:-?\d){9,15}(?!\d)')   # '계좌'라는 말 뒤의 번호
PASS = re.compile(r'(?<![A-Za-z0-9])M(?!(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01]))(?:\d{8}|\d{3}[A-Z]\d{4})(?![A-Za-z0-9])')   # 외교부 안내: 옛 여권 M12345678, 2021년부터 M123A4567. 'M20261227' 같은 문서 번호는 뺀다
PASS2 = re.compile(r'(?P<k>여권\s?(?:번호)?[^\w\n]{0,4})[A-Za-z]{1,2}\d{3}[A-Za-z0-9]\d{3,4}(?![A-Za-z0-9])')
LIC = re.compile(r'(?<![\d-])(?:1[1-9]|2[0-8])-\d{2}-\d{6}-\d{2}(?![\d-])')   # 지역 2자리(11~28)-연도 2자리-일련번호 6자리-2자리
LIC2 = re.compile(r'(?P<k>면허\s?(?:증|번호|증\s?번호)?[^\w\n]{0,4}(?:[가-힣]{2}[\s-]?)?)\d{2}[\s-]?(?:\d{2}[\s-]?)?\d{6}[\s-]?\d{2}(?!\d)')
ACCNO = re.compile(r'\d{2,6}-\d{2,7}-\d{2,8}(?:-\d{1,3})?')
TEL0 = re.compile(r'0(?:2|[3-6][1-5]|70)\d{7,8}')   # 붙여 쓴 집전화
OFFICE = re.compile(r'^(?:info|admin|help|contact|school|office|webmaster|sales|support|cs|master|marketing|abuse|noc|security|postmaster|hostmaster|service|care|customer|hello|press|recruit)(?![a-z])|^(?:webmaster|admin|help|support|office|school)', re.I)   # RFC 2142의 기관 메일 이름과 흔한 창구 이름
HOME = re.compile(r'(?:로|길|동|리)\s*\d+[^\n]{0,15}(?:\d+\s*동\s*\d+\s*호|\d+호|아파트|빌라|주택|맨션)|(?:아파트|빌라|맨션)\s*\d+')
ADDR = re.compile(r'[가-힣]+(?:시|도|군|구)\s+[가-힣0-9]+(?:구|군|읍|면|동|로|길)')
GCN = re.compile(r'(?:[1-3]\s*학년\s*\d{1,2}\s*반|[1-3]\s*-\s*\d{1,2}|[1-3]\d{4}|\d{1,2}\s*반)(?:\s*\d{1,2}\s*번)?[\s(,.:_\-]*([가-힣]{2,4})(?![가-힣])')
NGC = re.compile(r'(?<![가-힣])([가-힣]{2,4})\s*\(\s*(?:[1-3]\s*-\s*\d{1,2}|[1-3]\d{4}|[1-3]\s*학년|\d{1,2}\s*반|\d{1,2}\s*번)')
DATE = re.compile(r'^(?:19|20)?\d{2}[-./년 ]*\s*\d{1,2}[-./월 ]*\s*\d{1,2}일?\.?$')
_J = r'(?:이가|이는|이의|이와|이를|이도|이랑|이에게|에게|한테|가|은|는|이|을|를|의|와|과|도|랑|,|\.|\)|\s|$)'
TXT = re.compile(r'(?<![가-힣])([가-힣]{2,4})\s*(?:학생|군|양|어머니|아버지|엄마|아빠|모친|부친|학부모|보호자|모|부|母|父|할머니|할아버지)(?![가-힣]{3})(?![가-힣]?장)')
LAB = re.compile(r'(?:학생|성명|이름|보호자|신청인|대상자|신청자|대상|참가자)\s*(?:명|성명|이름)?\s*[:：=]\s*([가-힣]{2,4})')
TXT2 = re.compile(r'(?<![가-힣])([가-힣]{3})' + r'(?:이가|이는|이와|이를|이도|이랑|이에게|에게|한테|와의|과의|와|과|이|가|은|는)(?=\s)')

_PLAINNUM = re.compile(r'[\d.,:%+\-]+$')
SHORT = 40   # 이보다 긴 칸은 줄글로 보고 이름을 찾지 않는다

def cells(rows):
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v: yield r, c, v

def evidence(sheets):
    """표 전체의 근거: (막을 근거, 판단이 안 되는 근거, 통과시킬 근거). 줄글 속 이름은 세지 않는다."""
    pii, amb, okay = Counter(), Counter(), Counter()
    if len(sheets) > 1 and sheets[0][0] != 'csv': sheets = sheets + [('#시트 이름', [[t] for t, _ in sheets if t != '#메모·글상자'])]
    any_stu = any_staff = False
    for title, rows in sheets:
        if not rows: continue
        grid = {(r, c): v for r, c, v in cells(rows)}
        if not grid: continue
        H, Wd = max(r for r, _ in grid) + 1, max(c for _, c in grid) + 1
        blob = title + ' ' + ' '.join(v for (r, c), v in grid.items() if len(v) <= 30 and (r < 8 or c < 2))
        stu, staff, org, item = bool(STU.search(blob)), bool(STAFFCTX.search(blob)), bool(ORG.search(blob)), bool(ITEM.search(blob))
        any_stu |= stu; any_staff |= staff
        cols = {}; rws = {}
        for (r, c), v in grid.items(): cols.setdefault(c, []).append((r, v)); rws.setdefault(r, []).append((c, v))
        # 이름표(열 이름·행 이름)를 찾는다: 앞쪽 12줄과 앞쪽 3칸
        lab = {}
        for (r, c), v in grid.items():
            if len(v) > 20: continue
            n = N(v)
            k = ('sid' if L_SID.match(n) else 'pub' if L_PUBLIC.match(n) or L_AUTHOR.match(n) else 'staff' if L_STAFF.search(n) and len(n) <= 10 else 'name' if L_NAME.match(n) or L_PERSON.match(n) else 'birth' if L_BIRTH.search(n) else
                 'mail' if L_MAIL.search(n) else 'phone' if L_PHONE.search(n) else 'addr' if L_ADDR.search(n) else None)
            if k: lab[(r, c)] = k
        def under(r, c):
            a = [v for rr, v in sorted(cols[c]) if rr > r and (rr, c) not in lab]
            b = [v for cc, v in sorted(rws[r]) if cc > c and (r, cc) not in lab]
            return a, b
        named = set()
        for (r, c), k in lab.items():
            down, right = under(r, c)
            for vals, axis in ((down, 'd'), (right, 'r')):
                if not vals: continue
                if axis == 'r' and len(down) >= 3 and len(vals) < 3: continue
                n = len(vals)
                if k in ('name', 'staff', 'pub'):
                    g = [max([name_grade(x) for x in re.split(r'[,/·\n]| 외', v)] or [0]) or (2 if roman_name(v) else 0) for v in vals]
                    hit = sum(x > 0 for x in g); strong = sum(x == 2 for x in g)
                    if k == 'name' and L_SURE.search(N(grid[(r, c)])) and not hit:
                        loose = [v for v in vals if 2 <= len(v) <= 25 and re.search(r'[가-힣A-Za-z]{2}', v) and v not in NOT]
                        if len(loose) >= .5 * n: hit = strong = len(loose)
                    if k == 'pub' and n >= 3 and sum(bool(re.search(r'[가-힣]', v)) for v in vals) >= .6 * n: hit = strong = max(hit, 3); n = max(n, 1)
                    if k == 'name' and L_SURE.search(N(grid[(r, c)])) and hit / n >= .5: strong = max(strong, 1)
                    if not (strong >= 1 and hit / n >= (.25 if k == 'name' else .4)): continue
                    if axis == 'd': named.add(c)
                    if k != 'pub': pii['이름표 아래 이름'] += hit        # 학교 밖의 표도 같다. 사람 이름이면 역할을 가리지 않고 막고, 여는 것은 사용자가 정한다
                    else: okay['저자·공인으로 보이는 이름'] += hit
                elif k == 'sid':
                    h = sum(bool(re.fullmatch(r'(?:[1-3]\d{3,4}|\d{7,10}|[1-3]-\d{1,2}-\d{1,2}|[A-Za-z]{0,3}\d{4,10}|[1-3]\d{4}\D.*)', v)) for v in vals)
                    if h / n >= .5: pii['학번'] += h
                elif k == 'birth':
                    h = sum(bool(DATE.match(v)) for v in vals)
                    if h / n >= .4: pii['생년월일'] += h
                elif k == 'phone':
                    h = sum(bool(re.fullmatch(r'1[016789]\d{7,8}', v) or MOB.search(v)) for v in vals); t = sum(bool(TEL.search(v)) for v in vals)
                    if h: pii['전화 열'] += h
                    elif t and not org: (pii if stu else amb)['유선전화 열'] += t
                elif k == 'addr':
                    h = sum(bool(ADDR.search(v) or HOME.search(v)) for v in vals)
                    if sum(bool(HOME.search(v)) for v in vals) >= max(2, .2 * n): pii['집 주소'] += h
                    elif h / n >= .4 and (not org or sum(bool(HOME.search(v)) for v in vals) > n / 2): (pii if stu or named else amb)['주소'] += h
        # 이름표 없이 이름이 줄지어 있는 열·행
        for axis, lines in (('열', cols), ('행', rws)):
            for i, line in lines.items():
                if axis == '열' and i in named: continue
                tx = [v for _, v in line if re.search(r'[가-힣]', v)]
                if len(tx) < 3: continue
                g = [name_grade(v) for v in tx]
                top = next((k for (r, c), k in sorted(lab.items()) if (c if axis == '열' else r) == i and k in ('staff', 'pub')), None)
                strong, hit, dis = sum(x == 2 for x in g), sum(x > 0 for x in g), len({v for v, x in zip(tx, g) if x})
                if strong >= 3 and hit / len(tx) >= .6 and dis >= 3 and strong / hit >= .5:
                    (okay if top == 'pub' else pii)['이름이 줄지은 ' + axis] += hit
                elif strong >= 2 and hit / len(tx) >= .4 and dis >= 3: amb['이름이 섞인 ' + axis] += hit
        # 과목과 교사처럼 다른 말과 한 칸에 섞인 이름이 여러 칸에 되풀이되는 표
        short = [v for v in grid.values() if len(v) <= 20 and re.search(r'[가-힣]', v)]
        mixed = [x for v in short if re.search(r'[\n(/]', v) for x in re.split(r'[\n()/,·]', v) if name_grade(x) == 2]
        if len(mixed) >= 5 and len(mixed) >= .3 * len(short) and len(set(mixed)) >= 3: pii['칸마다 섞인 이름'] += len(mixed)
        # 칸 값 자체
        for (r, c), v in grid.items():
            if len(v) < 9 and _PLAINNUM.match(v): continue            # 짧은 숫자에는 번호도 이름도 들어갈 수 없다. 큰 측정 자료에서 시간을 아낀다
            if RRN.search(v) and (not v.isdigit() or lab.get((0, c)) == 'birth'): pii['주민번호'] += 1
            elif MOB.search(v): pii['휴대전화'] += 1
            if ACC.search(v) or ACC2.search(v): pii['계좌'] += 1
            if PASS2.search(v): pii['여권번호'] += 1                # '여권'이라는 말이 없으면 제품 번호와 구별되지 않아 열 단위로만 본다
            if LIC.search(v) or LIC2.search(v): pii['면허번호'] += 1
            for m in MAIL.findall(v):
                if not OFFICE.match(m): pii['이메일'] += 1
            for m in (list(GCN.finditer(v)) + list(NGC.finditer(v)) if len(v) <= SHORT else ()):
                if name_grade(m[1]) == 2: pii['학년·반과 붙은 이름'] += 1; break
            if len(v) <= 60 and HOME.search(v) and not org: amb['집 주소 꼴'] += 1
            if 6 <= len(v) <= SHORT and title != '#메모·글상자':
                for m in LAB.finditer(v):
                    if name_grade(m[1]) == 2: pii['이름표와 이름이 한 칸에'] += 1
            parts = [x for x in re.split(r'[,·\n]|(?<!\d)/', v) if re.search(r'[가-힣A-Za-z]', x)]
            if len(parts) >= 3 and sum(name_grade(x) == 2 for x in parts) >= max(2, .6 * len(parts)): pii['한 칸에 이름 여럿'] += 1
        # 숫자로 저장된 휴대전화(앞 0 빠짐), 줄지은 학번, 출석번호별 점수
        for c, line in cols.items():
            vals = [v for r, v in line if (r, c) not in lab and re.fullmatch(r'\d+', v)]
            if len(vals) < 3: continue
            ph = [v for v in vals if re.fullmatch(r'10[2-9]\d{7}', v)]
            if len(ph) >= .8 * len(vals) and len({v[2:5] for v in ph}) >= min(5, len(ph) * .5): (amb if item or org else pii)['앞 0 빠진 휴대전화 꼴'] += len(ph)
            sid = [int(v) for v in vals if re.fullmatch(r'[1-3](?:0[1-9]|1\d)(?:0[1-9]|[1-3]\d)', v)]
            if len(sid) >= .9 * len(vals) and len(sid) >= 8:
                step = sum(b - a in (1, 2, 3) for a, b in zip(sid, sid[1:])) / (len(sid) - 1)
                if step >= .7: pii['학번처럼 이어지는 다섯 자리'] += len(sid)
            hd = [N(v) for r, v in line if (r, c) not in lab and not v.isdigit()]
            seq = [int(v) for v in vals]
            if seq[:12] == list(range(1, 13)) and len(seq) <= 40 and any(h in ('번호', '번', '출석번호') for h in hd) and not item and re.search(r'점수|평가|성적|등급|수행|참여|태도|과제|제출', blob) and not pii: okay['출석번호별 기록'] += len(seq)
    return pii, amb, okay

