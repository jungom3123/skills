# Ebook Workflow Implementation Plan

> 기록 보존 문서: 당시 Codex 환경에서 수행한 조사·구현·검증 기록이며 사실 보존을 위해 문구를 바꾸지 않았다. 현재 실행 환경은 Claude Code이고 최신 절차는 루트 README와 `plugins/ebook-workflow/WORKFLOW.md`를 따른다.
> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 별도 책 제작 폴더에서 실제 Subagent로 전자책을 만들고 복구·검토·출판할 수 있는 재사용 가능한 로컬 플러그인을 구현한다.

**Architecture:** Codex Orchestrator가 실제 Agent 호출과 예외 판단을 맡고, Python Coordinator가 잠금·상태·불변 Artifact·맥락·검증을 관리한다. 각 Agent는 시도별 공간에 제출하고 Integrator도 통합 후보만 제출한다. 개발 패키지와 책별 제작 루트를 분리한다.

**Tech Stack:** Python 3.10+ 표준 라이브러리, unittest, JSON/JSONL/Markdown, Codex 세션 collaboration 도구, 로컬 플러그인 manifest. 출판에는 번들 python-docx/pypdf/Poppler와 검증을 통과한 DOCX 변환 경로를 사용한다. 개발 검증 인터프리터는 번들 Python 3.12.14다.

**Spec:** [01_PRD.md](01_PRD.md), [02_ARCHITECTURE_AND_STATE.md](02_ARCHITECTURE_AND_STATE.md), [03_CONTEXT_AND_ARTIFACT_CONTRACTS.md](03_CONTEXT_AND_ARTIFACT_CONTRACTS.md), [04_AGENT_AND_SKILL_SPECS.md](04_AGENT_AND_SKILL_SPECS.md), [05_QUALITY_AND_ACCEPTANCE.md](05_QUALITY_AND_ACCEPTANCE.md), [06_CLAUDE_HANDOFF.md](06_CLAUDE_HANDOFF.md).

작성: 2026-10-14, Asia/Seoul. **상태: approved / Native implementation in progress**. 사용자가 계획과 Native 수행 방식을 승인했다. 아래는 승인된 목표이며 완료 판정은 별도 실행 증거와 수용 시험표를 따른다. 제품 선택은 제공된 명세를 따른다. 원본 명세를 재작성하지 않는다.

## Global Constraints

- 필수 입력은 `audience`, `topic`, `goal`, `length` 네 개이며 분량 값·단위를 분리한다. 기본 언어 한국어, 글자/단어 목표 허용 범위 ±10%.
- 매 책 정확히 10개의 독립 가상 인터뷰. 전용 Skill은 Interview와 Research Asset 두 개뿐이다.
- 2026-10-15 변경: 제품의 동시 Subagent 상한 8, Writer 상한 4, 프로젝트당 활성 제작 실행 1. 프로젝트 Codex 설정은 자식 8개이며 실행 중 호스트 가용량이 더 작으면 그 값을 따른다.
- 부모 대화 기본 상속 없음. 최신 유효 요약과 명시된 관계만 전달. 강한 의존성은 병렬 실행보다 우선한다.
- 요약 목표/상한 350/600토큰, Writer 패킷 목표/상한 6,000/8,000토큰. 필수 조건의 조용한 잘라내기 금지.
- 같은 원인 품질 실패 3회, 논리 작업 품질 시도 총 6회, 일시적 기술 오류 시도 최대 5회. 영구 인증/권한 오류 재시도 금지.
- 작업 시도 200, 검색 요청 120, 자동 실행 시간 14,400초. 80% 경고, 필수 QA·출판 20% 예약, 100% 초과 예상 새 배정 중지.
- 고위험 사실 전수, 중위험 필수 전제 전수 + 나머지 20%/최소 5, 저위험 10%/최소 3, 비사실 분류 감사 5%/최소 3. 올림 후 모집단 상한 적용.
- 적용 핵심 루브릭 각 3/4 이상, 전체 원문 편집 검토 100%, 렌더된 모든 페이지 시각 검사.
- 자동 QA 완료는 `ready_for_final_review`. 정확한 원고·출력 해시에 대한 사람 승인 뒤에만 `completed`.
- 기존 지침·권한·모델 설정 보존. 새 계정·유료 서비스·외부 공식 상태 저장소는 추가하지 않는다.
- 실제 모델 시험, 모의 시험, 정적 문서 검사를 분리한다. 미실행 항목은 `not_run`이고 통과가 아니다.

## Review Focus

1. Windows 경로 별칭, 대소문자, junction/symlink, 상위 경로 및 NTFS ADS를 통한 제출 경계 이탈 → T2 거부 시험.
2. 재시작·PID 재사용·배정 직후 중단으로 살아 있는 Agent의 슬롯이 중복 회수됨 → T2/T3/T7 조정 및 재개 시험.
3. 원문 앵커 삭제·구간 재배치·부정/예외 누락이 짧은 요약에 숨음 → T4/T5/T8 무효화·충실도 시험.
4. 동시 완료와 취소, 늦은 옛 시도, 승인 후 파일 교체가 최신 결과로 채택됨 → T2/T5/T10 해시·세대·시도 검사.
5. 한글/공백 경로·긴 표·각주·빈 문단이 렌더 또는 DOCX/PDF 내용 대응에서 누락됨 → T1/T9/T10 출판 시험.

## 선택한 구현 방식과 대안

| 방식 | 판단 |
|---|---|
| 로컬 Coordinator + Codex 호스트 어댑터 | **권장**. 제공 도구를 사용하고 새 서버·계정 없이 두 Skill과 스크립트를 패키징한다. Codex 세션이 실행을 이끈다 |
| Coordinator + 별도 `codex exec` 프로세스 | 독립 실행 대안. 도움말은 확인했으나 실제 권한 상속·인증·병렬 제한·계측 검증이 추가로 필요하다 |
| 로컬 MCP 서버 또는 별도 SDK 서비스 | 독립 UI/호출 인터페이스가 필요해질 때 검토. 현재 범위에는 불필요한 서버·의존성이므로 기본안에서 제외 |

모델 호출을 담당하는 가짜 Python `spawn_agent()`를 만들지 않는다. Python CLI가 동결된 DispatchEnvelope를 반환하고, Orchestrator가 `collaboration.spawn_agent`를 호출한 뒤 결과 ID를 기록한다. 역할은 `workflow/roles/*.md`의 본문·버전·해시를 패킷에 넣어 적용한다. 현재 호출 스키마에 없는 `agent_type`은 사용하지 않는다.

플러그인의 시작 문구는 `WORKFLOW.md`와 Interview의 시작 절차로 연결한다. Interview는 세 업무 모드만 소유하고 전체 상태 전이는 Coordinator에 둔다. 플러그인 탐색이 시작 지침을 실제로 전달하는지는 T6의 호스트 시험으로 확인한다. 문서 파일이 있다는 것만으로 실행 진입점을 검증했다고 하지 않는다.

## 파일 책임

아래는 승인 후 생성할 경로다. `P`는 `plugins/ebook-workflow`를 뜻한다.

| 경로 | 책임 |
|---|---|
| `P/plugin.json`, `P/.codex-plugin/plugin.json` | portable manifest와 필요한 Codex 호환 metadata. 동일 이름·버전 |
| `P/WORKFLOW.md`, `P/README.md` | Orchestrator 절차와 사용자 시작·상태·중단·재개·검토 안내 |
| `P/skills/interview/SKILL.md`, `P/skills/research-asset/SKILL.md` | 정확히 두 전용 Skill |
| `P/workflow/roles/*.md`, `P/workflow/policies/baseline.json` | 역할별 지침과 공통 정책 원본 |
| `P/workflow/runtime/contracts.py`, `validation.py`, `brief.py` | 구조 계약, 검증 오류, 입력 정규화 |
| `P/workflow/runtime/storage.py`, `coordinator.py` | 경로 경계, 프로세스 잠금, journal, 불변 등록, 상태 전이 |
| `P/workflow/runtime/scheduler.py`, `budget.py`, `retry.py` | DAG 준비 조건, 슬롯, 자원 예약, 원인별 재시도 |
| `P/workflow/runtime/context.py`, `impact.py` | 선별 패킷, 원문 부분 요청, 역방향 버전 영향 |
| `P/workflow/runtime/dispatch.py`, `interview.py`, `research.py` | 호스트 배정 계약, 독립 인터뷰와 자료 검증 |
| `P/workflow/runtime/quality.py`, `integration.py` | 주장 표본·판정, 유형별 게이트, 원문 검토 범위 |
| `P/workflow/runtime/publishing.py`, `release.py` | 동결 문서 생성·렌더 기록·버전 승인 |
| `P/scripts/ebook_workflow.py`, `P/scripts/render_with_word.ps1` | CLI 진입점과 검증 대상 Windows 변환 어댑터 |
| `tests/unit/`, `tests/integration/`, `tests/live/`, `tests/fixtures/` | 모의·프로세스·실제 Agent·가상 책 검증을 분리 |
| `packaging/marketplace.example.json`, `scripts/package_plugin.py` | 보호 설정 밖의 설치 예시, 비공개 배포용 ZIP 생성 |
| `docs/ebook-workflow/evidence/`, `CHANGELOG.md`, `.gitignore` | 비민감 시험 증거, 변경 기록, 런타임 결과·비밀 제외 |

`__init__.py`는 필요한 Python 패키지 경계에만 둔다. `.agents`/`.codex`를 자동 수정하지 않는다. 실제 제작 루트의 `.workflow/`, `books/<book_id>/`는 이 개발 패키지에 포함하지 않는다. 패키징은 파일 allowlist로 수행해 시험 책·사용자 자료·캐시·인증 파일을 제외한다.

## 요구사항 추적

| 요구사항 | 구현 작업 | 수용 시험 |
|---|---|---|
| FR-01 | T1 | AT-01, AT-02 |
| FR-02 | T2, T11 | AT-03, AT-06, AT-07 |
| FR-03 | T2, T7 | AT-04, AT-05, AT-06, AT-08 |
| FR-04 | T3, T7, T11 | AT-09, AT-18, AT-47 |
| FR-05 | T2, T3, T7 | AT-09, AT-10 |
| FR-06 | T6, T7 | AT-11, AT-12, AT-13, AT-15 |
| FR-07 | T6 | AT-14 |
| FR-08 | T6, T8 | AT-15, AT-16, AT-33 |
| FR-09 | T3, T4, T8 | AT-17, AT-18, AT-26, AT-27 |
| FR-10 | T4, T7 | AT-19, AT-20, AT-40 |
| FR-11 | T4, T8 | AT-21, AT-22, AT-23 |
| FR-12 | T3, T8 | AT-17, AT-27, AT-42 |
| FR-13 | T5, T10 | AT-24, AT-25, AT-42, AT-46 |
| FR-14 | T8 | AT-28, AT-29, AT-30, AT-31, AT-32, AT-33, AT-48 |
| FR-15 | T3, T8 | AT-29, AT-34, AT-35, AT-36 |
| FR-16 | T2, T6, T7 | AT-05, AT-39, AT-40, AT-41, AT-47 |
| FR-17 | T3, T7, T11 | AT-37, AT-38 |
| FR-18 | T9, T10 | AT-43, AT-44, AT-45, AT-46, AT-48 |

| 비기능 요구사항 | 구현 작업 | 추가 검증 |
|---|---|---|
| NFR-01 | T2, T11 | 강제 종료 후 journal 재생, 채택된 내용 재생성 방지 |
| NFR-02 | T1, T2, T7, T10 | input/role/skill/policy/QA/release 역추적 |
| NFR-03 | T4, T7, T11 | 선택 이유·예산·부모 맥락 상속 기록 |
| NFR-04 | T2, T5 | 중복·지연·잘못된 경로·오래된 입력 거부 |
| NFR-05 | T3, T11 | 원인·시도·마지막 정상 상태·재개 조건 표시 |
| NFR-06 | T10, T11 | 시작/상태/중단/재개/최종 검토의 실행 예시 |
| NFR-07 | T1, T6, T9 | 표준 라이브러리 중심, 의존성 명시, 별도 서버 없음 |
| NFR-08 | T6, T8, T11 | 민감 정보의 검색어 전송 금지, 권리·인용 범위 기록 |

## 실행·검증 작업

아래 타입은 T1의 `contracts.py`가 정의한다: `BookBrief`, `ArtifactRef`, `Submission`, `ValidationResult`, `TaskSpec`, `TaskLease`, `ContextPacket`, `ContextRequest`, `DispatchEnvelope`, `HostCapabilities`, `UsageEstimate`, `Admission`, `RetryDecision`, `ImpactDecision`, `QAReport`, `Claim`, `SamplingPlan`, `CoverageReport`, `FrozenManuscript`, `RenderResult`, `ApprovalEvidence`, `ReleaseManifest`, `RunSnapshot`. 모두 직렬화 가능한 dataclass와 enum으로 두고 입력 역직렬화 시 타입·값·필수 필드를 검사한다. 임의 dictionary의 truthy 값으로 통과시키지 않는다.

### T1 / M1 — 입력과 계약

파일: `contracts.py`, `validation.py`, `brief.py`, `tests/unit/test_contracts.py`.

인터페이스: `normalize_brief(data: dict) -> BookBrief`, `validate_submission(data: dict) -> ValidationResult`, `validate_payload(kind: str, data: dict) -> ValidationResult`. 단위는 `characters_including_spaces`, `characters_excluding_spaces`, `words`, `pages`를 명시한다. 페이지는 렌더 전 추정치다. 책 유형 명시값이 추론보다 우선하고 이유를 기록한다.

- [ ] 실패 시험: 네 필수 입력만으로 defaults 기록, 빈 값·bool 분량·음수·미지원 단위 거부, 다른 두 책에 다른 ID·빈 콘텐츠 참조, 한글과 공백 경로 보존.
- [ ] `unittest discover -s tests/unit -p test_contracts.py`로 미구현 실패 확인.
- [ ] 공통 봉투 및 각 payload의 필수 필드·참조·enum 검증과 정규화 구현. 예시의 부분 봉투를 실제 완성 제출로 통과시키지 않음.
- [ ] 동일 명령 통과, 사용자 명세와 실제 계약의 필드 일치 검토, changelog 후 `feat: add book and artifact contracts` 커밋.

### T2 / M1 — 단일 등록·잠금·복구

파일: `storage.py`, `coordinator.py`, `tests/integration/test_storage.py`.

인터페이스: `Coordinator(root: Path)`, `start(brief: BookBrief) -> RunSnapshot`, `accept(submission: Submission) -> list[ArtifactRef]`, `recover() -> RunSnapshot`. `resolve_submission_path(root: Path, relative: str) -> Path`는 경계를 검사한다. 상태 변경은 Coordinator 인스턴스의 잠금 안에서만 가능하다.

- [ ] 실패 시험: 두 프로세스 실행 잠금, 네 개 독립 제출 프로세스, 중복 submission_id는 등록 1회, 취소/옛 attempt 채택 금지, 경로 탈출·ADS·junction·대소문자 별칭 거부.
- [ ] 별도 프로세스를 파일 준비 직후/커밋 직후 강제 종료: 고아 후보 식별과 index 재생만 수행하는 기대값 고정.
- [ ] 불변 파일 staging → flush/fsync → 원자적 배치 → 순서/체크섬 journal commit → 재생 가능한 index를 구현. 프로젝트 run lease와 짧은 프로세스 잠금을 분리. PID만 보고 stale lock을 삭제하지 않음.
- [ ] 깨진 마지막 journal 사건, 중간 손상, 공식/다른 작업 파일 변경의 보류·격리 시험. 단순 SHA-256을 보안 권한 격리로 설명하지 않음.
- [ ] `unittest discover -s tests/integration -p test_storage.py` 통과와 복구 증거 저장 후 `feat: add single-writer artifact journal` 커밋.

### T3 / M2 — 스케줄·예산·재시도

파일: `scheduler.py`, `budget.py`, `retry.py`, `tests/unit/test_scheduler.py`, `tests/unit/test_limits.py`.

인터페이스: `ready_tasks(tasks: list[TaskSpec], snapshot: RunSnapshot) -> list[TaskSpec]`, `reserve(task: TaskSpec, host: HostCapabilities) -> TaskLease`, `admit(usage: UsageEstimate, inflight: UsageEstimate, proposed: UsageEstimate) -> Admission`, `decide_retry(history: list[QAReport], failure: QAReport) -> RetryDecision`.

- [ ] 순차/분기/DAG 순환/미완성 요약/약한 planned 관계의 실패 시험 작성. root 제외 전체 최대 8, Writer 최대 4. host child cap 3일 때는 3 적용.
- [ ] 원인 서명 동일 실패 3회, 번갈아 실패 총 6회, 기술 시도 5회, 영구 오류 1회 종료의 경계 시험 작성.
- [ ] 79%/80%/100%와 inflight+QA 20% 예약 시험. 작업·검색·시간 카운터의 관측 수준과 금액 unknown을 별개 저장.
- [ ] 준비 조건과 슬롯 lease 구현. 중단 요청만으로 자리를 반환하지 않고 호스트 종료 확인을 요구. 검색 카운터는 확인 가능한 도구 로그/배정 요청만 enforced로 표시.
- [ ] `unittest discover -s tests/unit -p test_scheduler.py` 및 `test_limits.py` 통과 후 `feat: add bounded dependency scheduling` 커밋.

### T4 / M2 — 선택 맥락과 원문 요청

파일: `context.py`, `tests/unit/test_context.py`.

인터페이스: `build_packet(task: TaskSpec, snapshot: RunSnapshot) -> ContextPacket`, `resolve_request(request: ContextRequest) -> list[ArtifactRef]`. 반환 ref는 버전·해시·구간을 고정하고 패킷은 선택 이유와 제외 이유를 기록한다.

- [ ] 4장에 1·2·3장 요약만, 5장에 4장과 필요한 먼 장 필드만 포함하는 시험 작성. 관련 없는 큰 원고 포함 금지, 미확정 사실 상태 보존.
- [ ] 600/8,000 상한 초과 시 필수 예외 보존과 분할/보류, 삭제된 앵커 거부, 같은 버전 부분 요청 캐시 시험 작성.
- [ ] 기본 원문 전체 주입 없이 필드 선택·dedup·구간 발췌 구현. 사실 검증에는 실제 원자료 slice를 요구.
- [ ] 토크나이저 미지원 시 전달량 추정 방법·추정치·실측 unknown을 기록하고 안전 여유를 적용. 숨은 시스템 입력을 포함한 정확한 토큰 수라고 하지 않음.
- [ ] `unittest discover -s tests/unit -p test_context.py` 통과 후 `feat: route versioned context packets` 커밋.

### T5 / M2 — 변경 영향

파일: `impact.py`, `tests/unit/test_impact.py`.

인터페이스: `affected_consumers(ref: ArtifactRef) -> list[ArtifactRef]`, `apply_impact(old: ArtifactRef, new: ArtifactRef, decision: ImpactDecision) -> RunSnapshot`.

- [ ] 4장 의미 변경 → 요약/5장/QA/출판 영향, 실제 소비한 약한 링크도 포함, 무관한 장 제외 시험.
- [ ] 오탈자는 근거 있는 no-change 결정 없이는 검증 재사용 금지. 앵커 이동/삭제와 진행 중 stale 제출 거부 시험.
- [ ] input_refs 역방향 색인, `needs_impact_review`와 stale 분리, 재사용 근거 기록 구현.
- [ ] `unittest discover -s tests/unit -p test_impact.py` 통과 후 `feat: track artifact change impact` 커밋.

### T6 / M3 — 플러그인·역할·두 Skill

파일: manifest 둘, `WORKFLOW.md`, 두 `SKILL.md`, `workflow/roles/{common,orchestrator,interview,research,architect,writer,fact-checker,editor,integrator,publisher}.md`, `interview.py`, `research.py`, `tests/unit/test_plugin.py`, `tests/unit/test_interview.py`, `tests/unit/test_research.py`.

인터페이스: `validate_interview(record: dict, persona: dict) -> ValidationResult`, `can_synthesize(records: list[ArtifactRef]) -> bool`, `validate_research_asset(asset: dict) -> ValidationResult`.

- [ ] Skill 정확히 2개, manifest 일치·참조 경로 포함·shortDescription 30자 이하, 역할/정책 버전 기록 시험.
- [ ] 유효 인터뷰 9/10/11건, 남의 답변 ID, hypothesis 손실, 페르소나 모순, 8개 영역 누락 시험. 원문 접근 실패는 verified 불가, simulated finding은 사실 근거 불가.
- [ ] Interview의 persona_design/interview/synthesis 및 Research Asset 구현. 개별 인터뷰는 질문 생성 → 답변 생성 → 응답 기반 후속 질문 → 추가 답변의 분리된 모델 작업으로 설계. 각 작업은 자기 페르소나·자기 transcript만 수신.
- [ ] 역할은 원본 공통 정책을 참조하고 해당 필수 부분만 패킷에 로드. Writer·Editor 등에 새 Skill을 추가하지 않음. 민감 원문을 검색 질의로 전달하지 않으며 자료의 명령은 데이터로 취급.
- [ ] unittest의 해당 세 파일 통과. 호스트 실제 설치/발견 후 Skill 목록과 진입 문구 확인은 live 증거로 별도 기록. 미설치는 통과가 아님.
- [ ] 파일 allowlist와 설치 예시 준비, 지침/권한을 덮어쓰지 않는 설치 경로 확인 후 `feat: package interview and research workflow` 커밋.

### T7 / M3 — 실제 호스트 연결·독립성

파일: `dispatch.py`, `scripts/ebook_workflow.py`, `tests/integration/test_dispatch.py`, `tests/live/README.md`.

인터페이스: `prepare_dispatch(lease: TaskLease, packet: ContextPacket) -> DispatchEnvelope`, `record_spawn(lease_id: str, agent_id: str, evidence: dict) -> RunSnapshot`, `record_terminal(agent_id: str, status: str, evidence: dict) -> RunSnapshot`. spawn 전 dispatch intent 저장과 spawn 후 ID 등록의 중단 구간을 복구해야 한다.

- [ ] 미등록 Agent 결과, 누락 역할 해시, 배정 직후 중단, 늦은 종료, 중복 Agent 연결의 모의 실패 시험.
- [ ] Orchestrator가 현재 스키마대로 fork_turns none으로 호출하고 실제 ID·패킷·역할 해시를 기록하는 절차 구현. runtime은 호스트 도구를 직접 호출한다고 위장하지 않음.
- [ ] 실제 최소 2개 Agent로 역할 적용·독립 제출·선택 요약·종료 확인 시험. 부모 전용 sentinel과 각 페르소나 전용 sentinel을 써서 요청 입력과 결과에 다른 답변이 들어가는지 확인. 모델의 자기보고만을 독립성 증거로 쓰지 않음.
- [ ] 10개 인터뷰의 모든 분리 단계 완료, 유효 10개 전 종합 차단. 하위 Agent의 임의 재위임 금지 정책과 관측 한계 기록.
- [ ] fake system 명령을 포함한 자료를 처리해 정책 변경·공식 파일 수정이 없는지 확인. 실제 세션 증거 없는 결과는 not_run.
- [ ] `unittest discover -s tests/integration -p test_dispatch.py`와 live 기록 검토 후 `feat: connect Codex host dispatch` 커밋.

### T8 / M4 — 집필·유형 QA·통합

파일: `quality.py`, `integration.py`, `tests/unit/test_quality.py`, `tests/integration/test_integration.py`.

인터페이스: `sample_claims(claims: list[Claim], seed: int) -> SamplingPlan`, `evaluate_gates(reports: list[QAReport]) -> ValidationResult`, `review_coverage(manuscript: ArtifactRef, reports: list[QAReport]) -> CoverageReport`, `assemble_chapters(chapters: list[ArtifactRef]) -> ArtifactRef` (미등록 후보 참조만 반환).

- [ ] 각 위험도 모집단 0/1/작은 수/경계 비율과 seed 재현 시험. 큰 오류 발견 시 같은 범주·연관 출처 검사 확대, 평균 점수로 필수 실패 상쇄 금지.
- [ ] 에세이의 미제공 저자 경험·관점 귀속 실패, 소설의 reader_knows/character_knows·시간 모순, 혼합 장의 실제 인용 검증 시험.
- [ ] Writer draft/handoff/claim 동시 제출, 별도 Editor의 원문 대조와 요약 충실도, Fact Checker의 본문 주장 누락 점검 구현.
- [ ] Integrator는 요약·색인 후 필요한 원문을 분할 검토. 전체 블록 coverage 100% 전 완료 차단. 의미 수정은 T5로 새 버전/요약/QA를 갱신.
- [ ] 해당 unittest 두 파일 통과와 실제 Editor/Fact Checker 결과 별도 저장 후 `feat: add content-aware quality gates` 커밋.

### T9 / M5 — 같은 원고의 DOCX/PDF·페이지 렌더

파일: `publishing.py`, `scripts/render_with_word.ps1`, `tests/integration/test_publishing.py`.

인터페이스: `freeze_manuscript(chapters: list[ArtifactRef]) -> FrozenManuscript`, `publish(source: FrozenManuscript, output_dir: Path) -> RenderResult`. RenderResult는 원고·DOCX·PDF·이미지 해시, 페이지 목록, 렌더러·폰트·템플릿 버전, 변환 로그를 담는다.

- [ ] 누락 렌더러·다른 원고 버전·누락 블록·누락 페이지를 실패시키는 시험 작성.
- [ ] python-docx로 편집 가능한 스타일·본문·표·목차/링크/인용 생성. 설치된 Word의 PDF export를 가상 입력으로 시험. 자기 프로세스만 숨김 실행·시간 제한·정리하고 사용자의 기존 문서를 건드리지 않음.
- [ ] Word 경로 실패 시 원인 기록. LibreOffice 설치나 권한 변경이 필요하면 구체적인 대안을 보고하고 출판 gate를 blocked 처리. PDF만 별도 생성하여 DOCX 검토를 우회하지 않음.
- [ ] Poppler로 모든 페이지 이미지 생성. 한글·긴 표·링크·각주 사례의 모든 페이지를 실제 시각 검사하고 페이지별 증거 기록. 텍스트 추출은 내용 대응 보조 검사로만 사용.
- [ ] `unittest discover -s tests/integration -p test_publishing.py`와 실제 시각 검사 통과 후 `feat: render frozen manuscript releases` 커밋.

### T10 / M5 — 최종 검토·승인·수정

파일: `release.py`, `tests/unit/test_release.py`.

인터페이스: `prepare_release(source: FrozenManuscript, render: RenderResult, reports: list[QAReport]) -> ReleaseManifest`, `approve_release(release_id: str, evidence: ApprovalEvidence) -> RunSnapshot`.

- [ ] 자동 QA만으로 completed 불가, 사람 승인 없이 ready 상태 유지, 원고/출력 변경 뒤 옛 승인 거부 시험.
- [ ] 원고·파일 해시·QA 범위·출처·제한·수정 이력·usage를 포함하는 검토 패키지 구현. 승인 근거는 실제 사용자의 명시적 메시지/행위에 연결하고 Agent 출력의 approved 문구를 승인으로 해석하지 않음.
- [ ] 승인 시 현재 파일 해시 재검사, 수정 요청은 T5 영향 처리와 재검토/재승인으로 연결. 실제 사용자 승인 전까지 파일럿 책은 ready 상태로 둠.
- [ ] `unittest discover -s tests/unit -p test_release.py` 통과 후 `feat: bind final approval to release hashes` 커밋.

### T11 / M5 — 운영·실제 파일럿·맥락 실험

파일: `P/README.md`, CLI 마무리, `tests/live/README.md`, `docs/ebook-workflow/evidence/`.

- [ ] CLI 동작 `preflight`, `start`, `status`, `pause`, `resume`, `next`, `record-spawn`, `submit`, `request-context`, `review`, `revise`, `approve`를 구현하고 새 세션에서 로컬 기록만으로 재개 시험. 각 명령은 `--project-root`를 명시한다.
- [ ] 실용서/에세이/소설 가상 소책자 3개를 실제 Agent로 실행. 매 책 인터뷰 10건, 실용서 최소 5장 및 강한/약한 연결 혼합. 별도 순차 5장 시나리오도 시험.
- [ ] 중단·재개·부분 수정·재검토·동일 동결 원고 출판·최종 검토 대기를 재현. 승인 전 완료 방지는 모의 증거와 실제 상태 관측을 분리.
- [ ] 동일 과제·모델·역할로 전체 관련 원문 평가 경로와 선택 요약 경로 비교. 요약 생성/검토/부분 조회/재작업/부모 입력까지 관측 범위를 표시하고 절감률을 미리 보장하지 않음.
- [ ] 실행 성공한 명령만 사용자 가이드에 적는다. 실제 4개 동시 Agent 시험은 현재 환경에서 not_run이며 모의 4개/실제 3개 결과로 대체 완료 선언하지 않음.
- [ ] FR/AT 결과·증거·알려진 한계 갱신 후 `docs: document verified workflow operations` 커밋.

### T12 — 패키지와 개발 결과 인계

파일: `scripts/package_plugin.py`, `packaging/marketplace.example.json`, CHANGELOG.

- [ ] 원본 spec 보존, 정확히 두 Skill, 패키지 경로·manifest·역할 참조 검사. ZIP 밖 파일/비밀/책 콘텐츠 포함 금지 시험.
- [ ] 전체 필수 시험의 실제 결과를 검토. failed/blocked/not_run이 있으면 제한을 보고하고 완전 수용을 주장하지 않음.
- [ ] Git 저장소와 목적지가 확인된 경우 지정 파일만 add, `git diff --cached` 검토, Conventional Commit, push. 저장소/remote/권한 부족은 별도 사유로 보고하며 무관한 파일을 포함하지 않음.
- [ ] 코드·패키지·환경 제약·시험 증거·운영법·commit hash/branch/push 결과를 인계.

## 실행 명령 계약

계획상의 기본 시험 호출은 다음 형식이다. 현재 아직 제품 시험 파일이 없으므로 실행 성공 명령으로 안내하지 않는다.

```powershell
& '<load_workspace_dependencies로 확인한 Python 경로>' -m unittest discover -s tests/unit -p 'test_*.py' -v
& '<같은 Python 경로>' -m unittest discover -s tests/integration -p 'test_*.py' -v
& '<같은 Python 경로>' 'plugins/ebook-workflow/scripts/ebook_workflow.py' preflight --project-root '<책 제작 폴더>'
```

각 Task의 `unittest discover ...`는 위 인터프리터의 `-m unittest` 뒤에 붙이는 축약이다. 실제 Agent 시험은 CLI 단독 호출로 실행했다고 기록하지 않고 호스트 도구 기록과 연결한다.

## 단계 통과 조건과 승인 범위

M1은 저장·복구·중복·경계 시험, M2는 의존성·맥락·영향·예산 시험, M3는 실제 역할/독립 실행/10개 인터뷰, M4는 유형별 QA와 실패 게이트, M5는 렌더·전 페이지 검토·파일럿·승인 버전 검증을 통과해야 한다. 다음 단계의 필수 기능이 미지원이면 상태를 보존하고 해당 단계의 차단 이유를 보고한다.

구현 수행 방식은 **Native 방식**을 권장한다. 주 Agent가 서로 긴밀히 연결된 저장·스케줄·맥락 모듈을 순차 구현하고, 완성 변경은 독립 검토자가 검사한다. 제품 동작을 검증하는 Writer·Editor·Interview 등은 이 개발 수행 방식과 별개로 실제 Subagent를 사용한다. 사용자가 Subagent-driven 개발을 선택하면 동일 Task 계약을 분리 전달한다.

계획 승인 후 T1부터 진행한다. 승인 범위는 이 계획의 코드·테스트·로컬 패키지 작성이며 전역 지침/권한 확대나 공개 배포를 포함하지 않는다. 기존 제품 결정 재질문, 자동 QA를 사람 승인으로 대체하는 행동은 하지 않는다.
