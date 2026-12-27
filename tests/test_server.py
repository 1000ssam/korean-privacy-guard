"""MCP 서버: 공식 MCP 파이썬 라이브러리의 클라이언트로 붙어 본다."""
import asyncio, json, os, subprocess, sys
import shapes as S
from conftest import PLUGIN

err = lambda r: getattr(r, "is_error", getattr(r, "isError", None))

def test_official_client(box):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    p, *_ = S.plain(box)
    async def go():
        async with stdio_client(StdioServerParameters(command=sys.executable, args=[str(PLUGIN / 'server.py')], env={**os.environ})) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize(); names = [t.name for t in (await s.list_tools()).tools]; assert names == ['schema', 'view', 'run', 'write', 'save_original', 'open_columns']
                a = await s.call_tool('view', {'path': str(p)}); b = await s.call_tool('view', {'path': str(box / '없음.xlsx')}); return a, b
    a, b = asyncio.run(go()); v = json.loads(a.content[0].text); assert not err(a) and len(v['자료']) == 12 and err(b); assert not any(n in a.content[0].text for n in S.NAMES)

def test_garbage_does_not_kill_server():
    lines = ['nonsense', '[]', '{"jsonrpc":"2.0","method":"notifications/initialized"}', '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"view","arguments":{"x":1}}}', '{"jsonrpc":"2.0","id":2,"method":"ping"}']
    o = subprocess.run([sys.executable, str(PLUGIN / 'server.py')], input='\n'.join(lines).encode(), capture_output=True, timeout=30).stdout.decode().splitlines(); assert json.loads(o[-1])['id'] == 2 and len(o) == 4
