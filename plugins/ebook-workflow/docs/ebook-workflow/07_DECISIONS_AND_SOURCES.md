# 결정 기록과 기술 근거

> 기록 보존 문서: 당시 Codex 환경에서 수행한 조사·구현·검증 기록이며 사실 보존을 위해 문구를 바꾸지 않았다. 현재 실행 환경은 Claude Code이고 최신 절차는 루트 README와 `plugins/ebook-workflow/WORKFLOW.md`를 따른다.
버전: 1.1 · 근거 확인일: 2026-10-14

## 1. 사용자가 확정한 요구사항

| 결정 | 내용 |
|---|---|
| D-01 | 다양한 주제의 전자책을 반복 제작한다. |
| D-02 | 사용자 자료와 AI 외부 조사를 병행한다. |
| D-03 | 정상 작업은 최대한 자율 진행하고 최종 결과는 사람이 검토한다. |
| D-04 | 결과 형식은 PDF와 편집 가능한 DOCX다. |
| D-05 | 공식 상태와 결과물은 프로젝트 폴더에서 관리한다. 파일 확장자는 용도에 따라 선택한다. |
| D-06 | 기존 환경 지침은 보존한다. 기존 작업 후 요약 기록 설정은 제작 상태 관리의 장애로 보지 않는다. |
| D-07 | Agent는 독립된 결과물을 제출하고 통합 책임을 별도로 둔다. |
| D-08 | 전체 통합 원고 대신 관련 Agent·장에만 요약 맥락을 전달한다. |
| D-09 | 역할 지침, 검증, 지원되는 실행 제한을 함께 적용한다. |
| D-10 | Interview는 페르소나 설계·인터뷰·종합을 하나의 Skill로 통합한다. |
| D-11 | 별도 Research Asset Skill을 둔다. 다른 업무는 역할 기본 설정·QA로 관리한다. |
| D-12 | 인터뷰는 매 책 10명으로 고정한다. 기존 논의의 해석대로 페르소나 설정은 책별로 구성한다. |
| D-13 | Interview payload에 persona_version, skill_version, evidence_type을 추가한다. |
| D-14 | 기본 단계 실행, 예외 중앙 감독, 독립 집필 병렬 실행을 조합한다. |
| D-15 | 2026-10-15 사용자 변경: 동시에 수행하는 Subagent는 전체 최대 8개, Writer는 최대 4개다. 이전 전체 4개 결정을 대체한다. |
| D-16 | 네 필수 입력은 독자·주제·목표·분량이다. |
| D-17 | 완료·오류별 재작업·반복 실패 중단·사람 개입과 유형별 품질 정책을 적용한다. |

확정사항의 근거는 이 대화에서 사용자가 제공한 요구사항이다. 외부 문서를 근거로 사용자의 선택을 바꾼 것이 아니다.

## 2. 위임받아 정한 초기 설계값

| 결정 | 기본값과 이유 |
|---|---|
| A-01 | 프로젝트당 활성 제작 실행 1개. 전체 8개·Writer 4개 제한과 파일 무결성을 간단하게 보장하기 위한 v1 범위다. |
| A-02 | Orchestrator의 판단, Coordinator의 상태·파일 처리, Integrator의 내용 통합을 분리한다. |
| A-03 | 협업은 자유 채팅이 아니라 Context Router를 통한 버전 있는 패킷 전달이다. |
| A-04 | 실제 결과가 필요한 관계는 강한 의존성, 단순 관련성은 약한 연결로 모델링한다. |
| A-05 | 강한 의존성은 병렬성보다 우선한다. 준비된 독립 작업만 전체 최대 8개를 사용하고 Writer는 최대 4개로 제한한다. |
| A-06 | 요약 목표 350토큰·기본 상한 600, Writer 패킷 목표 6,000·기본 상한 8,000으로 시작한다. |
| A-07 | 상한 초과 시 필수 조건을 자르지 않고 선택·분할·기록된 예외로 처리한다. |
| A-08 | 같은 원인 품질 실패 3회, 논리 작업 품질 시도 총 6회, 기술 오류 최대 5회 시도로 제한한다. |
| A-09 | 사실 검증은 고위험 전수, 중간·낮은 위험 표본 + 오류 발견 시 확대다. 비사실 분류도 누락 감사한다. |
| A-10 | 기본 언어 한국어, 분량은 글자·단어 기준 ±10%를 초기 목표로 사용한다. |
| A-11 | 이미지·도표는 필요할 때만 사용하고, 저자 경험과 실제 사실의 허위 귀속을 금지한다. |
| A-12 | 자동 QA 후 ready_for_final_review, 사람 승인 후 completed로 구분한다. |
| A-13 | 예산 80% 경고, 필수 QA·출판 예약, 한도 초과 예상 시 새 작업 중단을 적용한다. |
| A-14 | 구체적인 Agent 호출·모델·렌더 도구는 실제 환경 점검 후 선택한다. |
| A-15 | A-06·A-07·A-13 변경(2026-10-22 사용자 결정, 0.3.0 반영): 작업 시도·실행 시간·패킷과 요약의 토큰은 기록만 하고 막지 않는다. 검색 요청 상한과 원문 추가 조회의 `max_tokens`는 유지한다. |

이 값들은 표준·최적값·정확성 보장이 아니다. 파일럿 결과에 따라 정책 버전을 올려 조정할 수 있다. 사용자 확정 요구인 인터뷰 10명·전체 동시 8개·Writer 4개·두 Skill·최종 출력은 성능 개선을 이유로 임의 변경하지 않는다.

## 3. 기술적으로 확인한 사실과 적용 범위

외부 자료는 아래 공식 문서만 기술 근거로 사용했다. 문서의 기능 설명이 특정 설치 환경에서 그대로 동작한다는 보장은 아니므로 구현 전 실제 지원 여부를 확인한다. 짧은 직접 인용은 원문의 일부이며, 프로젝트 설계값과 구분한다.

### S1. Codex Subagents

원문: https://learn.chatgpt.com/docs/agent-configuration/subagents

> “Return summaries from subagents instead of raw intermediate output.”

> “a custom agent file can’t override those settings.”

확인한 범위: Subagent의 요약 반환, Custom Agent의 역할 지침, 부모 권한 상속과 설정 한계다. 이에 따라 요약 중심 전달을 설계하되 역할 프롬프트와 기술적 권한 강제를 구분한다. 독립 맥락을 만드는 모든 옵션이 모든 클라이언트에 동일하게 존재한다고 해석하지 않는다.

### S2. Configuration Reference

원문: https://learn.chatgpt.com/docs/config-file/config-reference

> “Maximum number of spawned-agent threads that can be open concurrently, excluding the primary thread.”

확인한 범위: `agents.max_concurrent_threads_per_session`의 설명이다. 프로젝트의 전체 최대 8개·Writer 최대 4개 정책은 이 문서가 정한 권장값이 아니라 사용자 결정이다. 실제 환경에서 이 설정을 지원하는지 확인하고 프로젝트 잠금·스케줄러와 함께 적용한다.

### S3. Build skills

원문: https://learn.chatgpt.com/docs/build-skills

> “Skills use progressive disclosure to manage context efficiently.”

확인한 범위: Skill의 메타데이터와 필요 시 상세 지침을 읽는 구조다. 전용 Skill 두 개라는 수와 그 업무 분리는 사용자 결정이며, Skill 형식 자체가 도구 접근을 자동 차단한다는 근거로 사용하지 않는다.

### S4. Custom instructions with AGENTS.md

원문: https://learn.chatgpt.com/docs/agent-configuration/agents-md

> “Codex reads `AGENTS.md` files before doing any work.”

확인한 범위: 기존 프로젝트·전역 지침이 실행 전에 적용된다는 점이다. 이 패키지는 기존 파일을 대체하지 않는다. 사용자가 설명한 기존 환경 설정을 수용하며, 실제 문구에 새로운 충돌이 발견되면 별도로 보고한다.

### S5. Evaluation best practices

원문: https://developers.openai.com/api/docs/guides/evaluation-best-practices

> “Use human feedback to calibrate automated scoring.”

확인한 범위: 자동 평가를 사람의 판단에 맞춰 보정하는 원칙이다. 이 패키지의 0~4점, 표본 비율, 재시도 한도를 공식 권고 수치로 인용한 것이 아니다.

## 4. 실제 환경에서 아직 검증하지 않은 것

현재 사용자의 Codex 설치 버전, 사용 가능한 모델, 실제 Subagent 호출 인터페이스, 역할 파일 로딩, 컨텍스트 상속·격리 방식, 역할별 도구 제한, 운영체제·파일시스템의 저장 내구성, DOCX/PDF 렌더러, 사용량 관측 가능성은 실행 시험하지 않았다.

이 항목들은 불명확한 요구사항이 아니라 **구현 전 점검할 환경 사실**이다. Codex는 검사 결과를 기록하고, 지원되지 않는 기능을 조용히 가정하지 않아야 한다.

## 5. 이번 패키지의 범위

PRD, 설계 계약, Agent·Skill 명세, QA·수용 시험, Codex 인계문과 예시 데이터만 작성했다. 실제 워크플로·Agent 설정·Skill 구현·전자책 제작은 하지 않았다. 패키지의 문서·예시 검사 결과는 [08_DOCUMENT_CHECKS.md](08_DOCUMENT_CHECKS.md)에 분리해 기록한다.
