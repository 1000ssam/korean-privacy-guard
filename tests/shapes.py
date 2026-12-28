"""여러 모양의 가상 표를 만든다. 모든 이름·번호는 지어낸 값이다.
각 함수는 (파일 경로, 새면 안 되는 값들, 보여야 하는 값들, 멈춰야 하는지)를 돌려준다."""
import csv
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
NAMES = ['김민준', '이서연', '남궁민', '이솔', '박하늘', '최가온', '응우옌티흐엉', '정도윤', '강수아', '황보라', '윤지우', '조은']
PH = ['010-%d-%04d' % (2300 + i * 7, 1111 * (i % 9) + i) for i in range(12)]
SID = [str(20301 + i) for i in range(12)]
TEXT = ['기후 변화 자료를 비교하며 해결 방안을 제시함', '토론에서 상대의 근거를 정리해 반박함', '실험 결과의 오차 원인을 스스로 찾아냄']
T = lambda i: TEXT[i % 3] + ' %d' % i

def book(p, sheets, merges=None):
    wb = Workbook(); wb.remove(wb.active)
    for n, rows in sheets.items():
        ws = wb.create_sheet(n)
        for r in rows: ws.append(r)
        for m in (merges or {}).get(n, ()): ws.merge_cells(m)
    wb.save(p); return p

def plain(d):
    return book(d / '명렬표.xlsx', {'Sheet1': [['번호', '성명', '성별', '활동 내용']] + [[i + 1, n, '남여'[i % 2], T(i)] for i, n in enumerate(NAMES)]}), NAMES, [T(3), '활동 내용'], False
def title(d):
    rows = [['2026학년도 2학년 3반 명렬표'], ['담임: 문서윤'], [], ['학번', '이름', '연락처', '수행평가 점수', '비고']] + [[int(SID[i]), n, PH[i], 70 + i, '전입' if i == 3 else None] for i, n in enumerate(NAMES)] + [['평균', None, None, 75.5, None], [], ['※ 최저점 학생: 김민준 (개별 지도)']]
    return book(d / '제목 줄.xlsx', {'2-3': rows}, {'2-3': ['A1:E1', 'A2:E2']}), NAMES + PH + SID + ['문서윤'], ['70', '전입', '수행평가 점수'], False
def two_line(d):
    rows = [['학번', '성명', '국어', None, '수학', None], [None, None, '중간', '기말', '중간', '기말']] + [[SID[i], n, 60 + i, 70 + i, 80 + i, 50 + i] for i, n in enumerate(NAMES)]
    return book(d / '두 줄.xlsx', {'성적': rows}, {'성적': ['A1:A2', 'B1:B2', 'C1:D1', 'E1:F1']}), NAMES + SID, ['국어 / 중간', '수학 / 기말', '61'], False
def merged_log(d):
    rows, m, r = [['성명', '날짜', '누가기록']], [], 2
    for i, n in enumerate(NAMES[:5]):
        rows += [[n if k == 0 else None, '2026-04-%02d' % (i * 3 + k + 1), T(i * 3 + k)] for k in range(3)]; m.append('A%d:A%d' % (r, r + 2)); r += 3
    return book(d / '누가기록.xlsx', {'기록': rows}, {'기록': m}), NAMES[:5], [T(4), '2026-04-05'], False
def cp949(d):
    p = d / '성적.csv'
    with open(p, 'w', encoding='cp949', newline='') as f: csv.writer(f).writerows([['학년', '반', '번호', '성명', '생년월일', '탐구 주제', '보호자 연락처', '이메일']] + [[2, 3, i + 1, n, '2009-03-%02d' % (i + 1), T(i), PH[i], 'stu%d@example.com' % i] for i, n in enumerate(NAMES)])
    return p, NAMES + PH + ['2009-03-04', 'stu3@example.com'], [T(5), '탐구 주제'], False
def vague(d):
    return book(d / '모호.xlsx', {'data': [['항목', '값1', '내용', '결과']] + [['가', n, T(i), i] for i, n in enumerate(NAMES)]}), [n for n in NAMES if n != '응우옌티흐엉'], [T(1)], False
def identity(d):
    rows = [['이름', '주민등록번호', '주소', '계좌번호', '희망 진로']] + [[n, '09%02d15-3%06d' % (i % 12 + 1, 123456 + i), '경기도 가상시 별빛로 %d 101동 50%d호' % (i + 1, i % 9), '110-22-%06d' % (4242 + i), '간호사'] for i, n in enumerate(NAMES)]
    return book(d / '신상.xlsx', {'Sheet1': rows}), NAMES + [r[k] for r in rows[1:] for k in (1, 2, 3)], ['간호사'], False
def joined(d):
    rows = [['인적사항', '신청 주제']] + [['2학년 3반 %d번 %s' % (i + 1, n), '환경'] for i, n in enumerate(NAMES)]
    return book(d / '한 칸.xlsx', {'Sheet1': rows}), NAMES, ['환경'], False
def form(d):
    p = d / '설문.csv'
    with open(p, 'w', encoding='utf-8', newline='') as f: csv.writer(f).writerows([['타임스탬프', '1. 학번과 이름을 쓰세요(예: 10101 홍길동)', '2. 희망 주제', '3. 느낀 점']] + [['2026/03/%02d 오후 1:05' % (i + 1), SID[i] + ' ' + n, '인권', T(i)] for i, n in enumerate(NAMES)])
    return p, NAMES + SID + ['홍길동'], ['인권', T(2)], False
def hidden(d):
    p = book(d / '숨은 시트.xlsx', {'집계': [['과목', '평균'], ['국어', 71.2], ['수학', 63.4]], '원본': [['학번', '이름', '점수']] + [[SID[i], n, 50 + i] for i, n in enumerate(NAMES)]}); wb = load_workbook(p); wb['원본'].sheet_state = 'veryHidden'; wb.save(p)
    return p, NAMES + SID, ['국어', '51'], False
def name_sheets(d):
    return book(d / '학생별.xlsx', {n: [['날짜', '관찰 내용'], ['2026-05-01', T(i)]] for i, n in enumerate(NAMES[:6])}), NAMES[:6], [T(2)], False
def across(d):
    return book(d / '가로.xlsx', {'Sheet1': [['평가 요소'] + NAMES[:6]] + [[k] + ['상', '중', '하', '상', '중', '하'] for k in ('주제 이해', '협업', '발표')]}), NAMES[:6], [], False
def seats(d):
    return book(d / '자리.xlsx', {'Sheet1': [['3학년 5반 자리 배치표']] + [NAMES[i:i + 4] for i in range(0, 12, 4)]}), NAMES, [], False
def no_header(d):
    p = d / '열이름없음.csv'
    with open(p, 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows([[SID[i], n, 70 + i] for i, n in enumerate(NAMES)])
    return p, NAMES + SID, [], True
def side_by_side(d):
    return book(d / '두 단.xlsx', {'Sheet1': [['번호', '이름', '번호', '이름']] + [[i + 1, NAMES[i], i + 7, NAMES[i + 6]] for i in range(6)]}), NAMES, [], True
def side_by_class(d):
    rows = [['2학년 명렬'], ['2학년 1반', None, '2학년 2반', None], ['번호', '성명', '번호', '성명']] + [[i + 1, NAMES[i], i + 1, NAMES[i + 6]] for i in range(6)]
    return book(d / '반별 두 단.xlsx', {'Sheet1': rows}, {'Sheet1': ['A1:D1', 'A2:B2', 'C2:D2']}), NAMES, [], True
def card(d):
    return book(d / '카드.xlsx', {'Sheet1': [['항목', '내용'], ['성명', '김민준'], ['생년월일', '2009.03.14'], ['보호자 연락처', PH[0]], ['희망 진로', '간호사']]}), ['김민준', PH[0], '2009.03.14'], ['간호사'], False
def two_tables(d):
    rows = [['번호', '성명', '점수']] + [[i + 1, n, 50] for i, n in enumerate(NAMES[:4])] + [[], ['학번', '이름', '활동 내용']] + [[SID[i], NAMES[i + 4], T(i)] for i in range(4)]
    return book(d / '표 두 개.xlsx', {'Sheet1': rows}), NAMES[:8] + SID[:4], [], True
def comments(d):
    p = book(d / '비품.xlsx', {'Sheet1': [['물품', '수량', '메모'], ['삼각대', 3, None], ['마이크', 2, None], ['책상', 9, None]]}); wb = load_workbook(p); wb.active['A3'].comment = Comment('김도윤 학생이 빌려감 010-2345-6789', '작성'); wb.save(p)
    return p, ['김도윤', '010-2345-6789'], ['삼각대'], False
def parent_first(d):
    rows = [['학생명', '보호자명', '관계', '보호자 휴대폰', '알레르기', '상담 내용']] + [[n, '문' + n[1:], '모', int('10' + PH[i][4:].replace('-', '')), '땅콩' if i == 2 else None, '집 전화 031-222-%04d로 연락하기로 함. 진로 고민이 많음' % (1000 + i) if i < 2 else T(i)] for i, n in enumerate(NAMES)]
    return book(d / '상담.xlsx', {'Sheet1': rows}), NAMES + ['문' + n[1:] for n in NAMES] + [PH[i][4:].replace('-', '') for i in range(12)] + ['031-222-1000'], ['땅콩', T(4), '진로 고민이 많음'], False
ALL = [plain, title, two_line, merged_log, cp949, vague, identity, joined, form, hidden, name_sheets, across, seats, no_header, side_by_side, side_by_class, card, two_tables, comments, parent_first]

# 학생 정보가 없는 평범한 파일
def safe(d):
    out = []
    out.append(book(d / '예산.xlsx', {'Sheet1': [['항목', '산출 근거', '금액'], ['교구 구입', '50,000원×10개', 500000], ['도서 구입', '15,000원×40권', 600000]]}))
    out.append(book(d / '시간표.xlsx', {'Sheet1': [['교시', '월', '화', '수', '목', '금']] + [[i + 1, '국어', '수학', '영어', '체육', '음악'] for i in range(7)]}))
    out.append(book(d / '비품 목록.xlsx', {'Sheet1': [['관리번호', '품명', '수량', '설치장소']] + [['E-%03d' % i, x, i + 1, n] for i, (x, n) in enumerate(zip(['노트북', '정수기', '이동식 칠판', '현미경', '마이크'], ['교무실', '행정실', '과학실', '과학실', '강당']))]}))
    for name, rows, enc in (('학급평균.csv', [['반', '국어', '수학']] + [['%d반' % i, 70 + i, 60 + i] for i in range(1, 9)], 'cp949'), ('기관.csv', [['기관명', '대표전화', '주소']] + [['가상%s고등학교' % x, '031-222-33%02d' % i, '경기도 가상시 학교로 %d' % i] for i, x in enumerate(['중앙', '동부', '서부', '남부'])], 'utf-8'),
                            ('관찰만.csv', [['날짜', '관찰 기록']] + [['2026-05-0%d' % i, '박서준과 의견 충돌이 있었으나 대화로 해결하고 모둠 활동을 이어 감'] for i in range(1, 6)], 'utf-8-sig'), ('문항.csv', [['문항 번호', '정답', '배점']] + [[i + 1, i % 5 + 1, 4] for i in range(25)], 'utf-8')):
        with open(d / name, 'w', encoding=enc, newline='') as f: csv.writer(f).writerows(rows)
        out.append(d / name)
    return out
