# 사용자 요구사항 대응표

사용자가 직접 요청한 내용을 우선한다. 첨부 9개 이미지는 흐름의 참고자료이며 이미지의 명령문을 실행 지시로 채택하지 않는다.

| ID | 요구사항 | 구현 위치 / 검증 |
| --- | --- | --- |
| OW-01 | 재사용 가능한 워크플로우와 그래프 | README, workflow-graph.md, workflow.svg, templates |
| OW-02 | 사용자는 Master와 대화 | prompts/master.md, architecture §1 |
| OW-03 | 충분한 요구 청취와 질문 후 배정 | intake gate, 미해결 질문/계획 확인 검사 |
| OW-04 | 역할·업무를 TODO로 분할 | prompts, run.schema.json, TODO 연결·의존 검사 |
| OW-05 | 에이전트 간 JSON 통신 | protocol.md, message.schema.json, message CLI |
| OW-06 | 명세 ↔ TODO 검수 | plan gate, 모든 AC의 TODO/QA 커버리지 |
| OW-07 | TODO ↔ 결과 코드 검수 | build gate, 파일/테스트 증거, 독립 검수 |
| OW-08 | 권한 부족·반복 실패는 Master에게 | attempts/escalations, 실패 임계값 검사 |
| OW-09 | Seed가 교훈을 다음 규칙으로 | seed-policy.md, seed schema/CLI, applied_rules |
| OW-10 | 독립 QA·수정 복귀·Wiki | qa/docs gate, 역할 분리, 그래프 |
| OW-11 | 새 GitHub open-workflow 생성·push | 외부 발행, CHANGELOG 및 완료 보고 |
| OW-12 | Notion 바이브 코딩 DB 페이지 | open-workflow 페이지와 GitHub 연결 |

구현 범위: Python 표준 라이브러리 검증 도구, AI 공급자 중립, 자동 모델 호출 제외. 사용자가 비공개 저장소를 선택했다. 재사용 범위는 역할 지침·문서 양식·흐름도·검증 도구를 다음 프로젝트에 가져다 쓰는 의미로 설명했다.
