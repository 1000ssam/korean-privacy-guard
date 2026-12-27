"""같은 코드(plugin/stg)로 세 가지 판을 묶는다. plugin/, codex/package/, skill/을 고친 뒤 돌리고, 바뀐 결과를 함께 커밋한다.
  uv run --no-project --python 3.12 build.py
만드는 것: codex/plugin/(저장소 주소로 설치하는 Codex용), .agents/plugins/marketplace.json, skill/school-privacy-guard/scripts/, downloads/*.zip"""
import json, os, shutil, sys, tempfile, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent; SRC = ROOT / 'plugin'; NAME = 'school-privacy-guard'; SKIP = shutil.ignore_patterns('__pycache__', '*.pyc')
sys.path.insert(0, str(ROOT / 'codex'))
import make_plugin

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
    for d in (root / 'codex' / 'plugin', root / 'skill' / NAME / 'scripts', root / 'downloads'): shutil.rmtree(d, ignore_errors=True)
    make_plugin.plugin(root / 'codex' / 'plugin'); core(root / 'skill' / NAME / 'scripts'); shutil.copy(SRC / 'LICENSE', root / 'skill' / NAME / 'LICENSE')
    m = json.loads((ROOT / 'codex' / 'marketplace.json').read_text(encoding='utf-8')); m['plugins'][0]['source']['path'] = './codex/plugin'
    a = root / '.agents' / 'plugins'; a.mkdir(parents=True, exist_ok=True); (a / 'marketplace.json').write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    dl = root / 'downloads'; dl.mkdir()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); p = t / 'school-privacy-guard-plugin'; shutil.copytree(SRC, p / 'plugin', ignore=SKIP); shutil.copytree(ROOT / '.claude-plugin', p / '.claude-plugin'); shutil.copytree(ROOT / 'samples', p / 'samples'); pack(p, dl / 'school-privacy-guard-plugin.zip')
        c = t / 'school-privacy-guard-codex'; make_plugin.make(c); pack(c, dl / 'school-privacy-guard-codex.zip')
        s = t / NAME; shutil.copytree(ROOT / 'skill' / NAME, s, ignore=shutil.ignore_patterns('scripts', '__pycache__')); core(s / 'scripts'); shutil.copy(SRC / 'LICENSE', s / 'LICENSE'); pack(s, dl / 'school-privacy-guard-skill.zip')
    return dl

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    for p in sorted(build().iterdir()): print('%s %d KB' % (p.name, p.stat().st_size // 1024))
