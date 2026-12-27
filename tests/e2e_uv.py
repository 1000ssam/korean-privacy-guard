"""hooks.json과 .mcp.json에 적힌 명령을 그대로(uv로) 띄워 본다. 사용법: python e2e_uv.py <임시 폴더>"""
import json, os, subprocess, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1] / 'plugin'; sys.path.insert(0, str(Path(__file__).parent))
sub = lambda a: [x.replace('$' + '{CLAUDE_PLUGIN_ROOT}', str(R)) for x in a]
H = json.load(open(R / 'hooks/hooks.json', encoding='utf-8'))['hooks']['PreToolUse'][0]['hooks'][0]; M = json.load(open(R / '.mcp.json', encoding='utf-8'))['mcpServers']['table']
d = Path(sys.argv[1]).resolve() / '한글 공백 폴더'; d.mkdir(parents=True, exist_ok=True)
import csv
p = d / '명렬표.csv'
with open(p, 'w', encoding='cp949', newline='') as f: csv.writer(f).writerows([['번호', '성명', '활동 내용']] + [[i + 1, n, '토론에서 근거를 정리해 발표함'] for i, n in enumerate(['김민준', '이서연', '박하늘', '정도윤'])])
def hook(tool, inp):
    t = time.time(); r = subprocess.run([H['command']] + sub(H['args']), input=json.dumps({'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': inp, 'cwd': str(d)}, ensure_ascii=False).encode(), capture_output=True, timeout=300)
    return r.returncode, 'deny' in r.stdout.decode(), round(time.time() - t, 2), r.stderr.decode('utf-8', 'replace')[-300:]
print('처음', hook('Read', {'file_path': str(p)}))
for a in (('Read', {'file_path': str(p)}), ('Bash', {'command': 'cat "%s"' % p.as_posix()}), ('PowerShell', {'command': 'Get-Content "%s"' % p}), ('Bash', {'command': 'ls'}), ('Read', {'file_path': str(d / '없음.txt')})): print(a[0], hook(*a))
msgs = [{'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 't', 'version': '0'}}}, {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
        {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'view', 'arguments': {'path': str(p)}}},
        {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'run', 'arguments': {'paths': [str(p)], 'code': 'import pandas as pd\ndf = pd.read_csv(INPUTS[0], encoding="cp949")\nprint(df)\ndf.to_excel("정리.xlsx", index=False)'}}},
        {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'run', 'arguments': {'paths': [str(p)], 'code': 'open(r"%s", "w")' % p}}}]
t = time.time(); r = subprocess.run([M['command']] + sub(M['args']), input='\n'.join(json.dumps(m, ensure_ascii=False) for m in msgs).encode(), capture_output=True, timeout=600)
out = r.stdout.decode('utf-8'); print(out[:200]); print('\n'.join(json.loads(x)['result']['content'][0]['text'] for x in out.splitlines()[1:])); print('서버 %.1f초' % (time.time() - t), '이름 샘' if '김민준' in out else '이름 없음', r.stderr.decode('utf-8', 'replace')[-300:]); print(sorted(str(x.relative_to(d)) for x in d.rglob('*')))
