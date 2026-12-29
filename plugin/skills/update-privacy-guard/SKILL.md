---
name: update-privacy-guard
description: AI 개인정보 보호기(korean-privacy-guard)를 새 판으로 바꿉니다. "개인정보 보호기 업데이트해 줘", "보호기 최신 버전으로", "업데이트 알림 꺼 줘"처럼 사용자가 말했을 때만 씁니다.
---

# 개인정보 보호기 업데이트

**사용자가 말했을 때만 합니다.** 지금 대화하는 프로그램에 맞는 것 하나만 실행합니다. 사용자의 표 파일은 열지 않습니다.

**Claude Code** (첫 줄을 빼면 새 판이 있어도 "이미 최신"이라고 나옵니다)

```
claude plugin marketplace update korean-privacy-guard
claude plugin update korean-privacy-guard@korean-privacy-guard
```

**Codex, ChatGPT 데스크톱 앱**

```
codex plugin marketplace upgrade korean-privacy-guard
```

**안티그래비티** (임시 폴더에서)

```
git clone --depth 1 https://github.com/1000ssam/korean-privacy-guard
agy plugin install ./korean-privacy-guard/plugin
```

`agy` 없이 앱만 쓰면 앱을 끄고 받은 `plugin` 폴더의 내용을 `~/.gemini/config/plugins/korean-privacy-guard`에 덮어씁니다.

## 끝난 뒤

1. 명령이 알려 준 새 버전 번호를 사용자에게 전합니다. 번호를 확인하지 못했으면 됐다고 말하지 않습니다.
2. 프로그램을 다시 켜야 새 판이 적용된다고 알립니다.
3. **Codex는 다시 켠 뒤 훅을 다시 신뢰해야 막기가 작동합니다.** `/hooks`(ChatGPT 데스크톱 앱은 **설정 > Hook > AI 개인정보 보호기 > 모두 신뢰**)에서 사용자가 직접 누르게 합니다. 대신 누르거나 건너뛰지 않습니다.
4. 다시 켠 뒤 "개인정보 보호기 확인해 줘"라고 말해 시험하게 합니다.

## 업데이트 알림 끄기

사용자가 알림이나 새 판 확인을 끄고 싶다고 하면 홈 폴더의 `.korean-privacy-guard-state` 폴더에 빈 파일 `no-update-check`를 만듭니다. 다시 켜려면 그 파일을 지웁니다.
