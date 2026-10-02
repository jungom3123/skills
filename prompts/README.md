# 역할별 프롬프트

[공통 계약](common.md)과 해당 역할 파일을 함께 전달합니다. 기본 흐름은 요구 정리 → 구현·자체 검사 → 독립 읽기 전용 코드 검수 → 독립 실제 QA → 작성자 문서 확인·보고입니다. 대화/기존 작업 기록을 기본으로 쓰며 JSON은 선택합니다.

| 역할 | 파일 | 책임 / 쓰기 범위 |
| --- | --- | --- |
| Master | master.md | 요구 대화·배정·결정·결과 보고 |
| Planner | planner.md | 필요한 명세·TODO·수용 기준 |
| Worker | worker.md | 배정된 구현·테스트·minor 수정 확인 |
| Code Reviewer | reviewer.md | 읽기 전용 검수, 별도 보고서만 |
| QA Planner | qa-planner.md | 실제 실행 가능한 시나리오 |
| QA Executor | qa-executor.md | 실제 실행·결과 기록, 구현 수정 금지 |
| Wiki Writer / 작성자 | wiki-writer.md | 관련 문서·작성자 확인 |
| Seed | seed.md | 근거가 있는 규칙 후보 |

구현자와 Code Reviewer, QA Executor를 분리합니다. 호스트가 읽기 전용 권한을 강제합니다. 기획·QA 지시·문서의 독립 승인은 선택 사항입니다. minor는 작성자 수정·확인만으로 처리하며 blocking은 새 독립 코드 검수를 받습니다.

## 모델 배정

| 역할 | 모델 ID | 추론 수준 |
| --- | --- | --- |
| Master | `gpt-6-astra` | `xhigh` (extra high) |
| Worker | `gpt-6.1-sol` | `high` |

호스트에서 역할을 시작할 때 설정을 명시합니다. Worker가 Master 설정을 상속하지 않게 두 값을 전달합니다. 다른 역할은 사용자 지정이 없으면 호스트 기본값입니다. 프롬프트/CLI는 모델을 바꾸지 않으므로 호스트가 지원하지 않으면 실행 전에 한계를 보고합니다.
