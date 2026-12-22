# Changelog

## 2026-12-22

- 제출 파일의 해시를 Coordinator가 계산한다. 서브에이전트에는 해시 도구가 없는데 `content_hash`를 적으라고 지시했고, 값이 틀리면 제출이 거부됐다. 같은 제출에 든 원고를 가리키는 요약의 `source_ref` 해시도 채운다. writer는 코드 파일 대신 패킷 `output_schemas`를 따르고, publisher 지침은 실제 역할인 페이지 검토로 고쳤다.
- 작업 시도 횟수, 실행 시간, 패킷 토큰은 기록만 하고 막지 않는다(2026-10-22 사용자 결정). 설치 복사본에만 있던 임시 수정을 원본으로 옮긴 것이다. 검색 요청 상한과 `request-context`의 `max_tokens`는 유지한다. 함께 있던 사실 확인 건너뛰기는 옮기지 않았다. 다만 조사와 집필의 주장 ID가 달라 사실 확인 관문을 통과할 수 없는 문제는 아직 남아 있다.
- 0.3.0: 서브에이전트마다 모델과 effort를 지정했다. writer·architect·editor는 Opus `medium`, interview·research·fact-checker·integrator·publisher는 Sonnet `medium`. 지정하지 않으면 대화 중인 모델과 effort를 그대로 물려받는다.

## 2026-10-21

- Claude Code 플러그인으로 전환했다. `.claude-plugin/plugin.json`과 루트 `.claude-plugin/marketplace.json`, 역할별 서브에이전트 정의 `agents/*.md`(도구 allowlist로 웹 조사·Bash·재위임 제한), `.claude/settings.json`(동시 서브에이전트 8·재위임 깊이 1), `requirements.txt`, 저장소 `CLAUDE.md`를 추가했다. dispatch 결과의 spawn 계약을 Agent 도구(`ebook-workflow:<역할>`, 새 컨텍스트, 백그라운드)로 바꾸고 preflight가 서브에이전트 env를 보고한다. Codex 전용 설정·매니페스트·마켓플레이스 파일을 제거하고 운영 문서를 Claude Code 기준으로 고쳤다. 과거 검증 기록(07~10, 13~15, evidence)은 안내문만 추가하고 보존했다.
- 0.2.0: Coordinator가 모든 산출물 ID를 `<TYPE>-<SCOPE>[-<QUALIFIER>][-<nnn>]` 규칙으로 배정하고 다른 ID의 제출을 거부한다. 페르소나·장 ID 형식(PERSONA-nn, CHnn)을 계약으로 고정했다. 기존 책 폴더는 변경하지 않는다.
- 설계 단계를 Book Bible → 장별 blueprint(병렬) → dependency plan → 목차 편집 QA로 나누고, Bible에 독자 여정·voice·장별 outline을, blueprint에 키워드·hook/beats/payoff 스토리라인·CHnn-Snn 절 설계를 요구한다. 조사는 장별로 배정하고 Writer는 자기 장 자료만 받는다.
- 원고의 절 제목이 blueprint 절과 일치해야 하고 본문에 URL·출처 문구를 쓸 수 없다. 장 편집 QA에 voice_match·storyline_followed·examples_before_rules·reader_flow·hook_payoff, 최종 검토·release에 voice_match·reader_flow를 필수 규칙으로 추가했다. Architect·Writer·Editor 지침을 책다운 글쓰기 규칙으로 재작성했다.
- 출판 시 블록별 출처를 첫 등장 순서로 번호 매겨 본문에는 위첨자 [n]만 남기고 책 끝 ‘출처 및 참고자료’ 부록을 생성한다. DOCX·PDF 대조가 본문·표·부록 순서를 함께 검사한다.

## 2026-10-15

- 0.1.3: DOCX 본문·제목·목차·표·각주를 Pretendard로 통일하고 테마 글꼴 지정과 목차 자동 생성의 영향을 처리했다. 출판 메타데이터의 서체와 템플릿 버전을 갱신하고 실제 Word PDF의 사용 글꼴·내장 데이터 검사를 추가했다.

- Codex 로컬 마켓플레이스 목록과 CLI 설치·활성화 확인·갱신 안내를 추가했다. 출판용 번들 Python과 일반 Python의 의존성 차이 및 설치 검사 범위를 명시했다.

- 0.1.2: anti-slop 개발 검사와 원본 추적을 추가하고 strict 타입 오류 한 곳을 수정했다. JS/TS 검사와 Python·PowerShell 검증 범위를 구분한다.
- Word COM 종료 인수와 한글 오류 디코딩을 수정하고, 사용자 PowerShell의 실제 PDF 변환·오류 입력·프로세스 정리 시험을 추가했다. 실행 정책은 변경하지 않는다.
- 실제 렌더에서 발견한 목차 자기 포함·각주 번호 누락과 긴 표 머리글 반복을 수정하고 회귀 시험을 추가했다.

- 사용자 요청에 따라 전체 Subagent 동시 상한을 8개로 변경하고 Writer 상한 4개를 추가했다. 예약·중단 대기 작업을 포함하고 Writer가 가득 차도 다른 역할을 배정한다.
- 실제 호스트 가용량을 명시하도록 하고 프로젝트 Codex 설정을 8개로 지정했다. 전역 지침·권한·모델 설정은 보존했다.
- 플러그인을 0.1.1로 갱신하고 기존 시험 결과의 로컬 읽기용 모음을 제공했다. 이전 실행 증거는 새 8개 동시 실행의 증거로 재사용하지 않는다.

## 2026-10-14

- 실제 worker 23개 실행에서 인터뷰 4건·독립 QA 3건을 확인했다. 새 Agent 생성 한도로 나머지는 중단·복구 가능한 상태에 보존했다.
- 수용 시험을 24개 통과, 2개 환경 차단, 22개 미실행으로 분리하고 증거·사용 안내·개발용 marketplace 예시를 추가했다.

- 승인된 Native 계획에 따라 로컬 Coordinator, 체크섬 journal·복구·경로 검증, 의존성·맥락·예산·재시도 모듈을 구현했다.
- 실제 Codex 호스트 배정 계약, 역할 지침, Interview·Research Asset 두 Skill, 단계별 QA와 버전 영향 처리를 구현했다.
- DOCX 요소·출판 등록·페이지 검토·사람 승인 경로와 운영 CLI·패키징을 추가했다. Word 변환은 기존 실행 정책으로 차단되어 최종 렌더 수용은 미완료다.
- 독립 검토에서 확인한 인계 QA 교착, 오래된 입력·요약, 실행 증거 없는 제출, 경로 별칭, 빈 렌더 승인 문제에 회귀 시험을 추가하고 수정했다.

- 전자책 워크플로 개발 환경과 실제 Codex 도구·권한·문서 렌더 제약을 조사했다.
- FR-01~18, NFR-01~08과 AT-01~48에 연결되는 승인용 구현 계획 및 시험 추적표를 추가했다.
- 기존 요구사항 패키지와 전역 지침·설정을 보존했다. 제품 구현·실제 수용 시험·설치는 아직 수행하지 않았다.
- 계획 문서 정적 검사 10개를 통과했고, 제품 수용 시험 48개는 `not_run`으로 기록했다.
