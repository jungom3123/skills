# Run Coach Studio

개인의 현재 상태, 목표, 훈련 기간과 주간 가용 시간을 입력받아 안전 중심의 러닝 훈련 계획을 만들고, 동일한 계획 원본에서 Excel과 PDF를 생성하도록 설계한 Codex 플러그인입니다.

## 핵심 결과

- 계층형 오케스트레이션과 수평 병렬 검토를 결합한 멀티에이전트 구조
- 세션 난이도, 볼륨, 속도, 회복, 스트레칭, 식단, 근력 보강을 하나의 계획으로 통합
- `CLEAR / CAUTION / HOLD / EMERGENCY` 안전 게이트와 부하·일정 감사
- Excel과 PDF가 서로 다른 내용을 내지 않도록 단일 canonical plan 사용
- 산출물 해시와 검증 결과를 남기는 export manifest

## 에이전트 구조

```mermaid
flowchart TD
    A["L0 오케스트레이터"] --> B["L1 프로필 정규화·안전 분류"]
    B --> C["L2 매크로 일정 설계"]
    C --> D1["L3 세션 처방"]
    C --> D2["L3 회복·영양"]
    C --> D3["L3 근력·부상 회복력"]
    D1 --> E1["L4 부하·안전 감사"]
    D2 --> E1
    D3 --> E1
    D1 --> E2["L4 목표·캘린더 감사"]
    D2 --> E2
    D3 --> E2
    E1 --> F["L5 통합·적응 규칙"]
    E2 --> F
    F --> G["L6 Excel·PDF 게시"]
    G --> H["L7 산출물 QA"]
```

수평 에이전트는 독립적으로 제안하거나 감사하고, 상위 통합 에이전트는 충돌을 해결합니다. 훈련일과 휴식일을 별도 사일로로 두지 않고 하나의 부하·회복 모델에서 함께 판단합니다.

## 입력

`skills/create-running-program/assets/runner-profile-template.json`을 기준으로 다음 정보를 받습니다.

- 현재 러닝 수준과 최근 훈련량
- 목표 거리, 목표 기록 또는 완주 목표
- 훈련 시작일·종료일과 주간 가용 일정
- 통증, 부상 이력, 의료진 제한 사항
- 수면, 회복, 식단 제약과 선호

## 출력

- 주차별 개요와 일자별 훈련 계획
- 러닝 세션의 RPE, talk test, 볼륨, 강도, 워밍업·쿨다운
- 휴식일의 회복 방법, 스트레칭, 수면 및 영양 가이드
- 안전 경고, 적응 규칙, 누락 훈련 처리 원칙
- Excel 워크북, PDF 요약본, SHA-256 export manifest

`examples/`에는 시각·구조 QA를 통과한 샘플 결과가 있습니다. `dist/run-coach-studio.zip`은 검증된 배포 번들입니다.

## 사용 흐름

1. Codex에서 `create-running-program` 스킬을 실행합니다.
2. 프로필 질문에 답하거나 JSON 템플릿을 채웁니다.
3. 안전 게이트 결과와 계획 가정을 확인합니다.
4. canonical plan을 확정한 뒤 Excel과 PDF를 생성합니다.
5. manifest의 파일 해시와 QA 결과를 확인합니다.

## 안전 원칙

이 플러그인은 의료 진단이나 치료를 제공하지 않습니다. 응급 신호, 운동 금기 가능성, 악화되는 통증이 있으면 훈련 처방을 중단하고 적절한 의료 평가를 권고합니다. 누락된 훈련은 부채로 누적하지 않으며, 강도와 볼륨을 동시에 급격히 올리지 않습니다.

## 저장소 구성

```text
.codex-plugin/plugin.json
skills/create-running-program/
  SKILL.md
  agents/openai.yaml
  assets/runner-profile-template.json
  references/
docs/BUILD_PROCESS.md
examples/
dist/run-coach-studio.zip
```

## 검증

- Codex 플러그인 manifest 검증 통과
- skill 구조 및 참조 경로 검증 통과
- Excel 수식·시트 구조·렌더링 확인
- PDF 4페이지 렌더링 및 시각 QA 확인
- 위험 신호 입력에 대한 forward safety test 확인

배포 ZIP SHA-256: `9d86bd20e9a21a289e714720c3d8b8bbefbd84f01ba91be081cdafd6102258bb`

## 참고 근거

- [ACSM 운동 전 선별 합의문](https://pubmed.ncbi.nlm.nih.gov/26473759/)
- [IOC 부하와 부상 위험 합의문](https://bjsm.bmj.com/content/50/17/1043)
- [Academy of Nutrition and Dietetics·Dietitians of Canada·ACSM 스포츠 영양 입장문](https://pubmed.ncbi.nlm.nih.gov/26891166/)

