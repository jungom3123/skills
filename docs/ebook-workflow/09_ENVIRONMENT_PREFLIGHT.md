# M0 환경 점검 — 2026-10-14

> 기록 보존 문서: 당시 Codex 환경에서 수행한 조사·구현·검증 기록이며 사실 보존을 위해 문구를 바꾸지 않았다. 현재 실행 환경은 Claude Code이고 최신 절차는 루트 README와 `plugins/ebook-workflow/WORKFLOW.md`를 따른다.
> 이 문서는 0.1.0 시점의 기록이다. 2026-10-15의 전체 8개·Writer 4개 변경 및 이후 검증은 [14_CONCURRENCY_UPDATE.md](14_CONCURRENCY_UPDATE.md)를 따른다.

상태: **읽기 전용 환경 조사 완료, 구현 계획 검토 대기**. 실제 제품 및 수용 시험은 아직 실행하지 않았다. 날짜 기준은 Asia/Seoul이다.

## 범위와 기존 지침

개발 루트는 `C:\Users\pwns3\Desktop\vibe coding\write-workflow`다. 최초 파일은 Markdown 9개와 예시 JSON 4개다. 구현 코드, 프로젝트별 AGENTS.md, 프로젝트별 `.codex`/`.agents` 설정은 발견되지 않았다. 경로상 상위 AGENTS.md 후보를 확인했고, 전역 `C:\Users\pwns3\.codex\AGENTS.md`가 적용된다. 사용자가 제공한 지침과 일치한다.

`06_CODEX_HANDOFF.md`와 README의 순서에 따라 PRD, 구조, 계약, 역할, QA, 결정, 문서 검사 기록을 읽었다. 원본 문서의 검사 통과 기록은 이번 환경의 제품 검증 결과로 재사용하지 않는다. 기존 문서와 전역 지침·권한 설정은 변경하지 않는다.

산출물은 재사용 가능한 워크플로 플러그인이다. 실제 책의 제작 루트는 실행 시 별도로 지정한다. 개발 폴더에 실제 저자 자료나 출판용 책을 자동 생성하지 않는다. 가상 시험 자료만 개발 프로젝트의 테스트 공간에 둔다.

## 확인 결과

| 항목 | 관측 결과 | 판정과 구현 영향 |
|---|---|---|
| Git 상태·브랜치 | 두 명령 모두 `fatal: not a git repository` | 저장소·브랜치·remote 없음. 현 단계 commit/push 불가. remote를 임의 생성하거나 선택하지 않음 |
| Codex CLI | `codex-cli 0.162.0-alpha.17.2` | CLI 버전이며 데스크톱 UI 버전과 동일하다고 주장하지 않음 |
| CLI 기능 | `plugin add`, `plugin marketplace`, `exec --json`, `--output-schema`, `--ephemeral` 도움말 확인 | 명령 존재 확인. 플러그인 설치나 별도 모델 세션 실행은 미실시 |
| 현재 Agent 인터페이스 | `collaboration.spawn_agent`, `followup_task`, `send_message`, `list_agents`, `interrupt_agent`, `wait_agent` | 실제 제공 도구 계약 확인. Python 라이브러리 API가 아님 |
| 컨텍스트 상속 | `spawn_agent`에 `fork_turns: "none"` 지원 | 지원됨. 실제 부모·타 인터뷰 정보 비전달 시험은 `not_run` |
| 역할 자동 로딩 | 현재 spawn 스키마에 `agent_type` 없음 | 역할명만 지정해 설정이 로딩된다고 가정하지 않음. 버전·해시가 있는 역할 본문을 명시적으로 전달하는 어댑터 계획 |
| 동시 실행 | 현재 팀 전체 4슬롯, 부모 포함 | 이 환경의 자식 실행 한도는 3. 제품 상한 4를 유지하며 `min(4, host_child_capacity)` 적용 |
| Agent 종료 | interrupt/list 지원, close 도구 없음 | 중단 요청과 실제 종료를 구분. 종료 확인 전 슬롯 반환 금지 |
| 권한 | 현재 세션 `workspace-write`, `auto_review`, 네트워크 제한 | 전역 파일은 `approval_policy=on-request`; 활성 세션 정책이 실제 실행 기준. 둘 다 변경하지 않음 |
| 역할별 도구·파일 경계 | 현재 spawn 인수로 개별 allowlist/읽기 전용 샌드박스 지정 불가 | `policy_and_detection` 설계. 프롬프트를 OS 접근 제어라고 설명하지 않음 |
| 파일시스템 | .NET DriveInfo로 C: NTFS 확인 | 실제 원자적 교체·복구 시험은 미실시. CIM 조회는 접근 거부였으며 권한 확대 없이 다른 읽기 API로 확인 |
| Python | PATH Python 3.10.0, 번들 Python 3.12.14 | 개발 검증은 번들 3.12.14 우선. 핵심 런타임은 Python 3.10+ 표준 라이브러리 계획 |
| 다른 실행 도구 | Node 24.13.0, Git 2.55.0.windows.2, rg | 설치됨 |
| 번들 문서 라이브러리 | `docx`, `pypdf`, `reportlab` 모듈 발견 | 검색 가능한 모듈 존재만 확인. 출판 실행 성공은 아직 미검증 |
| 추가 Python 모듈 | 번들에 `pytest`, `jsonschema`, `tiktoken`, `mcp`, `fitz` 없음 | core는 unittest/표준 라이브러리로 검증. 없는 의존성을 기본 설치됨으로 취급하지 않음 |
| PDF 렌더 | 번들 `pdftoppm.exe` 발견 | 페이지 렌더 실행은 미실시 |
| DOCX 렌더 | PATH와 일반 설치 경로에 LibreOffice 없음. 번들 `render_docx.py`는 Windows에서 soffice 필요 | 기본 렌더 경로 사용 불가. 실제 출판 수용에는 대체 경로 검증 필요 |
| 대체 렌더 후보 | `C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE` 존재 | Word 변환 어댑터 후보. COM 활성화·PDF 내보내기 성공은 `unverified` |
| 한글 글꼴 | `C:\Windows\Fonts\malgun.ttf` 존재 | 글리프/표/링크와 사용 조건은 출판 단계 확인. 파일 자체를 패키지에 배포하지 않음 |
| 사용량 | 호스트 도구 스키마만으로 책별 실제 토큰·요율 확보 못함 | 호출/전달량/시간은 별도 기록. 금액과 절감률은 `unknown` |

## 선택한 실행 경계

권장안은 **로컬 Python Coordinator + 현재 Codex 세션의 Orchestrator + 실제 Subagent**다. Coordinator는 다음 작업과 입력 패킷을 만들고, Orchestrator가 호스트 도구를 직접 호출한다. Agent ID, 시도, 역할 해시, 전달 패킷 해시, 시작·종료 사건을 로컬 기록에 연결한다. 세션 중단 후에는 기록과 실제 Agent 상태를 대조한 뒤 재개한다.

이 연결은 Python에서 호스트 도구를 임의로 import하는 자동화가 아니다. Codex 세션이 수행하는 명시적인 어댑터 절차다. Codex 없이 Python 명령 하나만으로 모델 작업까지 무인 실행하는 기능은 v1 완료 주장에 포함하지 않는다. 세션 도구가 없으면 해당 실행을 차단한다. `codex exec`는 도움말로 확인한 대안이지만 추가 세션의 상속·권한·계측·비용을 검증하기 전 기본 경로로 사용하지 않는다.

플러그인은 두 Skill과 런타임·역할·운영 문서를 묶는다. 주 진입 문구와 Interview Skill의 시작 절차가 `WORKFLOW.md`를 안내한다. 별도 Orchestrator Skill을 추가하지 않는다. 기본안에 새 MCP 서버·원격 서비스는 필요하지 않다.

## 통제 수준과 차단 조건

| 통제 | 현재 수준 | 구현 후 입증해야 할 사항 |
|---|---|---|
| 호스트 샌드박스 | `enforced` — 활성 세션 정책 | 변경 없이 사용 |
| 역할별 도구 비노출/OS 파일 격리 | `unsupported` — 현재 spawn 인터페이스 | 필요하다면 별도 호환성 결정. 지원한다고 선언하지 않음 |
| 역할의 입력·쓰기 범위 | 현재 미구현, 목표 `policy_and_detection` | 패킷 범위, 공식 파일·다른 시도 변경 감지, 격리, 정상 채택 금지 |
| 단일 등록·잠금·상태 전이 | `unverified` | M1 충돌·중단 시험 후 해당 프로그램 경계만 `enforced`로 기록 |
| 독립 인터뷰 | `unverified` | M3의 실제 별도 컨텍스트·sentinel 시험 필요 |
| PDF/DOCX 전 페이지 검토 | `unverified` | 변환·렌더·모든 페이지 시각 검토 기록 필요 |

같은 OS 권한을 가진 Agent에 대한 악의적 변조 방지나 운영체제 보안 격리를 해시 검사만으로 보장하지 않는다. 정책 위반을 감지하면 공식 채택을 중지하고 영향을 격리한다. 부모 대화가 전달되거나 타 인터뷰 응답이 패킷에 섞이면 해당 인터뷰를 유효 건수에 포함하지 않는다.

이 환경에서는 **정확히 자식 4개의 실제 동시 제출 시험 AT-04**를 실행할 수 없다. 4개 프로세스의 저장 경쟁 모의 시험과 실제 자식 3개 제출 시험은 별도로 기록하고, 실제 4개 시나리오는 `not_run`으로 남긴다. PRD의 최대 4 이하 운영 조건과 정확히 4개를 사용하는 시험 조건을 구분한다. 완전 수용은 이를 지원하는 환경의 증거나 사용자의 명시적인 수용 시험 조정이 필요하다.

## 구현 승인과 변경 범위

별도 프로젝트 승인 파일은 발견되지 않았다. 사용자는 먼저 점검 결과와 요구사항별 계획을 제시하고 승인 절차를 따르라고 요청했다. 제공된 PRD와 보조 명세는 설계 기준으로 사용하며 같은 제품 결정을 다시 승인받지 않는다.

적용 중인 `superpowers:writing-plans`의 Execution Handoff는 계획을 저장·검토 요청하고 구현 전 응답을 기다리도록 한다. 이번에 추가하는 것은 이 환경 보고서, 구현 계획, 수용 시험 추적표, CHANGELOG뿐이다. 제품 코드·Skill·플러그인 설치·새 설정 생성은 계획 검토 후 시작한다.

`.git`, `.agents`, `.codex`는 현재 보호된 경로다. 필요한 저장소 초기화·설치 작업은 실제 권한 검토 경로를 따르며 우회하지 않는다. 전역 권한·모델 설정은 계획에 포함하지 않는다. remote가 확인되기 전 외부 저장소 생성이나 push 목적지를 추정하지 않는다.

## 재현 근거와 다음 검증

실행한 읽기 명령: `git status --short`, `git branch --show-current`, `codex --version`, `codex --help`, `codex plugin --help`, `codex plugin add --help`, `codex exec --help`, `python --version`, `node --version`, `git --version`, `Get-Command`, `Test-Path`, 번들 Python의 `importlib.util.find_spec`, .NET DriveInfo. 적용 설정은 필요한 키만 조회했고 인증 정보는 출력하지 않았다.

번들 런타임은 앱의 `load_workspace_dependencies` 결과(26.1013.11914)를 사용했다. 실제 실행 검증 전에는 설치 파일·도움말·스키마 확인을 기능 성공 증거로 승격하지 않는다.

- [공식 플러그인 패키지 형식](https://developers.openai.com/plugins/build/plugins): root manifest와 선택적 Codex 호환 manifest의 구분을 확인했다. 설치·탐색 동작은 M3에서 별도 시험한다.
- [공식 Subagents 문서](https://learn.chatgpt.com/docs/agent-configuration/subagents): 역할 지침과 상속되는 권한의 차이를 확인했다. 실제 호출 인수는 이 세션의 도구 스키마를 우선한다.
- 구체적인 구현·검증 순서는 [10_IMPLEMENTATION_PLAN.md](10_IMPLEMENTATION_PLAN.md), 시험 상태는 [11_ACCEPTANCE_MATRIX.json](11_ACCEPTANCE_MATRIX.json)에 기록한다.
