"""문서(hwp·hwpx·doc·docx·pdf·md)에서 표와 본문을 가려 읽는지. 견본은 한글 2024와 워드에서 저장한 가상 문서다."""
import importlib.util, json, shutil, zipfile
from pathlib import Path
import pytest
from conftest import hook
from stg import document, reader
from stg.service import call
from stg.tables import judge

DOCS = Path(__file__).parent / 'fixtures' / 'docs'
PDF = pytest.param('pdf', marks=pytest.mark.skipif(not (shutil.which('uv') or importlib.util.find_spec('pdfplumber')), reason='pdfplumber 없음'))
KINDS = ['hwp', 'hwpx', 'doc', 'docx', PDF]
SECRET = ['윤가람', '최보미', '한지후', '서도윤', '문채원', '배시우', '010-0000', '1990. 3. 2.', 'garam@', '세종대로', '02-000-1234']
def put(box, stem, e): p = box / ('문서.' + e); shutil.copy(DOCS / ('가상_%s.%s' % (stem, e)), p); return p
def cells(sh): return {(r, c): ''.join(v.split()) for r, line in sh.rows.items() for c, v in line.items()}

@pytest.mark.parametrize('e', KINDS)
def test_nothing_personal_is_shown(e, box):
    p = put(box, '신청서', e); s, a = call('schema', {'path': str(p)}); v, b = call('view', {'path': str(p)}); assert not a and not b, (s, v)
    t = json.dumps([s, v], ensure_ascii=False); assert not [x for x in SECRET if x in t], t
    for x in ('프로그램 참가 신청서', '업무에 도움이 될 것 같아 신청합니다.', '총무팀', '접수 기간은 2026년 11월 20일까지입니다.'): assert x in t, x
    out = v['내용']; assert out.index('프로그램 참가 신청서') < out.index('교육 신청자 명단') and '신청인 [이름] (서명)' in out and '담당 주무관 [이름], 문의 [전화번호]' in out

@pytest.mark.parametrize('e', KINDS)
def test_hook_blocks_and_lets_plain_documents_through(e, box):
    p = put(box, '신청서', e); b, text = hook('Read', {'file_path': str(p)}, box); assert b and 'view' in text and not [x for x in SECRET if x in text]
    assert hook('Bash', {'command': 'python3 -c "open(\'%s\',\'rb\').read()"' % p}, box)[0]
    q = put(box, '계획서', e); assert not hook('Read', {'file_path': str(q)}, box)[0]

def test_every_format_gives_the_same_table():
    def tables(e): return [cells(s) for s in reader.read(str(DOCS / ('가상_신청서.' + e))).sheets if not s.note]
    want = tables('docx'); assert len(want) == 2 and want[1][3, 1] == '최보미' and all(tables(e) == want for e in ('hwp', 'hwpx', 'doc'))
    assert [sorted(s.merges) for s in reader.read(str(DOCS / '가상_신청서.hwp')).sheets if not s.note] == [[(3, 1, 3, 3), (4, 1, 4, 3)], []]

@pytest.mark.parametrize('e', ['hwp', 'hwpx', 'doc', 'docx'])
def test_cut_files_are_never_passed(e, box):
    data = (DOCS / ('가상_신청서.' + e)).read_bytes()
    for n in (40, 600, len(data) // 2, len(data) - 700):
        p = box / ('끊김.' + e); p.write_bytes(data[:n]); v, bad = call('view', {'path': str(p)})
        assert hook('Read', {'file_path': str(p)}, box)[0] and not [x for x in SECRET if x in json.dumps(v, ensure_ascii=False)], n

def test_ways_around(box):
    p = put(box, '신청서', 'hwpx')
    for c in ('unzip %s -d 푼것', 'cp %s 문서.zip', 'unzip -p %s Contents/section0.xml', '7z x %s', 'tar -xf %s'): assert hook('Bash', {'command': c % p.name}, box)[0], c
    for c in ('ls -la %s', 'cp %s 사본.hwpx', 'unzip -l %s', 'mv %s 옮김/'): assert not hook('Bash', {'command': c % p.name}, box)[0], c

def test_one_table_and_no_writing(box):
    p = put(box, '신청서', 'hwpx'); v, bad = call('view', {'path': str(p), 'sheet': 2}); assert not bad and v['자료 줄 수'] == 6 and '윤가람' not in str(v)
    o, bad = call('write', {'path': str(p), 'version': v['판본'], 'sheet': 2, 'new_column': '의견', 'items': [{'row': 2, 'text': '가'}]}); assert bad and '문서' in o['멈춤']

MD = '# 회의 준비\n\n담당: 총무팀\n\n| 이름 | 연락처 | 부서 |\n|---|:---:|---|\n| 윤가람 | 010-0000-1201 | 총무팀 |\n| 최보미 | 010-0000-1202 | 기획팀 |\n\n윤가람이 장소를 예약함.\n'
def test_markdown_tables(box):
    p = box / '명단.md'; p.write_text(MD, encoding='utf-8'); v, bad = call('view', {'path': str(p)}); t = '\n'.join(v['내용'])
    assert not bad and hook('Read', {'file_path': str(p)}, box)[0] and not [x for x in ('윤가람', '최보미', '010-0000') if x in t] and '기획팀' in t and '[이름]이 장소를 예약함.' in t
def test_markdown_shapes():
    def rows(t): return [s.rows for s in document.read_md('a.md', t.encode('utf-8')).sheets if not s.note]
    assert rows('이름 | 나이\n--- | ---\n가 | 1\n\n끝') == [{1: {0: '이름', 1: '나이'}, 2: {0: '가', 1: '1'}}]                   # 바깥 줄표 없음
    assert rows('| a | b |\n|--|--|\n| x \\| y | `p|q` |') == [{1: {0: 'a', 1: 'b'}, 2: {0: 'x | y', 1: 'p|q'}}]     # 칸 안의 줄표
    assert rows('| a | b |\n설명 | 아님\n') == [] and rows('---\n제목: 가 | 나\n---\n') == []                                 # 구분 줄이 없으면 표가 아니다
    assert len(rows('<table><tr><td>성명</td><td>가</td></tr></table>\n')) == 1
def test_ordinary_markdown_passes(box):
    for i, t in enumerate(('# 설치\n\n문의 help@example.com, 담당 주무관 배시우\n', '| 명령 | 설명 |\n|---|---|\n| ls | 목록 |\n| cat | 보기 |\n', '| 이름 | 형 | 기본값 |\n|---|---|---|\n| path | string | 없음 |\n| limit | number | 10 |\n', '| 항목 | 값 |\n|---|---|\n| 버전 | 0.2 |\n')):
        p = box / ('글%d.md' % i); p.write_text(t, encoding='utf-8'); assert not hook('Read', {'file_path': str(p)}, box)[0], t

def test_names_in_text():
    def names(t): return document.told(t)
    assert set(names('주무관 배시우 과장 노은재')) == {'배시우', '노은재'} and names('신청인 윤가람 (서명)') == ['윤가람'] and names('성 명: 윤가람') and not names('과장 회의에서 팀장 간담회를 정함') and not names('담당 부서와 협의함')
