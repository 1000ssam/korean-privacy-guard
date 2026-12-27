"""옛 형식의 가상 파일을 만든다. 모든 이름·번호는 지어낸 값이다.
xls는 읽는 코드와 다른 사람이 만든 xlwt로 쓰고, BIFF5·옛 한셀은 쓸 수 있는 라이브러리가 없어 공개 명세대로 최소한만 적는다(짜임은 fixtures의 한셀 저장 견본으로 따로 확인한다)."""
import datetime, html, io, re, zipfile
from struct import pack
FIX = __import__('pathlib').Path(__file__).parent / 'fixtures'

def _ole(stream, path, name=None):
    from xlwt.CompoundDoc import XlsDoc
    f = io.BytesIO(); XlsDoc().save(f, stream); b = f.getvalue()
    if name: b = b.replace('Workbook'.encode('utf-16-le') + bytes(48) + pack('<H', 18), name.encode('utf-16-le').ljust(64, b'\0') + pack('<H', 2 * len(name) + 2), 1)
    path.write_bytes(b); return path

def xls(path, sheets, merges=None, hidden=(), dates='yyyy-mm-dd', formulas=()):
    """sheets: {이름: 줄 목록}. 줄 안의 None은 빈칸, '='로 시작하면 수식."""
    import xlwt
    wb = xlwt.Workbook(encoding='utf-8'); day = xlwt.easyxf(num_format_str=dates)
    for n, rows in sheets.items():
        ws = wb.add_sheet(n); ws.visibility = 1 if n in hidden else 0
        for r, line in enumerate(rows):
            for c, v in enumerate(line):
                if v is None: continue
                if isinstance(v, str) and v.startswith('='): ws.write(r, c, xlwt.Formula(v[1:]))
                elif isinstance(v, (datetime.date, datetime.datetime)): ws.write(r, c, v, day)
                else: ws.write(r, c, v)
        for a, b, c, d in (merges or {}).get(n, ()): ws.merge(a - 1, c - 1, b - 1, d - 1)   # (첫 줄, 첫 열, 끝 줄, 끝 열), 1부터
    wb.save(str(path)); return path

def _serial(v): return (datetime.datetime(v.year, v.month, v.day) - datetime.datetime(1899, 12, 30)).days
def _rec(i, b): return pack('<HH', i, len(b)) + b

def biff5(path, rows, codepage=949, ole=True):
    """엑셀 5.0/95: 글이 CP949 한 덩어리로 들어간다."""
    t = lambda s: s.encode('cp949'); bof = lambda dt: _rec(0x809, pack('<4H', 0x500, dt, 0x0DBB, 0x07CC)); body = bof(0x10)
    for r, line in enumerate(rows):
        for c, v in enumerate(line):
            if isinstance(v, str): body += _rec(0x204, pack('<4H', r, c, 0, len(t(v))) + t(v))
            elif isinstance(v, datetime.date): body += _rec(0x203, pack('<3Hd', r, c, 1, _serial(v)))
            elif v is not None: body += _rec(0x203, pack('<3Hd', r, c, 0, v))
    body += _rec(0x0A, b''); name = t('명렬표')
    glob = bof(5) + (_rec(0x42, pack('<H', codepage)) if codepage else b'') + _rec(0x41E, pack('<HB', 164, 10) + b'yyyy-mm-dd') + _rec(0xE0, pack('<8H', 0, 0, 0, 0, 0, 0, 0, 0)) + _rec(0xE0, pack('<8H', 0, 164, 0, 0, 0, 0, 0, 0))
    glob += _rec(0x85, pack('<IBBB', len(glob) + 4 + 7 + len(name) + 4, 0, 0, len(name)) + name) + _rec(0x0A, b'')
    if not ole: path.write_bytes(body); return path
    return _ole((glob + body).ljust(4096, b'\0'), path, 'Book')

def php(path, rows, enc='cp949'):
    """옛 웹 게시판에서 흔히 쓰던 짧은 PHP 조각이 만드는 꼴: 그릇 없이 표 하나의 레코드만 있다."""
    b = pack('<6H', 0x809, 8, 0, 0x10, 0, 0)
    for r, line in enumerate(rows):
        for c, v in enumerate(line):
            if isinstance(v, str): x = v.encode(enc); b += pack('<6H', 0x204, 8 + len(x), r, c, 0, len(x)) + x
            elif v is not None: b += pack('<5Hd', 0x203, 14, r, c, 0, v)
    path.write_bytes(b + pack('<HH', 0x0A, 0)); return path

def cell8(path, sheets, merges=None, hidden=(), repeat=()):
    """옛 한셀(Cell8): 줄 번호 4바이트, 글은 늘 UTF-16, 긴 레코드는 길이를 늘려 적는다."""
    w = lambda s: s.encode('utf-16-le'); units = lambda s: len(w(s)) // 2; sst, bodies = {}, []
    def rec(i, b): return pack('<HH', i, len(b)) + b if len(b) < 0x8000 else pack('<HHH', i, len(b) & 0x7FFF | 0x8000, len(b) >> 15) + b
    bof = lambda dt: rec(0x809, pack('<8H', 0x1001, dt, 0x09DF, 0x07D8, 0, 0, 0, 0))
    for n, rows in sheets.items():
        b = bof(0x10)
        for r, line in enumerate(rows):
            if (n, r + 1) in repeat: b += rec(0xB002, pack('<II', r - 1, r)); continue
            b += rec(0x208, pack('<IHHHHHI', r, 0, len(line), 300, 0, 0, 0x100))
            for c, v in enumerate(line):
                if v is None: continue
                if isinstance(v, str): b += rec(0xFD, pack('<IHHI', r, c, 0, sst.setdefault(v, len(sst))))
                elif isinstance(v, bool): b += rec(0x205, pack('<IHHBB', r, c, 0, v, 0))
                elif isinstance(v, datetime.date): b += rec(0x203, pack('<IHHd', r, c, 1, _serial(v)))
                elif isinstance(v, int) and abs(v) < 1 << 29: b += rec(0x27E, pack('<IHHi', r, c, 0, v << 2 | 2))
                else: b += rec(0x203, pack('<IHHd', r, c, 0, v))
        m = (merges or {}).get(n, ())
        if m: b += rec(0xE5, pack('<H', len(m)) + b''.join(pack('<IIHH', a - 1, c - 1, x - 1, d - 1) for a, x, c, d in m))
        bodies.append(b + rec(0x0A, b''))
    head = bof(5) + rec(0x42, pack('<H', 1200)) + rec(0x22, pack('<H', 0)) + rec(0x41E, pack('<HHB', 164, 10, 1) + w('yyyy-mm-dd')) + rec(0xE0, pack('<HH', 0, 0) + bytes(50)) + rec(0xE0, pack('<HH', 0, 164) + bytes(50))
    tail = rec(0xFC, pack('<II', len(sst), len(sst)) + b''.join(pack('<HB', units(s), 0) + w(s) for s in sst)) + rec(0x0A, b''); names = [rec(0x85, pack('<IBBBB', 0, n in hidden, 0, units(n), 1) + w(n)) for n in sheets]
    at = len(head) + sum(map(len, names)) + len(tail); out = head
    for x, b in zip(names, bodies): out += x[:4] + pack('<I', at) + x[8:]; at += len(b)
    return _ole((out + tail + b''.join(bodies)).ljust(4096, b'\0'), path)

def web(path, tables, enc='utf-8', style='plain', title='', close=True):
    """업무 시스템이 .xls 이름으로 내려 주는 HTML. style=sloppy는 닫는 표시를 빠뜨린 꼴."""
    td, tr = ('</td>', '</tr>') if style != 'sloppy' else ('', ''); out = []
    for rows in tables:
        t = '<TABLE border=1>' if style == 'sloppy' else '<table border="1">'
        for i, line in enumerate(rows): k = 'th' if i == 0 and style == 'plain' else 'td'; t += '<tr>' + ''.join('<%s style="mso-number-format:\'\\@\'">%s%s' % (k, '&nbsp;' if v is None else html.escape(str(v)).replace('\n', '<br>'), '</th>' if k == 'th' else td) for v in line) + tr
        out.append(t + ('</table>' if close else ''))
    body = '<html xmlns:x="urn:schemas-microsoft-com:office:excel">\r\n<head><meta http-equiv="Content-Type" content="text/html; charset=%s"><style>td {mso-number-format:"\\@";}</style></head><body>%s%s</body></html>' % ({'cp949': 'euc-kr'}.get(enc, enc), title, '<br>'.join(out))
    path.write_bytes(body.encode(enc)); return path

def xml2003(path, sheets, hidden=()):
    esc = lambda v: html.escape(str(v)).replace('\n', '&#10;'); out = '<?xml version="1.0" encoding="UTF-8"?>\n<?mso-application progid="Excel.Sheet"?>\n<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet" xmlns:x="urn:schemas-microsoft-com:office:excel">'
    for n, rows in sheets.items():
        out += '<Worksheet ss:Name="%s"><Table>' % esc(n); gap = False
        for r, line in enumerate(rows, 1):
            if not any(v is not None for v in line): gap = True; continue
            out += '<Row%s>' % (' ss:Index="%d"' % r if gap else ''); skip = gap = False
            for c, v in enumerate(line, 1):
                if v is None: skip = True; continue
                t, v = ('DateTime', v.isoformat() + 'T00:00:00.000') if isinstance(v, datetime.date) else ('Number', v) if isinstance(v, (int, float)) else ('String', v)
                out += '<Cell%s><Data ss:Type="%s">%s</Data></Cell>' % (' ss:Index="%d"' % c if skip else '', t, esc(v)); skip = False
            out += '</Row>'
        out += '</Table>%s</Worksheet>' % ('<WorksheetOptions xmlns="urn:schemas-microsoft-com:office:excel"><Visible>SheetHidden</Visible></WorksheetOptions>' if n in hidden else '')
    path.write_text(out + '</Workbook>', encoding='utf-8'); return path

def hancell(src, dst):
    """openpyxl로 만든 xlsx를 한셀 2024가 저장한 견본과 같은 꼴(x: 접두사, 묶인 서식, .cell 이름)로 바꾼다."""
    z = zipfile.ZipFile(src)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as o:
        for i in z.namelist():
            b = z.read(i)
            if re.match(r'xl/(workbook|styles|sharedStrings|worksheets/sheet\d+)\.xml$', i):
                t = b.decode('utf-8'); t = re.sub(r'<(/?)(\w+)(?=[\s>/])', r'<\1x:\2', t).replace('xmlns="http://schemas.openxmlformats.org/spreadsheetml', 'xmlns:x="http://schemas.openxmlformats.org/spreadsheetml')
                if i == 'xl/styles.xml':
                    a = t.index('<x:cellXfs'); x = re.compile(r'<x:xf [^>]*?/>|<x:xf .*?</x:xf>', re.S).search(t, a); s = x[0]
                    t = t[:x.start()] + '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice xmlns:hs="http://schemas.haansoft.com/office/spreadsheet/8.0" Requires="hs">' + s + '</mc:Choice><mc:Fallback>' + s + '</mc:Fallback></mc:AlternateContent>' + t[x.end():]
                b = t.encode('utf-8')
            o.writestr(i, b)
    return dst
