"""PDF에서 글과 표를 꺼내 JSON으로 내놓는 작은 프로그램. pdfplumber(MIT)가 있는 파이썬에서 따로 돈다(pdf.py가 띄운다).
  python pdfwork.py <PDF> <제한 초> <all|judge>
표는 선으로 칸이 나뉜 것만 표로 본다. 선이 없는 표는 칸을 정확히 알 수 없어, 칸이 벌어진 줄이라는 표시(gap)만 남긴다."""
import json, re, sys, time

# 자세히 볼 쪽을 고르는 넓은 그물. 여기 걸리지 않은 쪽은 judge에서 표를 찾지 않는다(판정은 pdf.py를 부른 쪽이 한다)
LIKELY = re.compile(r'성\s?명|이\s?름|성\s?함|연락처|전화|휴대|생년월일|주\s?소|주민|계좌|보호자|학번|사번|여권|면허|이메일|E-?mail|명단|신청[인자]|참석자|\d{6}\s?-\s?[1-8]|01[016789][-. ]?\d{3,4}[-. ]?\d{4}|name|phone', re.I)

def lines(page, boxes):
    """표 밖의 글을 줄로 묶는다: [(위치, 글, 벌어진 칸 수)]"""
    ws = [w for w in page.extract_words(keep_blank_chars=False, use_text_flow=False) if not any(a <= (w['x0'] + w['x1']) / 2 <= c and b <= (w['top'] + w['bottom']) / 2 <= d for a, b, c, d in boxes)]
    ws.sort(key=lambda w: (round(w['top'] / 3), w['x0'])); out = []
    for w in ws:
        if out and abs(out[-1][0] - w['top']) <= max(3, (w['bottom'] - w['top']) * .5): out[-1][1].append(w)
        else: out.append([w['top'], [w]])
    res = []
    for top, group in out:
        group.sort(key=lambda w: w['x0']); t = group[0]['text']; gap = 1
        for a, b in zip(group, group[1:]):
            wide = b['x0'] - a['x1'] > 1.8 * max(4, b['bottom'] - b['top']); gap += wide; t += ('   ' if wide else ' ' if b['x0'] - a['x1'] > .8 else '') + b['text']
        res.append((top, t, gap))
    return res

def grid(table):
    """선으로 나뉜 표를 병합까지 살린 칸으로: (칸, 병합, 세로 선 자리)"""
    xs = sorted({round(c[0]) for c in table.cells} | {round(c[2]) for c in table.cells}); ys = sorted({round(c[1]) for c in table.cells} | {round(c[3]) for c in table.cells})
    def near(v, vs):
        i = min(range(len(vs)), key=lambda i: abs(vs[i] - v)); return i
    def thin(vs):                                                   # 굵은 선 때문에 둘로 잡힌 자리를 하나로
        out = []
        for v in vs:
            if not out or v - out[-1] > 3: out.append(v)
        return out
    xs, ys = thin(xs), thin(ys); cells, merges = [], []
    for a, b, c, d in table.cells:
        r, q, k, m = near(b, ys), near(d, ys), near(a, xs), near(c, xs)
        if q <= r or m <= k: continue
        t = (table.page.crop((max(a, table.page.bbox[0]), max(b, table.page.bbox[1]), min(c, table.page.bbox[2]), min(d, table.page.bbox[3])), strict=False).extract_text(x_tolerance=1.5) or '').strip()
        cells.append((r, k, t))
        if q - r > 1 or m - k > 1: merges.append((r, k, q - 1, m - 1))
    return cells, merges, xs, len(ys) - 1

def main(path, limit, mode):
    import pdfplumber, pypdfium2
    end = time.monotonic() + limit; out = {'pages': [], 'cut': False, 'count': 0}
    doc = pypdfium2.PdfDocument(path); texts = []
    out['count'] = len(doc)
    for i in range(len(doc)):
        if time.monotonic() > end: out['cut'] = True; break
        try: texts.append(doc[i].get_textpage().get_text_range())
        except Exception: texts.append('')
    doc.close()
    with pdfplumber.open(path) as p:
        for i, text in enumerate(texts):
            if mode == 'judge' and not LIKELY.search(text): continue
            if time.monotonic() > end: out['cut'] = True; break
            page = p.pages[i]; items = []; boxes = []
            for t in page.find_tables():
                cells, merges, xs, n = grid(t)
                if len(cells) < 2: continue                         # 글을 두른 상자는 글로 본다
                boxes.append(t.bbox); items.append((t.bbox[1], {'cells': cells, 'merges': merges, 'xs': xs, 'rows': n, 'top': t.bbox[1] - page.bbox[1], 'left': page.bbox[3] - t.bbox[3]}))
            items += [(top, {'text': t, 'gap': gap}) for top, t, gap in lines(page, boxes)]
            items.sort(key=lambda x: x[0]); out['pages'].append({'page': i + 1, 'items': [x for _, x in items], 'blank': not text.strip(), 'images': len(page.images)}); page.close()
    return out

if __name__ == '__main__':
    import io, logging
    logging.disable(50); real = sys.stdout; sys.stdout = io.StringIO()
    try: res = main(sys.argv[1], float(sys.argv[2]), sys.argv[3])
    except Exception as e: res = {'error': 'password' if 'assword' in type(e).__name__ + str(e) else type(e).__name__}
    real.buffer.write(json.dumps(res, ensure_ascii=False).encode('utf-8')); real.flush()
