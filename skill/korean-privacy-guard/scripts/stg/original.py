"""save_original 도구: write나 run이 만든 결과로 원본을 바꾼다. 바꾸기 전 원본은 같은 폴더에 백업으로 남긴다. 사용자가 원본에 저장하라고 했을 때만 쓴다."""
import io, json, os, re, shutil, tempfile, time, zipfile
from .reader import digest, ext, read_csv, read_xlsx
from .tables import find_table
from .tools import MARK, MOVED, Stop, _book_state, _sheets, fresh, local, open_book

def made_from(path, versions, **more):
    """이 파일이 어느 판본의 원본에서 나왔는지 적어 둔다. 옛 원본으로 만든 결과가 새 원본을 덮지 않게 한다."""
    with open(_book_state(path), 'w', encoding='utf-8') as f: json.dump({'src': versions, **more}, f)

def _made(path):
    try: s = json.load(open(_book_state(path), encoding='utf-8'))
    except (OSError, ValueError): return [], {}
    v = s.get('src'); return v if isinstance(v, list) else [v], s

def _styles(z):
    n = next((x for x in z.namelist() if x.lower() == 'xl/styles.xml'), None); m = re.search(rb'<(?:\w+:)?cellXfs\b.*?</(?:\w+:)?cellXfs>', z.read(n), re.S) if n else None
    return len(re.findall(rb'<(?:\w+:)?xf\b', m[0])) if m else 0

def _lost(old, new, a, b):
    """원본에 있던 것이 결과에서 통째로 사라졌으면 그 이름들. 표만 새로 저장한 파일이 원본의 다른 시트나 서식을 지우는 일을 막는다."""
    out = []; x, y = zipfile.ZipFile(io.BytesIO(old)), zipfile.ZipFile(io.BytesIO(new)); names = {s.name for s in b.sheets}
    n = sum(s.name not in names for s in a.sheets)
    if n: out.append('시트 %d개' % n)
    if any(s.formulas for s in a.sheets) and not any(s.formulas for s in b.sheets): out.append('수식')
    has = lambda z, *k: any(any(t in i.lower() for t in k) for i in z.namelist())
    for k, t in (('매크로', ('vbaproject.bin',)), ('차트', ('/charts/',)), ('그림', ('/media/',)), ('메모', ('/comments',)), ('피벗 표', ('/pivottables/',)), ('도형', ('/drawings/drawing',))):
        if has(x, *t) and not has(y, *t): out.append(k)
    p, q = _styles(x), _styles(y)
    if p >= 4 and q < p / 2: out.append('서식 대부분')
    return out

def _count(book):
    return [(find_table(s), s) for s in _sheets(book)]

def save_original(path, version, result):
    p, book = open_book(path); p = os.path.realpath(p); old = open(p, 'rb').read()
    if digest(old) != book.version or str(version) != book.version: raise Stop('판본이 다릅니다. 내용을 본 뒤에 원본이 바뀌었거나 다른 파일입니다. 원본에 저장하지 않았습니다. schema부터 다시 하세요.')
    q, new = open_book(result)
    if os.path.realpath(q) == p: raise Stop('result에는 write나 run이 만든 결과 파일의 경로를 적으세요.')
    src, info = _made(q)
    if book.version not in src: raise Stop('이 원본의 지금 내용으로 write나 run이 만든 결과가 아닙니다. 원본에 저장하지 않았습니다. 지금 원본으로 결과를 다시 만드세요.')
    if book.flow: raise Stop('문서에는 저장할 수 없습니다. 원본은 그대로입니다.')
    if book.kind in MOVED: raise Stop('원본이 %s이라 그 형식으로는 저장할 수 없습니다. 원본은 그대로 두었습니다. 결과 파일을 쓰거나, 원본을 xlsx로 다시 저장한 뒤 하도록 사용자에게 알리세요.' % MOVED[book.kind])
    if ext(q) != ext(p) or new.kind != book.kind: raise Stop('결과의 형식(%s)이 원본(%s)과 달라 원본에 저장하지 않았습니다. 한셀(cell)은 write의 결과만 원본에 저장할 수 있습니다. 결과 파일은 그대로 있습니다.' % (ext(q), ext(p)))
    data = open(q, 'rb').read()
    if digest(data) != new.version: raise Stop('결과 파일이 그 사이 바뀌었습니다. 다시 시도하세요.')
    if book.kind == 'csv':
        if new.delimiter != book.delimiter: raise Stop('결과의 구분 기호가 원본과 달라 원본에 저장하지 않았습니다. sep=%r로 다시 저장하세요.' % book.delimiter)
        if new.encoding != book.encoding and not new.encoding.endswith('?'):     # 원본과 같은 글자 방식으로 되돌린다
            try: t = data.decode('utf-8-sig' if new.encoding.startswith('utf-8') else new.encoding).encode('utf-8-sig' if old.startswith(b'\xef\xbb\xbf') else book.encoding.rstrip('?'))
            except UnicodeError: t = None
            if t and [s.rows for s in read_csv(p, t).sheets] == [s.rows for s in new.sheets]: data = t
    elif not info.get('backup'):
        gone = _lost(old, data, book, new)
        if gone: raise Stop('원본에 있던 것이 결과에 없어 원본에 저장하지 않았습니다: %s. 결과 파일은 그대로 있습니다. 표만 새로 저장하지 말고 run에서 openpyxl의 load_workbook(INPUTS[0])으로 열어(매크로가 있으면 keep_vba=True) 바꿀 칸만 고쳐 다시 만들거나, write를 쓰세요. 그래도 안 되면 결과 파일을 쓰도록 사용자에게 알리세요.' % ', '.join(gone))
    if os.path.exists(os.path.join(os.path.dirname(p), '~$' + os.path.basename(p))): raise Stop('원본이 엑셀이나 한셀에 열려 있는 것 같습니다. 저장하고 닫은 뒤 다시 시도하도록 사용자에게 알리세요. 원본은 그대로입니다.')
    if not os.access(p, os.W_OK): raise Stop('원본이 읽기 전용이라 저장하지 않았습니다. 사용자에게 알리세요.')
    folder, (stem, e) = os.path.dirname(p), os.path.splitext(os.path.basename(p)); back = tmp = None
    try:
        back = fresh(folder, '%s_백업_%s' % (stem, time.strftime('%m%d_%H%M%S')), e); shutil.copy2(p, back)
        if digest(open(back, 'rb').read()) != book.version: raise Stop('백업이 원본과 달라 멈췄습니다. 원본은 그대로입니다.')
        fd, tmp = tempfile.mkstemp(prefix='.stg-', dir=folder)
        with os.fdopen(fd, 'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        shutil.copymode(p, tmp)
        if digest(open(p, 'rb').read()) != book.version: raise Stop('저장하는 동안 원본이 바뀌어 멈췄습니다. 원본은 그대로 두었습니다. 처음부터 다시 하세요.')
        os.replace(tmp, p)
    except (OSError, Stop) as x:
        for f in (tmp, back):
            try: f and os.path.exists(f) and os.unlink(f)
            except OSError: pass
        raise x if isinstance(x, Stop) else Stop('원본에 저장하지 못했습니다. 원본은 그대로입니다. 엑셀이나 한셀에서 원본을 닫았는지, 폴더에 쓸 수 있는지 확인하도록 사용자에게 알리세요.')
    v = digest(data); made_from(back, [v], backup=True); notes = []
    try: os.unlink(q); os.unlink(_book_state(q))                    # 같은 내용이 원본에 들어갔으므로 결과 파일은 남기지 않는다
    except OSError: pass
    d = os.path.dirname(q)
    try:
        if os.listdir(d) == [MARK]: os.unlink(os.path.join(d, MARK)); os.rmdir(d)
    except OSError: pass
    was = {s.name: t for t, s in _count(book)}; rows = []
    for i, (t, s) in enumerate(_count(new), 1):
        o = was.get(s.name) if book.kind != 'csv' else next(iter(was.values()), None)
        if o is None: continue
        if len(o.data) != len(t.data): rows.append('시트 %d: %d줄 → %d줄' % (i, len(o.data), len(t.data)))
        cut = [x.label for x in o.columns if x.raw and x.raw not in {y.raw for y in t.columns}]
        if cut: notes.append('시트 %d에서 없어진 열: %s' % (i, ', '.join(cut)))
    res = {'결과': '원본에 저장했습니다. 저장하기 전의 원본은 백업으로 남겼습니다.', '원본': p, '백업': back, '판본': v}
    if not os.path.exists(q): res['정리'] = '원본에 넣은 결과 파일은 내용이 같아서 지웠습니다. 남은 것은 원본과 백업뿐입니다.'
    if rows: res['자료 줄 수가 바뀜'] = rows
    if notes: res['알림'] = notes
    res['안내'] = '백업의 위치와 바뀐 줄 수를 사용자에게 알리세요. 백업에도 개인정보가 들어 있으니 확인이 끝나면 지우도록 안내하세요. 되돌리려면 result에 백업 경로를, version에 이 판본을 적어 다시 부르세요.'
    return res
