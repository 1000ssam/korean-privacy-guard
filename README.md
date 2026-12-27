# AI 개인정보 보호기

`korean-privacy-guard`

![라이선스](https://img.shields.io/badge/라이선스-MIT-blue) ![버전](https://img.shields.io/badge/버전-0.2%20시험판-orange)

코딩 에이전트(Claude Code, Codex, 안티그래비티)가 표를 열 때 이름과 연락처 같은 개인정보가 AI에 넘어가는 것을 막는 플러그인입니다. AI는 개인정보를 뺀 내용으로 작업합니다. 결과는 내 컴퓨터에서 원래 줄에 넣습니다.

| 구분 | 대상 |
| --- | --- |
| 표 파일 | xlsx, xls, cell(한셀), csv, tsv |
| 온라인 표 | 구글 시트, 노션 데이터베이스 |
| 준비 중 | 한글문서(hwpx) |

## 설치

쓰는 에이전트에 이렇게 말합니다.

```text
https://github.com/1000ssam/korean-privacy-guard 이거 설치해 줘
```

에이전트가 `INSTALL.md`를 읽고 설치합니다. 파이썬 실행 도구 [`uv`](https://docs.astral.sh/uv/)가 필요합니다. 없으면 함께 설치합니다. 설치한 뒤 에이전트를 다시 켭니다.

> [!IMPORTANT]
> Codex는 다시 켠 뒤 `Hooks need review` 화면에서 `Trust all and continue`를 골라야 합니다. ChatGPT 데스크톱 앱에서는 **설정 > Hook > AI 개인정보 보호기 > 모두 신뢰**를 누릅니다. 고르기 전에는 막지 않습니다. Codex 0.180 이상이 필요합니다.

<details>
<summary>명령어로 직접 설치</summary>

먼저 `uv`를 설치합니다. `uv` 없이 플러그인을 켜면 파일 읽기와 명령이 모두 막힙니다.

```bash
# Windows PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# Mac·Linux·WSL
curl -LsSf https://astral.sh/uv/install.sh | sh
# 공통
uv python install 3.12
```

Claude Code(대화창):

```text
/plugin marketplace add 1000ssam/korean-privacy-guard
/plugin install korean-privacy-guard@korean-privacy-guard
```

Codex(터미널):

```bash
codex plugin marketplace add 1000ssam/korean-privacy-guard
codex plugin add korean-privacy-guard@korean-privacy-guard
```

안티그래비티(터미널):

```bash
git clone https://github.com/1000ssam/korean-privacy-guard
agy plugin install ./korean-privacy-guard/plugin
```

</details>

**확인**: 에이전트를 다시 켠 뒤 "개인정보 보호기 확인해 줘"라고 말합니다. 에이전트가 플러그인에 든 가상 명단으로 시험합니다. 결과로 **막힘**과 **이름 빠짐** 두 가지를 알려 줍니다. Codex에서 반응이 없으면 `$check-privacy-guard`를 입력합니다.

## 동작 방식

![전체 흐름](assets/workflow.png)

훅은 AI가 도구를 쓸 때마다 자동으로 돕니다. 판정과 가리기는 AI가 아니라 내 컴퓨터의 규칙이 맡습니다. 구글 시트와 노션 표에 개인정보가 있으면 홈 폴더의 `AI 개인정보 보호기/가져온 표`에 원본 그대로 저장하고 이어서 작업합니다. 작업이 끝나면 이 파일은 직접 지워야 합니다.

## 가리는 것과 못 가리는 것

![가리는 순서](assets/masking.png)

### 가리는 것

| 대상 | 예 | AI가 보는 내용 |
| --- | --- | --- |
| 개인정보 열 | 성명, 연락처, 주민등록번호, 계좌, 주소, 사번 | 열 전체 제외 |
| 글 속의 전화번호·이메일, 주민등록번호·여권·운전면허·계좌번호 | 010-1234-5678 | [전화번호] |
| 이름 열에 있는 사람 | 김덕수, 덕수 씨 | [본인] 또는 [타인] |
| 이름 열에 없는 사람 + 호칭·직함·에게 | 오현정 팀장, 오현정에게 | [본인] 또는 [타인] |

### 못 가리는 것

| 대상 | 예 |
| --- | --- |
| 이름 열에 없는 사람(호칭 없음) | 오현정이 방문 |
| 일반 낱말과 구분하기 어려운 이름(성·호칭 없음) | 지원이 결석함 |
| 글 속의 주소, 생년월일, 별명 | 세종대로 1 |
| 민감한 내용 자체 | 우울증 진단 |
| 파일 이름과 폴더 이름 | 김덕수_신청서.xlsx |

## 한계

- **표만 지원**: PDF, 한글문서, 워드 파일은 막지 못합니다. 메일, 대화창에 붙여 넣은 글, 화면 캡처도 막지 못합니다.
- **! 명령**: 대화창에 `! cat 명단.csv`처럼 직접 입력하면 훅이 돌지 않습니다. 파일이 그대로 넘어가므로 말로 요청합니다.
- **로컬 전용**: 웹·휴대폰 채팅에는 적용되지 않습니다. 클라우드에서 도는 작업에도 적용되지 않습니다.
- **규칙 기반**: 코드 레벨에서 필터링하므로 추론이나 판단이 필요한 데이터는 거르지 못합니다. 예를 들어 "지원이 필요함"의 "지원"이 사람인지 낱말인지 구분하지 못합니다.
- **우회**: 실수를 막는 장치입니다. 일부러 돌아가는 것을 막는 잠금장치는 아닙니다.
- **개인정보 없이 쓰는 것이 최선**: 필요 없는 개인정보는 파일에서 미리 지우고 씁니다.
- **가명정보**: 원본을 가진 기관에서는 이름을 뺀 표도 개인정보로 관리해야 합니다. 원본을 구하기 어려운 AI 서비스 쪽에서도 개인정보인지는 판결이 갈립니다. 받는 쪽 사정을 함께 봐 개인정보가 아니라고 한 판결([수원지법 2017노7275](https://www.legaltimes.co.kr/news/articleView.html?idxno=52200))이 있습니다. 암호화해도 개인정보라고 한 판결([서울고법 2017나2074963](https://www.doctorsnews.co.kr/news/articleView.html?idxno=129093))도 있습니다. 조문([제2조](https://www.law.go.kr/법령/개인정보보호법/제2조))과 판례 정리는 [법적 한계](docs/legal.md)에 있습니다. 이 도구는 소속 기관의 지침과 필요한 동의를 대신하지 않습니다.

## 사용법

평소처럼 말합니다.

- "직원_명단.xlsx로 부서별 인원을 정리해 줘"
- "상담_기록.xlsx를 사람별로 요약해서 새 열에 넣어 줘"

**저장**: 원본의 사본을 만들어 작업합니다. "원본에 저장해"라고 하면 백업을 남기고 원본을 바꿉니다.

**열 허용**: 규칙이 '섬이름'처럼 사람과 관계없는 열을 이름 열로 잘못 보고 가릴 수 있습니다. 그 열이 작업에 필요하면 AI가 요청하고, 사용자에게 열을 고르는 창이 뜹니다. 창 문구와 응답은 AI를 거치지 않고 플러그인이 처리합니다. 안티그래비티처럼 창이 뜨지 않는 곳에서는 대화창에 `섬이름 허용`이라고 입력합니다. 고른 열은 내용 전체가 AI 서비스로 전송되고 그 대화에서만 적용됩니다. 고르지 않은 열과 다른 개인정보 열은 계속 가려지며, 파일 직접 열기는 계속 막고 주민등록번호·여권번호·운전면허번호 열은 고를 수 없습니다.

**원본 허용**: 이름이 꼭 필요하면 대화창 첫 줄에 `원본 허용 명단.xlsx`라고 입력합니다. 구글 시트와 노션은 `원본 허용 클라우드`라고 입력합니다. 그 대화에서만 적용됩니다. 주민등록번호·여권번호·운전면허번호가 든 파일은 허용해도 열지 않습니다.

## 정확도

규칙을 모르는 AI 두 종이 만든 가상 표 160개로 채점했습니다. 규칙을 고칠 때 보지 않은 표입니다.

| 항목 | 결과 |
| --- | --- |
| 개인정보가 든 표 막기 | 100/100 |
| 개인정보 열 가리기 | 229/231 |
| 글 속 전화번호·이메일 | 70/70 |
| 이름 열에 있는 사람(성 포함) | 135/136 |
| 이름 열에 있는 사람(성 제외) | 69/73 |
| 이름 열에 없는 사람(호칭 없는 경우 포함) | 55/70 |
| 개인정보가 없는 표 그대로 두기 | 55/60 |

AI가 만든 작은 가상 표라 실제 파일에서는 더 놓칠 수 있습니다. 자세한 결과와 확인한 환경은 [정확도 문서](docs/accuracy.md)에 있습니다.

## 지원 형식

| 형식 | 처리 |
| --- | --- |
| xlsx, xlsm, csv, tsv, 한셀 cell(2014 이후) | 같은 형식으로 저장 |
| 옛 xls, 옛 한셀 cell | 새 xlsx로 저장 |
| xlsb, ods, numbers | 막고 xlsx로 다시 저장 안내 |
| 암호 걸린 표 파일 | 막고 xlsx로 다시 저장 안내 |

## 스킬판

플러그인을 지원하지 않는 앱에서는 `skill/korean-privacy-guard` 폴더를 스킬 폴더에 복사합니다. 훅이 없어서 AI가 원본을 직접 여는 것을 막지 못합니다.

## 문서

- [자세한 사용법](docs/guide.md)
- [에이전트별 차이](docs/agents.md)
- [정확도와 확인한 환경](docs/accuracy.md)
- [법적 한계](docs/legal.md)
- [다른 도구와 비교](docs/comparison.md)

## 라이선스

[MIT](LICENSE) 라이선스를 따릅니다. 낱말 목록의 출처는 행정안전부 [공공데이터 공통표준용어](https://www.data.go.kr/data/15156379/fileData.do)와 [공통표준단어](https://www.data.go.kr/data/15156439/fileData.do), 국립국어원 [한국어 학습용 어휘 목록](https://www.korean.go.kr/front_eng/down/down_02V.do?etc_seq=70)(공공누리 제1유형)입니다. 한셀 견본 일부는 [Untack](https://github.com/LimePencil/untack)의 MIT 자료입니다. 직함 목록은 [ko-pii](https://github.com/Marker-Inc-Korea/ko-pii)의 MIT 자료를 참고했습니다.
