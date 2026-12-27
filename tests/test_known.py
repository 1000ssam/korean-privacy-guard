"""이미 찾은 이름·번호가 다른 칸에 있으면 [본인]·[타인]으로 바꾼다. 같은 값만 바꾸고 다른 낱말은 건드리지 않는다."""
import json, pytest
import shapes as S
from openpyxl import load_workbook
from stg.service import call
ROWS = [['사번', '성명', '점수', '메모'], [70001, '윤가람', 70, '윤가람이 맡아 처리함'], [70002, '조은', 81, '윤가람과 함께 방문. 조은 결과가 나옴'], [70003, '알리 하산', 81, '조은, 윤가람'], [70004, 'Maria Lopez', 90, 'maria lopez 요청으로 70001 확인'], [70005, '남궁서윤', 95, '남궁서윤님께 알리 하산을 소개']]
def look(p, **k): v, bad = call('view', {'path': str(p), **k}); assert not bad, v; return v
def col(v, name): i = v['차례'].index(next(k for k, x in v['열'].items() if x == name)); return [r[i] for r in v['자료']]

def test_same_values_in_any_row(box):
    v = look(S.book(box / 'a.xlsx', {'명단': ROWS})); m = col(v, '메모')
    assert m == ['[본인]이 맡아 처리함', '[타인]과 함께 방문. 조은 결과가 나옴', '[타인], [타인]', '[본인] 요청으로 [타인] 확인', '[본인]님께 [타인]을 소개'], m
    assert col(v, '점수') == ['70', '81', '81', '90', '95'] and '칸 5개' in ' '.join(v['알림']) and not [n for n in ('윤가람', '남궁', '하산', 'Lopez', '70001') if n in json.dumps(v, ensure_ascii=False)]

def test_other_sheet_and_other_file(box):
    log = [['날짜', '성명', '내용'], ['2026-03-02', '윤가람', '조은별과 상의함'], ['2026-03-03', '조은별', '혼자 처리함']]; base = [['번호', '성명'], [1, '윤가람'], [2, '조은별'], [3, '박새롬']]
    v = look(S.book(box / 'a.xlsx', {'명단': base, '기록': log + [['2026-03-04', '윤가람', '박새롬에게 전달']]}), sheet=2); assert col(v, '내용') == ['[타인]과 상의함', '혼자 처리함', '[타인]에게 전달']
    b = S.book(box / 'b.xlsx', {'명단': base}); c = S.book(box / 'c.xlsx', {'기록': [['날짜', '성명', '내용'], ['2026-03-04', '윤가람', '박새롬에게 전달']]}); assert col(look(c, link_path=str(b)), '내용') == ['[타인]에게 전달']

def test_other_words_and_short_numbers_stay(box):
    rows = [['번호', '성명', '횟수', '내용']] + [[1, '정보경', 1, '정보경진대회 준비'], [2, '이기주', 2, '번호 2번 창구, 2회 방문'], [3, '한주연', 3, '일주연장 신청']]; v = look(S.book(box / 'a.xlsx', {'표': rows}))
    assert col(v, '내용') == [r[3] for r in rows[1:]] and col(v, '횟수') == ['1', '2', '3']

def test_marks_copied_into_text_are_told(box):
    p = S.book(box / 'a.xlsx', {'명단': ROWS}); v = look(p); o, bad = call('write', {'path': str(p), 'version': v['판본'], 'new_column': '글', 'items': [{'row': 2, 'text': '[타인]과 처리함'}, {'row': 3, 'text': '처리함'}]})
    assert not bad and '가림 표시' in o['알림'] and '(2번째 줄)' in o['알림'] and load_workbook(p).active['D2'].value == ROWS[1][3]
