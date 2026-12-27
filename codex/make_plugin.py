"""Codex와 ChatGPT 데스크톱 앱에 넣을 플러그인 폴더를 만든다. 설치하거나 설정을 바꾸지는 않는다. 보통은 build.py가 부른다.
사용법: uv run --no-project --python 3.12 codex/make_plugin.py <새 폴더>"""
import shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; SRC = HERE.parent / 'plugin'; NAME = 'school-privacy-guard'

def plugin(p):
    """플러그인 폴더 하나. Windows의 Codex는 훅을 PowerShell로 돌리고 ${PLUGIN_ROOT}를 스스로 바꿔 주므로 모든 운영체제에서 같은 묶음을 쓴다(2026-12-26 확인)."""
    skip = shutil.ignore_patterns('__pycache__', '*.pyc'); shutil.copytree(HERE / 'package', p, ignore=skip); shutil.copytree(SRC / 'stg', p / 'stg', ignore=skip)
    for f in ('server.py', 'cli.py', 'tools.json', 'LICENSE', 'adapters/codex_hook.py'): (p / f).parent.mkdir(exist_ok=True); shutil.copy(SRC / f, p / f)
    return p

def make(out):
    out = Path(out).expanduser().resolve()
    if out.exists() and any(out.iterdir()): raise SystemExit('이미 내용이 든 폴더입니다. 새 폴더 이름을 적으세요.')
    p = plugin(out / 'plugins' / NAME); m = out / '.agents' / 'plugins'; m.mkdir(parents=True); shutil.copy(HERE / 'marketplace.json', m); shutil.copy(HERE / 'README.md', out)
    (out / '확인용').mkdir(); shutil.copy(HERE.parent / 'samples' / '가상_성적.csv', out / '확인용')
    return p

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    p = make(sys.argv[1]); print('만들었습니다: %s\n다음은 README.md의 설치 단계입니다.' % p.parents[1])
