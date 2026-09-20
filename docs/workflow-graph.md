# 워크플로우 그래프

![open-workflow 전체 흐름](workflow.svg)

## 대화부터 다음 실행까지

```mermaid
flowchart TB
  U["사용자 아이디어"] --> M["Master 요구사항 청취"]
  M --> Q{"목적 · 범위 · 제약 · 완료 기준이 명확한가?"}
  Q -- "미해결 질문" --> ASK["필요한 질문만 사용자에게"]
  ASK --> M
  Q -- "예" --> P["Planner: 명세 · 역할 · TODO · QA 계획"]
  P --> A{"사용자 계획 확인 근거"}
  A -- "수정 의견" --> M
  A -- "승인" --> PR["Plan Reviewer: 명세 ↔ TODO ↔ 시나리오"]
  PR -- "반려" --> P
  PR -- "통과" --> W["Worker: TODO 의존 순서대로 구현"]
  W --> AUTO["구조 · 문법 · 자동 테스트"]
  AUTO -- "통과" --> CR["Code Reviewer: TODO ↔ 코드 · 증거"]
  CR -- "통과" --> QP["QA Planner: 실제 실행 지시"]
  QP --> QV["QA Reviewer: 지시 검수"]
  QV -- "반려" --> QP
  QV -- "통과" --> QA["QA Executor: 실제 행동 · 기대값 · 증거"]
  QA -- "통과" --> DOC["Wiki Writer: 변경 관련 문서 갱신"]
  DOC --> DR["Docs Reviewer: 문서 ↔ 명세 · 코드 · QA"]
  DR -- "반려" --> DOC
  DR -- "통과" --> SEED["Seed AI: 사건 · 원인 · 재사용 규칙 후보"]
  SEED --> DONE["Master: 결과 · 증거 · 한계 보고"]
  DONE --> UA{"사용자 완료 확인"}
  UA -- "요구 미충족" --> FIX["Master: 수정 TODO · 재배정"]
  UA -- "완료" --> FIN["작업 완료"]
  SEED -. "규칙 채택은 별도" .-> ADOPT{"사용자 규칙 채택"}
  ADOPT -- "채택" --> ACTIVE["active 규칙 · 버전 기록"]
  ACTIVE -. "다음 작업에 적용 여부 판단" .-> M
  ADOPT -- "보류 · 반려" --> KEEP["후보 보존 · 자동 적용 안 함"]
  AUTO -- "실패" --> FIX
  CR -- "반려" --> FIX
  QA -- "코드 결함" --> FIX
  FIX --> W
  QA -- "지시 문제" --> QP
```

## 막혔을 때의 판단 경로

```mermaid
flowchart LR
  A["모든 작업/검수/QA 에이전트"] --> B{"권한 부족?"}
  B -- "즉시" --> E["JSON escalation + 시도 · 근거"]
  B -- "아니오" --> C{"같은 실패 반복 / 예산 소진?"}
  C -- "임계값 도달" --> E
  C -- "예산 내" --> L["시도 기록 후 수정 · 재검증"]
  E --> M["Master 판단"]
  M --> R["접근 변경"]
  M --> P["재계획 · 필요 시 사용자 재승인"]
  M --> U["사용자에게 정보/권한 질문"]
  M --> H["진행 보류"]
  R --> RES["해결 근거와 재개 단계 기록"]
  P --> RES
  U -- "응답으로 실제 해소" --> RES
  H -- "해소 조건 충족" --> RES
  RES --> G["해당 단계부터 검증 재실행"]
```

파란 선은 정상 진행, 주황 선은 수정·재검수, 보라 점선은 Master 판단·다음 실행의 학습 적용입니다. 이 그래프는 운영 절차를 표현하며 자동 실행 엔진을 뜻하지 않습니다. `workflow.svg`는 `python scripts/render_graph.py`로 다시 생성합니다.
