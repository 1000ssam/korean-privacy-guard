# 다른 도구와의 차이

아래 비교는 2026-12-27 기준 공개 문서만 읽고 정리한 내용이며, 직접 견주어 시험하지 않았습니다.

이 플러그인의 특징은 표 작업을 처음부터 끝까지 잇는 데 있습니다. 원본 열기를 막고, 개인정보만 빼서 읽힌 뒤, 결과를 이름이 든 원래 줄에 넣습니다. 한셀(`.cell`)과 옛 엑셀(`.xls`)을 읽고, Claude Code, Codex, 안티그래비티에서 같은 규칙으로 작동합니다. 기능 하나하나는 다른 도구에도 있습니다. 이름 열에 없는 사람의 이름은 줄글에서 호칭이나 직함이 붙은 것만 가립니다.

| 도구 | 다른 점 | 해당 도구가 나은 경우 |
| --- | --- | --- |
| [deid-guard](https://github.com/godic97/deid-guard) | Claude Code용입니다. 이름을 가명으로 바꾸고 줄글·워드·PDF도 일부 가립니다. 한셀과 옛 엑셀은 지원 목록에 없습니다. | 워드와 PDF까지 함께 가리고 싶을 때 |
| [온점(seteuk-harness)](https://github.com/ghga20-ui/seteuk-harness) | 수행평가 세특 전용입니다. 이름 열에 있는 이름을 가명으로 바꾸고 정해 둔 활동 폴더 안에서 막습니다. | 답안과 채점표로 세특을 처음부터 쓸 때 |
| [가명화 MCP](https://github.com/dongjukim-79/pseudonymizer-mcp) | Claude Desktop 중심입니다. 사람이 승인하면 원본에 반영합니다. | 승인 절차와 대응표가 필요할 때 |
| [pyveil](https://github.com/hyeonsangjeon/pyveil) | 코딩 에이전트 훅과 MCP 중계로 비밀번호 파일 읽기를 막고 결과 속 전화번호 같은 번호를 가립니다. 처음 보는 사람 이름은 찾지 않는다고 밝힙니다. | 비밀번호와 API 키가 새는 것을 막고 싶을 때 |
| [privacy_mask](https://github.com/wonhajin/privacy_mask) | Claude Code용입니다. 사용자가 입력한 글을 보내기 전에 가립니다. AI가 여는 파일은 다루지 않습니다. | 대화창에 직접 입력하거나 붙여 넣는 글을 가리고 싶을 때(함께 사용 가능) |
| [maskingtape](https://github.com/ChoHyeonChan/maskingtape) | 글을 넣으면 가려서 돌려주는 한국어 도구입니다. 내 컴퓨터에서 도는 AI로 문맥을 보고 이름을 판단하게 할 수 있습니다. 에이전트가 원본을 여는 것은 막지 않습니다. | 맥락을 봐야 알 수 있는 이름까지 가리고 싶을 때 |
| [ko-pii](https://github.com/Marker-Inc-Korea/ko-pii) | 한국어 개인정보를 찾고 되돌릴 수 있게 바꾸는 개발용 도구입니다. 에이전트가 원본을 여는 것은 막지 않습니다. | 직접 만드는 프로그램에 가리기 기능을 넣을 때 |
| [Presidio](https://github.com/data-privacy-stack/presidio) | 줄글에서 개인정보를 찾는 개발용 도구입니다. 모델과 규칙을 함께 쓰며 기본 구성은 영어입니다. | 여러 언어의 줄글을 다루는 프로그램을 만들 때 |
| 에이전트의 접근 거부 설정 | 파일이나 폴더를 통째로 막습니다. 이름 열만 빼고 읽게 할 수는 없습니다. | 절대 열면 안 되는 폴더가 있을 때(함께 사용 권장) |
| [ARX](https://arx.deidentifier.org/) | 다시 알아볼 위험을 통계로 재고 줄입니다. | 자료를 연구용으로 내보낼 때 |
