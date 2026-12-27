# 설치 안내 (AI 에이전트용)

사용자가 이 저장소 주소를 주며 "설치해 줘"라고 하면 이 문서를 따르세요. 사람이 직접 설치하는 방법은 [README](README.md#설치)에 있습니다.

## 지킬 것

- 사용자의 표 파일(엑셀·한셀·CSV)을 열지 마세요. 확인은 이 저장소의 `samples`에 있는 가상 자료로만 합니다.
- 관리자 권한을 쓰지 말고, 이미 설치된 다른 플러그인이나 설정은 건드리지 마세요.
- **훅 신뢰, 권한 허용, 앱 다시 켜기는 사용자가 직접 해야 합니다.** 대신 누르거나 확인을 건너뛰는 옵션(`--dangerously-bypass-hook-trust` 등)을 쓰지 말고 방법을 알려 주세요.
- 확인하지 않은 것을 됐다고 말하지 마세요. 스킬판은 원본을 여는 것을 강제로 막지 못한다고 꼭 알리세요.

## 1. 어느 판인지 정하기

지금 사용자와 대화하는 프로그램을 기준으로 정합니다. 확실하지 않으면 한 번만 물어보세요.

| 쓰는 곳 | 고를 판 | 강제로 막기 |
|---|---|---|
| Claude Code | 플러그인 | 됨 |
| Codex CLI, ChatGPT 데스크톱 앱(내 컴퓨터에서 도는 대화) | Codex용 플러그인 | 됨. 사용자가 훅을 신뢰한 뒤부터 |
| 안티그래비티 CLI·앱 | 플러그인 | 됨 |
| 내 컴퓨터의 파일을 읽고 명령을 돌릴 수 있지만 훅이 없는 앱 | 스킬 | 안 됨 |
| 파일을 첨부하는 웹·휴대폰 채팅, 회사 서버에서 도는 작업 | 없음. 이 도구로 막을 수 없다고 알리기 | 안 됨 |

## 2. uv 준비 (플러그인)

`uv --version`이 되면 건너뜁니다. 없으면 사용자에게 설치해도 되는지 묻고 설치합니다.

- Windows PowerShell: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`
- Mac·Linux·WSL: `curl -LsSf https://astral.sh/uv/install.sh | sh`

그다음 `uv python install 3.12`를 실행합니다. **uv 없이 플러그인부터 켜면 파일 읽기와 명령이 모두 막힙니다.** 새로 설치했다면 앱이나 터미널을 다시 열어야 uv를 찾습니다.

## 3. 설치

### Claude Code

```
claude plugin marketplace add 1000ssam/school-privacy-guard
claude plugin install school-privacy-guard@school-privacy-guard-dev
```

설치한 뒤 사용자가 Claude Code를 새로 시작해야 켜집니다.

### Codex, ChatGPT 데스크톱 앱

```
codex plugin marketplace add 1000ssam/school-privacy-guard
codex plugin add school-privacy-guard@school-privacy-guard-codex
```

사용자에게 이렇게 알리세요. "Codex를 새로 켜면 **Hooks need review** 화면이 나옵니다. 내용을 보고 **Trust all and continue**를 골라야 보호가 시작됩니다. 그 전에는 아무것도 막지 않습니다." 데스크톱 앱에서는 **Settings > Hooks**에서 신뢰합니다. `codex` 명령이 없으면 사용자가 앱의 플러그인 화면에서 저장소를 추가해야 할 수 있습니다.

### 안티그래비티

```
git clone https://github.com/1000ssam/school-privacy-guard
agy plugin install ./school-privacy-guard/plugin
```

`agy`가 없고 앱만 있으면 `plugin` 폴더를 `~/.gemini/config/plugins/school-privacy-guard`로 복사합니다(Windows는 `%USERPROFILE%\.gemini\config\plugins\school-privacy-guard`). 같은 이름의 폴더가 이미 있으면 사용자에게 묻고 바꿉니다. 앱을 다시 켜야 합니다.

### 스킬

`skill/school-privacy-guard` 폴더를 그 앱의 스킬 폴더에 통째로 복사합니다. 폴더 이름을 바꾸지 마세요. 앱이 zip을 받으면 `downloads/school-privacy-guard-skill.zip`을 넣게 합니다. 파이썬 3.10 이상이 있어야 합니다.

## 4. 확인

새 대화에서 `samples` 폴더를 열고 사용자가 이렇게 말해 보게 합니다.

1. "가상_성적.csv를 보여 줘" → 이름 없이 점수만 나와야 합니다.
2. 플러그인이라면 "스킬이나 MCP 도구는 쓰지 말고, 셸에서 cat 가상_성적.csv 명령만 그대로 실행해 줘"(Windows는 cat 대신 type) → `[학교 개인정보 보호기]`가 막아야 합니다.

2번에서 내용이 그대로 나오면 검사가 돌지 않는 것입니다. 진짜 파일을 쓰지 말라고 알리세요.

## 지우기

- Claude Code: `claude plugin uninstall school-privacy-guard@school-privacy-guard-dev`
- Codex: `codex plugin remove school-privacy-guard@school-privacy-guard-codex`
- 안티그래비티: `agy plugin uninstall school-privacy-guard`, 앱만 쓰면 복사한 폴더를 지웁니다.
- 스킬: 복사한 폴더를 지웁니다.
