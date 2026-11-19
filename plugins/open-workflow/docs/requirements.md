# 사용자 요구사항 대응표

현재 사용자의 요청을 우선한다. 아래는 0.4.0의 경량 운영 요구이며 과거 엄격 계약은 v1 검증으로 보존한다.

| ID | 현재 요구 | 구현 위치 / 확인 |
| --- | --- | --- |
| OW-01 | 프로젝트마다 재사용 가능한 역할·템플릿·그래프 | SKILL, prompts, templates, workflow.svg |
| OW-02 | Master 대화, 같은 범위의 기존 권한 재사용 | master, architecture 요구/권한 |
| OW-03 | 요구 정리 후 구현·자체 검사 | worker, requirements/TODO |
| OW-04 | 독립 읽기 전용 코드 검수 | reviewer, v2 build |
| OW-05 | blocking/minor 분류; minor 작성자 확인, blocking 새 검수 | reviewer, review template, finding_closures |
| OW-06 | 실제 독립 QA와 실패 수리·영향 재실행 | qa-executor, v2 qa |
| OW-07 | 기획·QA 지시·문서 독립 승인 필수 제거 | 모든 active 지침, v2 gate |
| OW-08 | 기본 대화 기록; JSON/폴더/해시/snapshot/event 선택 | SKILL, protocol, lightweight example |
| OW-09 | 순수 문서 작성자 확인, 행동 지침 우회 금지 | docs_only, SKILL/prompts 예외 |
| OW-10 | spec/implementation/docs 및 시나리오 절차 버전 분리 | v2 schema, protocol |
| OW-11 | 권한·반복 실패/예산 중단과 Master 판단 | common, architecture |
| OW-12 | Seed 후보/사용자 채택 분리 | seed-policy, seed prompt |
| OW-13 | 설치본 staged 검증·backup·권한 재사용 | adoption, installer |

구현은 공급자 중립의 운영 지침과 표준 라이브러리 선택형 검증 도구다. 자동 모델 호출, 사용자 동의나 실제 신원 인증은 포함하지 않는다. GitHub/Notion 갱신은 해당 프로젝트 지침과 요청 범위를 따른다.
