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
# ---------- 1. 전체 흐름 ----------
P, I = 330, 836
c = Chart(1000, 948, '전체 흐름', 'AI가 표를 열려고 하면 훅이 개인정보가 있는지 검사한다. 없으면 그대로 넘기고, 있으면 막는다. 막힌 표는 MCP 도구가 대신 읽어 개인정보를 뺀 내용만 넘기고, 원본의 사본을 만들어 AI가 쓴 결과를 그 줄에 넣는다.')
c.lane(14, 632, '내 컴퓨터', '정해진 규칙으로만 판단', '#eff6ff', '#1d4ed8'); c.lane(686, 300, 'AI', '이 칸에 들어온 내용만 AI가 봅니다', '#f9fafb', '#6b7280', 'dash')
c.box('요청', I, 122, 250, '표를 열려고 함', ['파일, 구글 시트, 노션'], 'ai')
c.box('훅', P, 122, 440, '훅이 검사', ['파일은 열기 전, 구글 시트·노션은 AI에게 주기 전'])
c.ask('표', P, 240, 440, '개인정보가 있나?'); c.box('그대로', I, 240, 250, '그대로 봄', [], 'pass')
c.ask('허용', P, 342, 440, '사용자가 “원본 허용”을 입력했나?'); c.box('원본', I, 342, 250, '원본을 봄', [], 'pass')
c.box('막음', P, 440, 440, '막음', [], 'stop')
c.box('도구', P, 540, 440, 'MCP 도구가 대신 읽음', ['개인정보 열은 빼고, 남은 칸의 이름과 번호는 가림'])
c.box('작업', I, 540, 250, '가린 내용을 봄', ['할 일을 줄 번호로 지시'], 'ai')
c.box('사본', P, 660, 440, '원본의 사본을 만듦', ['이름이 그대로 든 새 파일'], 'rule')
c.box('넣기', P, 772, 440, '사본에 작업', ['“3번째 줄에 이 글” → 사본의 3번째 줄에 넣음'])
c.box('저장', P, 884, 440, '완성된 사본', ['“원본에 저장해”라고 하면 백업한 뒤 원본을 바꿈'], 'done')
c.go('요청.l', '훅.r'); c.go('훅.b', '표.t'); c.go('표.r', '그대로.l', label='아니오', at=(600, 240)); c.go('표.b', '허용.t', label='예'); c.go('허용.r', '원본.l', label='예', at=(600, 342)); c.go('허용.b', '막음.t', label='아니오', color=RED); c.go('막음.b', '도구.t'); c.go('도구.r', '작업.l'); c.go('작업.b', '사본.r', via=[(I, 660)]); c.go('사본.b', '넣기.t'); c.go('넣기.b', '저장.t')
c.save('workflow')

# ---------- 2. 가리는 순서 ----------
D, O = 312, 800
c = Chart(1000, 820, '가리는 순서', '먼저 열마다 개인정보 열인지 보고 통째로 뺀다. 남은 칸에서는 번호, 이름 열에 있는 사람, 이름 열에 없는 사람을 차례로 찾아 그 부분만 바꾼다. 어디에도 걸리지 않으면 그대로 넘어간다.')
c.back.append('<rect x="14" y="12" width="972" height="250" rx="12" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.5"/><rect x="14" y="296" width="972" height="512" rx="12" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.5"/>')
c.text(38, 44, '1단계. 개인정보 열은 통째로 보호', 19, True, INK, 'start', c.back); c.text(38, 326, '2단계. 나머지 열은 개인정보만 골라 보호', 19, True, INK, 'start', c.back)
c.ask('이름', D, 98, 480, '열 이름이 개인정보인가?', ['성명, 연락처, 사번']); c.ask('값', D, 210, 480, '값이 이름이나 번호처럼 생겼나?', ['열 이름이 “구분”이어도 값이 010-…이면 해당'])
c.box('뺌', O, 154, 300, '열 전체를 뺌', [], 'stop')
c.go('이름.b', '값.t', label='아니오'); c.go('이름.r', (620, 140), via=[(620, 98)], label='예', at=(586, 98), color=RED, head=False); c.go((620, 140), '뺌.l', via=[(620, 154)], color=RED); c.go('값.r', (620, 154), via=[(620, 210)], label='예', at=(586, 210), color=RED, head=False)
c.ask('번호', D, 386, 480, '전화번호, 이메일, 주민번호 같은 꼴인가?', ['010-1234-5678']); c.box('번호X', O, 386, 300, '[전화번호]로 치환', [], 'stop')
c.ask('안', D, 496, 480, '이름 열에 있는 사람인가?', ['김덕수, 덕수가, 덕수 씨']); c.box('사람X', O, 556, 300, '[본인] 또는 [타인]으로 치환', [], 'stop')
c.ask('밖', D, 616, 480, '이름 뒤에 호칭, 직함, “에게”가 있나?', ['이름 열에 없는 사람. 오현정 팀장, 오현정에게'])
c.box('그대로', D, 744, 480, '그대로 AI에게 넘어감', ['오현정이 방문, 우울증 진단'], 'pass')
c.go('값.b', (D, 294), label='아니오', at=(D, 262))
for a, b in (('번호', '안'), ('안', '밖'), ('밖', '그대로')): c.go(a + '.b', b + '.t', label='아니오')
c.go('번호.r', '번호X.l', label='예', color=RED)
c.go('안.r', (620, 540), via=[(620, 496)], label='예', at=(586, 496), color=RED, head=False); c.go((620, 540), '사람X.l', via=[(620, 556)], color=RED); c.go('밖.r', (620, 556), via=[(620, 616)], label='예', at=(586, 616), color=RED, head=False)
c.save('masking')
