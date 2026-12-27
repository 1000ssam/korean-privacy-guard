"""육안 확인용 가상 자료를 만든다. 이름은 모두 지어낸 것이다."""
import csv, random, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
sys.path.insert(0, str(Path(__file__).parent))
import shapes as S
d = Path(__file__).resolve().parents[1] / 'samples'; d.mkdir(exist_ok=True); wb = Workbook(); a = wb.active; a.title = '명렬표'
a.append(['2026학년도 2학년 3반 명렬표 (가상 자료)']); a.merge_cells('A1:D1'); a['A1'].font = Font(bold=True, size=14); a.append(['학번', '성명', '보호자 연락처', '비고'])
for i, n in enumerate(S.NAMES): a.append([int(S.SID[i]), n, S.PH[i], '전입' if i == 4 else None])
b = wb.create_sheet('누가기록'); b.append(['날짜', '성명', '활동 내용']); R = random.Random(1); rows = [(i, k) for i in range(12) for k in range(2)]; R.shuffle(rows)
ACT = ['기후 변화 자료를 비교하여 지역별 차이를 표로 정리함', '모둠 토론에서 상대 근거의 약점을 짚고 대안을 제시함', '인구 이동의 원인을 설문으로 조사하고 결과를 발표함', '시장 실패 사례를 찾아 정부 역할의 장단점을 설명함']
for i, k in rows: b.append(['2026-0%d-%02d' % (4 + k, i + 3), S.NAMES[i], ACT[(i + k) % 4]])
for ws in (a, b):
    for c in ws[2 if ws is a else 1]: c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor='DDEBF7'); c.alignment = Alignment(horizontal='center')
    for k, w in zip('ABCD', (12, 14, 50 if ws is b else 18, 12)): ws.column_dimensions[k].width = w
wb.save(d / '가상_2학년3반.xlsx')
with open(d / '가상_성적.csv', 'w', encoding='cp949', newline='') as f: csv.writer(f).writerows([['학번', '성명', '중간', '기말']] + [[S.SID[i], n, 60 + i * 3, 65 + i * 2] for i, n in enumerate(S.NAMES)])
with open(d / '가상_학급평균.csv', 'w', encoding='cp949', newline='') as f: csv.writer(f).writerows([['반', '국어', '수학']] + [['%d반' % i, 70 + i, 60 + i] for i in range(1, 9)])
