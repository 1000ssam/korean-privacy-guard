"""시트에서 표의 짜임(제목 줄, 열 이름 줄, 자료 줄)을 찾고 열마다 학생 식별 열인지 정한다. 확실하지 않으면 추측하지 않고 까닭을 적어 멈춘다."""
import itertools, os, re, time
from collections import Counter
from . import titles, words as W
from .grid import blank, grid_kinds, misread
from .people import COMMON, DAILY
from .reader import col_name, read, read_csv, ext, Unreadable, TABLE, MAYBE, MD

# ---------- 열 이름을 원문 그대로 보여 줘도 되는 낱말 ----------
VOC = set('''가정 가정통신문 가점 감상 감상문 감점 강의 강좌 강좌명 개념 개별 개선 개수 개요 개인 객관식 건강 검사 검토 결과 결과물 결론 결석 결석일수 결시 경험 계열 계획 계획서 고민 공감 공동체 공부 공책 과목 과목명 과정 과제 과제명 과학 관련 관심 관심분야 관심사 관찰 관찰내용 관찰일 교과 교과목 교과서 교내 교외 교우 교우관계 교육 교육과정 교육청 구분 구성 구체적 구체적인 국가 국사 국어 국적 규칙 근거 글쓰기 금액 급식 기간 기관 기록 기록일 기말 기말고사 기술 기여 기여도 기준 기타 기한 끈기 나눔 날짜 남녀 남은 남은점 내용 내신 노력 노트 논술 논의 누가기록 누계 느낀 느낀점 능력 단계 단원 단원명 달성 담당 답변 답안 대상 대학 도서 도서명 도움 독서 독서활동 독후감 동기 동료평가 동아리 동아리명 동아리활동 등급 등수 리더십 마감 만점 만족도 맡은 매체 면담 면적 모둠 모둠명 모둠활동 목록 목적 목차 목표 문단 문제 문제해결 문학 문항 문화 물리 물품 미술 미인정 미제출 반영 반영비율 발달 발전 발표 발표내용 발표일 발표자료 방법 방안 방학 배려 배운 배운점 배점 백분율 번호 변화 보고서 보완 보완점 보통 보충 복습 본인 봉사 봉사활동 부문 부분 부서 분류 분석 분야 분량 비고 비교 비율 비판적 사고 사고력 사례 사유 사회 산출물 상담 상담내용 상담일 상벌 상점 상태 상호평가 생각 생명과학 생활 생활태도 서명 서술 서술형 석차 선정 선정이유 선택 선택과목 설계 설문 설명 성격 성별 성실 성실도 성실성 성장 성적 성찰 성취 성취기준 성취도 성취수준 세계사 세부 세부내용 세부능력 세부특기 세특 세특초안 소감 소감문 소계 소속 소통 수강 수량 수상 수업 수업시간 수업태도 수업참여 수준 수준별 수학 수행 수행평가 순서 순위 스스로 시간 시기 시작 시험 신청 신청일 실기 실습 실천 실험 심화 아쉬운 안내 어려운 어려웠던 언어 역량 역사 역할 연계 연구 연도 연번 영상 영어 영역 예습 예시 오답 완료 완료여부 완성 완성도 요소 요약 요일 용도 우수 원인 월일 유의사항 유형 윤리 음악 응답 응답시간 의견 의사소통 이수 이수단위 이유 이해 이해도 인문 인상 인상깊은 인성 인용 인원 인정 일반 일시 일자 읽은 자기 자기성찰 자기주도 자기주도성 자기평가 자료 자료조사 자세 자신 자율 자율활동 작성 작성일 작품 작품명 장래희망 장래 장소 장점 재적 저자 적극성 적용 전공 전반 전체 점검 점수 정답 정도 정리 정보 정보활용 정의 제목 제작 제출 제출물 제출여부 제출일 제출일시 조건 조별 조별활동 조사 조사내용 조치 조퇴 종류 종합 종합의견 종합평가 주간 주관식 주도성 주된 주요 주장 주제 주제명 주제탐구 주차 준비 준비도 중간 중간고사 중점 지각 지구과학 지도 지리 지원 지필 지필평가 진도 진로 진로활동 진로희망 진로희망사항 진학 진행 질문 질병 집중 집중도 차시 참고 참고문헌 참고자료 참고사항 참여 참여도 참여태도 창의 창의성 창의적 창의적체험활동 채점 책임 책임감 책제목 처리 첨삭 체육 체험 초안 총점 총계 최고 최저 최종 추가 추천 출결 출결상황 출석 출석률 출석일수 출처 출판사 친구 칭찬 코드 키워드 타임스탬프 탐구 탐구계획 탐구과정 탐구내용 탐구동기 탐구방법 탐구보고서 탐구주제 탐구활동 탐색 태도 토론 토의 통합 통합과학 통합사회 특기 특기사항 특이 특이사항 특징 판단 팀명 편차 평가 평가기준 평가내용 평가요소 평가일 평균 포트폴리오 표준편차 표현 표현력 품명 프로그램 프로젝트 피드백 필기 필요 학교 학급 학급활동 학기 학년 학년도 학년반 학생 학습 학습내용 학습목표 학습지 학습태도 한국사 한문 한줄평 합계 합산 핵심 핵심개념 핵심어 해결 해당 해설 행동 행동특성 행사 행사명 협동 협력 협업 형성평가 화학 확인 확장 환산 환산점수 활동 활동내용 활동명 활동일 활동지 활용 회차 횟수 후속 후속활동 희망 희망대학 희망사항 희망전공 희망주제 희망직업 희망진로 흥미 관찰기록 기재 기재내용 활동기록 활동사항 활동주제 탐구활동명 과제제출 문제점 기대효과 근태 재시험 원점수 표준점수 단위 학점 세목 특성 수행과제 논제 관점 의의 한계 시사점 느낌 다짐 각오 책이름 읽기 쓰기 듣기 말하기 어휘 문법 창체 자치 적응 봉사시간 시수 교시 월 화 수 목 금 토 일 반 조 팀 순 번 계 남 여 상 중 하 주 급 값 점 평 비 연 석식 중식 조식 메뉴 식단 예산 지출 수입 잔액 단가 규격 재고 품목 위치 장치 기종 용량 수정한 색상 정답률 난이도 변별도 배부 배정 층 호실 가격 시설 원고 명렬표 명단 학생부 생활기록부 행발 행특 종합의견초안 응시 응시인원 대표 회의 안건 결정 결정사항 학생수 이번 다음 지난 가장 무엇 무엇을 어떤 어떻게 왜 본문 요청 요청사항 바라는 바라는점 건의 건의사항 좋았던 좋아하는 잘하는 싫어하는 하고싶은 하고 싶은 싶은말 말 점과 점은 점을 것 것은 것을 때 때는 및 또는 등 중에서 대한 대해 대하여 위해 위한 위하여 통해 통한 관한 따른 기타의견 성명 이름 학번 연락처 전화 전화번호 휴대폰 휴대전화 핸드폰 주소 이메일 메일 생년월일 생일 주민등록번호 주민번호 보호자 학부모 부모 어머니 아버지 계좌 계좌번호 예금주 은행 아이디 비밀번호 담임 교사 담당자 선생님 강사 출석번호 비상 비상연락망 비상연락처 관계 거주지 학생명 학생이름 보호자명 성함 학적 전입 전출 졸업 입학 신상 사진 서식 신장 체중 키 몸무게 시력 혈액형 알레르기 질환 투약 요양호 수면 식사 운동 취미 종교 가족 형제 통학 통학방법 등교 하교 귀가 교통 교통편 방과후 야자 자습 돌봄 특별실 청소 청소구역 구역 당번 주번 일정 기념 구입 제품 상품 상품명 제품명 파일 파일명 크기 장비 관리 관리번호 설치 설치장소 점검일 제조 제조사 모델 모델명 보관 폐기 수리 대여 대여일 반납 반납일 상장 상장명 수여 수여일 방문 방문일 문의 접수 접수일 접수번호 접수일자 접수방법 접수일시 문서 문서번호 발신 기관명 현황 회수 회수율 고사명 쪽지시험 지필고사 강사명 업무 보직 직위 직급 내선 발행연도 등록번호 지은이 문구 버스 탑승 탑승지 탑승장소 정류장 모집 모집인원 경쟁률 인물 시대 업적 동물 악기 보유 서식지 업체 업체명 적요 공개 배정표 결과표 성적표 점수표 평가표 기록표 신청서 동의서 동의 동의여부 회신 회신여부 납부 납부여부 미납 환불 환불액 금액합계 활동시간 활동장소 활동소감 발표주제 발표태도 발표순서 발표력 수업소감 질문내용 탐구질문 탐구결과 결론도출 실험결과 실험태도 자료해석 자료수집 논리성 독창성 정확성 전달력 이해력 분석력 응용력 표현방법 완성여부 책 도서분야 읽은날 감명 줄거리 교훈 본받을점 서평 인상깊었던 구절 추천이유 대회 대회명 수상내역 자격증 자격증명 취득 취득일 봉사내용 봉사장소 봉사기관 진로상담 학습상담 생활상담 교우상담 후속조치 후속지도 지도내용 지도교사 관찰자 상담자 기록자 기록내용 교과활동 자율교육과정 교과융합 융합 보충학습 과제명칭 명칭 등록 등록일 갱신 이전 이후 전후 사전 사후 사전평가 사후평가 진단평가 총괄평가 모의고사 전국연합 영역별 과목별 학급별 학년별 개인별 모둠별 주차별 월별 일별 차시별 노력도 구입일 읽고 기억 기억에 남는 그 그리고 바이트 글자수 바탕 바탕으로 적기 적으세요 쓰세요 써주세요 항목 산출 내역 원 대수 부담임 팀장 팀원 모둠장 조장 부서명 사업명 소재지 민원인 피보험자 피보험자명 장치명 사용자 영화 원소 기호 회기 요지 경로 위험도 피드백내용 활동구분 활동기간 월일시 시점 지망 월요일 화요일 수요일 목요일 금요일 토요일 일요일 범위 통계 분포 분산 최고점 최저점 최댓값 최솟값 중앙값 점수대 미만 없는 방문자 방문목적 목적 임용 임용일 발령 발령일 급여 급여액 수당 호봉 경력 직원번호 사번 사업자번호 대표전화 예산액 집행액 교사명 교직원 직원 직원명 위원 위원명 담당업무 업무분장 연수명 이수시간 강사명 운영 요일 운영요일 사원 사원명 사원번호 기본급 상여 공제 실수령액 고객 고객명 고객번호 주문 주문번호 주문일 배송 배송지 배송비 상품 상품번호 결제 결제일 결제금액 결제수단 매출 매출액 매입 지점 지점명 거래처 거래처명 대표자 대표자명 참석 참석자 참석여부 회의명 회의일 안건 계약 계약일 계약번호 계약금액 계약기간 만기일 시작일 종료일 입사일 퇴사일 근속 연차 휴가 근무 근무일 근무시간 직책 직무 회원 회원명 회원번호 가입 가입일 포인트 최근 구매 구매일 구매금액 이용 이용일 환자 환자명 진료 진료일 진료과 처방 예약 예약일 예약시간 예약번호 수납 보험 보험사 임차인 임대인 보증금 월세 호수 동호수 세대주 세대 관리비 납입 납입일 회비 입금 입금일 입금액 출금 은행명 차량 차량번호 차종 지원자 지원일 지원분야 학력 면접 면접일 합격여부 발주 발주일 납품 납품일 공급가액 부가세 보내는 받는 분 운송장 운송장번호 송장번호 시도 시군구 인구 판매 판매량 판매가 원가 이익 할인 할인율 후기 별점 플랜 구독 채널 유입 캠페인 티켓 문의일 처리상태 처리일 우선순위 버전 링크'''.split())
BASE = frozenset(VOC)                                               # 사람 이름과 겹치는 낱말을 더하기 전의 열 이름 낱말
VOC |= COMMON | W.PEOPLE | W.ROLE_WORDS
SUF = set('은 는 이 가 을 를 의 에 와 과 도 로 별 명 수 란 일 용 량 율 률 점 값 표 자 형 번 차 회 급 등 및 한 할 된 인 적 성 에서 으로 하기 하는 하며 하여 해서 에게 까지 부터 이나 했던 하였던 한점 적인 시 권 쪽 개 건 칸 란에'.split())
EN = set('sheet first last full password mobile contact required no id name score total date time class grade group title topic subject note notes memo comment comments feedback type sum avg average mean rank level team report essay test quiz exam homework hw attendance participation presentation project result results rubric point points pt pts max min q a b c d e f s pbl ai pdf url link timestamp mbti ppt ok ox pass fail status item code book author year month day week email phone tel address student number sid birth parent guardian cm kg m km kb mb rgb ip mac isbn'.split())
_RUN = re.compile(r'[가-힣]+|[A-Za-z]+|\d+|[^가-힣A-Za-z\d]+')

def _covered(run):
    if run in VOC: return len(run) > 1 or run in VOC
    sur = run[0] in W.SUR or run[:2] in W.SUR2
    if len(run) <= 3 and sur or W.name_grade(run) or len(run) > 40: return False
    n = len(run); ok = [False] * (n + 1); ok[0] = True               # ok[i]: 앞 i글자가 아는 낱말로 나뉨
    for i in range(1, n + 1):
        for j in range(max(0, i - 8), i):
            if not ok[j]: continue
            p = run[j:i]
            if p in VOC and (len(p) >= 2 or j == 0 and not sur and n == 2): ok[i] = True; break   # '책을'처럼 한 글자 낱말+조사는 두 글자일 때만
            if j and p in SUF and (not sur or (i == n and j >= 4 and len(p) == 1) or len(p) >= 2 and j >= 4): ok[i] = True; break
    return ok[n]

def safe_label(text):
    """(보여 줄 이름, 모두 아는 낱말인지). 사전에 없는 낱말은 □로 바꾼다. 학생 이름이 열 이름 자리에 있어도 원문이 나가지 않는다."""
    out, known, unknown = [], 0, 0
    for run in _RUN.findall(re.sub(r'\s+', ' ', text).strip()[:160]):
        ch = run[0]
        if '가' <= ch <= '힣': ok = _covered(run) or len(run) == 1 and run in SUF and bool(out) and out[-1].isdigit()
        elif ch.isascii() and ch.isalpha(): ok = run.lower() in EN
        elif ch.isdigit(): ok = len(run) <= 2 or run == '100' or bool(re.fullmatch(r'(?:19|20)\d\d', run))
        else: out.append(re.sub(r'[^\s()\[\]/,.:%·~+\-_?!&\'"]', '', run)); continue
        if ok: known += not ch.isdigit()
        else: unknown += 1
        out.append(run if ok else '□')
    s = re.sub(r'(?:□\s*){2,}', '□ ', ''.join(out)).strip()
    if not known and unknown: return '모르는 이름', False
    return s or '(기호)', not unknown and bool(known or s)

def title_label(text):
    """AI에게 보여 줄 열 이름. '부두이름', '선박번호'처럼 끝말로 열 이름임이 분명하면 모르는 낱말이어도 그대로 보여 준다. 앞말이 사람 이름 같으면 가린다."""
    s, ok = safe_label(text); v = text.strip(); m = re.fullmatch(r'([가-힣]{1,8}?)\s?(이름|명칭|번호)', v)
    if ok or not m or W.name_grade(m[1]) == 2 or W.name_grade(m[1]) and len(m[1]) > 2 or len(v) <= 3 and v[0] in W.SUR: return s, ok
    return v, ok

# ---------- 식별 열 이름 ----------
THING = re.compile(r'(?:제품|상품|파일|물품|품목|꽃|책|도서|팀|모둠|조|동아리|과목|강좌|단체|기관|업체|학교|대학|작품|행사|활동|프로그램|프로젝트|시설|부서|악기|동물|식물|색|곡|영화|장치|기기|과제|주제|단원|식당|메뉴|자격증|대회|(?<!대)상)(?:의)?(?:이름|명)')
OPINION = re.compile(r'의견|내용|요청|희망|동의|면담|상담|바라는|여부|위치|선물|발송|한마디|소감|참여|총회|회차|만족')
STATE = re.compile(r'(?:여부|유무|일자|일시|시각|금액|잔액|수수료|건수|횟수|상태|구분|종류|은행명|부서명|제목|기간|사유|마스킹)$')   # '이메일 수신 여부'처럼 값이 개인정보가 아닌 열
def header_kind(label):
    """괄호 속 덧말이 붙은 열 이름('사번(EMP)', '성명(한글)')은 덧말을 뗀 것도 본다."""
    k = _header_kind(label); bare = re.sub(r'\([^)]*\)|\[[^\]]*\]', '', label)
    return k or (_header_kind(bare) if bare != label and bare.strip() else None)
def _header_kind(label):
    """열 이름만 보고 식별 열 종류를 정한다. 아니면 None. '?'가 붙은 종류는 값도 함께 보고 정한다."""
    n = W.N(label)
    if not n: return None
    if STATE.search(n) and not re.search(r'출생|생년', n): return None
    if re.search(r'여권(?:번호|no)', n): return '여권번호'
    if re.search(r'운전면허|면허증?번호', n): return '면허번호'
    if re.search(r'주민(?:등록)?번호|외국인등록|건강보험증?번호', n): return '주민번호'
    if re.search(r'학번|학적번호|수험번호|개인번호|학생번호|학생코드|학생id|studentid|studentno|^sid$', n): return '학번'
    if re.search(r'출석번호|학급번호|반번호|학년반번', n): return '출석번호'
    if W.L_BIRTH.search(n) and not OPINION.search(n): return '생년월일'
    if re.search(r'계좌|예금주', n): return '계좌'
    if W.L_MAIL.search(n): return '이메일'
    if W.L_PHONE.search(n) and not OPINION.search(n): return '전화번호'
    if W.L_ADDR.search(n) and not re.search(r'(?:ip|mac|url|웹|홈페이지|누리집|도메인|서버)주소', n): return '주소'
    if re.search(r'^(?:id|아이디|계정|비밀번호|비번|password|pw)$|계정$|아이디$|(?:카톡|카카오|인스타|라인|줌|게임)\w*id$|사용자이름|username', n): return '계정'
    if re.search(r'보호자|학부모|^부$|^모$|^부모$|어머니|아버지|모친|부친|^형제', n) and not OPINION.search(n): return '보호자'
    if re.search(r'인적사항|학생명|학생성명|(?<![속독특])성명|성함', n): return '성명'
    if re.fullmatch(r'(?:passenger|guest|customer|employee|member|patient|student|user|client|attendee|applicant|staff|contact|holder|owner|traveler|visitor|participant|passport|full|english|korean)s?names?', n): return '성명'
    if re.search(r'이름', n) and not THING.search(n): return '성명?' if n in ('이름', '이름성별') else '성명'
    if W.L_NAME.match(n) or re.search(r'(?:대상|학생|평가자|발표자|신청자|제출자|응답자|수상자|참가자|참여자|내담자|피해자|가해자|대여자|조장|팀장|모둠장)$', n) and not OPINION.search(n.replace('참여자', '').replace('상담', '')): return '성명?'
    if W.L_AUTHOR.match(n): return '저자'
    if W.person_number(n): return '개인별 번호'
    if W.L_SNS.match(n): return '계정?'
    if W.person_word(n) and not OPINION.search(n.replace('대상', '')): return '성명?'
    if re.search(r'^(?:환불|입금|송금|이체|지급)(?:처|정보|통장)?$', n): return '계좌?'
    if W.L_PERSON.match(n): return '성명?'
    if W.L_STAFF.search(n) and len(n) <= 10: return '교직원?'
    if n in ('번호', '번', '순번', '연번', '순', 'no', '일련번호', 'num'): return '번호?'
    return None

PAT = (('주민번호', W.RRN), ('전화번호', W.MOB), ('전화번호', W.TEL), ('이메일', W.MAIL), ('여권번호', W.PASS), ('여권번호', W.PASS2), ('면허번호', W.LIC), ('면허번호', W.LIC2), ('계좌', W.ACC), ('계좌', W.ACC2))
FIXED = ('주민번호', '여권번호', '면허번호')                          # 법이 따로 정한 고유식별정보. 허용해도 원본을 열지 않는다
def scrub(v):
    from . import glue
    v = _scrub(v); return glue.marks(v, PAT) if '\n' in v else v
def _scrub(v):
    """줄글 속에서도 형식이 분명한 번호·전자우편만 표시로 바꾼다."""
    for k, p in PAT: v = p.sub(lambda m: (m.groupdict().get('k') or '') + '[' + k + ']', v)
    return v

def _names_in(v):
    parts = [x for x in re.split(r'[,/·\n]', v) if x.strip()]
    return max([W.name_grade(x) for x in parts] or [0]) or (2 if W.roman_name(v) else 0)

def _person_like(v):
    v = re.sub(r'\s*\([^()]{1,12}\)\s*$', '', v) or v
    return bool(_names_in(v)) or (bool(re.fullmatch(r'[가-힣]{2,12}(?: [가-힣]{1,8}){0,3}|[A-Za-z][A-Za-z .\-]{2,40}', v)) and v not in W.NOT and v not in VOC)

def _surnamed(v):
    """성씨로 시작하는 세 글자이고 아는 낱말이 아닌 값. 하나로는 알 수 없지만 한 열이 거의 모두 이러면 이름 열이다."""
    v = v.strip(); return bool(re.fullmatch(r'[가-힣]{3}', v)) and v[0] in W.SUR and v not in VOC and v not in W.NOT and v[2] not in W.TAIL_BAD and not re.search(r'[시군구읍면동리역산강천섬도]$', v) or W.name_grade(v) == 2
_ROAD = re.compile(r'^(?:[가-힣]{2,7}(?:특별시|광역시|특별자치시|특별자치도|시|도|군|구)?\s+){1,3}(?:[가-힣]{1,6}(?:읍|면|동)\s+)?[가-힣0-9]{1,12}(?:대로|로|길)(?:\s?\d+번?길)?\s*\d{1,4}(?:-\d{1,4})?(?!\d)')   # 도로명 주소: 시·군·구 + 도로 이름 + 건물 번호
def value_kind(vals):
    """칸 값의 꼴만 보고 식별 열 종류를 정한다. 줄글 열은 이름을 살피지 않는다."""
    n = len(vals)
    if not n: return None
    prose = sum(_sentence(scrub(v)) for v in vals) >= .5 * n       # 문장이 절반을 넘으면 기록 열이다. 열은 남기고 view에서 번호만 바꾼다
    for k, p in PAT:
        h = 0 if prose else sum(bool(p.search(v)) for v in vals)
        if k == '주민번호' and h >= 3 and all(v.isdigit() for v in vals) and (len({v[2:4] for v in vals}) < 3 or all(v.startswith('880') for v in vals)): h = 0   # 바코드와 접수번호
        if h and (h / n >= .2 and sum(map(len, vals)) / n < 40): return k
    if sum(bool(re.fullmatch(r'0?1[016789]\d{7,8}', v)) for v in vals) >= max(2, .8 * n) and len({v[2:6] for v in vals}) >= min(4, n * .5): return '전화번호'
    if n >= 2 and sum(bool(W.TEL0.fullmatch(v)) for v in vals) >= .8 * n and len(set(vals)) >= .5 * n: return '전화번호'
    short = [v for v in vals if len(v) <= W.SHORT]
    if sum(bool(W.HOME.search(v) or re.search(r'\d+동\s*\d+호', v)) for v in short) >= max(2, .2 * n): return '주소'
    if not prose and sum(bool(_ROAD.search(v)) for v in vals) >= max(2, .6 * n): return '주소'
    if sum(map(len, vals)) / n > 25: return None                   # 줄글
    joined = sum(any(W.name_grade(m[1]) == 2 for m in list(W.GCN.finditer(v)) + list(W.NGC.finditer(v)) + list(W.LAB.finditer(v))) for v in short)
    if joined >= max(1, .3 * n): return '이름이 든 칸'
    def several(v):
        p = [x for x in re.split(r'[,·\n]|(?<!\d)/', v) if re.search(r'[가-힣A-Za-z]', x)]; q = v.split()
        return len(p) >= 2 and sum(W.name_grade(x) == 2 for x in p) >= .6 * len(p) or len(q) >= 2 and all(W.name_grade(x) == 2 for x in q)
    many = sum(map(several, short))
    if many >= max(1, .3 * n): return '이름이 든 칸'
    pieces = sum(len(v.split()) <= 2 and any(W.name_grade(x) == 2 for x in re.split(r'[\s_\-.()\[\]]+', v)) and bool(re.search(r'\d', v)) for v in short)
    if n >= 3 and pieces >= .6 * n: return '이름이 든 칸'
    g = [W.name_grade(v) or (2 if W.roman_name(v) else 0) for v in vals]
    strong, hit, dis = sum(x == 2 for x in g), sum(x > 0 for x in g), len({v for v, x in zip(vals, g) if x})
    if strong and (n <= 3 or strong >= 2 and hit / n >= .4 and dis >= 2): return '이름으로 보이는 값'
    if n >= 3 and strong and len(set(vals)) >= .8 * n and sum(map(_surnamed, vals)) >= .9 * n: return '이름으로 보이는 값'
    sid = [int(v) for v in vals if re.fullmatch(r'[1-3](?:0[1-9]|1\d)(?:0[1-9]|[1-3]\d)', v)]
    if len(sid) >= 8 and len(sid) >= .9 * n and sum(0 < b - a < 4 for a, b in zip(sid, sid[1:])) >= .7 * (len(sid) - 1): return '학번'
    return None

_CUT = re.compile(r'([\n()/,·])')
def _swap(v, low=2):
    """'수학\\n김가람' → '수학\\n[이름]'. 짧은 칸에서 다른 말과 구분 기호로 나뉜 이름만 바꾼다."""
    if len(v) > 20 or not _CUT.search(v): return v
    return ''.join(re.sub(re.escape(x.strip()), '[이름]', x) if W.name_grade(x) >= low and x.strip() not in VOC else x for x in _CUT.split(v))
def mixed_names(vals):
    """과목과 교사처럼 다른 말과 한 칸에 섞인 이름이 되풀이되는 표인지. 줄글은 보지 않는다."""
    hit = [v for v in vals if _swap(v) != v]; return len(hit) >= 3 and len(set(hit)) >= 3

def value_type(vals):
    n = len(vals)
    if not n: return '빈칸'
    if sum(bool(re.fullmatch(r'-?[\d,]+(?:\.\d+)?%?', v)) for v in vals) >= .8 * n: return '숫자'
    if sum(bool(W.DATE.match(v) or re.match(r'\d{4}[-./]\s?\d{1,2}[-./]\s?\d{1,2}|\d{1,2}[/월]\s?\d{1,2}일?$', v)) for v in vals) >= .7 * n: return '날짜'
    if sum(map(len, vals)) / n > 25: return '긴 글'
    k = len(set(vals))
    return '고르는 값 %d가지' % k if n >= 5 and k <= max(2, min(8, n * .4)) else '짧은 글'

class Column:
    __slots__ = ('c', 'raw', 'label', 'known', 'kind', 'type', 'opened')
    def __init__(s): s.opened = False

class Table:
    """problem이 있으면 짜임이 확실하지 않아 내용을 다루지 않는다."""
    def __init__(s): s.header, s.columns, s.data, s.problem, s.detail, s.above, s.notes, s.totals, s.repeats, s.shape = [], [], [], None, '', [], [], [], [], None   # 뒤의 넷: 자료에서 뺀 줄 번호(제목·표 밖 글·합계·되풀이된 열 이름)
    def ident(s, *kinds): return [x for x in s.columns if x.kind and (not kinds or x.kind in kinds)]

_TOTAL = re.compile(r'^(?:합계|총계|평균|계|소계|총점|전체|총평균|학급평균|학년평균|최고점?|최저점?|표준편차|총인원|응시인원)$')
def _total_row(cells, idcols):
    """합계·평균 줄인지. 학생 이름이나 학번 칸에 다른 값이 있으면 '전체'라는 말이 있어도 학생 줄이다."""
    word = lambda c: bool(_TOTAL.match(re.sub(r'\s', '', cells[c])))
    if any(c in cells and not word(c) for c in idcols): return False
    return any(word(c) for c in (sorted(cells)[:3] if idcols else sorted(cells)[:1]))
def _known(v): return len(v) <= 60 and not _sentence(v) and not re.fullmatch(r'[\d\s.,/%:~\-]+', v) and (safe_label(v)[1] or bool(header_kind(v)))
def _strong(v): return W.name_grade(v) == 2 and v not in VOC

# ---------- 열 이름 줄과 자료 줄 가리기 ----------
_ASK = re.compile(r'\?\s*\*?\s*$|세요|시오|인가요|나요|까요|는가|은가|\((?:선택|필수|예)|예\s*[:)]|\*\s*$')
_END_ = re.compile(r'(?:함|음|임|됨|짐|남|김|움|봄|옴|냄|줌|킴|림|침|힘|다|요|죠)[\s.!~]*$')
_NOUN = re.compile(r'(?:어려움|다짐|도움|모임|느낌|배움|나눔)\s*$')
_SID = re.compile(r'\s*(?:[1-3]\d{4}(?!\d)|\d{7,10}\s*$|[1-3]\s*-\s*\d{1,2}\s*-\s*\d{1,2})')
_DAY = re.compile(r'(?:\d{4}[-./]\s?)?\d{1,2}[-./]\s?\d{1,2}\.?|\d{4}년.*일|(?:\d{1,2}월\s*)?\d{1,2}일|\d{1,2}월|\d{4}[-./]\d{1,2}[-./]\d{1,2}.*')
def _sentence(v):
    """설문 질문이 아닌 문장이나 긴 글."""
    if _ASK.search(v): return False
    return len(v) > 40 or len(v) >= 12 and bool(_END_.search(v)) and not _NOUN.search(v) or len(v) >= 20 and bool(re.search(r'[가-힣][.!]\s+[가-힣]', v))
def _personal(v):
    """학번·이름·연락처처럼 학생 한 명의 자료로 보이는 칸. 괄호 속 예시(예: 10101 홍길동)는 보지 않는다."""
    core = re.sub(r'\([^()]*\)', '', v).strip() or v
    if _ASK.search(v) and not _SID.match(core): return False
    return bool(_SID.match(core)) or _strong(core) or any(p.search(core) for _, p in PAT) or len(v) <= W.SHORT and any(W.name_grade(m[1]) == 2 for m in list(W.GCN.finditer(v)) + list(W.NGC.finditer(v)))
def _title_word(v): return len(v) <= 12 and (header_kind(v) in ('성명', '학번') or W.N(v) in ('이름', 'name')) and not _personal(v)

def _below(sh, order, r):
    rows = sh.rows; me = set(rows[r].values()); out = {}
    for q in itertools.islice((q for q in order if q > r and set(rows[q].values()) != me), 200):
        for c, v in rows[q].items(): out.setdefault(c, []).append(v)
    return out

_NUMB = re.compile(r'-?[\d,]+(?:\.\d+)?%?')
_BLANK = re.compile(r'[\s\-–—./*xX]*|(?:해당\s*)?없음|미정|미상|미등록|미제출|미기재|모름|n/?a|none|null', re.I)
def _contrast(sh, order, r):
    """칸의 글이 바로 아래 열의 꼴과 다른 열의 수. 열 이름은 '점수'처럼 아래 숫자와 다르고, 자료 줄은 제 열의 꼴과 같다."""
    n = 0
    for c, col in _below(sh, order, r).items():
        v = sh.rows[r].get(c)
        if not v or _NUMB.fullmatch(v): continue
        if len(col) > 1 and re.match(r'(?:합계|평균|총계|계)$', col[-1]): col = col[:-1]
        share = lambda f: sum(map(f, col)) >= .7 * len(col)
        if share(lambda x: bool(_NUMB.fullmatch(x))): n += 1
        elif share(lambda x: bool(_DAY.fullmatch(x))): n += not _DAY.fullmatch(v)
        elif any(share(lambda x: bool(p.search(x))) for _, p in PAT): n += not any(p.search(v) for _, p in PAT)
        elif share(lambda x: bool(_SID.match(x))): n += not _SID.match(v)
        elif sum(map(len, col)) >= 25 * len(col): n += len(v) <= 15 or bool(_ASK.search(v))
        elif len(col) > 1 and all(re.search(r'\d', x) for x in col): n += not re.search(r'\d', v) and len(v) <= 15 and not _BLANK.fullmatch(v)   # 아래는 모두 'VF-101' 같은 번호인데 이 칸에만 숫자가 없음
        elif len(col) > 1 and share(lambda x: W.name_grade(x) > 0): n += bool(not W.name_grade(v) and (_known(v)))
    return n

def _is_data(sh, order, r):
    """열 이름 줄 후보가 사실은 자료 줄이라는 증거가 있는지."""
    cells = sh.rows[r]; vals = list(cells.values()); mine = [v for v in vals if _personal(v)]
    if len(mine) > 1 or mine and not _strong(mine[0]): return True                       # 학번·연락처나 이름 둘 이상
    if _contrast(sh, order, r) >= 2: return False
    if mine and not any(map(_title_word, vals)) or any(map(_sentence, vals)): return True
    same = 0
    for c, col in _below(sh, order, r).items():
        v = cells.get(c)
        if not v: continue
        if _DAY.fullmatch(v) and sum(bool(_DAY.fullmatch(x)) for x in col) >= .6 * len(col): return True            # 날짜 열의 첫 값
        if re.fullmatch(r'[0-9]+', v) and len(col) >= 2 and all(x == str(int(v) + i + 1) for i, x in enumerate(col[:3])): return True   # 번호가 아래로 이어짐
        if len(v) >= 20 and not _ASK.search(v) and sum(map(len, col)) >= 20 * len(col): return True                 # 긴 글 열의 첫 값
        if (W.name_grade(v) or safe_label(v)[0] == '모르는 이름') and v not in VOC and not header_kind(v) and value_kind(col) in ('이름으로 보이는 값', '이름이 든 칸', '학번'): return True
        same += v in col
    return (same >= 2 or same == 1 and len(vals) <= 2) and not any(map(_title_word, vals))   # 제 열에 되풀이되는 값

def _across(sh, order, r):
    """사람 이름이 옆으로 늘어선 줄인지. 열 이름 없이 이름 열이 둘 있는 명단은 아니다."""
    cells = sh.rows[r]; who = [c for c, x in cells.items() if _strong(x) or any(W.name_grade(m[1]) == 2 for m in W.GCN.finditer(x[:W.SHORT]))]; k = len({cells[c] for c in who})
    if not (k >= 3 or k == 2 and k >= .5 * len(cells)): return False
    near = [sh.rows[q] for q in order if q != r][:8]
    down = sum(sum(_strong(b.get(c, '')) for b in near) >= .5 * max(1, sum(c in b for b in near)) and any(c in b for b in near) for c in who)
    return not (down == len(who) and k < .7 * len(cells))

def _sample(vals, most=4000):
    """아주 긴 열은 처음부터 끝까지 고르게 뽑아 본다."""
    return vals if len(vals) <= most else vals[::len(vals) // most + 1]

_THING_ID = re.compile(r'(?:물품|상품|제품|품목|자산|비품|자재|부품|도서|재고|문서|주문|접수|송장|운송장|사업|예산|시설|장비|분류|표준|행정|지역|우편)(?:관리|식별|일련|등록)?(?:코드|번호|id)|바코드|isbn|issn|sku|^(?:코드|품번|모델번호|시리얼(?:번호)?|일련번호)$')
def _each_person(n, vals):
    """줄마다 다른 '신도번호', '차트번호' 같은 열인지. n은 다듬은 열 이름."""
    return len(vals) >= 3 and len(set(vals)) == len(vals) and bool(re.search(r'.(?:번호|사번|no|id|코드)$', n)) and not _THING_ID.search(n) and not re.search(r'문항|좌석|순번|연번|호실|차시|사건', n) and all(re.search(r'\d', v) and 4 <= len(v) <= 30 for v in vals)

def find_table(sh, grid=True):
    """줄이 나뉜 칸이 있으면 붙인 글로도 보고, 어느 한쪽에서 개인정보로 나온 열은 뺀다."""
    from . import glue
    t = _find_table(sh, grid)
    if not glue.split(sh): return t
    for by in ('', ' '):                                            # '010-/1234'는 붙여야, 'KIM/YOUNGSU'는 띄워야 보인다
        u = _find_table(glue.sheet(sh, by), grid)
        if t.problem and not u.problem: t = u; continue
        if not t.problem and not u.problem and t.header == u.header:
            more = {x.c: x.kind for x in u.columns}
            for x in t.columns:
                if x.kind is None and not x.opened: x.kind = more.get(x.c)
    return t
def _find_table(sh, grid=True):
    """grid가 거짓이면 서식을 명단으로 잘못 보았는지 다시 살피지 않는다(grid.py가 줄과 열을 바꿔 부를 때)."""
    t = Table(); rows = sh.rows; order = sorted(rows)
    if not order: t.problem = '빈 시트'; return t
    top = order[:20]; score = {}; con = {r: _contrast(sh, order, r) for r in top if len(rows[r]) > 1}; wide = next((r for r in order if len(rows[r]) > 1), None)
    for r in top:
        vals = list(rows[r].values()); known = len({v for v in vals if _known(v)}); title = any(map(_title_word, vals))
        if _is_data(sh, order, r): continue
        plain = sum(not re.fullmatch(r'[\d./월일()\s]+', v) for v in vals)                 # 날짜·번호만 있는 칸은 세지 않는다
        if len(vals) == 1:
            if sh.width() == 1 and header_kind(vals[0]): score[r] = 1
        elif title or con[r] >= 2 or r == wide and (con[r] and known or known >= 2 and known >= plain and not any(_NUMB.fullmatch(v) for v in vals)): score[r] = known + con[r] + title - 2 * any(map(_strong, vals))
    h = max(score, key=lambda r: (score[r], r)) if score else None                          # 점수가 같으면 자료에 가까운 아래 줄
    form = Counter(header_kind(rows[r].get(min(rows[r]), '')) for r in order[:500] if len(rows[r]) <= 6 and not _sentence(rows[r][min(rows[r])]))
    if h is None and len([k for k in form if k and not k.endswith('?')]) >= 2 and not any(_SID.match(rows[r][min(rows[r])]) for r in order):
        t.problem = '세로로 적은 서식'; t.detail = '열 이름이 줄마다 왼쪽에 적힌 서식으로 보입니다.'; return t
    for r in (top if h is None else [x for x in top if x < h]):
        if _across(sh, order, r):
            t.problem = '이름이 가로로 놓임'; t.detail = '%d번째 줄 %s~%s열에 사람 이름으로 보이는 값이 옆으로 놓여 있습니다.' % (r, col_name(min(rows[r])), col_name(max(rows[r]))); return t
    if h is None: return _headless(sh, t, order, '열 이름으로 볼 만한 줄이 없습니다. 첫 줄부터 명단 자료일 수 있습니다.')
    first = Counter(header_kind(rows[r].get(min(rows[r]), '')) for r in order[:500] if r > h and len(rows[r]) <= 6 and len(rows[r][min(rows[r])]) <= 20 and not _sentence(rows[r][min(rows[r])]))
    if sum(v for k, v in first.items() if k and not k.endswith('?') or k == '성명?') >= 2 and len([k for k in first if k and k != '번호?']) >= 2:
        t.problem = '세로로 적은 서식'; t.detail = '열 이름이 줄마다 왼쪽에 적힌 서식으로 보입니다.'; return t
    # 열 이름 줄 위에 자료처럼 여러 칸을 채운 줄이 있으면 그 줄들을 잃게 되므로 멈춘다
    def full(r): return len(rows[r]) >= 2 and len(set(rows[r]) & set(rows[h])) >= .7 * len(rows[h])
    lone = [r for r in order if r < h and len(rows[r]) == 1 and _strong(next(iter(rows[r].values())))]
    over = [r for r in order if r < h and full(r) and (r not in con or con[r] < 2) and (r != h - 1 or _is_data(sh, order, r) or not all(_known(v) or re.fullmatch(r'\d{1,3}', v) for v in rows[r].values()))] + (lone if len(lone) > 1 else [])
    if len(over) == 1 and len(lone) < 2 and not any(q in rows for q in range(over[0] + 1, h)) and over[0] < h - 1 and not any(_SID.match(v) for v in rows[over[0]].values()): over = []   # 빈 줄로 떨어진 '담임 | 홍길동' 같은 안내 줄. 줄 번호는 알린다
    if over: return _headless(sh, t, order, '%d번째 줄이 열 이름처럼 보이지만, 그 위의 %s번째 줄도 자료처럼 보입니다.' % (h, ', '.join(map(str, sorted(over)[:8]))))
    # 두 줄(세 줄) 열 이름
    header = [h]; i = order.index(h)
    def spans(r): return [(a, b, c, d) for a, b, c, d in sh.merges if a <= r <= c]
    if i and order[i - 1] == h - 1:
        up = rows[h - 1]
        if len(up) >= 2 and not any(map(_personal, up.values())) and (con.get(h - 1, 0) >= 2 or all(_known(v) or re.fullmatch(r'\d{1,3}', v) for v in up.values())): header.insert(0, h - 1)
    while i + 1 < len(order) and len(header) < 3:
        q = order[i + 1]; cur, nxt = rows[order[i]], rows[q]
        if q != order[i] + 1 or not all(_known(v) or re.fullmatch(r'\d{1,2}(?:[./]\d{1,2})?|\d차', v) for v in nxt.values()) or any(map(_strong, nxt.values())): break
        gap = any(c not in cur for c in nxt); tall = any(a <= order[i] and c >= q for a, _, c, _ in spans(q)); wide = any(a == order[i] and d > b for a, b, _, d in spans(order[i]))
        idc = [c for c, v in cur.items() if (header_kind(v) or '').rstrip('?') in ('성명', '학번', '출석번호')]
        def under(c):                                              # 위가 비었거나 묶음 제목이거나 날짜 번호일 때만 열 이름의 둘째 줄이다
            if c not in cur: return not _NUMB.fullmatch(nxt[c])
            if any(a <= order[i] <= x and b <= c <= d and (d > b or x >= q) for a, b, x, d in sh.merges): return True
            return c + 1 not in cur and c + 1 in nxt or bool(re.fullmatch(r'\d{1,2}(?:[./]\d{1,2})?', cur[c])) and not _NUMB.fullmatch(nxt[c])
        if not all(map(under, nxt)): break
        if not (gap or tall or wide) or any(c in nxt and header_kind(cur[c]) != '보호자' and not wide for c in idc): break
        header.append(q); i += 1
    grid = {}
    for k, r in enumerate(header):
        line = dict(rows[r])
        for a, b, c, d in sh.merges:
            if a <= r <= c and b in rows.get(a, {}):
                for x in range(b, d + 1): line.setdefault(x, rows[a][b])
        if k + 1 < len(header) and not any(a == r and d > b for a, b, c, d in sh.merges):
            last = None
            for x in range(sh.width()):
                if x in line: last = line[x]
                elif last and x in rows[header[k + 1]]: line[x] = last
        for x, v in line.items():
            if v not in grid.setdefault(x, []): grid[x].append(v)
    # 자료 줄
    idcols = [c for c, v in grid.items() if (header_kind(' / '.join(v)) or '').rstrip('?') in ('성명', '학번')]
    hv = [set(rows[r].values()) for r in header]; prev = header[-1]
    for r in order[i + 1:]:
        cells = rows[r]; vals = list(cells.values()); gap = r > prev + 1; prev = r
        if set(vals) in hv: t.repeats.append(r); continue
        if len(vals) == 1:
            c0 = min(cells); wide = any(a == r and b == c0 and d - b >= 2 for a, b, _, d in sh.merges)
            who = (header_kind(' / '.join(grid.get(c0, []))) or '').rstrip('?') in ('성명', '학번', '번호', '출석번호'); v0 = re.sub(r'^\s*[*#•\-]\s*', '', vals[0])
            alone = who and not wide and len(v0) <= 20 and not re.search(r'[:：]|이하\s*여백|확인|^끝$|^이상', v0) and (_person_like(v0) or _personal(v0) or re.fullmatch(r'\d{1,3}', v0))   # 이름만 적힌 학생 줄
            if len(grid) > 1 and not alone and (gap or wide or re.match(r'\s*(?:※|\*|#|주\)|주:|비고\s*:|☞|•|-\s)', vals[0])): t.notes.append(r); continue
        elif gap and not any(map(_strong, vals)) and len({v for v in vals if _known(v)}) >= max(2, .6 * len(vals)) and any(header_kind(v) for v in vals):
            t.problem = '한 시트에 표가 여러 개'; t.detail = '%d번째 줄과 %d번째 줄에서 표가 따로 시작하는 것으로 보입니다.' % (header[0], r); t.header = header; return t
        if _total_row(cells, idcols) and not any(map(_personal, vals)): t.totals.append(r); continue
        t.data.append(r)
    if grid and misread(sh, header, t.data):
        t = Table(); t.problem = '세로로 적은 서식'; t.detail = '항목 이름 옆에 값을 적은 서식으로 보입니다.'; return t
    t.above = [r for r in order if r < header[0]]
    t.header = header; cols = sorted(set(grid) | {c for r in t.data for c in rows[r]})
    for c in cols:
        x = Column(); x.c = c; parts = grid.get(c, []); x.raw = ' / '.join(parts); vals = _sample([rows[r][c] for r in t.data if c in rows[r]])
        lab = [title_label(p) for p in parts]; x.label = ' / '.join(a for a, _ in lab) or '이름 없는 열'; x.known = bool(lab) and all(b for _, b in lab)
        x.type = value_type(vals); hk = next((k for k in [header_kind(x.raw)] + [header_kind(p) for p in reversed(parts)] if k), None); vk = value_kind(vals)
        if vk in ('전화번호', '주민번호', '여권번호') and _THING_ID.search(W.N(x.raw)) and all(re.fullmatch(r'[1-9]\d+|M\w+', v) for v in vals): vk = None   # 숫자만으로는 물건 번호와 구별되지 않는다. 열 이름이 물건 번호라고 하면 그것을 따른다
        if hk == '성명?': hk = '성명' if not vals or sum(map(_person_like, vals)) >= .3 * len(vals) and (vk or len(set(vals)) >= .5 * len(vals) or any(W.name_grade(v) for v in vals)) else None
        if hk == '교직원?':
            who = re.search(r'(?:담임|교사|강사|담당자|위원|직원|주무관|선생님)(?:명|이름|성명)?$', W.N(parts[-1] if parts else '')) and len(set(vals)) >= 3 and sum(_person_like(v) and not re.search(r'(?:부|과|실|팀|계|센터|학교|반|위원회)$', v) for v in vals) >= .8 * len(vals)   # 외국 이름처럼 꼴로 알 수 없는 이름
            hk = '담당자 이름' if vk or who or vals and sum(_names_in(v) > 0 for v in vals) >= .4 * len(vals) else None
        if hk == '계좌?': hk = '계좌' if vals and sum(bool(W.ACCNO.search(v)) for v in vals) >= .5 * len(vals) else None
        if hk == '계정?': hk = '계정' if vals and sum(bool(re.search(r'[A-Za-z0-9_.]{3}', v)) for v in vals) >= .5 * len(vals) and len(set(vals)) >= .5 * len(vals) else None
        if hk == '번호?' and vk: hk = vk                            # 열 이름이 '번호'여도 값이 전화번호나 학번이면 그것으로 본다
        x.kind = None if hk == '저자' else hk or vk
        if x.kind == '주소' and x.type in ('긴 글', '숫자') and not vk: x.kind = None if hk != '주소' else x.kind
        t.columns.append(x)
    grid_names = sum(x.kind in ('이름이 든 칸', '이름으로 보이는 값') for x in t.columns) >= 2   # 이름이 여러 열에 흩어진 표
    for x in t.columns:
        if grid_names and not x.kind and any(_strong(rows[r].get(x.c, '')) for r in t.data): x.kind = '이름으로 보이는 값'
    person = any(x.kind and x.kind not in ('번호?', '담당자 이름') for x in t.columns)
    for x in t.columns:                                            # 뜻을 모르는 열에 자릿수가 같고 겹치지 않는 긴 번호가 있으면 학번으로 본다
        vals = [rows[r][x.c] for r in t.data if x.c in rows[r]]
        if person and not x.kind and not x.known and len(vals) >= 3 and all(re.fullmatch(r'[A-Za-z]{0,2}\d{7,10}', v) for v in vals) and len({len(v) for v in vals}) == 1 and len(set(vals)) == len(vals): x.kind = '학번'
    # 열 이름을 새로 붙인 표에서는 원래 열 이름이 자료 첫 줄로 밀려 있을 수 있다. 그 줄도 열 이름으로 보고 판단한다
    old = rows[t.data[0]] if t.data else {}; old = old if len(old) >= 2 and sum(bool(header_kind(v)) for v in old.values()) >= 2 and not any(map(_personal, old.values())) else {}
    for x in t.columns:
        if x.kind or x.c not in old: continue
        k = header_kind(old[x.c]) or ''; vals = [rows[r][x.c] for r in t.data[1:] if x.c in rows[r]]; n = W.N(re.sub(r'\([^)]*\)', '', old[x.c]))
        if k and not k.endswith('?') and k != '저자': x.kind = k
        elif k == '성명?' and vals and sum(map(_person_like, vals)) >= .3 * len(vals): x.kind = '성명'
        elif _each_person(n, vals): x.kind = '개인별 번호'
    for x in t.columns:                                            # 사람 표에서 성씨로 시작하는 세 글자가 줄지은 열('차주', '캐디명')과 동·호수
        vals = [rows[r][x.c] for r in t.data if x.c in rows[r]]; n = W.N(x.raw.split(' / ')[-1])
        if not person or x.kind or len(vals) < 3 or header_kind(x.raw) == '저자' or THING.search(n): continue
        if sum(bool(re.fullmatch(r'[가-힣]{3}', v)) and v[0] in W.SUR_ALL and v[2] not in W.TAIL_BAD and v not in VOC and v not in W.NOT and v not in DAILY and v not in titles.ALL and not re.search(r'[시군구읍면동리역산강천섬도]$', v) for v in vals) >= .6 * len(vals) and len(set(vals)) >= .5 * len(vals) and Counter(v[-1] for v in vals).most_common(1)[0][1] < .6 * len(vals): x.kind = '이름으로 보이는 값'
        elif sum(W.name_grade(m[1]) == 2 for m in (re.fullmatch(r'[^()]{1,10}\(([가-힣]{3})\)', v) for v in vals) if m) >= .7 * len(vals) and len(set(vals)) >= .8 * len(vals): x.kind = '이름이 든 칸'      # '별이(윤가람)'. 같은 과목이 되풀이되는 시간표는 아니다
        elif re.search(r'동호|세대|호수|호실', n) and sum(bool(re.fullmatch(r'\d{3,4}\s?(?:동|-)\s?\d{3,4}\s?호?', v)) for v in vals) >= .7 * len(vals): x.kind = '주소'
    for x in t.columns:                                            # 사람 명단에서 줄마다 다른 '신도번호', '차트번호' 같은 열은 그 사람의 번호로 본다
        vals = [rows[r][x.c] for r in t.data if x.c in rows[r]]; n = W.N(re.sub(r'\([^)]*\)', '', x.raw.split(' / ')[-1]))
        if person and not x.kind and _each_person(n, vals): x.kind = '개인별 번호'
        if person and not x.kind and re.search(r'.(?:id|아이디|계정)$', n) and not _THING_ID.search(n) and len(vals) >= 2 and len(set(vals)) >= .8 * len(vals) and sum(bool(re.fullmatch(r'@?[A-Za-z][\w.\-]{2,30}', v)) for v in vals) >= .6 * len(vals): x.kind = '계정'   # 사람 표의 '블로그 ID'. 사람 열이 없는 표의 '센서 ID'는 보지 않는다
    labs = {W.N(x.raw.split(' / ')[-1]) for x in t.columns}; seat = bool(labs & {'반', '학급', '학년반'}) and bool(labs & {'번호', '번'})   # 반과 번호가 함께 있으면 학생을 짚을 수 있다
    for x in t.columns:
        if x.kind == '번호?': x.kind = '출석번호' if person or seat and W.N(x.raw.split(' / ')[-1]) in ('번호', '번') else None
    dup = Counter(W.N(x.raw.split(' / ')[-1]) for x in t.columns if x.kind in ('성명', '학번') and header_kind(x.raw))   # '1반 / 성명', '2반 / 성명'도 되풀이로 본다
    last = Counter(W.N(x.raw.split(' / ')[-1]) for x in t.columns); same = Counter(W.N(x.raw) for x in t.columns if x.kind in ('성명', '학번'))
    if any(v > 1 for v in same.values()) or any(v > 1 for v in dup.values()) and sum(v for v in last.values() if v > 1) >= .6 * len(t.columns):
        t.problem = '여러 단으로 나뉜 표'; t.detail = '같은 식별 열이 옆으로 되풀이되어 한 줄에 사람이 여러 명 있습니다.'
    if not t.data and not t.problem: t.problem = '자료 줄이 없음'; t.detail = '%s번째 줄을 열 이름으로 보았고, 그 아래에 자료가 없습니다.' % ', '.join(map(str, header))
    if not t.problem and (con.get(h, 0) >= 2 or sum(map(_known, rows[h].values())) >= 2):   # 열 이름 줄이 확실하면 사전에 없는 열 이름도 보여 준다. 사람 이름이나 번호처럼 생긴 것은 계속 가린다
        for x in t.columns:
            if not x.known and x.raw and not (x.kind in ('이름으로 보이는 값', '이름이 든 칸') and not header_kind(x.raw)) and all(map(_plain_title, grid.get(x.c, []))): x.label = x.raw
    for x in t.columns:
        if sh.opened and x.kind not in FIXED and {W.N(x.raw), W.N(x.raw.split(' / ')[-1])} & set(sh.opened): x.kind = None; x.opened = True
    return t

_TITLE_END = re.compile(r'(?:이름|명|번호|코드|일자|일시|금액|비용|수량|횟수|점수|등급|구분|종류|유형|상태|여부|내용|사유|비고|지역|장소|시간|기간|단위|규격|위치|비율|결과|방식|분야|기관|부서)$')
def _plain_title(p):
    """사전에 없는 열 이름을 그대로 보여 줘도 되는지. 첫 사람의 자료가 열 이름 자리에 온 것일 수 있어, 이름·번호처럼 생긴 것은 안 된다."""
    q = re.sub(r'\([^)]*\)', '', p).strip()
    if not q or len(p) > 20 or _sentence(p) or re.search(r'@|\d{3}', p) or any(r.search(p) for _, r in PAT) or W.roman_name(q) or re.fullmatch(r'[A-Z][a-z]+(?: [A-Z][a-z]+)+', q): return False
    if any(W.name_grade(w) == 2 or len(w) >= 3 and W.name_grade(w[:3]) and w[:3] not in VOC and w[:3] not in DAILY for w in re.split(r'[\s()/_\-·,]+', p) if w): return False     # '윤가람 관찰', '윤가람점수'
    if _TITLE_END.search(q): return W.name_grade(q) < 2
    return not (_personal(q) or W.name_grade(q) or re.fullmatch(r'[가-힣]{2,4}', q) and q[0] in W.SUR_ALL or ' ' in q and not any(w in VOC or w in DAILY for w in q.split()))

def _headless(sh, t, order, why):
    """열 이름을 정하지 못한 표: 값은 보이지 않고 줄 번호와 열마다의 꼴만 알려 준다."""
    rows = sh.rows; wide = [r for r in order if len(rows[r]) >= 2] or order; first = wide[0]; body = [r for r in order if r >= first]
    t.problem = '열 이름을 찾지 못함'; t.above = [r for r in order if r < first]
    t.detail = why + ' 여러 칸이 채워진 첫 줄은 %d번째 줄이고, 거기서부터 내용이 있는 줄은 %d줄입니다.' % (first, len(body))
    t.shape = {'first': first, 'count': len(body), 'width': sh.width(), 'cols': []}
    for c in range(sh.width()):
        vals = [rows[r][c] for r in body if c in rows[r]]
        if vals: t.shape['cols'].append((c, value_kind(vals), value_type(vals)))
    return t

# 값이 이름처럼 보이지 않아도(외국 이름, 한두 줄짜리 표) 열 이름의 짝으로 학생 표를 알아본다
_STUDENT_COL = re.compile(r'점수|성적|등급|석차|\d차|기록|출결|출석|결석|지각|희망|학년|학급|성별|국적|평가|수행|과제|제출|태도|참여|관찰|상담|세특|특기사항|활동|소감|느낀점|발표|동아리|모둠|진로|담임|보호자|학부모|학번|생일|생년|혈액형|신장|체중|알레르기|중간|기말|내신|수강|선택과목|^번호$|^번$|^\d*반$|^조$|^키$|^(?:국어|수학|영어|과학|사회|한국사|체육|음악|미술|정보|국|영|수)$'
                          r'|student|score|grade|class|attendance|absence|gender|birth|guardian|parent|homeroom|midterm|final|quiz|exam|homework|assignment')
_THING_COL = re.compile(r'종류|크기|용량|확장자|수정한|가격|단가|금액|수량|재고|규격|색상|제조|모델|품목|품명|제품|물품|개화|서식지|먹이|원소|기호|시대|업적|재위|출판|저자|면적|바코드|용도|기능|원산지|칼로리|price|qty|quantity|stock|size|type|categor|sku|colou?r|brand|cost|path|file|version|modified|unit|weight|barcode')
_NAME_EN = ('name', 'fullname', 'firstname', 'lastname', 'firstlastname')
def _roster(sh, t):
    """'학생' 열이나, '이름' 옆에 학생 표다운 열이 있는지: '막음', '모름', None"""
    order = sorted(sh.rows)
    for i, r in enumerate(order[:15]):
        if t.header and t.problem in (None, '자료 줄이 없음') and r not in t.header: continue   # 열 이름 줄을 알면 그 줄만 본다
        cells = sh.rows[r]
        if any(map(_sentence, cells.values())): continue
        for c, v in cells.items():
            n = W.N(v)
            if len(v) > 20 or header_kind(v) not in ('성명', '성명?') or THING.search(n) or not safe_label(v)[1]: continue
            vals = [x for x in (sh.rows[q].get(c, '') for q in order[i + 1:i + 300]) if x and x != v]
            people = [x for x in vals if re.search(r'[가-힣A-Za-z]{2}', x) and not re.search(r'\d|\.[A-Za-z]{2,5}$', x) and len(x) <= 40 and x not in VOC and x not in W.NOT and not _sentence(x)]
            if not people or len(people) < .5 * len(vals): continue
            near = [W.N(x) for k, x in cells.items() if k != c and len(x) <= 30]
            if len(near) < 2 and i + 1 < len(order): near += [W.N(x) for k, x in sh.rows[order[i + 1]].items() if k != c and len(x) <= 12 and _known(x)]   # 두 줄 열 이름
            student, thing = any(map(_STUDENT_COL.search, near)), any(map(_THING_COL.search, near))
            if n in _NAME_EN:                                      # 영어 name은 물건 이름에도 흔하다
                full = sum(bool(W.roman_name(x) or re.fullmatch(r"[A-Z][a-z'\-]+(?: [A-Z][a-z'\-]*\.?){1,3}", x) or W.name_grade(x)) for x in people) >= .6 * len(people)
                if student and not thing or full and (student or not thing): return '막음' if student else '모름'
            elif n in ('학생', '학생이름', '학생명', 'student', 'studentname'): return '막음'
            elif student and not thing: return '막음'
            elif sh.width() == 1: return '모름'
    return None

def _hidden(sh, t):
    """도구가 빼는 열이면 훅도 막는다. 도구와 훅의 판단이 어긋나 원본이 통째로 열리는 일을 막는다."""
    out = []; heads = [W.N(x.raw) for x in t.columns]; blob = ' '.join(heads) + ' ' + ' '.join(v for r in t.above[:5] for v in sh.rows[r].values())
    for x in t.columns:
        vals = [v for v in (sh.rows[r].get(x.c) for r in t.data) if v]
        if not vals: continue
        if x.kind in FIXED + ('계좌', '이메일'):
            if x.kind != '이메일' or not all(W.OFFICE.match(m) for v in vals for m in W.MAIL.findall(v)) and not W.ORG.search(blob): out.append(x.kind)
        elif x.kind == '전화번호':
            if any(W.MOB.search(v) or re.fullmatch(r'0?1[016789]\d{7,8}', v) for v in vals): out.append(x.kind)          # 유선전화만 있으면 기관 번호로 본다
        elif x.kind == '성명' and len(vals) >= 2 and (W.L_SURE.search(W.N(x.raw)) or W.person_word(W.N(x.raw.split(' / ')[-1]))) and not any(map(_THING_COL.search, heads)) and sum(map(_person_like, vals)) >= .6 * len(vals): out.append(x.kind)
        elif x.kind == '담당자 이름' and len(vals) >= 3: out.append(x.kind)
    for _, k, _ in (t.shape['cols'] if t.shape else ()):
        if k in FIXED + ('계좌',): out.append(k)
    return sorted(set(out))

STRONG = ('성명', '학번', '출석번호', *FIXED, '생년월일', '계좌', '보호자', '계정')
def judge(book):
    from . import document                                         # document가 이 파일을 쓰므로 여기서 부른다
    if book.kind in document.KINDS: return document.judge(book)
    return judge_book(book)

def judge_book(book):
    from . import glue
    v, why = _judge_book(book); mail = book.kind == 'pdf' and v == '막음' and set(why) <= {'이메일'}
    if mail: why = sorted({*why, *(k for sh in book.sheets if sh.rows and not sh.note for t in [find_table(sh)] for k in grid_kinds(sh, t) + [x.kind for x in t.columns if x.kind in STRONG and x.type != '빈칸' and header_kind(x.raw) in STRONG])})   # PDF는 메일만 있으면 통과시키므로 다른 것이 더 있는지 끝까지 본다
    if v == '막음' and not mail or not any(map(glue.split, book.sheets)): return v, why
    for by in ('', ' '):
        a, b = _judge_book(glue.book(book, by))
        if a == '막음' and not mail: return a, b
        if mail: why = sorted({*why, *b})
    return v, why
def _judge_book(book):
    """파일을 직접 읽어도 되는지: ('막음'|'모름'|'통과', [식별 열 종류])"""
    sheets = []
    for sh in book.sheets:
        if sh.rows:
            w = min(sh.width(), 400)
            sheets.append((sh.name, [[line.get(c, '') for c in range(w)] for line in (sh.rows.get(r, {}) for r in range(1, max(sh.rows) + 1))] if max(sh.rows) < 4 * len(sh.rows) + 2000 else [[l.get(c, '') for c in range(w)] for _, l in sorted(sh.rows.items())]))
        if sh.side: sheets.append(('#메모·글상자', [[x] for x in sh.side]))
    if len(book.sheets) == 1 and book.kind != 'csv' and book.sheets[0].rows: sheets[0] = ('시트', sheets[0][1])
    pii, amb, _ = W.evidence(sheets)
    why = [k for k, _ in pii.most_common()]
    if set(why) <= {'이름표 아래 이름'} and not amb and 0 < sum(len(x) for sh in book.sheets for x in sh.rows.values()) <= 2000 and all(blank(sh, find_table(sh)) for sh in book.sheets if sh.rows): return '통과', []   # 항목 이름만 있는 빈 신청서 양식
    names = [s.name for s in book.sheets if W.name_grade(s.name) == 2 and s.name not in VOC]
    if len(names) >= 2 and '이름이 줄지은 열' not in why: why.append('시트 이름')
    found = []
    for sh in book.sheets:
        if not sh.rows or why: continue
        t = find_table(sh); found.append((sh, t)); why += grid_kinds(sh, t)
        why += sorted({x.kind for x in t.columns if x.kind in STRONG and x.type != '빈칸' and header_kind(x.raw) in STRONG and x.kind != '출석번호' and W.N(x.raw) != 'id'})   # id는 물건 목록에도 흔하다
        if any(x.kind == '출석번호' and x.type != '빈칸' for x in t.columns) and {W.N(x.raw.split(' / ')[-1]) for x in t.columns} & {'반', '학급', '학년반'}: why.append('출석번호')
        why += _hidden(sh, t)
        if not why and any(x.kind == '성명' for x in t.columns) and any(re.search(r'국적|성별|학년|^반$|담임|동아리|진로|신장|체중|^키$', W.N(x.raw)) for x in t.columns): why.append('성명')
    if not why and any(x.kind == '담당자 이름' for _, t in found for x in t.columns): why.append('담당자 이름')
    if not why:
        seen = {_roster(sh, t) for sh, t in found}
        if '막음' in seen: why.append('성명')
        elif '모름' in seen: amb['이름 열'] += 1
    if not why:
        from .known import told                                    # known이 이 파일을 쓰므로 여기서 부른다
        if any(told(sh, t) for sh, t in found): why.append('글 속의 사람 이름')
    if why: return '막음', why
    if amb: return '모름', [k for k, _ in amb.most_common()]
    return '통과', []

def judge_path(path, seconds=25):
    """경로 하나를 판정한다. 읽지 못하면 표 확장자는 '모름', 글 파일은 '통과'."""
    e = ext(path)
    if e in MAYBE: return _judge_loose(path, time.monotonic() + seconds)
    try: book = read(path, time.monotonic() + seconds)
    except Unreadable as x: return '모름', [str(x)]
    return judge(book)

def _surely_students(book):
    """웹 문서의 표가 학생 표라는 강한 근거가 있는지: 학번·주민번호 열이 있거나, 이름 옆에 점수·번호·출결 같은 열이 있다."""
    for sh in book.sheets:
        if not sh.rows: continue
        t = find_table(sh)
        if any(header_kind(x.raw) in ('학번', *FIXED) and x.type != '빈칸' for x in t.columns) or t.shape and any(k == '학번' for _, k, _ in t.shape['cols']) or _roster(sh, t) == '막음': return True
    return False

def _judge_loose(path, end):
    """txt·확장자 없음·out·tmp·bak처럼 표가 아닐 때가 많은 파일. 웹 문서나 설정을 저장해 둔 것이 대부분이라, 확장자를 바꾼 학생 표라는 강한 근거가 있을 때만 막는다."""
    if os.path.getsize(path) > 50_000_000: return '통과', []
    if ext(path) in MD:
        try: return judge(read(path))
        except Unreadable: return '통과', []
    try: book = read(path, min(end, time.monotonic() + 8))         # 큰 기록 파일(.out)에 표 표시가 조금 든 경우 오래 붙잡지 않는다
    except Unreadable: book = None
    if book and book.kind != 'csv':
        v, why = judge(book)
        if book.kind != 'html': return (v, why) if v == '막음' else ('통과', [])   # 이진 엑셀이나 XML 표
        if v != '통과' and _surely_students(book): return '막음', why
    try: book = read_csv(path)                                     # 그 밖에는 구분 글자로 칸이 고르게 나뉜 글만 표로 본다
    except Unreadable: return '통과', []
    n = [len(r) for r in list(book.sheets[0].rows.values())[:50]]
    if not n or sum(x >= 2 and x == Counter(n).most_common(1)[0][0] for x in n) < .7 * len(n): return '통과', []
    return judge(book)
