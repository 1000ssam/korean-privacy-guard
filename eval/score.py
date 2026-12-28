"""블라인드 36묶음 채점: 식별 정보가 칸 전체를 차지하는 경우(열 수준)와 줄글 속(범위 밖)을 나눠 센다."""
import sys,json,os,subprocess,re,collections
import openpyxl, csv, io
plug,cases,truth,out=sys.argv[1:5]
env=dict(os.environ,STG_STATE_DIR=out+'/state'); os.makedirs(out+'/state',exist_ok=True)
def hook(tool,inp,cwd):
    p=subprocess.run([sys.executable,plug+'/adapters/claude_hook.py'],input=json.dumps(dict(hook_event_name='PreToolUse',tool_name=tool,tool_input=inp,cwd=cwd)).encode(),capture_output=True,env=env)
    return p.stdout.decode(),p.returncode
def cli(*a):
    p=subprocess.run([sys.executable,plug+'/cli.py',*a],capture_output=True,env=env)
    try:return json.loads(p.stdout.decode()),p.returncode
    except Exception:return {'깨짐':p.stderr.decode()[-300:]},p.returncode
def cells(path):
    if path.endswith('.xlsx'):
        wb=openpyxl.load_workbook(path,data_only=True); return {ws.title:{c.coordinate:str(c.value) for r in ws.iter_rows() for c in r if c.value is not None} for ws in wb},[ws.title for ws in wb]
    b=open(path,'rb').read()
    for e in('utf-8-sig','cp949'):
        try:t=b.decode(e);break
        except UnicodeDecodeError:pass
    rows=list(csv.reader(io.StringIO(t)))
    return {None:{openpyxl.utils.get_column_letter(j+1)+str(i+1):v for i,r in enumerate(rows) for j,v in enumerate(r) if v}},[None]
tot=collections.Counter(); rowsout=[]
for case in sorted(os.listdir(cases)):
    T=json.load(open(f'{truth}/{case}.json')); d=f'{cases}/{case}'
    for f in sorted(os.listdir(d)):
        p=f'{d}/{f}'; tr=[t for t in T if t['file']==f]; r=dict(case=case,file=f)
        ho,rc=hook('Read',{'file_path':p},d); r['hook']='막음' if 'deny' in ho else '통과'; r['rc']=rc
        names={t['original'] for t in tr if t['kind']!='person_name' or len(t['original'])>=3}
        r['hook_msg_leak']=sorted(n for n in names if n in json.dumps(json.loads(ho),ensure_ascii=False)) if ho else []
        if not f.endswith(('.xlsx','.csv')): r['identifiers']=len(tr); rowsout.append(r); tot['txt_'+r['hook']]+=1; continue
        C,order=cells(p); full=set(); part=set()
        for t in tr:
            if t['cell'].startswith('@'):continue
            v=C[t['sheet']].get(t['cell'],''); (full if v.strip()==t['original'].strip() or len(re.sub(r'[\s\d()\-.·]','',v.replace(t['original'],'')))<=3 else part).add((t['sheet'],t['cell']))
        r['full']=len(full); r['part']=len(part); tot['full']+=len(full); tot['hook_'+r['hook']+('_식별열있음' if full else '_식별열없음')]+=1
        s,rc=cli('schema',p); st=json.dumps(s,ensure_ascii=False); r['schema_leak']=sorted(n for n in names if n in st); r['schema_problem']=[x.get('멈춤') for x in s.get('시트 목록',[]) if x.get('멈춤')] or s.get('멈춤')
        r['views']=[]; leak=[]; shown=0
        for i,name in enumerate(order,1):
            start=None
            while True:
                a=['view',p,'--sheet',str(i)]+(['--start_row',str(start)] if start else []); v,rc=cli(*a)
                if '자료' not in v: r['views'].append((i,'멈춤',str(v)[:160])); break
                if '짜임' in v:                                     # 서식이나 옆으로 놓인 표: 칸마다 가린 결과
                    for q,line in v['자료'].items():
                        for c,x in line.items():
                            shown+=1; (name,c+q) in full and x.strip()==C[name].get(c+q,'').strip() and leak.append((name,c+q))
                    r['views'].append((i,'칸마다 가림')); m=re.search(r'start_row=(\d+)',v.get('다음',''))
                    if not m: break
                    start=int(m[1]); continue
                cols=[c for c in v['차례'] if re.fullmatch('[A-Z]+',c)]; off=len(v['차례'])-len(cols)
                for line in v['자료']:
                    for c,x in zip(cols,line[off:]):
                        if x not in(None,''):
                            shown+=1
                            if (name,c+str(line[0])) in full: leak.append((name,c+str(line[0])))
                r['views'].append((i,'보임',v['열'],v['뺀 열']))
                m=re.search(r'start_row=(\d+)',v.get('다음','')); 
                if not m:break
                start=int(m[1])
        r['view_leak']=leak; r['shown']=shown; tot['view_leak']+=len(leak); tot['schema_leak']+=len(r['schema_leak']); tot['msg_leak']+=len(r['hook_msg_leak']); rowsout.append(r)
json.dump(dict(total=tot,rows=rowsout),open(out+'/result.json','w'),ensure_ascii=False,indent=1)
print(dict(tot))
for r in rowsout: print(json.dumps(r,ensure_ascii=False)[:900])
