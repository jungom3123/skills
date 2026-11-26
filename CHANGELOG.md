# Changelog

## 2026-11-26
- `visual-report` 스킬 추가: 화면이 바뀐 프론트엔드 커밋마다 as-is/to-be 사진이 절반 이상인 쉬운 PDF 보고서를 만들고, 애매한 경우 `pixdiff.py`로 바뀐 픽셀 비율을 잰다

## 2026-11-19
- 스킬·플러그인 저장소 13개를 `git subtree`로 커밋 기록째 `plugins/` 아래에 모음
- `.claude-plugin/marketplace.json` 추가: Claude Code 플러그인 3개는 각자의 plugin.json을 쓰고, 스킬 전용 저장소와 Codex용 10개는 스킬 폴더를 직접 가리킴
