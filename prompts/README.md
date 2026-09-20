# 역할별 프롬프트

각 에이전트에 [공통 계약](common.md)과 해당 역할 파일을 함께 전달합니다. 이 문서는 재사용 산출물이며 지금 대화의 시스템 권한을 바꾸지 않습니다.

| 역할 | 파일 | 쓰기 범위 |
| --- | --- | --- |
| Master | master.md | 대화·배정·판정·상태 기록 |
| Planner | planner.md | 명세·TODO·수용 기준 |
| Plan Reviewer | reviewer.md | 별도 검수 기록만 |
| Worker | worker.md | 배정된 구현 파일·테스트·결과 |
| Code Reviewer | reviewer.md | 별도 검수 기록만 |
| QA Planner | qa-planner.md | 실행 가능한 QA 시나리오 |
| QA Reviewer | reviewer.md | 별도 검수 기록만 |
| QA Executor | qa-executor.md | 테스트 데이터·실행 증거만 |
| Wiki Writer | wiki-writer.md | 변경 관련 문서 |
| Docs Reviewer | reviewer.md | 별도 검수 기록만 |
| Seed | seed.md | 규칙 후보 |

검수자 네 역할은 해당 gate에 맞는 별도 actor로 인스턴스화합니다. 호스트는 읽기 전용 권한을 강제하고 에이전트의 보고/검수 채널은 별도로 제공합니다.
