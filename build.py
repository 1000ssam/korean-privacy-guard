"""플러그인(plugin/)은 Claude Code, Codex, 안티그래비티가 함께 쓴다. 이 프로그램은 스킬판과 zip을 묶는다. plugin/이나 skill/을 고친 뒤 돌리고, 바뀐 결과를 함께 커밋한다.
  uv run --no-project --python 3.12 build.py
만드는 것: skill/korean-privacy-guard/scripts/, downloads/*.zip"""
import os, shutil, sys, tempfile, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent; SRC = ROOT / 'plugin'; NAME = 'korean-privacy-guard'; SKIP = shutil.ignore_patterns('__pycache__', '*.pyc')

def core(d):
    """도구 코드만: stg, cli.py, tools.json"""
    d.mkdir(parents=True, exist_ok=True); shutil.copytree(SRC / 'stg', d / 'stg', ignore=SKIP)
    for f in ('cli.py', 'tools.json'): shutil.copy(SRC / f, d / f)

def pack(folder, out):
    """시각과 순서를 고정해 같은 내용이면 같은 zip이 나오게 한다."""
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(x for x in folder.rglob('*') if x.is_file() and '__pycache__' not in x.parts):
            i = zipfile.ZipInfo(str(p.relative_to(folder.parent)).replace(os.sep, '/'), (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; i.create_system = 3
            i.external_attr = (0o755 if p.suffix == '.command' else 0o644) << 16; z.writestr(i, p.read_bytes())

def build(root=ROOT):
    root = Path(root)
    for d in (root / 'skill' / NAME / 'scripts', root / 'downloads'): shutil.rmtree(d, ignore_errors=True)
    core(root / 'skill' / NAME / 'scripts'); shutil.copy(SRC / 'LICENSE', root / 'skill' / NAME / 'LICENSE')
    dl = root / 'downloads'; dl.mkdir()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); p = t / NAME
        for d in ('plugin', '.claude-plugin', '.agents', 'samples'): shutil.copytree(ROOT / d, p / d, ignore=SKIP)
        shutil.copy(ROOT / 'INSTALL.md', p); pack(p, dl / (NAME + '.zip'))
        s = t / 'skill' / NAME; shutil.copytree(ROOT / 'skill' / NAME, s, ignore=shutil.ignore_patterns('scripts', '__pycache__')); core(s / 'scripts'); shutil.copy(SRC / 'LICENSE', s / 'LICENSE'); pack(s, dl / (NAME + '-skill.zip'))
    return dl

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    for p in sorted(build().iterdir()): print('%s %d KB' % (p.name, p.stat().st_size // 1024))
