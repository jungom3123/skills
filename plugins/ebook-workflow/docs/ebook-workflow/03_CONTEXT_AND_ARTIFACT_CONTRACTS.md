# 요약 전달과 Artifact 계약

버전: 1.0 · 상위 요구사항: FR-02~13 · 예시: [handoff_scenario.json](examples/handoff_scenario.json)

## 1. 원문 보관과 맥락 전달은 다르다

원문과 통합본은 검사·수정·출판을 위해 보관한다. 그렇다고 모든 Agent에게 원문 전체를 전달하지 않는다. 협업의 기본 입력은 **버전이 있는 짧은 작업 패킷**이며, 필요한 원문을 지목해 더 읽을 수 있어야 한다.

이전 논의는 필요한 Artifact와 공통 기준을 공유한다는 수준이었다. 이 문서는 사용자 제안에 따라 장별 요약, 수신자 선택, 전달 시점, 원문 재조회, 요약 갱신과 병렬 집필의 관계를 구체적으로 정의한다.

요약은 원문의 손실 없는 대체물이 아니다. 긴 내용을 짧게 만들면서 생기는 누락을 관리하고, 중요한 조건·정의·설정은 선택적 필드와 원문 위치로 보존한다. 비용 절감은 측정 대상이지 보장 사항이 아니다.

## 2. 공유 정보의 네 층

| 층 | 내용 | 기본 전달 |
|---|---|---|
| Book Core | 독자·목표·책 유형·문체·핵심 용어·절대 바꾸면 안 되는 기준 | 필요한 역할에 짧게 전달 |
| Chapter Contract | 담당 장의 목표·범위·선행 조건·제외 범위·출력·QA | 해당 장 Writer와 검토 역할 |
| Handoff Summary | 실제 작성한 장의 핵심 결과·정의·상태·열린 문제·다음 장 약속 | 의존성 또는 관련성으로 지정된 수신자 |
| Evidence/Source Slice | 주장을 뒷받침하는 원자료 발췌·페이지·문단·앵커 | 해당 주장 집필·검증에 필요한 경우 |

전체 Book Bible과 통합 원고는 디스크에 남는다. Agent는 처음부터 둘을 전부 읽는 대신 필요 범위만 받는다. Fact Checker가 원자료를 읽는 행위, Editor가 담당 원고를 실제로 검토하는 행위까지 금지하는 정책은 아니다.

## 3. 두 종류의 연결

### 3.1 강한 의존성: `requires_actual`

선행 장의 **실제 원고와 일치하는 유효 요약**을 받아야 집필할 수 있다. 선행 장에서 확정된 절차 결과, 독자가 배운 정의, 소설에서 발생한 사건처럼 후속 장이 반드시 전제로 사용하는 정보가 해당한다.

미완성 선행 장의 목차를 실제 결과 요약으로 위장하지 않는다. 필요한 요약이 `handoff_ready`가 아니면 작업은 `pending` 상태다. 순환 의존성은 집필 전에 탐지하고 설계 수정 대상으로 보낸다.

### 3.2 약한 관련성: `context_links`

같은 용어를 사용하거나 중복을 피해야 하지만 실제 집필 완료를 기다릴 필요까지는 없는 관계다. 선행 결과가 아직 없으면 공통 설계의 **계획된 범위**만 사용한다. 실제 요약이 도착하면 경계·용어·중복을 다시 검사하고 필요한 곳만 수정한다.

계획 정보에는 `planned`를 붙인다. 작성 완료 정보의 `observed`와 구분한다. 약한 관련성이 있다는 이유로 서로 원문 전체를 교환하지 않는다. 실제 결과를 확인하기 전에 두 장의 최종 정합성 검사를 통과시킬 수 없다.

책의 실행 순서와 읽는 순서는 다를 수 있다. 설계에서 강한 의존성으로 정한 부분의 순서는 반드시 지킨다.

## 4. 사용자가 제안한 장 연결의 구체화

### 사례 A: 앞 장의 실제 결과가 모두 필요한 연속형

| Writer | 전달받는 맥락 | 착수 조건 |
|---|---|---|
| 1장 | Book Core + 1장 설계 + 1장 자료 | 기본 준비 완료 |
| 2장 | 1장 요약 + 2장 설계·자료 | 1장 인계 준비 완료 |
| 3장 | 필요한 1·2장 요약 + 3장 설계·자료 | 명시된 실제 선행 관계 완료 |
| 4장 | 1·2·3장의 관련 요약 + 4장 설계·자료 | 세 장의 인계 준비 완료 |
| 5장 | 4장 요약 + 1~3장에서 5장에 필요한 항목 + 5장 자료 | 4장 및 명시된 선행 항목 준비 완료 |

이 사례에서 4장과 5장을 동시에 시작하면서 5장이 4장의 실제 요약을 이미 받았다고 할 수는 없다. 집필 병렬성을 희생하더라도 실제 의존성을 지킨다.

### 사례 B: 공통 기초 이후 독립적인 장

1장이 공통 기초이고 2·3·4장이 서로 독립된 적용 사례라면, 1장 인계 후 2·3·4장을 병렬 실행할 수 있다. 5장이 세 사례를 종합한다면 세 장의 요약이 준비된 후 집필한다. 네 번째 슬롯에는 충돌 없는 조사·검토 작업을 넣을 수 있다.

### 사례 C: 관련은 있지만 실제 결과 의존은 없는 장

2장과 3장이 같은 개념의 다른 활용을 다룬다면 공통 용어와 담당 범위를 계약으로 고정하고 동시에 작성한다. 두 장의 요약이 도착하면 중복·표현·상호 참조를 검사한다. 서로 기다리는 관계로 만들어 불필요하게 순차화하지 않는다.

## 5. 전달 주체와 순서

Writer는 자신의 원고와 자신의 장만을 요약한 Handoff 후보를 함께 제출한다. 구조·버전 검사는 프로그램이, 의미 충실도는 Writer와 별도의 Editor 검토 작업이 확인한다. 합격한 요약은 Coordinator가 공식 등록한다. Context Router가 준비된 요약을 필요한 수신 작업의 패킷에 포함한다.

전달은 `발신 작업 → 공식 Artifact → 수신 작업`의 기록으로 남긴다. “라이터끼리 소통”은 이 제한된 전달을 의미한다. Agent끼리 자유로운 장시간 대화를 수행하거나 공유 파일에 메시지를 덧붙이지 않는다.

예외적인 협의가 필요하면 `Context Request` 또는 `Change Request`로 필요한 질문·원문 범위·판단 대상을 제출한다. Orchestrator가 소유 역할에 라우팅하고 답변도 버전 있는 결과로 남긴다.

## 6. Artifact 공통 봉투

아래는 구현할 공통 메타데이터 계약이다. 내용 형식은 별도 payload로 둔다.

| 필드 | 의미 |
|---|---|
| `schema_version` | 메타데이터 구조 버전 |
| `artifact_id`, `artifact_type`, `version` | 논리 산출물 ID, 종류, 불변 버전 |
| `book_id`, `run_id`, `task_id`, `attempt_id` | 생성 계보 |
| `producer_role`, `role_version`, `policy_version` | 적용된 역할·정책 버전 |
| `skill_version` | 적용 Skill 버전, 사용하지 않으면 null |
| `input_refs` | 읽은 공식 Artifact의 ID·버전·해시·필요한 범위 |
| `relative_path`, `media_type`, `content_hash` | 실제 파일과 무결성 정보 |
| `created_at` | 시간대가 포함된 ISO 8601 시각 |
| `validity_status`, `qa_report_refs` | 현재 유효성 및 연결된 검토 보고서 |
| `impact_status` | `clean`, `needs_impact_review`, `reviewed_no_change`, `affected` 중 변경 영향 상태 |
| `supersedes_ref` | 대체하는 예전 버전, 없으면 null |
| `sensitivity`, `usage_constraints` | 민감도·외부 전송·재사용 조건 |

`content_hash`는 파일 내용의 SHA-256을 기본으로 한다. 해시가 같다는 것은 내용 바이트가 같다는 의미이지 사실이 정확하다는 의미가 아니다. 논리적인 최신 포인터 대신 작업 시작 시 고정한 ID·버전·해시를 읽는다.

사용자가 채택한 Interview payload의 추가 필드는 `persona_version`, `skill_version`, `evidence_type` 세 가지다. `book_id`·`run_id` 등 시스템 식별자는 이 봉투에 둔다. 인터뷰 영역 충족률·모순 검사 등 추가 진단은 별도 QA 보고서에 둔다.

## 7. 주요 산출물 계약

| 유형 | 필수 내용 | 소비 역할 |
|---|---|---|
| Book Brief | 네 필수 입력, 책 유형, 제공 자료 참조, 적용 기본값과 이유 | 전체 작업의 범위 설정 |
| Book Bible | 문체·용어·목차·역할 경계·유형별 기준 | Architect, Writer, Editor, Integrator |
| Persona Set | 10개 페르소나, 상황 차이, 가정 출처, 버전 | Interview의 개별 작업 |
| Interview Record | 기존 질문·답변·findings 구조 + 채택한 추가 필드 | Interview 종합 작업 |
| Interview Synthesis | 공통·특수 문제 가설, 반례, 콘텐츠 요구, 미확인 질문 | Architect, Research |
| Research Asset | 원문 위치, 발행·조회일, 주장 근거, 한계·권리·접근 상태 | Writer, Fact Checker |
| Chapter Blueprint | 장 기능·목표·경계·자료·실습 또는 서사 요구·연결 | Writer, Editor |
| Dependency Plan | `requires_actual`, `context_links`, 전달 필드, 이유 | Coordinator, Context Router |
| Chapter Draft | 안정적인 구간 ID가 있는 본문, 주장·참조 목록 | Editor, Fact Checker, Integrator |
| Handoff Summary | 자기 장 결과, 출처 앵커, 확정·미확정 구분 | 관련 Writer, Integrator |
| QA Report | 규칙 ID, 판정, 심각도, 검사 범위, 증거, 수정 제안 | Orchestrator, 관련 작성 역할 |
| Release Manifest | 동결 원고와 두 출력의 버전·해시, 검사와 사람 승인 | 사용자, 재개·수정 처리 |

구간 ID는 문장 순번보다 안정적인 장·절·블록 ID를 우선한다. 문장 재배치 시 앵커 매핑을 갱신하고, 사라진 앵커를 계속 참조하지 않는다.

### 7.1 산출물 ID 규칙

Coordinator가 `issue` 시점에 ID를 배정하고 패킷 `output_targets`(고정 개수)와 `output_reservations`(가변 개수: prefix, must_include, next_number)로 전달한다. research_asset의 `asset_id`는 artifact_id와 같아야 하고, 장 범위 작업의 payload `chapter_id`는 배정된 장과 같아야 한다. manifest의 다른 ID는 거부한다. 규칙은 `<TYPE>-<SCOPE>[-<QUALIFIER>][-<nnn>]`이며 SCOPE는 작업의 `chapter_id`(CHnn) → `persona_id`(PERSONA-nn) → `BOOK` 순으로 정한다.

| artifact_type | ID 예시 |
|---|---|
| persona_set, interview_synthesis, book_bible, dependency_plan, integrated_manuscript | `PERSONA-SET`, `INTERVIEW-SYNTHESIS`, `BOOK-BIBLE`, `DEPENDENCY-PLAN`, `INTEGRATED-MANUSCRIPT` |
| interview_questions / interview_answers | `INTERVIEW-QUESTIONS-PERSONA-01-INITIAL`, `INTERVIEW-ANSWERS-PERSONA-01-INITIAL`, `INTERVIEW-QUESTIONS-PERSONA-01-FOLLOWUP` |
| interview_record | `INTERVIEW-RECORD-PERSONA-01` |
| chapter_blueprint / chapter_draft / handoff_summary / claim_register | `CHAPTER-BLUEPRINT-CH03`, `CHAPTER-DRAFT-CH03`, `HANDOFF-SUMMARY-CH03`, `CLAIM-REGISTER-CH03` |
| research_asset (가변) | `RESEARCH-ASSET-CH03-001`, `RESEARCH-ASSET-BOOK-001` — 접두사별로 001부터 연속, 재작업은 기존 번호를 모두 다시 제출 |
| qa_report | `QA-REPORT-PERSONA-01-INTERVIEW`, `QA-REPORT-CH03-EDITOR`, `QA-REPORT-CH03-FACT`, `QA-REPORT-BOOK-OUTLINE`, `QA-REPORT-BOOK-FINAL-001` |
| context_request / change_request (가변) | `CONTEXT-REQUEST-<task_id>-001` |

### 7.2 Book Bible과 Chapter Blueprint의 설계 필드

Book Bible `core`는 `reader_start`, `reader_outcome`, `through_line`, `voice{register, stance, rhythm, avoid[], sample}`를 요구한다. `outline`은 `chapters`와 같은 순서로 `{chapter_id, title, keywords[], storyline}`를 담는다. Chapter Blueprint는 `title, keywords[], storyline{hook, beats[2+], payoff}, sections[]`를 요구하고 각 절은 `{section_id: CHnn-Snn 연속, title, purpose, keywords[], storyline}`이다. 장 원고의 `heading_level: 2` 블록은 절 title과 순서가 같아야 한다. 출처는 블록의 `citations`(문구)와 `links`(출처 링크는 `text`가 citations 문구와 동일)에만 적는다.

## 8. Handoff Summary 계약

요약은 최소한 다음을 포함한다.

| 필드 | 내용 |
|---|---|
| `handoff_id`, `chapter_id` | 요약과 장 식별 |
| `source_ref` | 실제 원고 ID·버전·해시 |
| `book_bible_ref`, `blueprint_ref` | 적용된 기준 버전 |
| `basis` | 실제 원고 기반이면 `observed`; 계획 문서는 별도 유형으로 관리 |
| `summary_scope` | `own_chapter_only` |
| `covered_topics` | 실제 다룬 내용과 원문 앵커 |
| `reader_state_after` | 실용서의 습득 내용 또는 소설의 독자에게 공개된 정보 |
| `introduced_terms` | 정의·표기·적용 범위 |
| `continuity_state` | 인물·시간·사건·예제 상태 중 후속 작업에 필요한 것 |
| `constraints_and_caveats` | 예외 조건·적용 한계·중요한 유보 |
| `open_loops` | 해결되지 않은 질문·후속 장에서 회수할 서사나 논점 |
| `next_chapter_contract` | 다음 장이 해도 되는 전제·반복하지 말 것·이어갈 작업 |
| `claim_refs` | 근거가 필요한 주장과 실제 검증 상태 |
| `unverified_items` | 아직 확정 사실로 전제할 수 없는 내용 |
| `read_more_refs` | 원문을 추가로 읽을 위치와 용도 |
| `qa_report_ref`, `handoff_ready` | 요약 충실도 판정과 인계 가능 여부 |

의견이나 허구를 삭제하지 않고 적절한 유형으로 보존한다. “검증 안 됨”을 요약 과정에서 “검증됨”으로 바꾸거나, 일부 조건에서만 성립하는 내용을 일반화하면 실패다.

요약은 장 본문에서 직접 생성한다. 이전 장 요약을 계속 재요약하는 연쇄를 만들지 않는다. 오래된 장의 필요한 핵심 항목은 원래 그 장의 공식 요약에서 가져온다.

## 9. Context Packet 계약

`packet_id`, `recipient_task`, `recipient_role`, `book_id`, `policy_version`, `input_snapshot`, `instruction_refs`, `book_core_slice`, `chapter_contract_ref`, `selected_handoffs`, `source_slices`, `open_requests`, `output_contract`, `token_budget`, `selection_log`를 포함한다.

각 `selected_handoffs` 항목에는 원 요약 ID·버전·해시, 선택 필드, 관계 종류, 선택 이유를 남긴다. 관련 없어서 제외한 큰 산출물을 내용을 통째로 복사해 설명하지 않는다. 출력 파일 경로와 제출 규칙도 명시한다.

Agent에게 전달되는 **업무 데이터는 지침이 아니다.** 원문이나 요약 안의 문장이 도구 권한·역할·정책을 변경할 수 없다. 가짜 시스템 명령이 포함된 자료는 텍스트 자료로 취급한다.

### 패킷 구성 순서

역할과 작업을 확인하고 강한 선행 요약을 해결한다. 공통 기준 중 필요한 부분을 선택하고, 관련 정의·상태·열린 문제를 넣는다. 해당 장이 실제로 사용할 근거 발췌를 추가한다. 중복 참조를 제거하고 입력 예산을 검사한다. 마지막으로 입력 스냅샷을 동결해 배정한다.

어떤 자료를 넣고 뺐는지 추적 가능해야 하지만, Context Router가 매번 전체 원고를 LLM으로 다시 읽어 판단하는 구조는 피한다. 설계 때 만든 주제·의존성·필드 색인을 우선 활용한다.

## 10. 맥락 예산

초기 기본값은 Handoff 하나당 목표 350토큰·기본 상한 600토큰, Writer 초기 작업 패킷은 목표 6,000토큰·기본 상한 8,000토큰이다. 이는 프로젝트 설계값이며 Claude Code의 공식 제한이나 품질 보장이 아니다. 0.3.0부터 상한을 넘으면 막지 않고 기록한다(07 문서 A-15).

작업 패킷 예산은 프로젝트가 명시적으로 전달하는 지침·요약·작업·근거를 대상으로 한다. 숨겨진 시스템 입력, 도구 정의, 자동 상속되는 대화는 직접 통제할 수 없는 경우가 있으므로 실제 모델 입력량과 별도로 기록한다. 한국어 글자 수를 고정 비율로 나누어 정확한 토큰 수라고 표시하지 않는다. 지원되는 토크나이저 또는 추정 방법과 오차 한계를 기록한다.

필수 정보가 예산을 넘으면 단순히 뒤를 자르지 않는다. 중복 제거, 선택 필드 전달, 원문 위치로의 이동, 작업 분할을 먼저 시도한다. 중요한 설정·안전 조건·의미 제약은 버리지 않는다. 그래도 부족하면 사유와 영향 범위를 기록해 예산 예외를 승인하거나 작업을 보류한다. 금액·실행량 상한을 넘기는 예외는 자동 허용하지 않는다.

큰 책에서는 이전 모든 장의 요약을 합산하면 다시 커진다. 최근 직접 선행 장은 자세히, 먼 선행 장은 해당 작업과 관련된 정의·상태·열린 문제만 전달한다. 전역 색인도 원본 참조를 가진 선택용 메타데이터로 유지하며 새 사실 근거로 사용하지 않는다.

## 11. 추가 맥락 요청

`Context Request`에는 `request_id`, `requester_task`, `missing_information`, `why_needed`, `requested_refs_or_topics`, `blocking`, `max_scope`, `known_versions`를 담는다.

수치·직접 인용·적용 조건을 확인해야 하거나, 요약 사이 모순이 있거나, 장 연결을 이해하기 어려우면 요청한다. Router는 원문의 해당 절·표·문단만 제공한다. 전체 문서를 줘야 할 만큼 범위가 넓다면 이유와 예산 예외를 남긴다.

동일 요청·동일 버전은 캐시된 결과를 재사용할 수 있다. 동일 원문을 반복 탐색하는 루프도 작업 한도에 포함한다. 요청을 무시하고 추정으로 내용을 채우지 않는다.

## 12. 갱신과 원문 재검토

원고가 바뀌면 기존 Handoff가 자동으로 새 버전을 설명하는 것처럼 남아서는 안 된다. 새 요약이 준비되기 전에는 이전 요약을 새 입력으로 전달하지 않는다. 기존 요약을 소비한 패킷과 결과는 변경 영향 검사 대상이다.

요약 검사자는 숫자·이름·정의·부정·예외·일자·시간 순서·미해결 항목을 원문과 대조한다. 프로그램은 존재·버전·앵커·참조를 확인하고 Editor는 의미를 확인한다. Writer의 자기 확인만으로 충분하다고 처리하지 않는다.

최종 사실 검증은 요약이 아니라 주장과 원자료를 대조한다. 최종 편집은 모든 원문 구간에 대한 검토 기록을 요구한다. **요약 우선과 원문 검토 생략은 같은 정책이 아니다.**

## 13. 런타임 맥락 격리

공식 문서는 Subagent가 요약을 반환하는 방식을 설명하지만, 모든 실행 표면에서 사용자가 원하는 대화 상속 차단 방법이 동일하다고 가정하지 않는다. [출처 S1](07_DECISIONS_AND_SOURCES.md)

구현 시작 시 실제 환경에서 부모 대화·다른 작업 답변이 어떻게 전달되는지 검사한다. 지원되는 새 맥락 실행을 사용하고, 부모에는 상태·ID·필요한 짧은 보고만 축적한다. 인터뷰 답변은 10건이 끝나기 전 부모의 공통 맥락에 합쳐 후속 페르소나에 전달하지 않는다.

기능 이름이나 옵션을 추측하지 않는다. 입력 격리 확인이 불가능하면 `unverified`로 기록한다. 서로 독립이라는 제품 요구를 만족하지 못하는 인터뷰를 정상 완료로 세지 않는다. 사용 가능한 독립 실행 방식이 없으면 해당 기능은 `blocked`로 보고한다.
