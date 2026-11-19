# 문서 패키지 검사 기록

> 기록 보존 문서: 당시 Codex 환경에서 수행한 조사·구현·검증 기록이며 사실 보존을 위해 문구를 바꾸지 않았다. 현재 실행 환경은 Claude Code이고 최신 절차는 루트 README와 `plugins/ebook-workflow/WORKFLOW.md`를 따른다.
> 이 문서는 0.1.0 시점의 기록이다. 2026-10-15의 전체 8개·Writer 4개 변경 및 이후 검증은 [14_CONCURRENCY_UPDATE.md](14_CONCURRENCY_UPDATE.md)를 따른다.

검사일: 2026-10-14 · 대상: 요구사항 문서와 정적 예시 데이터

## 결과

문서·예시 데이터에 대해 **32개의 정적 검사 항목을 통과**했다. 이 기록은 제품의 48개 수용 시험을 수행했다는 의미가 아니다. 실제 워크플로, Subagent, 두 Skill, DOCX/PDF 결과는 아직 구현하거나 실행하지 않았다.

## 검사한 범위

UTF-8 파일 읽기, 빈 파일·미완성 표시 확인, 상대 링크, Markdown 코드 블록·표의 구조, 제외 요청된 서비스 명칭과 관련 구현 요소의 부재를 확인했다. 실제 `AGENTS.md`나 `SKILL.md` 설정 파일 또는 제품 코드를 이 패키지에 생성하지 않았음을 확인했다.

PRD의 18개 기능 요구사항과 48개 수용 시험 ID가 고유하며, 모든 기능 요구사항이 수용 시험에서 참조되는지 확인했다. 네 예시 JSON의 파싱, 가상 예시 표시, 고정 인원·병렬 상한·재시도 값, 인터뷰 답변 참조와 가설 표시를 확인했다.

요약 전달 예시에서는 원문·요약의 SHA-256, Artifact ID·버전·해시 참조, 원문 앵커, 선택한 요약 필드의 존재를 확인했다. 연속형·분기형 의존성의 비순환성, 의도적으로 잘못 만든 순환형 사례의 순환 존재, 4장의 선행 요약 세 개와 5장의 선택적 패킷 구성을 검사했다.

## 별도로 수행하지 않은 검사

사용자 Codex 환경에서의 실제 역할 설정 로딩, 도구·파일 접근 강제 제한, 실제 맥락 상속, 실제 Subagent 동시 실행, 작업 중단·재개, 모델 사용량·금액, 실제 인터뷰·조사·집필, 문서 렌더·출판은 시험하지 않았다.

예시 JSON의 `handoff_ready`는 정적 시험 시나리오의 가정이다. 실제 생성 원고가 의미 검토를 통과했다는 주장이 아니다. 전체 원문 대비 비용 절감률도 측정하지 않았다.

## 문서 간 정합성 검토

최신 사용자 결정에 맞춰 프로젝트 파일 중심 관리, 독립 제출과 단일 등록, 관련 작업만의 요약 전달, 전역 4개 상한, 10개 독립 인터뷰, 전용 Skill 두 개, 유형별 QA, 최종 사용자 승인, 동일 동결 원고의 DOCX/PDF 출력을 확인했다.

강한 선행 결과와 병렬 집필이 충돌할 경우 의존성을 우선한다. 원고·요약·근거·판정의 버전을 연결하고, 요약이 사실 근거를 대신하지 않도록 했다. 기술적으로 지원되지 않는 기능과 문서상의 운영 정책을 구분했다.

예시 재생성을 두 번 반복해도 문서와 예시의 내용이 변하지 않는지도 별도로 확인했다. 중복 문단과 중복 계약 행은 제거한 후 재검사했다.

## 검사 항목별 결과

| 항목 | 결과 |
|---|---|
| `utf8_and_nonempty` | 통과 |
| `removed_out_of_scope_service_references` | 통과 |
| `no_live_agent_or_skill_implementation_files` | 통과 |
| `no_unresolved_authoring_markers` | 통과 |
| `relative_document_links` | 통과 |
| `balanced_markdown_fences` | 통과 |
| `no_duplicate_document_blocks` | 통과 |
| `markdown_table_column_counts` | 통과 |
| `prd_has_18_unique_functional_requirements` | 통과 |
| `acceptance_has_48_unique_cases` | 통과 |
| `all_functional_requirements_have_acceptance_links` | 통과 |
| `all_examples_are_marked_example_only` | 통과 |
| `user_fixed_counts_10_and_4` | 통과 |
| `retry_limits_consistent` | 통과 |
| `outputs_and_human_approval` | 통과 |
| `four_book_inputs_exist` | 통과 |
| `interview_evidence_turn_refs_exist` | 통과 |
| `interview_provenance_preserved` | 통과 |
| `interview_added_versions_present` | 통과 |
| `fixture_source_hashes_match_content` | 통과 |
| `fixture_handoff_hashes_match_payloads` | 통과 |
| `fixture_artifact_refs_and_versions_resolve` | 통과 |
| `fixture_source_anchors_exist` | 통과 |
| `sequential_example_dag_and_initial_ready` | 통과 |
| `chapter4_waits_for_1_2_3` | 통과 |
| `branching_example_exposes_three_parallel_tasks` | 통과 |
| `cycle_example_is_actually_cyclic` | 통과 |
| `chapter4_packet_contains_exact_required_summaries` | 통과 |
| `chapter5_selective_packet_not_all_prior_summaries` | 통과 |
| `context_selected_fields_exist` | 통과 |
| `no_full_manuscript_in_default_example_packets` | 통과 |
| `doc_constraints_preserve_existing_environment` | 통과 |

파일을 수정하면 링크·예시 참조·해시와 관련 요구사항의 정합성을 다시 확인해야 한다. 제품 검증은 [05_QUALITY_AND_ACCEPTANCE.md](05_QUALITY_AND_ACCEPTANCE.md)의 실제 실행 기록으로 별도 입증한다.
