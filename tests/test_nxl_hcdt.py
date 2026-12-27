"""넥셀 nxl과 한셀 서식 hcdt: 읽지는 못하고 막는다."""
import pytest
from conftest import hook
import oldfiles as O
from stg import guard as G
from stg.service import call

ROWS = [['학번', '성명', '연락처']] + [[20301 + i, n, '010-0000-%04d' % i] for i, n in enumerate(['김가상', '이견본', '박연습', '최시험'])]

@pytest.mark.parametrize('name', ['명렬표.nxl', '명렬표.hcdt', '학생 명렬표.NXL'])
def test_blocked(tmp_path, name):
    O.xls(tmp_path / name, {'명렬표': ROWS}); p = str(tmp_path / name)
    assert hook('Read', {'file_path': p}, tmp_path)[0]
    for c in ('cat "%s"' % name, 'strings "%s"' % name, 'grep -a 010 "%s"' % name, 'grep -ra 010 .', 'python3 -c "print(open(\'%s\',\'rb\').read())"' % name, 'cp "%s" a.json' % name):
        assert G.check_shell(c, str(tmp_path)).block, c
    for c in ('ls -la', 'cp "%s" 사본/' % name, 'git status', 'rm "%s"' % name): assert not G.check_shell(c, str(tmp_path)).block, c
    assert G.check_prompt('@"%s" 정리해 줘' % name, str(tmp_path)).block
    (tmp_path / 'a.txt').write_bytes((tmp_path / name).read_bytes())   # .txt로 바꾼 사본은 읽을 때 살핀다
    assert G.check_shell('strings a.txt', str(tmp_path)).block and hook('Read', {'file_path': str(tmp_path / 'a.txt')}, tmp_path)[0]
    out, bad = call('schema', {'path': p}); assert bad and 'xlsx로 다시 저장' in out['멈춤'] and '김가상' not in str(out)
