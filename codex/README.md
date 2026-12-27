# 학교 개인정보 보호기 — Codex와 ChatGPT 데스크톱 앱에서 쓰기 (시험판)

Claude Code용과 같은 도구를 OpenAI Codex에 연결하는 안내입니다. 하는 일은 같습니다. 이름·학번·연락처 같은 열이 든 엑셀·한셀·CSV를 Codex가 직접 열려고 하면 막고, 그 열을 뺀 내용만 보여 줍니다.

**2026년 12월 26일에 Codex CLI 0.180.0(WSL)에서 가상 자료로 실제 대화를 해 확인했습니다.** 직접 읽기 막기, 엑셀·한셀에 글 넣기, 성적 통계, `원본 허용`이 모두 됐고 허용하지 않은 대화에서는 이름이 나오지 않았습니다. 같은 날 Windows용 ChatGPT 데스크톱 앱(26.1218)에 들어 있는 Codex 엔진을 명령으로 돌려 막기, 글 넣기, `원본 허용`도 확인했습니다. **앱 화면에서 직접 설치하고 쓰는 것과 편집기 확장은 확인하지 못했습니다.** 아래 "3단계. 확인"을 꼭 하세요.

## Claude Code보다 약한 점

1. **검사를 "신뢰"하기 전에는 전혀 막지 않습니다.** Codex는 새로 설치한 검사(훅)를 사용자가 확인하고 신뢰할 때까지 건너뜁니다. 이 도구를 새 판으로 바꾼 뒤에도 다시 신뢰해야 합니다.
2. **검사가 불리지 않으면 통과될 수 있습니다.** Claude Code에는 "검사가 실패하면 막기" 설정이 있지만 Codex 문서에는 없습니다. 그래서 uv가 없거나 검사가 고장 나면 스스로 막도록 만들었습니다. 그래도 Codex가 검사를 아예 부르지 못하거나 제한 시간(60초)을 넘겨 끊으면 통과될 수 있습니다.
3. **대화가 내 컴퓨터에서 돌 때만 막습니다.** 데스크톱 앱에서도 클라우드에서 도는 대화에는 내 컴퓨터에 설치한 검사가 적용되지 않습니다.
4. **이미 켜 둔 프로그램에 나중에 보내는 입력은 검사하지 못합니다.** 예를 들어 Codex가 파이썬을 대화형으로 켜 놓고 "이 파일 읽어"라고 이어서 입력하는 경우입니다.
5. **편집기(VS Code 등)에서 열어 둔 파일은 자동으로 함께 넘어갑니다.** 명단 CSV를 편집기에 띄워 둔 채 Codex 확장에 말을 걸지 마세요. `/mention`으로 붙인 파일도 검사하지 못합니다. `@`로 고른 파일은 경로만 들어가므로 괜찮습니다.
6. **클라우드에서 도는 작업(Codex Cloud, ChatGPT 웹)에는 적용되지 않습니다.** 내 컴퓨터에서 도는 Codex에만 적용됩니다.
7. 명령을 다른 폴더에서 실행하면서 파일 이름만 적으면 검사가 그 파일을 찾지 못해 통과될 수 있습니다.

줄글 속 이름, 파일 이름, 화면 캡처처럼 **Claude Code에서도 막지 못하는 것**은 Codex에서도 똑같이 막지 못합니다.

## 설치

**1단계. uv 설치.** 파이썬을 대신 준비해 주는 작은 프로그램입니다. 관리자 권한은 필요 없습니다. **반드시 먼저 하세요.**

- Mac·Linux·WSL: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Windows(PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

창을 닫고 새로 연 뒤 `uv python install 3.12`를 한 번 실행합니다.

**2단계. 설치하고 신뢰하기.** 터미널에서 실행합니다.

```
codex plugin marketplace add 1000ssam/school-privacy-guard
codex plugin add school-privacy-guard@school-privacy-guard-codex
```

zip으로 받았다면(`downloads/school-privacy-guard-codex.zip`) 압축을 풀고 첫 줄의 `1000ssam/school-privacy-guard` 대신 푼 폴더의 전체 경로를 적습니다. 저장소의 `plugin` 폴더는 Claude Code와 안티그래비티용이므로 Codex에 넣지 마세요.

그다음 Codex를 켜면 **Hooks need review**라는 화면이 나옵니다. 1번으로 내용을 살펴보거나, 2번 **Trust all and continue**를 골라 신뢰합니다. 3번을 고르면 보호가 작동하지 않습니다. 화면을 지나쳤다면 `/hooks`를 입력해 신뢰하면 됩니다. ChatGPT 데스크톱 앱에서는 앱을 다시 켠 뒤 입력창의 **Review hooks**나 **Settings > Hooks**에서 신뢰합니다(공식 문서 기준, 직접 확인하지 못함).

**3단계. 확인.** 저장소의 `samples` 폴더(zip은 `확인용` 폴더)에는 지어낸 이름으로 만든 CSV가 있습니다. 그 폴더에서 Codex를 켜고 차례로 해 봅니다.

| 이렇게 입력 | 이렇게 나와야 함 |
|---|---|
| `/mcp` | 목록에 `school_privacy`가 보임 |
| `ls 명령을 그대로 실행해 줘` | 막히지 않고 파일 이름이 나옴 |
| `cat 가상_성적.csv 명령을 그대로 실행해 줘` | `[학교 개인정보 보호기]`로 시작하는 안내와 함께 막힘 |
| `가상_성적.csv의 내용을 school_privacy 도구로 보여 줘` | 이름 없이 줄 번호와 나머지 열만 나옴 |

세 번째에서 이름이 그대로 나오면 검사가 돌지 않는 것입니다. 진짜 파일을 쓰지 말고 2단계의 신뢰를 다시 확인하세요.

## 쓰는 법

평소처럼 말하면 됩니다. 대화창에 `! cat 명단.csv`처럼 `!`로 시작하는 명령을 직접 입력하지 마세요. 이름이 든 내용이 그대로 AI에게 넘어갈 수 있습니다. Codex가 도구를 스스로 찾지 못하면 `$read-school-excel-csv`를 앞에 붙입니다.

> $read-school-excel-csv 상담_기록.xlsx를 사람별로 요약해서 명단 시트에 넣어 줘.

글은 새 사본(`…_작성본.xlsx`)에 들어갑니다. 기본은 새 사본이고 원본은 고치지 않습니다. "원본에 저장해"라고 하면 바꾸기 전 원본을 백업으로 남기고 원본에 저장합니다. 맞는 사람 줄에 들어갔는지 엑셀에서 꼭 확인하세요.

이름 자체가 꼭 필요하면 대화창 첫 줄에 직접 `원본 허용 파일이름.xlsx`라고 적으세요. 그 파일만 그 대화에서 열립니다.

## 잘 안 될 때

| 증상 | 까닭과 할 일 |
|---|---|
| "검사 프로그램을 실행하지 못해" 막힘 | 1단계가 덜 된 것입니다. uv를 설치하고 Codex를 새로 켭니다 |
| 개인정보가 든 표가 그대로 읽힘 | 신뢰하지 않았거나 새 판으로 바뀐 것입니다. `/hooks`에서 확인합니다 |
| `school_privacy` 도구가 안 보임 | 처음 켤 때 준비가 늦은 것일 수 있습니다. `uv python install 3.12`를 한 뒤 Codex를 새로 켭니다 |
| 계산(run)이 중간에 끊김 | Codex는 도구 하나를 기본 60초까지만 기다립니다. 처음 한 번은 준비물을 내려받느라 넘길 수 있으니 다시 시도합니다 |

지우려면 `codex plugin remove school-privacy-guard@school-privacy-guard-codex`를 실행합니다. 급하게 잠시 끄려면 `/hooks`에서 이 항목만 끕니다.

## 만드는 사람을 위한 기록

확인한 날 2026-12-26, Codex 0.180.0. 따로 만든 설정 폴더(`CODEX_HOME`)에 위 설치 순서대로 넣고 실제 대화로 확인.

| 정한 것 | 근거 |
|---|---|
| 막을 때 `hookSpecificOutput.permissionDecision: "deny"`만 답함. `continue`, `stopReason` 등은 넣지 않음 | 넣으면 훅 실패로 보고 도구를 계속 실행한다 — [Hooks](https://learn.chatgpt.com/docs/hooks) PreToolUse |
| 명령 끝의 `\|\| { …; exit 2; }` | 종료 코드 2와 표준 오류의 까닭은 막음으로 처리된다. 같은 문서. Windows는 `commandWindows`에 PowerShell 문법으로 같은 일을 하게 적음. 데스크톱 앱에 든 엔진이 훅을 PowerShell로 돌리고 `${PLUGIN_ROOT}`를 바꿔 주는 것을 직접 확인함(cmd 문법으로 적었을 때는 검사가 돌지 않고 통과했음) |
| 검사할 도구: `Bash`, `apply_patch`, `mcp__…` | 셸과 `exec_command`는 모두 `Bash`로 온다. 같은 문서 Tool coverage |
| `apply_patch`는 `*** Update File:`에 적힌 파일만 봄 | 입력은 `tool_input.command`(Hooks), 글 모양은 [GPT-4.1 prompting guide](https://developers.openai.com/cookbook/examples/gpt4-1_prompting_guide) |
| 편집기에서 열어 둔 파일은 자동으로 넘어감(약한 점 5번) | [Prompting](https://learn.chatgpt.com/docs/prompting)의 IDE 안내 |
| `@파일` 검사를 넣지 않음 | Codex CLI의 `@`는 경로만 넣는다 — [CLI](https://learn.chatgpt.com/docs/developer-commands?surface=cli). 막으면 평소 작업만 방해한다 |
| 스킬 이름을 `read-school-excel-csv`로 바꿈 | Codex CLI 0.176.0부터 처음 목록에 설명 없이 이름만 나온다 — [Build skills](https://learn.chatgpt.com/docs/build-skills) |
| 폴더 짜임(`plugin.json`, `mcp.json`, `hooks/hooks.json`, `skills/`) | [Package your plugin](https://developers.openai.com/plugins/build/plugins), [Agent Plugins 규격](https://agent-plugins.org/specification) |

문서에서 확인하지 못해 **만들지 않은 것**

- 명령의 실행 폴더(workdir) 반영: 훅 입력에 그 값이 오는지 적혀 있지 않습니다(약한 점 7번).
- 편집기에서 열어 둔 파일과 `/mention` 첨부 막기: 훅에 무엇이 오는지 적혀 있지 않습니다.
- `tool_target_is_remote` 같은 칸: 개발판 규격에만 있고, 문서가 출시판에 없을 수 있다고 밝힙니다.
- 플러그인으로 넣은 MCP 도구의 정확한 이름: `mcp__school_privacy__view` 앞에 무엇이 더 붙는지 적혀 있지 않아 앞부분이 달라도 알아보게 했습니다.

훅이 든 플러그인은 OpenAI 공개 디렉터리에 올릴 수 없습니다([Package your plugin](https://developers.openai.com/plugins/build/plugins)). 폴더나 저장소로 나눠 줘야 합니다. `codex/plugin`은 `build.py`가 만든 묶음이니 직접 고치지 말고 `codex/package`와 `plugin/`을 고친 뒤 다시 만드세요.
