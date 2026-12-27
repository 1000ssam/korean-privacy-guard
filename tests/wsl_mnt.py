"""WSL의 /mnt/c 경로와 Windows식 표기로 같은 파일을 가리켜 본다. 사용법: python wsl_mnt.py </mnt/c 아래 임시 폴더>"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import hook
from stg.service import call
d = sys.argv[1]; os.makedirs(d, exist_ok=True); p = d + '/명렬 표.csv'
with open(p, 'w', encoding='cp949', newline='') as f: csv.writer(f).writerows([['번호', '성명', '활동 내용']] + [[i + 1, n, '발표함'] for i, n in enumerate(['김민준', '이서연', '박하늘'])])
w = 'C:' + p[6:].replace('/', '\\')
for want, tool, inp in ((1, 'Read', {'file_path': p}), (1, 'Bash', {'command': 'cat "%s"' % p}), (1, 'Bash', {'command': "powershell.exe -Command \"Get-Content '%s'\"" % w}), (1, 'Bash', {'command': 'cmd.exe /c type "%s"' % w}), (1, 'Bash', {'command': "python3 - <<'EOF'\nprint(open(r'%s').read())\nEOF" % p}), (1, 'Bash', {'command': 'python.exe -c "print(open(\'%s\').read())"' % w.replace('\\', '\\\\')}),
                        (1, 'Bash', {'command': 'cat ' + p.replace(' ', '\\ ')}), (0, 'Bash', {'command': 'explorer.exe "%s"' % w}), (0, 'Bash', {'command': 'ls "%s"' % d})):
    b, _ = hook(tool, inp, '/tmp'); print('OK ' if b == bool(want) else 'XX ', bool(want), tool, list(inp.values())[0][:60].replace('\n', ' '))
v, bad = call('view', {'path': w}); print('OK ' if not bad and '김민준' not in str(v) else 'XX ', 'view', v.get('자료'))
o, bad = call('write', {'path': w, 'version': v['판본'], 'new_column': '세특', 'items': [{'row': 3, 'text': '글'}]}); print('OK ' if not bad else 'XX ', o)
r, bad = call('run', {'paths': [w], 'code': 'import csv\nrows = list(csv.reader(open(INPUTS[0], encoding="cp949")))\nprint(rows)\ncsv.writer(open("새.csv", "w", encoding="utf-8-sig", newline="")).writerows(rows)'}); print('OK ' if not bad and r['성공'] and '김민준' not in str(r) else 'XX ', r)
