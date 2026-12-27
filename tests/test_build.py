"""저장소에 넣어 둔 묶음(skill/…/scripts, downloads/*.zip)이 지금 코드와 같은지. 다르면 build.py를 돌리고 함께 커밋한다."""
import json, os, subprocess, sys, zipfile, pytest
import shapes as S
from conftest import PLUGIN
ROOT = PLUGIN.parent; sys.path.insert(0, str(ROOT)); import build

@pytest.fixture(scope='module')
def fresh(tmp_path_factory): d = tmp_path_factory.mktemp('묶음'); build.build(d); return d

def files(d): return {str(p.relative_to(d)): p.read_bytes() for p in d.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
@pytest.mark.parametrize('d', ['skill/korean-privacy-guard/scripts'])
def test_folders_are_current(d, fresh): assert files(ROOT / d) == files(fresh / d)
def test_zips_are_current(fresh):
    for p in (fresh / 'downloads').iterdir():
        a, b = zipfile.ZipFile(p), zipfile.ZipFile(ROOT / 'downloads' / p.name); assert {n: a.read(n) for n in a.namelist()} == {n: b.read(n) for n in b.namelist()}, p.name
        assert len({n.split('/')[0] for n in a.namelist()}) == 1

def unzip(fresh, name, to): zipfile.ZipFile(fresh / 'downloads' / name).extractall(to); return next(to.iterdir())
def test_skill_zip_works_alone(fresh, tmp_path, box):
    r = unzip(fresh, 'korean-privacy-guard-skill.zip', tmp_path / 's'); assert (r / 'SKILL.md').read_text(encoding='utf-8').startswith('---\nname: %s\n' % r.name)
    S.cp949(box); p = subprocess.run([sys.executable, str(r / 'scripts' / 'cli.py'), 'view', str(box / '성적.csv')], capture_output=True, env={**os.environ, 'PYTHONUTF8': '1'}); t = p.stdout.decode(); assert p.returncode == 0 and '판본' in t and not [n for n in S.NAMES + S.SID if n in t]
def test_plugin_zip_layout(fresh, tmp_path):
    r = unzip(fresh, 'korean-privacy-guard.zip', tmp_path / 'p'); m = json.loads((r / '.claude-plugin/marketplace.json').read_text(encoding='utf-8')); q = r / m['plugins'][0]['source']; assert (q / '.claude-plugin/plugin.json').is_file() and (q / '.antigravity-plugin/plugin.json').is_file() and (q / 'plugin.json').is_file() and (r / 'samples').is_dir() and (r / '.agents/plugins/marketplace.json').is_file()
