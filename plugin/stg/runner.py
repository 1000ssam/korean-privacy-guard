"""run 도구: 에이전트가 짠 파이썬 코드를 원본 사본에 돌린다. 화면 출력과 오류 원문은 버리고, 결과 파일은 보호 폴더에 둔다."""
import json, os, re, shutil, signal, stat, subprocess, sys, tempfile, threading, time
from .original import made_from
from .reader import digest
from .tables import safe_label
from .tools import MARK, Stop, for_code, fresh, local

LIBS = ('pandas==2.3.3', 'openpyxl==3.1.5')
BOOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boot.py')

def interpreter():
    """표 라이브러리가 있는 파이썬을 고른다. 지금 파이썬에 있으면 그대로, 없으면 uv가 준비한 임시 환경을 쓴다."""
    try:
        import importlib.util as u
        if u.find_spec('pandas') and u.find_spec('openpyxl'): return [sys.executable, '-I'], True
    except Exception: pass
    uv = os.environ.get('UV') or shutil.which('uv')
    if uv:
        cmd = [uv, 'run', '--no-project', '--no-config', '--quiet', '--python', '%d.%d' % sys.version_info[:2]]
        for x in LIBS: cmd += ['--with', x]
        return cmd + ['python', '-I'], True
    return [sys.executable, '-I'], False

def launch(cmd, cwd, env, timeout):
    """[격리를 끼울 자리] 나중에 Windows AppContainer·macOS sandbox-exec·bwrap을 넣는다면 이 함수만 바꾼다."""
    kw = {'creationflags': 0x08000000 | 0x00000200} if os.name == 'nt' else {'start_new_session': True}   # 창 없음 + 새 프로세스 묶음
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    try: p.wait(timeout); return True
    except BaseException as e:                                     # 시간 초과나 종료 신호: 띄운 것을 함께 끝낸다
        if os.name == 'nt': subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)
        else:
            try: os.killpg(p.pid, signal.SIGKILL)
            except OSError: pass
        p.wait()
        if not isinstance(e, subprocess.TimeoutExpired): raise
        return False

def _rm(d):
    def fix(f, p, e):
        try: os.chmod(p, stat.S_IWRITE | stat.S_IREAD); f(p)
        except OSError: pass
    for _ in range(5):
        shutil.rmtree(d, onerror=fix)
        if not os.path.exists(d): return True
        time.sleep(.4)
    return False

def alive(pid):
    """그 번호의 프로세스가 아직 있는지. 알 수 없으면 있다고 본다."""
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32; h = k.OpenProcess(0x00100000, False, pid)   # SYNCHRONIZE
        if not h: return k.GetLastError() == 5                     # 권한이 없으면 있는 것이다
        try: return k.WaitForSingleObject(h, 0) == 0x102
        finally: k.CloseHandle(h)
    try: os.kill(pid, 0); return True
    except ProcessLookupError: return False
    except OSError: return True

def sweep():
    """앞선 실행이 도중에 꺼져 남긴 원본 사본을 지운다. 이름에 적힌 프로세스가 끝난 것만 지운다."""
    base = tempfile.gettempdir()
    try: names = os.listdir(base)
    except OSError: return
    for n in names:
        m = re.fullmatch(r'stg-run-(?:(\d+)-)?\w+', n); d = os.path.join(base, n)
        try:
            if not m or os.path.islink(d) or not os.path.isdir(d) or hasattr(os, 'getuid') and os.stat(d).st_uid != os.getuid(): continue
            if m[1] and int(m[1]) != os.getpid() and not alive(int(m[1])) or not m[1] and time.time() - os.stat(d).st_mtime > 86400: _rm(d)
        except (OSError, OverflowError): pass

class _Quit(BaseException): pass
def _on_quit():
    """종료 신호를 받으면 임시 사본을 지우고 끝나게 한다. 되돌릴 수 있도록 앞의 처리기를 돌려준다."""
    if threading.current_thread() is not threading.main_thread(): return {}
    def stop(n, f): raise _Quit(n)
    old = {}
    for n in ('SIGTERM', 'SIGHUP', 'SIGBREAK'):
        s = getattr(signal, n, None)
        if s is not None:
            try: old[s] = signal.signal(s, stop)
            except (OSError, ValueError): pass
    return old

def run(code, paths, timeout=180):
    sweep(); old = _on_quit(); top = tempfile.mkdtemp(prefix='stg-run-%d-' % os.getpid()); quit = None
    try: out = _run(code, paths, timeout, top)
    except _Quit as e: quit = e.args[0]
    finally:
        clean = _rm(top)
        for s, h in old.items(): signal.signal(s, h)
    if quit is not None: os._exit(128 + quit)
    if not clean: out['임시 파일'] = '임시 폴더를 다 지우지 못했습니다. 사용자에게 알리세요: ' + top
    return out

def _run(code, paths, timeout, top):
    if not str(code or '').strip(): raise Stop('code가 비어 있습니다.')
    if isinstance(paths, str): paths = [paths]
    src = [os.path.abspath(local(p)) for p in paths or []]
    if not src or not all(os.path.isfile(p) for p in src): raise Stop('paths에 있는 파일을 찾지 못했습니다. 전체 경로가 맞는지 확인하세요.')
    d = {k: os.path.join(top, k) for k in ('in', 'work', 'temp', 'ctl')}
    for x in d.values(): os.mkdir(x)
    inputs, versions = [], []
    for i, p in enumerate(src):
        sub = os.path.join(d['in'], str(i + 1)); os.mkdir(sub); versions.append(digest(open(p, 'rb').read())); name, data = for_code(p); q = os.path.join(sub, name)
        if data is None: shutil.copyfile(p, q)
        else:
            with open(q, 'wb') as f: f.write(data)
        os.chmod(q, stat.S_IREAD); inputs.append(q)
    with open(os.path.join(d['ctl'], 'job.json'), 'w', encoding='utf-8') as f:
        json.dump({'code': code, 'top': top, 'owner': os.getpid(), 'inputs': inputs, 'work': d['work'], 'temp': d['temp'], 'lib': os.path.dirname(os.path.dirname(BOOT))}, f, ensure_ascii=False)
    cmd, libs = interpreter()
    env = {k: v for k, v in os.environ.items() if not re.search(r'KEY|TOKEN|SECRET|PASSWORD|^PYTHON|^VIRTUAL_ENV|^CONDA_', k, re.I)}   # 깨진 가상환경이 uv를 멈추지 않게 한다
    env.update(TEMP=d['temp'], TMP=d['temp'], TMPDIR=d['temp'], PYTHONUTF8='1', MPLBACKEND='Agg')
    ended = launch(cmd + [BOOT, d['ctl']], d['work'], env, max(5, min(int(timeout or 180), 900)))
    try: res = json.load(open(os.path.join(d['ctl'], 'result.json'), encoding='utf-8'))
    except (OSError, ValueError): res = None
    note = '화면 출력과 오류 원문은 보여 주지 않습니다. 결과는 현재 폴더에 xlsx나 csv로 저장하고 schema·view로 확인하세요.'
    if not ended: return {'성공': False, '오류 종류': '시간 초과', '안내': note}
    if res is None:
        if not os.path.exists(os.path.join(d['ctl'], 'started')): return {'성공': False, '오류 종류': '실행 준비 실패', '안내': '표 라이브러리(pandas, openpyxl)를 준비하지 못했습니다. 처음 한 번은 인터넷 연결이 필요합니다.'}
        return {'성공': False, '오류 종류': '비정상 종료', '안내': note}
    if not res.get('ok'):
        out = {'성공': False, '오류 종류': res.get('kind'), '코드 줄': res.get('line')}
        if res.get('hint'): out['코드에 쓴 이름'] = res['hint']
        if str(res.get('kind')).startswith('막힌 동작'): out['안내'] = '코드는 현재 폴더에만 파일을 쓸 수 있고, 다른 프로그램 실행과 인터넷 연결은 막혀 있습니다. 상대 경로로 저장하세요.'
        else: out['안내'] = note + ('' if libs else ' 이 환경에는 pandas가 없습니다.')
        if res.get('kind') == 'UnicodeDecodeError': out['안내'] = 'CSV의 글자 방식이 맞지 않습니다. schema가 주는 "run에서 읽는 법"이나 "코드 예시"의 encoding을 그대로 쓰세요. ' + out['안내']
        return out
    made = sorted(os.path.join(a, f) for a, _, fs in os.walk(d['work']) for f in fs)
    if not made: return {'성공': True, '결과 파일': [], '안내': '만든 파일이 없습니다. ' + note}
    base = os.path.join(os.path.dirname(src[0]), os.path.splitext(os.path.basename(src[0]))[0] + '_결과')
    try:
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, MARK), 'w', encoding='utf-8') as f: f.write('이 폴더의 파일은 AI 개인정보 보호기가 보호합니다. 지우면 보호가 풀립니다.\n')
        shown, hidden = [], 0
        for m in made:
            sub = os.path.relpath(os.path.dirname(m), d['work']).split(os.sep); sub = [x for x in sub if x != '.'][:5]          # 1반/결과.xlsx, 2반/결과.xlsx가 섞이지 않게 폴더를 지킨다
            stem, e = os.path.splitext(os.path.basename(m)); where = os.path.join(base, *sub); os.makedirs(where, exist_ok=True); q = fresh(where, stem, e); shutil.move(m, q); made_from(q, versions)
            if os.path.basename(m) in code and all(x in code or safe_label(x)[1] for x in sub): shown.append('/'.join([*sub, os.path.basename(q)]))
            else: hidden += 1
    except OSError: raise Stop('원본이 있는 폴더에 결과를 저장하지 못했습니다. 폴더에 쓸 수 있는지 확인하세요.')
    out = {'성공': True, '결과 폴더': base, '결과 파일': shown}
    if hidden: out['이름을 가린 파일'] = '%d개(코드가 자료로 지은 이름이라 보여 주지 않음)' % hidden
    out['안내'] = '계산은 끝났지만 값은 아직 보지 않은 상태입니다. 답하기 전에 반드시 view로 결과 파일을 열어 값을 확인하세요. 열어 보지 않은 숫자를 답하지 마세요. ' + note
    return out
