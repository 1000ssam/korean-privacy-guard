import sys,os,random,csv,tempfile,collections,json
plug,n,seed=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); sys.path.insert(0,plug); sys.dont_write_bytecode=True
from stg.tables import judge_path
src=open(os.path.dirname(os.path.abspath(__file__))+'/fuzz.py').read()
R=random.Random(seed); ns={'R':R}
exec(src[src.index("SUR='"):src.index('TXT=')],ns); name=ns['name']; FOR=ns['FOR']
T=tempfile.mkdtemp(); C=collections.Counter(); ex=collections.defaultdict(list)
def put(rows):
    p=T+'/t.csv'; 
    with open(p,'w',encoding='utf-8-sig',newline='') as f: csv.writer(f).writerows(rows)
    v=judge_path(p); os.unlink(p); return v
for i in range(n):
    N=R.randint(3,32); h=R.choice(['성명','이름','학생명','학생 이름','학생']); mode=R.choice(['보통','외국이름만','소수'])
    if mode=='소수': N=R.randint(1,3)
    ppl=[R.choice(FOR) if mode=='외국이름만' else name() for _ in range(N)]
    extra=R.choice([['점수'],['번호'],['학번'],['기록'],['1차','2차'],['희망 과목'],['반','번호'],['출결']])
    def cell(k,j): return {'점수':R.randint(30,100),'번호':j+1,'학번':f'203{j+1:02d}','기록':'토론에서 근거를 들어 말했다.','1차':R.randint(1,20),'2차':R.randint(1,20),'희망 과목':R.choice(['물리','미술']),'반':R.randint(1,9),'출결':R.choice(['출석','결석'])}[k]
    rows=[[h]+extra]+[[p]+[cell(k,j) for k in extra] for j,p in enumerate(ppl)]
    v=put(rows)[0]; key=f'학생표/{mode}/{v}'; C[key]+=1
    if v=='통과' and len(ex[key])<8: ex[key].append(rows[0]+[N])
SAFE=[lambda:[['품목','수량','단가']]+[[R.choice(['복사 용지','토너','마우스','키보드','칠판']),R.randint(1,50),R.randint(1,90)*1000] for _ in range(12)],
 lambda:[['날짜','행사','장소']]+[[f'2026-0{R.randint(3,9)}-{R.randint(10,28)}',R.choice(['체육대회','현장 학습','학부모 상담 주간']),R.choice(['운동장','강당'])] for _ in range(9)],
 lambda:[['단원','성취기준','차시']]+[[R.choice(['조선의 성립','고려의 정치','일제 강점기']),f'[10한사{R.randint(1,3):02d}-0{R.randint(1,6)}]',k] for k in range(1,10)],
 lambda:[['id','name','price']]+[[k,R.choice(['apple','desk','lamp']),R.randint(1,99)] for k in range(1,20)],
 lambda:[['반','평균','응시 인원']]+[[k,round(R.uniform(50,90),1),R.randint(20,32)] for k in range(1,11)],
 lambda:[['이름','종류','크기']]+[[R.choice(['main.py','index.html','logo.png'])+str(k),'파일',R.randint(1,900)] for k in range(8)],
 lambda:[['인물','시대','업적']]+[[x,'조선','제도를 정비했다'] for x in ['세종','정약용','이순신','신사임당','김정호']],
 lambda:[['date','visits','signup']]+[[f'2026-11-{k:02d}',R.randint(10,900),R.randint(0,30)] for k in range(1,29)]]
for i in range(n//2):
    k=R.randrange(len(SAFE)); rows=SAFE[k](); v=put(rows)[0]; C[f'무관한표/{v}']+=1
    if v!='통과' and len(ex['무관한표'])<8: ex['무관한표'].append((v,rows[0]))
print(json.dumps(C,ensure_ascii=False,indent=0)); print(json.dumps(ex,ensure_ascii=False))
