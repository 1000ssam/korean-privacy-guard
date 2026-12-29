# 에이전트별 차이

Claude Code, Codex, 안티그래비티가 `plugin` 폴더 하나를 함께 씁니다. 2026-12-27에 합친 플러그인을 Claude Code 2.1.358, Codex CLI 0.180.0, 안티그래비티 CLI 1.6.4(모두 WSL)에서 가상 자료로 실제 대화해 막기와 읽기를 확인했습니다. `원본 허용`과 `섬이름 허용` 입력도 세 곳에서 확인했습니다. 열을 고르는 창(MCP elicitation)은 Claude Code, Claude 데스크톱 앱, Codex, ChatGPT 데스크톱 앱의 실제 화면에서 확인했습니다. 안티그래비티(CLI 1.6.4, 앱 2.41.1)는 지원한다고 알리지만 창 없이 바로 취소로 답하므로 `섬이름 허용`을 입력하게 합니다.

## 비교

| 항목 | Claude Code | Codex | 안티그래비티 |
|---|---|---|---|
| 훅이 실패했을 때 | 막음 | 훅 오류·`uv` 미설치 시 자체 막음, 미호출·60초 초과 시 통과 가능 | 통과 구조(45초 초과·오류·`uv` 미설치 시 자체 막음, 미호출 시 통과 가능) |
| 따로 할 일 | 없음 | 설치·판 올림마다 훅 신뢰(`/hooks`), 도구 못 찾을 때 `$read-excel-csv-safely` | 쓰기·계산 시 도구 허용, Windows 앱은 수동 복사 |
| 확인한 환경 | CLI 2.1.358(WSL·Windows) 막기·읽기·원본 허용(원본 허용은 WSL), Win 데스크톱 앱(19.56994) 막기·읽기·쓰기·열 고르는 창 | CLI 0.180.0(WSL) 막기·읽기·쓰기·통계·원본 허용, Win 앱(26.1218) 앱 화면 읽기·열 고르는 창, 엔진 명령 막기·쓰기·원본 허용(편집기 확장 미확인) | CLI 1.6.4(WSL) 막기·읽기·쓰기·통계·원본 허용, Win 앱(2.41.1) 막기·읽기·쓰기·열 허용(앱 계산·원본 허용·IDE 미확인) |

## 새 판 알림

연결 프로그램(MCP 서버)이 뜰 때 하루에 한 번 새 판을 확인합니다. 2026-12-29에 가짜 새 판 번호로 세 곳에서 확인했습니다.

| 프로그램 | 알리는 방법 | 확인 |
|---|---|---|
| Claude Code | 말을 보낼 때 화면에 한 줄(AI에게는 넘기지 않음) | CLI(WSL) 출력에서 확인, 데스크톱 앱 미확인 |
| Codex | 말을 보낼 때 화면에 한 줄(AI에게는 넘기지 않음) | CLI 0.180.0(WSL) 대화 화면에서 확인. `codex exec`에는 나오지 않음. ChatGPT 데스크톱 앱 미확인 |
| 안티그래비티 | 표 도구를 쓸 때 결과에 붙여 AI가 전함 | CLI 1.6.4(WSL)에서 확인, 앱 미확인 |

업데이트 명령은 Claude Code와 Codex에서 0.2.0 → 0.3.0으로, 안티그래비티에서 0.3.0 위에 덮어 설치하는 것으로 확인했습니다.

## Codex

Codex는 `plugin/plugin.json`, `plugin/mcp.json`, `plugin/hooks/codex.json`을 읽습니다. 새로 설치하거나 새 판으로 바꾼 뒤 사용자가 훅을 신뢰해야 막기가 작동합니다. 실행 시 **Hooks need review** 화면에서 내용을 살펴본 뒤 **Trust all and continue**를 골라 신뢰합니다. 건너뛰면 보호가 작동하지 않습니다. 지나쳤으면 `/hooks`에서 신뢰합니다. ChatGPT 데스크톱 앱에는 이 화면이 나오지 않으므로 **설정 > Hook > AI 개인정보 보호기 > 모두 신뢰**를 직접 누릅니다. Codex 0.166은 `plugin.json`에 적은 훅을 읽지 못해 보호가 빠집니다. 0.180에서 확인했습니다. 도구를 스스로 찾지 못하면 `$read-excel-csv-safely`를 앞에 붙입니다.

### 약한 점

- 훅 미신뢰 상태(설치 직후·새 판 교체 직후)에서 전혀 막지 않음
- 실패 시 막기 설정 없음(훅 오류·`uv` 미설치 시 자체 막음, 미호출·60초 초과 시 통과 가능)
- 클라우드 작업(Codex Cloud, ChatGPT 웹, 앱의 클라우드 대화) 미적용
- 이미 켜 둔 대화형 프로그램(대화형 파이썬 등)의 후속 입력 미검사
- 편집기(VS Code 등)에 열어 둔 파일 자동 전달 및 `/mention` 첨부 미검사(`@` 파일은 경로만 전달되어 무방)
- 대화창의 `!` 직접 명령 미검사
- 다른 폴더에서 파일 이름만 적어 실행한 명령 미탐지 가능
- 줄글 속 이름·파일 이름·화면 캡처 등 Claude Code와 동일한 한계
- 편집기 확장 미확인

### 문제 해결

| 증상 | 원인과 조치 |
|---|---|
| "검사 프로그램을 실행하지 못해" 막힘 | `uv` 미설치 — `uv` 설치 후 Codex 재실행 |
| 개인정보가 든 표가 그대로 읽힘 | 훅 미신뢰 또는 새 판 교체 — `/hooks`에서 다시 신뢰 |
| `privacy_table` 도구 미표시 | 첫 실행 준비 지연 — `uv python install 3.12` 후 Codex 재실행 |
| 계산(`run`) 중간 끊김 | 도구 기본 제한 시간(60초) 초과 — 재시도 |

## 안티그래비티

### 약한 점

- 훅 오류·60초 초과 시 통과하는 구조(45초 초과·오류·`uv` 미설치 시 자체 막음 응답, 미호출 시 통과 가능)
- 클라우드 작업(Remote Agents) 미적용으로 간주

### 앱에 넣는 법

앱을 끈 상태에서 `plugin` 폴더를 `C:\Users\내이름\.gemini\config\plugins\` 안에 복사하고 폴더 이름을 `korean-privacy-guard`로 바꾼 뒤 앱을 켭니다.

### 확인한 것과 못 한 것

- 확인: CLI 1.6.4(WSL) 직접 읽기 막기·읽기·엑셀/한셀 글 넣기·성적 통계·`원본 허용`(2026-12-26·27, `@` 첨부는 경로만 전달), Windows 앱(2.41.1) 이름 없이 읽기·셸 직접 읽기 막기(2026-12-26), 글 넣기·`섬이름 허용`(2026-12-27)
- 미확인: Windows 앱의 계산, 앱의 `원본 허용`, 안티그래비티 IDE
- IDE 사용 전 점검: "개인정보 보호기 확인해 줘"라고 요청해 "막힘"이 나오지 않으면 사용 중단

## 개발 기록

2026-12-26에 `CODEX_HOME`을 분리해 Codex 0.180.0에서 설치·대화를 확인했고, 2026-12-27에 합친 `plugin` 폴더로 다시 확인했습니다.

| 정한 것 | 근거 |
|---|---|
| 막을 때 `hookSpecificOutput.permissionDecision: "deny"`만 반환(`continue`, `stopReason` 제외) | 포함 시 훅 실패로 간주해 도구 실행 — [Hooks](https://learn.chatgpt.com/docs/hooks) PreToolUse |
| 명령 끝 `\|\| { …; exit 2; }`, Windows는 `commandWindows`에 PowerShell 문법 사용 | 종료 코드 2와 표준 오류 사유는 막음 처리(같은 문서). 앱 내장 엔진이 PowerShell 실행 및 `${PLUGIN_ROOT}` 치환 확인(cmd 문법은 미실행 통과) |
| 검사 대상: `Bash`, `apply_patch`, `mcp__…` | 셸과 `exec_command` 모두 `Bash`로 전달 — 같은 문서 Tool coverage |
| `apply_patch`는 `*** Update File:` 경로만 검사 | 입력은 `tool_input.command`(Hooks), 형식은 [GPT-4.1 prompting guide](https://developers.openai.com/cookbook/examples/gpt4-1_prompting_guide) |
| 편집기 열린 파일 자동 전달 주의 명시 | [Prompting](https://learn.chatgpt.com/docs/prompting) IDE 안내 |
| `@파일` 검사 제외 | Codex CLI의 `@`는 경로만 전달 — [CLI](https://learn.chatgpt.com/docs/developer-commands?surface=cli) |
| 스킬 이름 `read-excel-csv-safely` | Codex CLI 0.176.0부터 첫 목록에 설명 없이 이름만 표시 — [Build skills](https://learn.chatgpt.com/docs/build-skills) |
| 폴더 구성(`plugin/plugin.json`, `plugin/mcp.json`, `plugin/hooks/codex.json`, `skills/`) | [Package your plugin](https://developers.openai.com/plugins/build/plugins), [Agent Plugins 규격](https://agent-plugins.org/specification) |

### 문서에서 확인하지 못해 만들지 않은 것

- 명령 실행 폴더(`workdir`) 반영: 훅 입력 포함 여부 미기재
- 편집기 열린 파일·`/mention` 첨부 차단: 훅 입력 형식 미기재
- `tool_target_is_remote` 등: 개발판 규격에만 존재, 출시판 포함 불확실
- 플러그인 MCP 도구 접두사: `mcp__privacy_table__view` 앞부분 미기재로 접두사 무관하게 인식

훅이 든 플러그인은 OpenAI 공개 디렉터리에 올릴 수 없어([Package your plugin](https://developers.openai.com/plugins/build/plugins)) 폴더나 저장소로 배포합니다.
