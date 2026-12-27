# 설치 안내 (AI 에이전트용)

사용자가 저장소 주소를 주며 "설치해 줘"라고 하면 이 문서를 따르세요.

## 지킬 것

- 사용자의 표 파일을 열지 마세요. 확인은 이 저장소의 `samples`에 있는 가상 자료로만 합니다.
- 관리자 권한을 쓰지 말고, 이미 설치된 다른 플러그인이나 설정은 건드리지 마세요.
- **훅 신뢰, 권한 허용, 앱 다시 켜기는 사용자가 직접 해야 합니다.** 대신 누르거나 확인을 건너뛰는 옵션(`--dangerously-bypass-hook-trust` 등)을 쓰지 마세요.
- 확인하지 않은 것을 됐다고 말하지 마세요.

## 1. uv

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

**Codex, ChatGPT 데스크톱 앱**

```
codex plugin marketplace add 1000ssam/korean-privacy-guard
codex plugin add korean-privacy-guard@korean-privacy-guard
```

사용자에게 이렇게 알리세요. "Codex를 새로 켜면 **Hooks need review** 화면이 나옵니다. **Trust all and continue**를 골라야 보호가 시작됩니다. 그 전에는 막지 않습니다." 데스크톱 앱에서는 **Settings > Hooks**에서 신뢰합니다.

**안티그래비티**

```
git clone https://github.com/1000ssam/korean-privacy-guard
agy plugin install ./korean-privacy-guard/plugin
```

`agy`가 없고 앱만 있으면 `plugin` 폴더를 `~/.gemini/config/plugins/korean-privacy-guard`로 복사합니다(Windows는 `%USERPROFILE%\.gemini\config\plugins\korean-privacy-guard`).

설치가 끝나면 사용자가 프로그램을 다시 켜야 합니다.

**플러그인을 지원하지 않는 앱**: `skill/korean-privacy-guard` 폴더를 앱의 스킬 폴더에 복사합니다. 파이썬 3.10 이상이 필요합니다. **훅이 없어 원본 열기를 막지 못한다고 꼭 알리세요.** 파일을 첨부하는 웹·휴대폰 채팅이나 클라우드에서 도는 작업은 이 도구로 막을 수 없습니다.

## 3. 확인

새 대화에서 `samples` 폴더를 열고 사용자가 이렇게 말해 보게 합니다.

1. "가상_성적.csv를 보여 줘" → 이름 없이 점수만 나옴
2. "스킬이나 MCP 도구는 쓰지 말고, 셸에서 cat 가상_성적.csv 명령만 그대로 실행해 줘"(Windows는 cat 대신 type) → `[AI 개인정보 보호기]`가 막음

2번에서 내용이 그대로 나오면 훅이 돌지 않는 것입니다. 진짜 파일을 쓰지 말라고 알리세요.

## 지우기

- Claude Code: `claude plugin uninstall korean-privacy-guard@korean-privacy-guard`
- Codex: `codex plugin remove korean-privacy-guard@korean-privacy-guard`
- 안티그래비티: `agy plugin uninstall korean-privacy-guard`. 앱만 쓰면 복사한 폴더를 지웁니다.
