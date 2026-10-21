# 전자책 멀티에이전트 제작 시스템
## Claude Code 구현용 요구사항 패키지 · v1.1

작성일: 2026-10-14 · 언어: 한국어 · 상태: 구현 인계용 명세, 제품 구현 전

이 패키지는 **프로젝트 폴더에서 실행·복구할 수 있는 전자책 제작 워크플로**를 Claude Code가 만들기 위한 문서입니다. 이번 산출물은 요구사항, 설계 계약, 구현 인계 지침과 예시 데이터입니다. 실제 에이전트 설정, Skill 파일, 실행 프로그램, 전자책은 아직 만들지 않았습니다.

## 먼저 읽을 문서

| 문서 | 답하는 질문 |
|---|---|
| [01_PRD.md](01_PRD.md) | 무엇을 만들고, 무엇을 만들지 않으며, 언제 완성인가? |
| [02_ARCHITECTURE_AND_STATE.md](02_ARCHITECTURE_AND_STATE.md) | 누가 실행·통합·저장하고, 중단과 재작업은 어떻게 처리하는가? |
| [03_CONTEXT_AND_ARTIFACT_CONTRACTS.md](03_CONTEXT_AND_ARTIFACT_CONTRACTS.md) | 전체 원고 대신 어떤 요약을 누구에게 전달하는가? |
| [04_AGENT_AND_SKILL_SPECS.md](04_AGENT_AND_SKILL_SPECS.md) | 각 역할의 책임·입출력·도구 사용·두 Skill의 경계는 무엇인가? |
| [05_QUALITY_AND_ACCEPTANCE.md](05_QUALITY_AND_ACCEPTANCE.md) | 사실·실용성·저자 관점·소설의 일관성과 시스템 동작을 어떻게 검증하는가? |
| [06_CLAUDE_HANDOFF.md](06_CLAUDE_HANDOFF.md) | Claude Code에 어떤 지시를 주고 어떤 순서로 구현시키는가? |
| [07_DECISIONS_AND_SOURCES.md](07_DECISIONS_AND_SOURCES.md) | 사용자가 확정한 것, 위임된 기본값, 확인한 기술 근거는 무엇인가? |

예시 데이터는 [examples/book_brief.json](examples/book_brief.json), [examples/policy_baseline.json](examples/policy_baseline.json), [examples/handoff_scenario.json](examples/handoff_scenario.json), [examples/interview_record.json](examples/interview_record.json)에 있습니다. **실행 설정이나 이미 완료된 제작 결과가 아니라 계약을 설명하는 예시**입니다. 마지막 문서 검사는 [08_DOCUMENT_CHECKS.md](08_DOCUMENT_CHECKS.md)에 기록합니다.

## 사용 방법

이 폴더 전체를 구현 대상 프로젝트의 `docs/ebook-workflow/`로 복사합니다. 파일끼리의 상대 경로를 유지합니다. Claude Code에는 `06_CLAUDE_HANDOFF.md`의 실행 지시문을 전달합니다. PRD만 단독으로 전달하기보다 이 패키지를 함께 제공해야 요약 전달, 동시 쓰기, 재시도 규칙이 빠지지 않습니다.

기존 `CLAUDE.md`와 실행 환경 설정은 보존합니다. 이 패키지는 상위 지침을 대체하거나 권한을 확대하는 문서가 아닙니다. 프로젝트 지침 사이에 실제 충돌이 발견되면 Claude Code가 그 문구와 영향을 먼저 보고하도록 합니다.

## 핵심 결정

프로젝트의 공식 상태와 산출물은 로컬 폴더에 저장합니다. Subagent는 각자의 제출 공간만 사용하고, 검증을 통과한 결과를 단일 Coordinator가 공식 결과로 등록합니다. 내용 통합은 Integrator의 책임입니다.

맥락은 **관계가 있는 역할과 장 사이에만, 버전이 있는 요약 패킷으로 전달**합니다. 요약은 원문을 대신하는 사실 근거가 아니며 필요한 경우 원문의 해당 부분을 추가로 읽습니다. 앞 장의 실제 결과가 필요한 작업은 기다리고, 독립적인 작업만 전체 Subagent 최대 8개까지 병렬 실행하고, 그중 Writer는 최대 4개로 제한합니다.

전용 Skill은 `Interview`와 `Research Asset` 두 개입니다. 다른 역할은 기본 지침, 품질 정책, 프로그램 검증 및 지원되는 실행 제한으로 통제합니다.

## 문서 해석 순서

사용자의 최신 명시적 요구사항이 가장 우선합니다. 이 패키지 내부에서는 PRD의 요구사항 ID가 제품 범위를 정하고, 설계·계약·QA 문서가 세부 동작을 정합니다. `policy_baseline.json`의 값은 위임받아 정한 초기 기본값이며 표준이나 정확성 보장이 아닙니다. 기술 문서와 실제 Claude Code 환경이 다르면 런타임의 검증 결과를 근거로 호환성 결정을 기록합니다.

**문서 검사 통과와 제품 시험 통과는 다릅니다.** 제품의 실행·복구·PDF/DOCX 생성 시험은 구현 후에 별도로 수행해야 합니다.
