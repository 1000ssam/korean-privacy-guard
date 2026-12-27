"""사람을 뜻하는 열 이름 낱말을 공공데이터 공통표준용어에서 뽑아 plugin/stg/people.py를 만든다(개발용).
  python tests/make_people.py <공통표준용어 CSV> <공통표준단어 CSV> <한국어 학습용 어휘 목록 txt>
일상 낱말은 국립국어원 「한국어 학습용 어휘 목록」(2003, https://www.korean.go.kr/front_eng/down/down_02V.do?etc_seq=70, 공공누리 제1유형)에서 가져온다.
아는 낱말(열 이름을 그대로 보여 줘도 되는 말)은 공공데이터 공통표준단어(https://www.data.go.kr/data/15156439/fileData.do, 이용허락범위 제한 없음)에서 가져온다.
자료: 행정안전부_공공데이터 공통표준용어(2025-11-01), https://www.data.go.kr/data/15156379/fileData.do, 이용허락범위 제한 없음.
시험 자료에 맞춰 낱말을 손으로 더하지 않는다. '…명' 용어 가운데 뜻풀이가 사람의 이름이라고 한 것만 쓴다."""
import csv, re, sys
from pathlib import Path
NOT = re.compile(r'(?:저자|저작자|저작권자|원작자|사업자|법인|식별자|확장자|종자|본사|직장|공사|대학원|테이블소유자|기관|회사)$')   # 책에 딸린 이름과 사람이 아닌 것
got = set()
for r in csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')):
    n, d = r['공통표준용어명'], r['공통표준용어설명']; s = n[:-1]
    if not n.endswith('명') or n.endswith('성명') or not r['공통표준도메인명'].startswith('명') or NOT.search(s) or not re.search(r'(?:자|인|주|원|사|관|부모|장)$', s): continue
    if re.search(r'사람|(?:담당자|대표자|주인|식구|승무원|직원|이사|환자|의사|보호자|배우자|구성원|사용자|결재자|채무자|상관|자연인|삼자|수신자|쪽|여자|어머니|가진 자|있는 자|창작한 자)[^.]{0,20}이름', d): got.add(s)
got |= {s[1:] for s in got if s[0] == '피' and len(s) >= 4}                              # 피신청인 → 신청인
base = sorted(s for s in got if not any(s[i:] in got for i in range(1, len(s) - 1)))          # '거래처담당자'는 '담당자'로 끝나므로 '담당자'만 둔다
sys.path.insert(0, str(Path(__file__).parents[1] / 'plugin')); sys.dont_write_bytecode = True
from stg import words as W
rows = list(csv.reader(open(sys.argv[2], encoding='utf-8-sig'))); k = next(i for i, x in enumerate(rows[0]) if '단어명' in x and '영문' not in x)
common = sorted({r[k].strip() for r in rows[1:] if re.fullmatch(r'[가-힣]{2,8}', r[k].strip()) and not W.name_grade(r[k].strip()) and r[k].strip()[0] not in W.SUR | {'남'} or len(r[k].strip()) == 2 and r[k].strip().isalpha() and not W.name_grade(r[k].strip())})   # 사람 이름일 수 있는 낱말은 넣지 않는다
daily = sorted({re.sub(r'\d+$', '', l.split('\t')[1].strip()) for l in open(sys.argv[3], encoding='cp949') if l.count('\t') >= 3 and l.split('\t')[0].strip().isdigit()}); daily = [x for x in daily if re.fullmatch(r'[가-힣]{2,3}', x)]
def block(xs, n): return '\n'.join(' '.join(xs[i:i + n]) for i in range(0, len(xs), n))
Path(__file__).parents[1].joinpath('plugin/stg/people.py').write_text('"""행정안전부 공공데이터 공통표준용어·공통표준단어(이용허락범위 제한 없음)에서 tests/make_people.py가 뽑은 낱말. 손으로 고치지 않는다.\nPEOPLE: 사람을 뜻하는 열 이름의 끝말. COMMON: 열 이름에 나와도 그대로 보여 줄 수 있는 일반 낱말.\nDAILY: 국립국어원 「한국어 학습용 어휘 목록」(2003, 공공누리 제1유형)의 두세 글자 낱말. 지원, 나라처럼 일반 낱말이기도 한 이름을 골라내는 데만 쓴다."""\nPEOPLE = frozenset(\'\'\'' + block(base, 24) + "'''.split())\nCOMMON = frozenset('''" + block(common, 40) + "'''.split())\nDAILY = frozenset('''" + block(daily, 40) + "'''.split())\n", encoding='utf-8')
print(len(got), '→', len(base), '| 일반 낱말', len(common), '| 일상 낱말', len(daily))
