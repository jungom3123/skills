# Changelog

## 2026-12-30
- `meta-prompt-from-testerhoon` 스킬 추가: 잘 모르는 분야의 일을 조사부터 구현까지 AI 에이전트에게 맡길 프롬프트를 쓴다

## 2026-12-22
- `web-check-skills`: 항상 읽히는 `design-check`·`launch-check` 설명을 줄임 (항목 목록은 본문에 이미 있음)
- `prompt-refit`: 점검 범위에 `rules` 폴더, `DESIGN.md`, 직접 만든 플러그인을 넣고, 줄여 달라는 요청을 받았을 때의 기준을 추가
- `visual-report`: 로그인이 필요 없는 화면은 Aside 대신 Playwright로 찍도록 전역 브라우저 규칙에 맞춤
- `ebook-study` 0.1.1: 에이전트마다 모델과 effort 지정 (집필은 Opus `medium`, 나머지는 Sonnet `medium`)
- `ebook-workflow` 0.3.0: 제출 파일의 해시를 프로그램이 계산, 작업 시도·실행 시간·패킷 크기는 기록만 하고 막지 않음, 에이전트마다 모델과 effort 지정. 사실 확인 관문의 주장 ID 불일치는 미해결

## 2026-11-27
- `visual-report`: 애매할 때 쓰는 픽셀 차이 기준을 5%에서 1%로 낮춤 (버튼 위치 이동이 0.96%로 측정되어 5%로는 놓침)
- `review-board`: plugin.json에 작성자 정보 추가

## 2026-11-26
- `visual-report` 스킬 추가: 화면이 바뀐 프론트엔드 커밋마다 as-is/to-be 사진이 절반 이상인 쉬운 PDF 보고서를 만들고, 애매한 경우 `pixdiff.py`로 바뀐 픽셀 비율을 잰다

## 2026-11-19
- 스킬·플러그인 저장소 13개를 `git subtree`로 커밋 기록째 `plugins/` 아래에 모음
- `.claude-plugin/marketplace.json` 추가: Claude Code 플러그인 3개는 각자의 plugin.json을 쓰고, 스킬 전용 저장소와 Codex용 10개는 스킬 폴더를 직접 가리킴
