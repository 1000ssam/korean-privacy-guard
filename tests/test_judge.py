"""훅의 파일 판정: 열 이름의 짝으로 학생 표를 알아보되, 물건 목록은 막지 않는다."""
import csv, itertools, random, pytest
import shapes as S
from conftest import hook
from stg.tables import judge_path
FR = ['바트에르덴', '아이굴', '무함마드 알리', '타나카 유이', '왕샤오밍', '응우옌티흐엉', '나탈리아', '사토 하루카', '이솔', '조은']
EN = ['Aigul', 'Natalia', 'Yui Tanaka', 'Bat-Erdene', 'Muhammad Ali', 'Tran Minh Anh']
def verdict(d, rows, kind=0):
    if kind: return judge_path(S.book(d / 'a.xlsx', {'Sheet1': rows}))[0]
    with open(d / 'a.csv', 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows(rows)
    return judge_path(d / 'a.csv')[0]

COLS = {'점수': lambda R: R.randint(40, 100), '1차': lambda R: R.randint(1, 20), '기록': lambda R: R.choice(['발표함', '토론에 참여함']), '출결': lambda R: R.choice(['출석', '지각']), '희망 과목': lambda R: R.choice(['물리', '화학']), '번호': lambda R: R.randint(1, 30), '반': lambda R: R.randint(1, 9), '동아리': lambda R: '방송부', '제출': lambda R: R.choice('OX')}
@pytest.mark.parametrize('n', [1, 2, 3, 8])
def test_school_privacys_with_unusual_names(tmp_path, n):
    for seed in range(150):
        R = random.Random(seed * 10 + n); head = R.choice(['이름', '학생', '학생 이름', '성명', '이름', '학생명']); more = R.sample(list(COLS), R.randint(1, 3)); names = R.sample(FR, n)
        rows = [[head] + more] + [[x] + [COLS[c](R) for c in more] for x in names]
        if R.random() < .3: rows = [r[1:] + r[:1] for r in rows]
        if R.random() < .3: rows = [['2학년 3반 명단']] + rows
        assert verdict(tmp_path, rows, seed % 2) != '통과', rows

def test_student_header_alone(tmp_path):
    for rows in ([['학생', '주제'], ['아이굴', '환경']], [['학생'], ['바트에르덴'], ['나탈리아']], [['이름'], ['아이굴'], ['나탈리아']], [['Student', 'Topic'], ['Aigul', 'Energy']], [['날짜', '학생', '내용'], ['2026-05-01', '왕샤오밍', '토론']]): assert verdict(tmp_path, rows) != '통과', rows

def test_english_name_needs_evidence_of_people(tmp_path):
    for more, val in ((['score'], [90]), (['class', 'grade'], ['A', 3]), (['email'], ['kid@example.com']), (['phone'], ['010-2345-6789']), (['점수'], [80])): assert verdict(tmp_path, [['id', 'name'] + more] + [[i + 1, x] + val for i, x in enumerate(EN)]) != '통과', more
    assert verdict(tmp_path, [['id', 'name', 'topic']] + [[i, x, 'energy'] for i, x in enumerate(['Kim Minjun', 'Lee Seoyeon', 'Park Jiho'])]) != '통과'
    for head, rows in ((['id', 'name', 'price'], [[1, 'apple', 1000], [2, 'desk', 50000], [3, 'lamp', 20000]]), (['id', 'name', 'price'], [[1, 'Desk Lamp', 1000], [2, 'Office Chair', 50000]]), (['id', 'name'], [[1, 'apple'], [2, 'desk']]), (['name', 'type', 'size'], [['readme', 'text', 3], ['photo', 'image', 9]]), (['id', 'name', 'stock', 'category'], [[1, 'pencil', 3, 'office']]), (['ID', 'Name', 'Price'], [[1, 'Notebook', 3], [2, 'Eraser', 1]])): assert verdict(tmp_path, [head] + rows) == '통과', (head, rows)

def test_things_and_public_figures_still_pass(tmp_path):
    for rows in ([['이름', '종류', '크기'], ['수업자료', 'PPT', '3MB'], ['평가계획', '한글 문서', '1MB'], ['사진모음', '압축 파일', '20MB']], [['이름', '용량', '수정한 날짜'], ['예산안.xlsx', '30KB', '2026-03-01']], [['번호', '품목', '수량'], [1, '노트북', 3], [2, '정수기', 1]], [['번호', '이름', '가격'], [1, '연필', 500], [2, '색종이', 900]], [['꽃 이름', '개화 시기'], ['진달래', '3월'], ['동백', '1월']], [['인물', '시대', '업적'], ['세종', '조선', '훈민정음 창제'], ['장영실', '조선', '자격루']],
                 [['이름', '시대', '업적'], ['칭기즈 칸', '몽골 제국', '제국 건설'], ['나폴레옹', '근대 프랑스', '법전 편찬']], [['구분', '교사', '학생'], ['1학년', 20, 250], ['2학년', 22, 245]], [['모둠 이름', '점수'], ['반짝반짝', 10], ['물음표', 9]], [['문항', '학생', '교사'], ['만족한다', '45%', '60%']],
                 [['분야', '책 제목', '출판사', '추천 학년', '한 줄 소개'], ['총류', '인공지능에게 묻다', '도토리서가', '2학년', '사진 자료가 풍부하다.'], ['철학', '감정에도 이름이 있다', '모퉁이책방', '전 학년', '각 장 끝에 질문이 있어 활동에 맞다.'], ['철학', '나를 지키는 말하기', '푸른책방', '3학년', '읽기 쉽다.']]): assert verdict(tmp_path, rows) == '통과', rows

def test_hook_uses_the_same_judgment(box):
    p = S.book(box / 'a.xlsx', {'Sheet1': [['이름', '점수'], ['바트에르덴', 80]]}); assert hook('Bash', {'command': 'python3 -c "import pandas as pd; print(pd.read_excel(\'a.xlsx\'))"'}, box)[0]
    (box / 'items.csv').write_text('id,name,price\n1,apple,10\n2,desk,20\n', encoding='utf-8'); assert not hook('Bash', {'command': 'cat items.csv'}, box)[0]
