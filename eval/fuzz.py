"""무작위 표로 네 가지를 본다: 식별값 누출 / 학생 줄의 조용한 누락 / 다른 학생에게 연결 / 다른 줄에 쓰기.
넷째 인자로 옛 형식(xls,cell8,cell,html,xml,biff5)을 주면 그 형식으로 저장하고, 같은 표를 xlsx로 저장했을 때와 답이 같은지도 본다."""
import sys,os,random,json,csv,tempfile,collections,shutil,re
plug,n,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); OLD=sys.argv[4].split(',') if len(sys.argv)>4 else []
tmp=tempfile.mkdtemp(prefix='fuzz-'); os.environ['STG_STATE_DIR']=tmp+'/state'; os.makedirs(tmp+'/state')
sys.path.insert(0,plug); sys.dont_write_bytecode=True
from stg.service import call
import openpyxl
from pathlib import Path
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tests'))
R=random.Random(seed)
SUR='김이박최정강조윤장임한오서신권황안송류홍'; SUR2=['남궁','선우','제갈','황보']
SYL='가경규나다도라린민별보빈서선솔수슬아연영예우원유율은이인재정주준지진찬채태하한해현혜호훈희'
FOR=['바트에르덴','응우옌 티 란','알리 하산','엘레나 김','다니엘 리']
def name():
    x=R.random()
    if x<.05:return R.choice(FOR)
    s=R.choice(SUR2) if x<.09 else R.choice(SUR)
    return s+''.join(R.choice(SYL) for _ in range(1 if R.random()<.08 else 2))
TXT=['모둠 토론에서 근거를 두 가지 들어 주장을 폈다.','실험 결과를 표로 정리하고 오차의 까닭을 설명함.','발표 자료를 만들 때 출처를 꼼꼼히 적었다.','지도에서 하천의 방향을 찾아 친구에게 알려 줌.','처음에는 어려워했으나 끝까지 문제를 풀었다.','이름 없는 풀꽃을 주제로 시를 써서 낭독함.','활동 내용을 다시 읽고 결론을 고쳐 썼다.']
def dump(path,sheets,enc='utf-8-sig'):
    if path.endswith('.csv'):
        with open(path,'w',encoding=enc,newline='',errors='replace') as f: csv.writer(f).writerows(sheets[0][1])
    else:
        wb=openpyxl.Workbook(); wb.remove(wb.active)
        for t,rows in sheets:
            ws=wb.create_sheet(t)
            for r in rows: ws.append(r)
        wb.save(path)
def old(kind,d,rows):
    """같은 표를 옛 형식으로 저장한다. 읽는 코드와 다른 라이브러리(xlwt)나 tests/oldfiles.py가 쓴다."""
    import oldfiles as O
    d=Path(d); s={'기록':rows}
    if kind=='xls': return str(O.xls(d/'자료.xls',s))
    if kind=='cell8': return str(O.cell8(d/'자료.cell',s))
    if kind=='biff5': return str(O.biff5(d/'자료.xls',rows,R.choice([949,1252,None])))
    if kind=='xml': return str(O.xml2003(d/'자료.xls',s))
    if kind=='html': return str(O.web(d/'자료.xls',[[l or [None] for l in rows]],R.choice(['utf-8','cp949','utf-16']),R.choice(['plain','sloppy'])))
    dump(str(d/'임시.xlsx'),[('기록',rows)]); return str(O.hancell(d/'임시.xlsx',d/'자료.cell'))
def cells(o):
    """사본을 openpyxl로 다시 읽는다. 한셀 사본의 묶인 서식은 openpyxl이 읽지 못해 풀고 읽는다."""
    from stg.tools import _plain_styles; import io
    return [list(x) for x in openpyxl.load_workbook(io.BytesIO(_plain_styles(open(o,'rb').read()))).active.iter_rows(values_only=True)]
def strip(o): return {k:v for k,v in o.items() if k not in ('판본','형식')} if isinstance(o,dict) else o
C=collections.Counter(); bad=[]
def fail(k,i,info): C[k]+=1; bad.append((k,i,info)) if len([b for b in bad if b[0]==k])<4 else None
for i in range(n):
    d=f'{tmp}/{i}'; os.mkdir(d); N=R.randint(4,32); g,b=R.randint(1,3),R.randint(1,12)
    st=[]; used=set()
    while len(st)<N:
        nm=name()
        if nm in used and R.random()<.9: continue
        used.add(nm); no=len(st)+1; st.append(dict(name=nm,no=no,sid=f'{g}{b:02d}{no:02d}',phone=f'010-{R.randint(2000,9999)}-{R.randint(1000,9999)}'))
    dup={k for k,v in collections.Counter(s['name'] for s in st).items() if v>1}
    idc=R.choice([['sid','name'],['no','name'],['g','b','no','name'],['name'],['sid','name','phone'],['yn','no','name']])
    H=dict(sid=R.choice(['학번','학 번']),name=R.choice(['성명','이름','학생명','학생 이름']),no=R.choice(['번호','번','출석번호']),g='학년',b='반',phone=R.choice(['전화번호','연락처','휴대폰']),yn='연번',txt=R.choice(['기록','활동 내용','관찰 내용','특기사항','누가기록']),score=R.choice(['점수','1차','중간고사']),opt=R.choice(['1지망','월요일','희망 과목']))
    def val(s,k,j): return dict(sid=s['sid'],name=s['name'],no=s['no'],g=g,b=b,phone=s['phone'],yn=j+1,txt=R.choice(TXT)+f' #{i}-{s["no"]}-{j}',score=R.randint(40,100),opt=R.choice(['과학','미술','체육','음악'])).__getitem__(k)
    cols=idc+R.choice([['txt'],['score','txt'],['opt','score','txt'],['txt','score']])
    head=R.random()>=.15; title=R.random()<.3 and head
    pre=[[f'{g}학년 {b}반 자료']]+([[]] if R.random()<.5 else []) if title else []
    recs=[s for s in st for _ in range(R.choice([1,1,2]))] if R.random()<.5 else list(st)
    if R.random()<.4: R.shuffle(recs)
    body=[[val(s,k,j) for k in cols] for j,s in enumerate(recs)]
    rows=pre+([[H[k] for k in cols]] if head else [])+body; first=len(pre)+(1 if head else 0)+1
    if OLD: kind=R.choice(OLD); p=old(kind,d,rows); ex='.xlsx'; C['형식 '+kind]+=1
    else: ex=R.choice(['.xlsx','.csv']); p=d+'/자료'+ex; dump(p,[('기록',rows)],R.choice(['utf-8-sig','cp949']) if ex=='.csv' else None)
    secret={s['name'] for s in st if len(s['name'])>2}|{s['sid'] for s in st}|({s['phone'] for s in st} if 'phone' in cols else set())
    sc,_=call('schema',{'path':p}); v,e=call('view',{'path':p}); C['표']+=1
    if OLD:
        from stg.tables import judge_path
        q=d+'/비교.xlsx'; dump(q,[('기록' if kind!='biff5' else '명렬표',rows)]); s2,_=call('schema',{'path':q}); v2,_=call('view',{'path':q}); C['xlsx와 견줌']+=1
        if kind=='html': [x.update({'시트 이름':''}) for o in (sc,s2) for x in o.get('시트 목록',[])]
        for w,a,b_ in (('schema',strip(sc),strip(s2)),('view',strip(v),strip(v2)),('훅',judge_path(p),judge_path(q))):
            if a!=b_: fail('답이다름_'+w,i,dict(kind=kind,cols=cols,head=head,title=title,키=[k for k in b_ if a.get(k)!=b_[k]] if isinstance(b_,dict) else (a[0],b_[0])))
        C['훅 '+judge_path(p)[0]]+=1
    for w,o in (('schema',sc),('view',v)):
        t=json.dumps({k:x for k,x in o.items() if k!='판본'},ensure_ascii=False); L=[x for x in secret if x in t]   # 판본은 16진수라 다섯 자리 학번과 우연히 겹친다
        if L: fail('누출_'+w,i,dict(cols=cols,head=head,title=title,N=len(L),kind=['학번' if x.isdigit() else '글자' for x in L][:3],판본안=[x in str(o.get('판본')) for x in L][:3]))
    if '자료' not in v: C['멈춤'+('_열이름있음' if head else '_열이름없음')]+=1; 
    else:
        C['보임'+('_열이름있음' if head else '_열이름없음')]+=1
        got={x[0] for x in v['자료']}; nx=v.get('다음'); 
        while nx:
            m=int(re.search(r'start_row=(\d+)',nx)[1]); v2,_=call('view',{'path':p,'start_row':m}); got|={x[0] for x in v2['자료']}; nx=v2.get('다음')
        miss=[r for r in range(first,first+len(body)) if r not in got]
        if miss: fail('조용한누락' if not v.get('알림') else '알린누락',i,dict(cols=cols,head=head,title=title,miss=len(miss),of=len(body)))
        # 쓰기
        if ex=='.xlsx' or head:
            r=R.choice(sorted(got)); w,e=call('write',{'path':p,'version':v['판본'],'items':[{'row':r,'text':'시험글'}],'new_column':'세특 초안'})
            if e: C['쓰기멈춤']+=1
            else:
                o=w['사본']; rr=cells(o) if ex=='.xlsx' else None
                if rr is None:
                    raw=open(o,'rb').read()
                    try:t=raw.decode('utf-8-sig')
                    except UnicodeDecodeError:t=raw.decode('cp949')
                    rr=list(csv.reader(t.splitlines()))
                hit=[k+1 for k,x in enumerate(rr) if '시험글' in x]
                C['쓰기']+=1
                if hit!=[r]: fail('쓰기줄오류',i,(r,hit))
    # 연결
    base=[['학번','성명','비고']]+[[s['sid'],s['name'],''] for s in st]; bp=d+'/명렬.xlsx'; dump(bp,[('명렬',base)])
    if head:
        lk,e=call('view',{'path':p,'link_path':bp})
        if '자료' in lk:
            for x in lk['자료']:
                k=x[0]-first
                if not 0<=k<len(recs): continue
                want=recs[k]['no']+1; C['연결시도']+=1
                if x[1] is None: C['연결안함_동명' if recs[k]['name'] in dup else '연결안함']+=1
                elif x[1]!=want: fail('잘못연결',i,dict(cols=cols,row=x[0],want=want,got=x[1],dup=recs[k]['name'] in dup))
                else: C['연결맞음']+=1
    shutil.rmtree(d)
shutil.rmtree(tmp)
print(json.dumps(C,ensure_ascii=False,indent=0)); 
for b_ in bad: print(b_)
