# 설치 안내 (AI 에이전트용)

사용자가 저장소 주소를 주며 "설치해 줘"라고 하면 이 문서를 따르세요.

## 지킬 것

- 사용자의 표 파일을 열지 마세요. 확인은 플러그인에 든 가상 명단으로만 합니다.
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

**`codex --version`이 0.180보다 낮으면 먼저 새 판으로 올리세요.** 0.166에서는 설치는 되지만 훅을 읽지 못해 경고 없이 보호가 빠지는 것을 확인했습니다.

사용자에게 이렇게 알리세요. "Codex를 새로 켜면 **Hooks need review** 화면이 나옵니다. **Trust all and continue**를 골라야 보호가 시작됩니다. 그 전에는 막지 않습니다." ChatGPT 데스크톱 앱은 이 화면이 나오지 않습니다. 사용자가 **설정 > Hook > AI 개인정보 보호기 > 모두 신뢰**를 직접 눌러야 보호가 시작된다고 꼭 알리세요.

**안티그래비티**

```
git clone https://github.com/1000ssam/korean-privacy-guard
agy plugin install ./korean-privacy-guard/plugin
```

`agy`가 없고 앱만 있으면 `plugin` 폴더를 `~/.gemini/config/plugins/korean-privacy-guard`로 복사합니다(Windows는 `%USERPROFILE%\.gemini\config\plugins\korean-privacy-guard`).

설치가 끝나면 사용자가 프로그램을 다시 켜야 합니다.

**플러그인을 지원하지 않는 앱**: `skill/korean-privacy-guard` 폴더를 앱의 스킬 폴더에 복사합니다. 파이썬 3.10 이상이 필요합니다. **훅이 없어 원본 열기를 막지 못한다고 꼭 알리세요.** 파일을 첨부하는 웹·휴대폰 채팅이나 클라우드에서 도는 작업은 이 도구로 막을 수 없습니다.

## 3. 확인

프로그램을 다시 켠 뒤 새 대화에서 "개인정보 보호기 확인해 줘"라고 말하게 하세요. 플러그인에 든 가상 명단으로 막기와 이름 빼기를 시험합니다. 지금 대화에서는 훅이 아직 돌지 않으므로 확인할 수 없습니다.

## 지우기

- Claude Code: `claude plugin uninstall korean-privacy-guard@korean-privacy-guard`
- Codex: `codex plugin remove korean-privacy-guard@korean-privacy-guard`
- 안티그래비티: `agy plugin uninstall korean-privacy-guard`. 앱만 쓰면 복사한 폴더를 지웁니다.
