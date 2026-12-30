# skills

Claude Code 스킬과 플러그인 15개를 한곳에 모은 플러그인 마켓플레이스입니다. 각각 따로 있던 저장소를 `git subtree`로 커밋 기록째 `plugins/<저장소 이름>/`에 옮겼습니다.

## 설치
마켓플레이스를 한 번 추가한 뒤, 필요한 플러그인만 골라 설치합니다. 비공개 저장소라서 GitHub 로그인(`gh auth login`)이 되어 있어야 합니다.

```
/plugin marketplace add jungom3123/skills
```

| 플러그인 | 내용 | 설치 | 원래 용도 |
|---|---|---|---|
| metaprompt | 메타프롬프트로 프롬프트 템플릿 작성과 테스트 | `/plugin install metaprompt --marketplace jungom3123/skills` | Claude Code 스킬 |
| prompt-refit | 지침 파일을 최신 Claude 프롬프팅 문서에 맞춰 점검 | `/plugin install prompt-refit --marketplace jungom3123/skills` | Claude Code 스킬 |
| web-check-skills | 출시 전 점검, 디자인 점검 | `/plugin install web-check-skills --marketplace jungom3123/skills` | Claude Code 스킬 |
| visual-report | 화면 변경 커밋의 as-is/to-be PDF 보고서 | `/plugin install visual-report --marketplace jungom3123/skills` | Claude Code 스킬 |
| meta-prompt-from-testerhoon | 잘 모르는 분야의 일을 조사부터 구현까지 맡길 프롬프트 작성 | `/plugin install meta-prompt-from-testerhoon --marketplace jungom3123/skills` | Claude Code 스킬 |
| kor-gov-brief-skill | 정부 R&D 설명회 스타일 발표자료 규칙 | `/plugin install kor-gov-brief-skill --marketplace jungom3123/skills` | Claude Code 스킬 |
| review-board | 6개 관점 코드 분석 보드 | `/plugin install review-board --marketplace jungom3123/skills` | Claude Code 플러그인 |
| ebook-study | 설명형 공부책(.docx) 제작 | `/plugin install ebook-study --marketplace jungom3123/skills` | Claude Code 플러그인 |
| ebook-workflow | 품질 게이트가 있는 전자책 제작 워크플로 | `/plugin install ebook-workflow --marketplace jungom3123/skills` | Claude Code 플러그인 |
| tech-discovery-radar | 근거 기반 기술 탐색과 로드맵 | `/plugin install tech-discovery-radar --marketplace jungom3123/skills` | Codex 스킬 |
| open-workflow | 요구사항 대화부터 QA까지의 프로젝트 워크플로 | `/plugin install open-workflow --marketplace jungom3123/skills` | Codex 스킬 |
| work-manual-builder | 암묵지를 업무 매뉴얼(SOP)로 정리 | `/plugin install work-manual-builder --marketplace jungom3123/skills` | Codex 스킬 |
| language-vocabulary | 외국어 단어 설명과 Notion 단어장 저장 | `/plugin install language-vocabulary --marketplace jungom3123/skills` | Codex 플러그인 |
| run-coach-studio | 개인 러닝 훈련 계획 작성 | `/plugin install run-coach-studio --marketplace jungom3123/skills` | Codex 플러그인 |
| shopping-review-writer | 쇼핑몰별 한국어 구매 후기 작성 | `/plugin install shopping-review-writer --marketplace jungom3123/skills` | Codex 플러그인 |

## 구조
- `.claude-plugin/marketplace.json`: 15개 플러그인 목록
- `plugins/<저장소 이름>/`: 원래 저장소 내용을 그대로 옮긴 폴더입니다. 원래 구조를 유지해서 `ebook-study`처럼 `plugins/ebook-study/plugins/ebook-study`로 겹쳐 보이는 경로도 있습니다.
- Claude Code 플러그인 3개(review-board, ebook-study, ebook-workflow)는 각자의 `plugin.json`을 씁니다. 나머지 12개는 `marketplace.json`에서 스킬 폴더를 직접 가리킵니다.

## 알아둘 점
- **Codex용 스킬:** 원래 Codex용이던 6개는 `SKILL.md` 형식이 같아서 Claude Code에서도 불러올 수 있습니다. 다만 본문에 Codex 전용 도구나 `agents/openai.yaml`을 전제로 한 부분이 있을 수 있습니다.
- **원래 저장소:** 기존 13개 저장소는 그대로 남아 있습니다. 앞으로는 이 저장소에서 수정하세요.
- **ebook-workflow:** 원래 저장소의 기본 브랜치 `feat/ebook-workflow`를 가져왔습니다.
- **Windows에서 클론할 때:** 경로가 긴 파일이 있으므로 `git clone -c core.longpaths=true`를 권장합니다.
