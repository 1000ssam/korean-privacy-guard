"""README의 순서도를 그린다. 고친 뒤 다시 돌린다.
  uv run --no-project --with pillow --with resvg-py python assets/make_flow.py <Pretendard 글꼴 폴더>
부품은 상자(box), 갈림길(ask), 화살표(go) 세 가지뿐이고 화살표는 직선과 90도 꺾임으로만 긋는다."""
import sys
from html import escape
from pathlib import Path
from PIL import ImageFont
HERE = Path(__file__).parent; FD = Path(sys.argv[1]); FONT = "Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', 'Noto Sans KR', sans-serif"
INK, SUB, LINE = '#111827', '#4b5563', '#64748b'
LOOK = {'rule': ('#ffffff', '#1d4ed8'), 'ai': ('#ffffff', '#6b7280'), 'user': ('#ffffff', '#111827'), 'stop': ('#fef2f2', '#b91c1c'), 'pass': ('#f3f4f6', '#6b7280'), 'done': ('#ecfdf5', '#047857'), 'ask': ('#dbeafe', '#1d4ed8')}
def face(size, bold): return ImageFont.truetype(str(next(FD.glob('*Pretendard-%s.*' % ('Bold' if bold else 'Regular')))), size)
def width(t, size, bold=False): return face(size, bold).getlength(t)

class Chart:
    def __init__(s, w, h, title, desc): s.w, s.h, s.title, s.desc, s.back, s.lines, s.items, s.n = w, h, title, desc, [], [], [], {}
    def text(s, x, y, t, size=15, bold=False, fill=SUB, anchor='middle', layer=None): (s.items if layer is None else layer).append('<text x="%g" y="%g" font-size="%g" font-weight="%d" fill="%s" text-anchor="%s">%s</text>' % (x, y, size, 700 if bold else 400, fill, anchor, escape(t)))
    def lane(s, x, w, name, note, fill, stroke, dash=''):
        s.back.append('<rect x="%g" y="12" width="%g" height="%g" rx="12" fill="%s" stroke="%s" stroke-width="1.5"%s/>' % (x, w, s.h - 24, fill, stroke, ' stroke-dasharray="7 5"' if dash else ''))
        s.text(x + w / 2, 42, name, 19, True, INK, layer=s.back); s.text(x + w / 2, 63, note, 14, layer=s.back)
    def _put(s, key, x, y, w, title, lines, look, shape):
        h = 34 + 21 * len(lines) + (14 if lines else 12); fill, stroke = LOOK[look]; pad = 34 if shape == 'ask' else 14
        for t, size, bold in [(title, 17, True)] + [(l, 14.5, False) for l in lines]:
            assert width(t, size, bold) <= w - pad, (key, t, round(width(t, size, bold)), w - pad)
        l, r, a, b = x - w / 2, x + w / 2, y - h / 2, y + h / 2; assert l >= 0 and r <= s.w and b <= s.h, key
        for k, (l2, r2, a2, b2) in s.n.items(): assert r <= l2 or l >= r2 or b <= a2 or a >= b2, ('겹침', key, k)
        s.n[key] = (l, r, a, b)
        s.items.append('<path d="M%g %gL%g %gL%g %gL%g %gL%g %gL%g %gz" fill="%s" stroke="%s" stroke-width="1.8" stroke-linejoin="miter"/>' % (l, y, l + 16, a, r - 16, a, r, y, r - 16, b, l + 16, b, fill, stroke) if shape == 'ask' else '<rect x="%g" y="%g" width="%g" height="%g" rx="9" fill="%s" stroke="%s" stroke-width="1.6"/>' % (l, a, w, h, fill, stroke))
        top = a + 28 if lines else y + 6
        s.text(x, top, title, 17, True, INK if look != 'stop' else '#991b1b')
        for i, t in enumerate(lines): s.text(x, top + 23 + 21 * i, t, 14.5)
    def box(s, key, x, y, w, title, lines=(), look='rule'): s._put(key, x, y, w, title, list(lines), look, 'box')
    def ask(s, key, x, y, w, title, lines=()): s._put(key, x, y, w, title, list(lines), 'ask', 'ask')
    def _side(s, spec):
        if not isinstance(spec, str): return spec
        k, d = spec.split('.'); l, r, a, b = s.n[k]; return {'l': (l, (a + b) / 2), 'r': (r, (a + b) / 2), 't': ((l + r) / 2, a), 'b': ((l + r) / 2, b)}[d]
    def go(s, a, b, via=(), label='', at=None, color=LINE, head=True):
        p = [s._side(a), *via, s._side(b)]
        for (x1, y1), (x2, y2) in zip(p, p[1:]): assert abs(x1 - x2) < .6 or abs(y1 - y2) < .6, ('비스듬한 선', a, b, p)
        s.lines.append('<path d="M%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="miter"%s/>' % ('L'.join('%g %g' % q for q in p), color, ' marker-end="url(#%s)"' % ('red' if color == '#b91c1c' else 'line') if head else ''))
        if label:
            (x1, y1), (x2, y2) = p[0], p[1]; x, y = at or (((x1 + x2) / 2, (y1 + y2) / 2 - (4 if y2 > y1 else 0))); w = width(label, 14.5, True) + 12
            s.items.append('<rect x="%g" y="%g" width="%g" height="22" rx="5" fill="#ffffff" stroke="#cbd5e1"/>' % (x - w / 2, y - 11, w)); s.text(x, y + 5, label, 14.5, True, INK)
    def part(s, x, y, n, title, lines=()):
        s.items.append('<circle cx="%g" cy="%g" r="15" fill="#1d4ed8"/>' % (x, y)); s.text(x, y + 6, n, 17, True, '#ffffff'); s.text(x, y + 42, title, 17, True, INK)
        for i, t in enumerate(lines): s.text(x, y + 65 + 20 * i, t, 14)
    def rule(s, y, x1, x2): s.back.append('<path d="M%g %gL%g %g" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="4 5"/>' % (x1, y, x2, y))
    def save(s, name):
        mark = ''.join('<marker id="%s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="%s"/></marker>' % m for m in (('line', LINE), ('red', '#b91c1c')))
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-labelledby="t d" font-family="%s"><title id="t">%s</title><desc id="d">%s</desc><defs>%s</defs><rect width="%d" height="%d" fill="#ffffff"/>%s</svg>\n' % (s.w, s.h, s.w, s.h, FONT, escape(s.title), escape(s.desc), mark, s.w, s.h, ''.join(s.back + s.lines + s.items))
        (HERE / (name + '.svg')).write_text(svg, encoding='utf-8')
        import resvg_py; (HERE / (name + '.png')).write_bytes(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=s.w * 2, font_dirs=[str(FD)], font_family='Pretendard')))

RED = '#b91c1c'
# ---------- 1. 요청부터 저장까지 ----------
U, A, B, I = 107, 336, 608, 889
c = Chart(1000, 1606, '요청부터 저장까지', '사용자가 말로 요청하면 AI가 도구를 쓰려 하고, 내 컴퓨터의 규칙이 실행 직전에 검사한다. 개인정보가 든 표를 직접 열려고 하면 막고, 전용 도구가 개인정보를 가린 내용만 넘긴다. AI의 결과는 이름이 든 사본에 넣고, 요청이 있을 때만 백업을 남기고 원본에 저장한다.')
c.lane(14, 186, '사용자', '말로 요청하고 확인', '#ffffff', '#9ca3af'); c.lane(212, 566, '내 컴퓨터', '정해진 규칙으로만 판단', '#eff6ff', '#1d4ed8'); c.lane(790, 198, 'AI 서비스', '내용이 넘어가는 곳', '#f9fafb', '#6b7280', 'dash')
c.box('요청', U, 122, 166, '말로 요청', ['“명단을 부서별로', '정리해 줘”'], 'user'); c.box('정함', I, 122, 166, '할 일을 정함', ['어떤 도구를 쓸지', '고릅니다'], 'ai')
c.box('도구', I, 252, 166, '도구 사용 요청', ['파일 읽기, 명령,', '전용 도구 등'], 'ai'); c.box('훅', B, 252, 236, '실행 직전 검사(훅)', ['AI가 부르지 않아도', '앱이 자동으로 돌립니다'])
c.ask('전용', B, 380, 236, '전용 도구를 쓰나?', ['이 플러그인의 도구인지 봅니다'])
c.ask('표', B, 508, 236, '개인정보가 든 표인가?', ['읽을 수 없는 표는 막습니다'])
c.box('실행', I, 508, 166, '그대로 실행', ['평소와 똑같습니다'], 'pass')
c.ask('허용', B, 636, 236, '사용자가 허용했나?', ['첫 줄에 “원본 허용 파일이름”'])
c.box('원본', I, 636, 166, '원본을 그대로 봄', ['주민·여권·면허번호가', '든 표는 허용 안 됨'], 'pass')
c.box('막음', B, 768, 236, '막음', ['내용은 넘기지 않고', '전용 도구를 쓰라고 안내합니다'], 'stop'); c.box('다시', I, 768, 166, '전용 도구로 요청', ['안내를 받고', '다시 요청합니다'], 'ai')
c.go('요청.r', '정함.l'); c.go('정함.b', '도구.t'); c.go('도구.l', '훅.r'); c.go('훅.b', '전용.t'); c.go('전용.b', '표.t', label='아니오'); c.go('표.r', '실행.l', label='아니오', at=(752, 508)); c.go('표.b', '허용.t', label='예'); c.go('허용.r', '원본.l', label='예', at=(752, 636)); c.go('허용.b', '막음.t', label='아니오', color=RED); c.go('막음.r', '다시.l', color=RED)
c.go('다시.r', '도구.r', via=[(981, 768), (981, 252)])
c.part(U, 330, '1', '열기 전에 막기', ['AI가 원본을', '직접 열지 못하게', '합니다'])
c.rule(842, 24, 978)
c.box('읽기', A, 912, 214, '표 읽기', ['원본을 내 컴퓨터에서 열어', '열 이름과 자료 줄을 찾습니다']); c.go('전용.l', '읽기.t', via=[(A, 380)], label='예', at=(412, 380))
c.ask('짜임', B, 912, 236, '표의 짜임이 분명한가?', ['열 이름과 자료를 구별합니다']); c.box('멈춤', I, 912, 166, '까닭을 받음', ['짐작하지 않고', '멈춥니다'], 'pass')
c.box('열', B, 1038, 236, '개인정보 열 빼기', ['성명, 연락처,', '주민등록번호, 계좌 등']); c.box('칸', B, 1158, 236, '남은 칸 가리기', ['번호는 [전화번호]처럼,', '이름은 [본인], [타인]으로'])
c.box('봄', I, 1158, 166, '가린 내용을 봄', ['이름 대신', '줄 번호를 받습니다'], 'ai')
c.go('읽기.r', '짜임.l'); c.go('짜임.r', '멈춤.l', label='아니오', at=(752, 912)); c.go('짜임.b', '열.t', label='예'); c.go('열.b', '칸.t'); c.go('칸.r', '봄.l')
c.part(U, 960, '2', '가려서 넘기기', ['남은 내용과', '줄 번호만', 'AI에게 갑니다'])
c.rule(1226, 24, 978)
c.box('결과', I, 1296, 166, '결과를 보냄', ['줄 번호별 글이나 값,', '또는 계산 코드'], 'ai'); c.box('작업', B, 1296, 236, '이름이 든 사본에 작업', ['줄 번호로 자리를 찾고, 원본이', '그 사이 바뀌었으면 멈춥니다'])
c.ask('저장', B, 1418, 236, '원본에 저장하라고 했나?', ['“원본에 저장해”']); c.box('백업', A, 1418, 214, '백업 뒤 원본에 저장', ['바꾸기 전 파일을 남깁니다'], 'done'); c.box('사본', B, 1532, 236, '새 사본으로 저장', [], 'done')
c.box('확인', U, 1532, 166, '엑셀에서 확인', ['사람과 내용이', '맞는지 봅니다'], 'user')
c.go('봄.b', '결과.t'); c.go('결과.l', '작업.r'); c.go('작업.b', '저장.t'); c.go('저장.l', '백업.r', label='예', at=(477, 1418)); c.go('저장.b', '사본.t', label='아니오'); c.go('사본.l', '확인.r'); c.go('백업.b', (A, 1532), head=False)
c.part(U, 1300, '3', '제자리에 넣기', ['AI는 이름을', '모르는 채로', '일합니다'])
c.save('flow-1-overview')

# ---------- 2. 무엇을 가릴지 ----------
D, O = 312, 800
c = Chart(1000, 1096, '무엇을 가릴지 정하는 순서', '열 이름과 값으로 개인정보 열을 골라 통째로 빼고, 남은 칸에서는 번호 꼴, 명단에 있는 이름, 성을 뺀 이름, 호칭이 붙은 이름을 차례로 찾아 그 부분만 바꾼다. 어디에도 걸리지 않으면 그대로 넘어간다.')
c.back.append('<rect x="14" y="12" width="972" height="372" rx="12" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.5"/><rect x="14" y="398" width="972" height="686" rx="12" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.5"/>')
c.text(38, 44, '열마다', 19, True, INK, 'start', c.back); c.text(38, 430, '남은 칸마다', 19, True, INK, 'start', c.back)
c.ask('이름', D, 112, 480, '열 이름이 개인정보를 뜻하나?', ['성명, 연락처, 민원인, 사번 등. 사람 이름은 값도 함께 봅니다']); c.ask('값', D, 230, 480, '개인정보처럼 생긴 값이 많은가?', ['번호는 20%, 이름은 40% 이상. 문장이 대부분인 열은 빼지 않음']); c.box('남김', D, 340, 300, '열을 남김')
c.box('뺌', O, 171, 300, '열 전체를 뺌', ['AI는 그 열이 있다는 것만', '알고 값은 보지 못합니다'], 'stop')
c.go('이름.b', '값.t', label='아니오'); c.go('값.b', '남김.t', label='아니오'); c.go('이름.r', (620, 146), via=[(620, 112)], label='예', at=(586, 112), color=RED, head=False); c.go((620, 146), '뺌.l', via=[(620, 171)], color=RED); c.go('값.r', (620, 171), via=[(620, 230)], label='예', at=(586, 230), color=RED, head=False)
c.ask('번호', D, 496, 480, '전화번호, 주민등록번호 같은 꼴인가?', ['이메일, 계좌번호, 여권번호, 운전면허번호도 봅니다']); c.box('번호X', O, 496, 300, '그 값만 바꿈', ['[전화번호], [주민번호]처럼'], 'stop')
c.ask('명단', D, 622, 480, '명단에 있는 이름이나 번호인가?', ['같은 파일의 모든 시트에서 찾습니다. 예: “윤가람이”']); c.box('명단X', O, 622, 300, '[본인] 또는 [타인]', ['그 줄의 사람이면 [본인]'], 'stop')
c.ask('성', D, 758, 480, '성을 뺀 이름이고, 사람이라는 표시가 있나?', ['“가람 씨”, “가람에게”처럼 호칭이나 ‘에게’가 붙은 것', '일반 낱말이 아닌 이름은 아무것도 붙지 않아도 찾음']); c.box('성X', O, 758, 300, '[본인] 또는 [타인]', ['“예산 지원이 필요함”은 그대로 둠'], 'stop')
c.ask('호칭', D, 896, 480, '호칭, 직함, ‘에게’가 붙은 이름인가?', ['이름 열에 없는 사람. 예: “오현정 팀장”, “박태훈에게”']); c.box('호칭X', O, 896, 300, '[타인]', [], 'stop')
c.box('그대로', D, 1028, 480, '그대로 AI에게 넘어감', ['건강이나 상담 내용, 호칭 없는 낯선 이름도 여기에 들어갑니다'], 'pass')
c.go('남김.b', '번호.t')
for a, b in (('번호', '명단'), ('명단', '성'), ('성', '호칭'), ('호칭', '그대로')): c.go(a + '.b', b + '.t', label='아니오')
for a in ('번호', '명단', '성', '호칭'): c.go(a + '.r', a + 'X.l', label='예', color=RED)
c.save('flow-2-masking')

# ---------- 3. 구글 시트와 노션에서 불러온 표 ----------
P, I = 359, 850
c = Chart(1000, 640, '구글 시트와 노션에서 불러온 표', '구글 시트나 노션, 데이터베이스의 결과는 가져온 뒤 AI에게 넘어가기 직전에 검사한다. 사람 정보가 있으면 내 컴퓨터에 저장하고 위치만 알려, 전용 도구로 가린 내용을 읽게 한다.')
c.lane(14, 690, '내 컴퓨터', '정해진 규칙으로만 판단', '#eff6ff', '#1d4ed8'); c.lane(718, 268, 'AI 서비스', '내용이 넘어가는 곳', '#f9fafb', '#6b7280', 'dash')
c.box('가져와', I, 122, 236, '표를 가져와 달라고 요청', ['구글 시트, 노션, 데이터베이스'], 'ai'); c.box('돌아옴', P, 122, 400, '결과가 내 컴퓨터로 돌아옴', ['AI에게 넘기기 직전에 검사합니다'])
c.ask('사람', P, 244, 400, '사람 정보가 든 표인가?', ['메일, 메신저, 일정, 문서는 살피지 않습니다']); c.box('그냥', I, 244, 236, '결과를 그대로 받음', [], 'pass')
c.ask('풀림', P, 366, 400, '사용자가 허용했나?', ['첫 줄에 “원본 허용 클라우드”']); c.box('다봄', I, 366, 236, '결과를 그대로 받음', ['이 대화에서 가져온 표 모두'], 'pass')
c.box('보관', P, 494, 400, '내용 대신 위치만 알림', ['표는 ‘학교 개인정보 보호기/가져온 표’에 저장합니다.', '끝나면 사용자가 지웁니다'], 'stop'); c.box('이어', I, 494, 236, '전용 도구로 읽음', ['전체 흐름의 2번으로', '이어집니다'], 'ai')
c.go('가져와.l', '돌아옴.r'); c.go('돌아옴.b', '사람.t'); c.go('사람.r', '그냥.l', label='아니오'); c.go('사람.b', '풀림.t', label='예'); c.go('풀림.r', '다봄.l', label='예'); c.go('풀림.b', '보관.t', label='아니오', color=RED); c.go('보관.r', '이어.l', color=RED)
c.h = 580; c.back = [x.replace('height="616"', 'height="556"') for x in c.back]
c.save('flow-3-internet')
