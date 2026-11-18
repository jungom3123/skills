# metaprompt

할 일을 한 줄로 적으면 프롬프트 템플릿을 만들고, 테스트 입력으로 실행해 성공 기준 대비 결과까지 보고하는 Claude Code 스킬입니다. Anthropic의 [metaprompt.ipynb](https://github.com/anthropics/claude-cookbooks/blob/main/misc/metaprompt.ipynb)를 바탕으로 만들었습니다.

## 하는 일
1. **준비 사항 확인:** 성공 기준, 테스트 방법, 초안 프롬프트가 있는지 한 번만 묻습니다. 없으면 직접 만들고 "가정"으로 표시한 뒤 진행합니다.
2. **생성:** 메타프롬프트로 `{$VARIABLE}` 형식의 단일 턴 템플릿을 작성합니다.
3. **테스트:** 변수를 채운 프롬프트를 서브에이전트(기본 Haiku)에 병렬로 보내, 이 대화의 맥락 없이 실행합니다.
4. **채점과 보고:** 기준마다 근거를 먼저 쓰고 판정한 뒤, `template.md`와 `test-report.md`로 저장합니다.

## 설치
```bash
git clone https://github.com/jungom3123/metaprompt ~/.claude/skills/metaprompt
```
Claude Code에서 "프롬프트 템플릿 만들어줘"처럼 요청하거나 `/metaprompt`를 입력하면 실행됩니다.

## 예시
[`examples/review-sentiment`](examples/review-sentiment)에 리뷰 감성 분류 프롬프트를 v1에서 v2로 개선한 과정이 있습니다. 테스트 6건 기준으로 v1은 4건 완전 통과, v2는 6건 모두 완전 통과했습니다.

## 한계
- 단일 턴 프롬프트 전용입니다.
- 서브에이전트에 Claude Code 시스템 프롬프트가 붙기 때문에, 순수 API 호출과 결과가 조금 다를 수 있습니다.
- 서브에이전트 하나가 약 66k 토큰을 씁니다. 테스트 6건이면 약 40만 토큰입니다.

## 라이선스
`references/metaprompt.md`는 Anthropic claude-cookbooks의 메타프롬프트 원문입니다(MIT, [LICENSE](references/LICENSE-claude-cookbooks)).
