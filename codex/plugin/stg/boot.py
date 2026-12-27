"""run 도구가 띄우는 별도 프로세스의 받침. 에이전트가 짠 코드를 돌리고 성공 여부·오류 종류·줄 번호만 남긴다.
실수를 막는 장치일 뿐 격리가 아니다: 일부러 뚫으려는 코드는 막지 못한다."""
import json, os, sys
ctl = sys.argv[1]
req = json.load(open(os.path.join(ctl, 'job.json'), encoding='utf-8'))
sys.dont_write_bytecode = True
NAME = '<명단 코드>'
def done(**k):
    with _open(os.path.join(ctl, 'result.json'), 'w', encoding='utf-8') as f: json.dump(k, f, ensure_ascii=False)
_open = open
class Blocked(PermissionError): pass
for m in ('pandas', 'openpyxl', 'numpy', 'csv', 'zipfile', 'tempfile', 'encodings.cp949', 'encodings.idna'):
    try: __import__(m)
    except Exception: pass
_open(os.path.join(ctl, 'started'), 'w').close()
sys.path.insert(0, req['lib'])
roots = [os.path.realpath(x) for x in (req['work'], req['temp'], ctl)]
on = [False]
def inside(p):
    if isinstance(p, int): return True
    try: q = os.path.realpath(os.fsdecode(p))
    except Exception: return False
    return q == os.path.realpath(os.devnull) or any(q == r or q.startswith(r + os.sep) for r in roots)
def guard(ev, a):
    if not on[0]: return
    if ev == 'open':
        mode, flags = a[1], a[2] or 0
        w = any(c in mode for c in 'wax+') if isinstance(mode, str) else flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        if w and not inside(a[0]): raise Blocked('쓰기')
    elif ev in ('os.remove', 'os.rmdir', 'os.truncate', 'os.mkdir', 'shutil.rmtree', 'os.chmod'):
        if not inside(a[0]): raise Blocked('쓰기')
    elif ev in ('os.rename', 'shutil.move', 'os.link', 'os.symlink'):
        if not (inside(a[0]) and inside(a[1])): raise Blocked('쓰기')
    elif ev in ('shutil.copyfile', 'shutil.copytree'):
        if not inside(a[1]): raise Blocked('쓰기')
    elif ev in ('subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.startfile', 'os.fork', 'os.forkpty', 'pty.spawn', 'webbrowser.open'): raise Blocked('다른 프로그램')
    elif ev in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto', 'socket.bind', 'urllib.Request', 'smtplib.connect', 'ftplib.connect'): raise Blocked('인터넷')
sys.addaudithook(guard)
sink = _open(os.devnull, 'w', encoding='utf-8'); sys.stdout = sys.stderr = sink
os.chdir(req['work'])
def known(s): return isinstance(s, str) and 0 < len(s) <= 80 and s in req['code']   # 에이전트가 스스로 쓴 글자만 되돌려준다
SAFE_MOD = ('builtins', 'pandas', 'numpy', 'openpyxl', 'zipfile', 'csv', 'json', 're', 'decimal', 'datetime', 'zlib', 'shutil', 'os', 'io', 'struct', 'xml', 'encodings')
def report(e):
    tb, line = e.__traceback__, None
    while tb:
        if tb.tb_frame.f_code.co_filename == NAME: line = tb.tb_lineno
        tb = tb.tb_next
    t = type(e)
    if isinstance(e, Blocked): return dict(ok=False, kind='막힌 동작: ' + e.args[0], line=line)
    out = dict(ok=False, kind=t.__name__ if (t.__module__ or '').split('.')[0] in SAFE_MOD else '코드가 정한 오류', line=line)
    hint = getattr(e, 'name', None) if isinstance(e, (NameError, ImportError, AttributeError)) else (e.args[0] if isinstance(e, KeyError) and e.args else None)
    if known(hint): out['hint'] = hint
    return out
def watch():
    """이 실행을 시킨 서버가 강제로 꺼지면 원본 사본을 지우고 끝낸다."""
    import shutil, stat, time
    def gone(pid):
        if os.name == 'nt':
            h = kernel.OpenProcess(0x00100000, False, pid)
            if not h: return kernel.GetLastError() != 5
            try: return kernel.WaitForSingleObject(h, 0) != 0x102
            finally: kernel.CloseHandle(h)
        try: os.kill(pid, 0); return False
        except ProcessLookupError: return True
        except OSError: return False
    def fix(f, p, e):
        try: os.chmod(p, stat.S_IWRITE | stat.S_IREAD); f(p)
        except OSError: pass
    if os.name == 'nt':
        import ctypes; kernel = ctypes.windll.kernel32
    while not gone(req['owner']): time.sleep(1)
    on[0] = False
    try: os.chdir(os.path.dirname(req['top']))
    except OSError: pass
    for _ in range(3): shutil.rmtree(req['top'], onerror=fix)
    os._exit(1)
if req.get('owner') and req.get('top'):
    import threading; threading.Thread(target=watch, daemon=True).start()
g = {'__name__': '__main__', '__file__': NAME, 'INPUTS': req['inputs'], 'INPUT': req['inputs'][0] if req['inputs'] else None, 'OUT': req['work']}
try: code = compile(req['code'], NAME, 'exec')
except SyntaxError as e: done(ok=False, kind='SyntaxError', line=e.lineno); os._exit(0)
except ValueError: done(ok=False, kind='ValueError', line=None); os._exit(0)
res = dict(ok=True); on[0] = True
try: exec(code, g)
except SystemExit as e: res = dict(ok=e.code in (None, 0), kind='SystemExit')
except BaseException as e: res = report(e)
finally:
    g.clear()
    import gc; gc.collect()
    on[0] = False
    done(**res); sys.stdout.flush()
    os._exit(0)
