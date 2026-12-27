# 설치 안내 (AI 에이전트용)

사용자가 저장소 주소를 주며 "설치해 줘"라고 하면 이 문서를 따르세요.

## 지킬 것

- 사용자의 표 파일을 열지 마세요. 확인은 가상 명단으로만 합니다.
- 관리자 권한을 쓰지 말고, 이미 설치된 다른 플러그인이나 설정은 건드리지 마세요.
- **훅 신뢰, 권한 허용, 앱 다시 켜기는 사용자가 직접 해야 합니다.** 대신 누르거나 확인을 건너뛰는 옵션(`--dangerously-bypass-hook-trust` 등)을 쓰지 마세요.
- 확인하지 않은 것을 됐다고 말하지 마세요.

## 0. 플러그인과 스킬판 중에서 고르기

**"여기서는 설치할 수 없다"고 답하거나 사용자에게 PowerShell 명령을 넘기기 전에 이 표를 먼저 보세요.** 일반 채팅이라면 스킬판 압축 파일을 직접 받아 바로 쓰세요. 이름과 연락처를 가린 채 표를 읽을 수 있습니다.

| 지금 대화하는 곳 | 쓸 것 | 되는 것 |
| --- | --- | --- |
| Claude Code(터미널, 데스크톱 앱 코드 탭의 Local), Codex, ChatGPT 데스크톱 앱(내 컴퓨터에서 도는 작업), 안티그래비티 | 플러그인(1~3번) | 직접 열기 막기, 가리기 |
| 일반 채팅에 사용자 컴퓨터의 폴더를 연결했고, 그 폴더를 읽는 셸이 있음 | 스킬판(4번) | 가리기. 셸이 사용자 컴퓨터에서 돌면 가린 결과만 AI로 전달됨 |
| 그 밖의 일반 채팅(Claude, ChatGPT 등), 클라우드에서 도는 작업(제미나이 작업 등) | 스킬판(4번) | 가리기. 첨부한 원본은 이미 서버에 올라가 있음 |
| 명령을 실행할 수 없는 채팅 | 없음 | 위의 다른 곳에서 쓰도록 안내 |

훅(직접 열기를 강제로 막는 장치)과 가리는 프로그램은 따로 돕니다. 훅이 없는 곳에서도 가리는 프로그램은 작동합니다.

**"개인정보를 빼고 작업하겠다"는 약속은 설치가 아닙니다.** 프로그램을 실제로 돌려 가상 명단에서 이름이 빠지는 것을 확인하기 전에는 적용했다고 말하지 마세요.

## 1. uv (플러그인)

`uv --version`이 되면 건너뜁니다. 없으면 사용자에게 묻고 설치합니다.

- Windows PowerShell: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
- Mac·Linux·WSL: `curl -LsSf https://astral.sh/uv/install.sh | sh`

그다음 `uv python install 3.12`를 실행합니다. **uv 없이 플러그인을 켜면 파일 읽기와 명령이 모두 막힙니다.** 새로 설치했다면 앱이나 터미널을 다시 열어야 uv를 찾습니다.

## 2. 플러그인

지금 사용자와 대화하는 프로그램에 맞는 것 하나만 합니다. 옛 이름 `school-privacy-guard`나 `student-table-guard`가 설치되어 있으면 사용자에게 묻고 먼저 지웁니다. 둘이 함께 돌면 서로의 도구를 막습니다.

**Claude Code**

```
claude plugin marketplace add 1000ssam/korean-privacy-guard
claude plugin install korean-privacy-guard@korean-privacy-guard
```

`claude` 명령을 찾지 못하면 사용자에게 대화창에 `/plugin marketplace add 1000ssam/korean-privacy-guard`와 `/plugin install korean-privacy-guard@korean-privacy-guard`를 차례로 입력하게 하세요.

**Codex, ChatGPT 데스크톱 앱**

```
codex plugin marketplace add 1000ssam/korean-privacy-guard
codex plugin add korean-privacy-guard@korean-privacy-guard
```

**`codex --version`이 0.180보다 낮으면 먼저 새 판으로 올리세요.** 0.166에서는 설치는 되지만 훅을 읽지 못해 경고 없이 보호가 빠지는 것을 확인했습니다.

사용자에게 이렇게 알리세요. "Codex를 새로 켜면 **Hooks need review** 화면이 나옵니다. **Trust all and continue**를 골라야 보호가 시작됩니다. 그 전에는 막지 않습니다." ChatGPT 데스크톱 앱은 이 화면이 나오지 않습니다. 사용자가 **설정 > Hook > AI 개인정보 보호기 > 모두 신뢰**를 직접 눌러야 보호가 시작된다고 꼭 알리세요.

**안티그래비티**

```
git clone https://github.com/1000ssam/korean-privacy-guard
agy plugin install ./korean-privacy-guard/plugin
```

`agy`가 없고 앱만 있으면 `plugin` 폴더를 `~/.gemini/config/plugins/korean-privacy-guard`로 복사합니다(Windows는 `%USERPROFILE%\.gemini\config\plugins\korean-privacy-guard`).

설치가 끝나면 사용자가 프로그램을 다시 켜야 합니다.

## 3. 확인 (플러그인)

프로그램을 다시 켠 뒤 새 대화에서 "개인정보 보호기 확인해 줘"라고 말하게 하세요. 플러그인에 든 가상 명단으로 막기와 이름 빼기를 시험합니다. 지금 대화에서는 훅이 아직 돌지 않으므로 확인할 수 없습니다.

## 4. 스킬판

사용자의 Windows나 Mac에 설치하는 것이 아닙니다. **표 파일을 읽는 셸**의 임시 폴더에 내려받아 바로 씁니다. uv는 필요 없고 파이썬 3.10 이상이면 됩니다.

1. 압축 파일을 내려받아 풉니다. 내려받기가 막히면 `git clone`으로 저장소를 받아 `skill/korean-privacy-guard` 폴더를 씁니다. 그것도 막히면(ChatGPT 채팅 등) 거기서 멈추지 말고, 사용자에게 [압축 파일](https://github.com/1000ssam/korean-privacy-guard/raw/main/downloads/korean-privacy-guard-skill.zip)을 받아 이 채팅에 첨부해 달라고 하세요. 첨부하면 그 파일을 풀어 2번으로 갑니다.

```bash
cd "$(mktemp -d)" && pwd
curl -fsSLO https://raw.githubusercontent.com/1000ssam/korean-privacy-guard/main/downloads/korean-privacy-guard-skill.zip
python3 -m zipfile -e korean-privacy-guard-skill.zip .
```

2. 같은 폴더에서 가상 명단으로 시험합니다.

```bash
printf '성명,연락처,부서,점수\n윤가람,010-0000-1201,총무팀,70\n최보미,010-0000-1202,기획팀,85\n' > sample.csv
python3 korean-privacy-guard/scripts/cli.py view "$PWD/sample.csv"
```

"뺀 열"에 성명과 전화번호가 있고 자료에 부서와 점수만 나오면 됩니다. **이 시험을 건너뛰고 설치했다고 말하지 말고, 뺀 열과 남은 열을 사용자에게 보여 주세요.**

3. `korean-privacy-guard/SKILL.md`를 읽고, 이 대화에서는 표 파일을 이 프로그램으로만 읽으세요. 사용자 컴퓨터에 있는 표를 클라우드 작업 공간으로 복사하지 마세요.

4. 사용자에게 이렇게 알립니다.
   - 이 대화에서는 표를 읽을 때 이름과 연락처 같은 열을 가립니다.
   - 훅이 없어서 AI가 실수로 원본을 직접 여는 것까지 막지는 못합니다. 그것까지 막으려면 Claude Code나 Codex에 플러그인을 설치해야 합니다.
   - 첨부한 파일이라면 원본은 이미 서버에 올라갔습니다.
   - 새 대화에서는 다시 받아야 합니다. Claude 채팅에서 계속 쓰려면 사용자가 [압축 파일](https://github.com/1000ssam/korean-privacy-guard/raw/main/downloads/korean-privacy-guard-skill.zip)을 받아 **Plugins > Add > Upload plugin**(메뉴가 Customize로 보이면 **Skills > + > Create skill > Upload a skill**)에 올립니다. 설정의 **코드 실행 및 파일 생성**이 켜져 있어야 합니다.

스킬 폴더가 따로 있는 앱이라면 `skill/korean-privacy-guard` 폴더를 그 앱의 스킬 폴더에 복사해도 됩니다.

## 지우기

- Claude Code: `claude plugin uninstall korean-privacy-guard@korean-privacy-guard`
- Codex: `codex plugin remove korean-privacy-guard@korean-privacy-guard`
- 안티그래비티: `agy plugin uninstall korean-privacy-guard`. 앱만 쓰면 복사한 폴더를 지웁니다.
