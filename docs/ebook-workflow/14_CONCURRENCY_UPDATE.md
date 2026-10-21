# 동시 실행 상한 변경 — 2026-10-15

> 기록 보존 문서: 당시 Codex 환경에서 수행한 조사·구현·검증 기록이며 사실 보존을 위해 문구를 바꾸지 않았다. 현재 실행 환경은 Claude Code이고 최신 절차는 루트 README와 `plugins/ebook-workflow/WORKFLOW.md`를 따른다.
사용자 요청에 따라 플러그인 0.1.1은 **전체 Subagent 최대 8개, 그중 Writer 최대 4개**를 허용한다. 주 Orchestrator는 제외하며 다른 역할에 고정된 4개 제한은 없다. Writer 4개+다른 역할 4개 또는 비Writer 8개가 가능하다.

## 적용 범위

- 런타임 정책: `plugins/ebook-workflow/workflow/policies/baseline.json`, `POLICY-BASELINE-1.1`.
- 프로젝트 Codex 설정: `.codex/config.toml`의 `[agents] max_concurrent_threads_per_session = 8`.
- 배정: 모든 역할의 intent/spawned/interrupt_requested 예약을 전체 상한에 포함하고, 같은 상태의 writer만 별도로 4개까지 허용한다. 취소 요청만으로 슬롯을 반환하지 않는다.
- 스케줄러: Writer 상한이 찼으면 준비된 Editor·Research 등 다른 역할을 선택한다.
- 호스트: dispatch에 확인한 `host_child_capacity`를 반드시 전달한다. 실제 상한은 정책 8개와 호스트 가용량 중 작은 값이다. `next`에도 실제 가용량을 전달할 수 있다.
- 기존 실행: 다른 책의 고정된 정책을 자동으로 확대하지 않는다. 사용자가 확인한 `BOOK-LIVE-DESK-NOTES` 실행만 이번 요청에 따라 8/4로 갱신하고 journal에 이전/이후 값과 이유를 남겼다. 산출물 해시와 blocked 상태는 보존했다.

전역 `config.toml`과 `AGENTS.md`는 변경 전후 SHA-256이 동일하다. 프로젝트 설정에는 동시 실행 키 하나만 추가했으며 샌드박스·승인·모델·도구 권한을 변경하지 않았다.

`agents.max_concurrent_threads_per_session`이 주 스레드를 제외한 자식 동시 수라는 점은 [공식 구성 참조](https://learn.chatgpt.com/docs/config-file/config-reference)에서 확인했다. 프로젝트 TOML 구문 검사와 설치된 CLI의 `features list`는 통과했다. `codex features`는 `--strict-config`를 지원하지 않아 해당 조합으로 검증했다고 기록하지 않는다.

## 검증과 제한

[새 회귀 시험](evidence/concurrency-8-writer-4-tests.json)은 전체 8개/9번째 차단, Writer 4개/5번째 차단, 비Writer 8개, 더 큰 호스트의 정책 우회 방지, 더 작은 호스트 우선, 취소·종료·intent의 슬롯 유지, 같은 예약 재시도의 중복 계수 방지, Writer 포화 시 다른 역할 배정, 기존 더 낮은 정책 보존을 검사한다.

[설정 및 기존 실행 갱신 증거](evidence/concurrency-config-update.json)는 새 정책·프로젝트 설정·원본 해시 보존 결과를 담는다. 이 시험은 프로그램 검증이며 실제 모델 8개를 동시에 실행한 결과가 아니다.

현재 채팅에서 제공된 호스트 슬롯이나 이전 `agent thread limit reached` 오류가 설정 파일 변경으로 즉시 해소됐다고 주장하지 않는다. 새 세션에서 실제 가용량을 확인해야 하며, **8개 실제 동시 실행은 not_run**이다. 이전 0.1.0 실행 증거와 정적 검사 해시는 당시 기록으로 유지한다. AT-09의 이전 통과 판정을 새 8/4 수용의 통과로 재사용하지 않는다.

## 페르소나·인터뷰 읽기

로컬 `tmp/live-ten-interviews/review/README.md`에서 읽기용 모음과 원본 JSON 링크를 볼 수 있다. `personas.md`는 생성된 페르소나 10명이고, `PERSONA-DESK-01.md`~`PERSONA-DESK-04.md`는 완료된 인터뷰 4건의 문답·findings다. 1~3번은 Editor QA 통과, 4번은 QA 미실행이다. 5번은 첫 질문 단계만 끝났고 6~10번은 인터뷰 미실행이다.

읽기용 파일은 채택된 원본의 SHA-256을 확인한 뒤 기계적으로 변환했다. 영어 원문을 번역·재생성하지 않았다. 원본과 읽기용 데이터는 Git과 플러그인 ZIP에 포함하지 않는다.
