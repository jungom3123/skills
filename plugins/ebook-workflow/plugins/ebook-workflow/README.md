# 전자책 제작 워크플로

Claude Code 주 세션(Orchestrator)과 역할별 서브에이전트가 로컬 파일로 협업하는 플러그인이다. 코드 실행 시험과 실제 호스트 시험은 분리하며, 제품 수용 상태는 개발 프로젝트의 `docs/ebook-workflow/11_ACCEPTANCE_MATRIX.json`에서 확인한다. 패키지가 만들어졌다는 사실은 출판까지 검증됐다는 뜻이 아니다.

## 시작

Claude Code 세션에 다음처럼 요청한다.

> ebook-workflow의 Interview Skill과 WORKFLOW.md를 사용해 전자책을 제작해줘. 제작 폴더는 내가 지정한 별도 폴더를 사용해. 독자는 입문자, 주제는 독서 메모, 목표는 메모에서 질문 하나 만들기, 분량은 공백 포함 12,000자야.

설치 전 소스에서도 이 폴더의 `WORKFLOW.md`와 `scripts/ebook_workflow.py`를 명시해 실행할 수 있다. Python 3.10 이상이 필요하다. 출판에는 python-docx, pypdf, Pillow, Poppler 및 사용 가능한 DOCX 변환기가 추가로 필요하다. 출판 의존성은 저장소 `requirements.txt`로 가상환경에 설치하며 전역 Python에 자동 설치하지 않는다.

0.1.3부터 DOCX의 본문·제목·목차·표·각주는 **Pretendard**를 사용한다. 한글·영문·숫자 글꼴을 지정하고 테마 글꼴의 덮어쓰기를 제거했다. Word/LibreOffice가 사용할 수 있도록 Pretendard 데스크톱 TTF/OTF를 설치해야 한다. 웹용 WOFF/WOFF2를 Word에 직접 지정하지 않는다. 제공된 웹폰트와 이 사용자 환경의 설치 TTF는 같은 1.3.9 버전이다.

PDF는 이 DOCX를 변환한다. DOCX에는 글꼴 이름을 지정하며 글꼴 파일 자체를 내장하지 않으므로 다른 PC에서 편집할 때도 Pretendard 설치가 필요하다. 개발 저장소의 `scripts/verify_word.py`는 실제 PDF 글자에 사용된 모든 글꼴이 Pretendard인지, 내장 글꼴 스트림이 있는지 검사한다. 사용되지 않은 PDF 글꼴 리소스는 글꼴 대체로 판정하지 않는다. 새 환경과 다른 렌더러는 별도 변환·페이지 검토로 확인한다.

다음 기본 명령은 별도 프로세스의 시작·상태·중단·재개 시험에서 실행했다. 셸의 `python`이 필요한 인터프리터인지 `preflight`로 확인한다. 경로는 실제 패키지 위치와 제작 폴더로 바꾼다.

```powershell
python 'scripts/ebook_workflow.py' preflight --project-root 'C:/Books/my-book'
python 'scripts/ebook_workflow.py' start --project-root 'C:/Books/my-book' --payload 'brief.json'
python 'scripts/ebook_workflow.py' status --project-root 'C:/Books/my-book'
python 'scripts/ebook_workflow.py' pause --project-root 'C:/Books/my-book'
python 'scripts/ebook_workflow.py' resume --project-root 'C:/Books/my-book'
python 'scripts/ebook_workflow.py' next --project-root 'C:/Books/my-book'
```

`brief.json`의 가상 예시:

```json
{"audience":"입문 독자","topic":"독서 메모","goal":"질문 하나 만들기","length":{"value":12000,"unit":"characters_including_spaces"}}
```

일반 실행의 execution_mode는 live다. simulation은 자동 시험용이며 최종 출판 승인을 받을 수 없다. 새 책은 기존 책과 다른 ID·원고·페르소나로 시작한다. 제작 루트 한 곳에는 활성 실행 하나만 허용한다.

제공 자료는 선택적인 `materials` 배열에 `path`와 `purpose`(research 또는 author_perspective)를 적는다. 파일은 책 폴더에 복사하고 해시로 보존한다. 실제 저자 경험을 귀속하려면 author_perspective 자료와 원문 위치가 필요하다. 기본적으로 민감 자료의 외부 검색 전송은 허용하지 않는다.

## 0.2.0: 목차 설계·책다운 문체·출처 부록

산출물 ID는 Coordinator가 `CHAPTER-DRAFT-CH03`, `QA-REPORT-CH03-EDITOR`, `RESEARCH-ASSET-CH03-001`처럼 유형-범위-구분자 규칙으로 배정하며 Agent가 고른 이름은 거부된다. 설계는 Book Bible(독자 출발·도착 상태, through_line, voice 규정과 예시 문단, 장별 제목·키워드·스토리라인) → 장별 blueprint(hook/beats/payoff와 절 단위 키워드·스토리라인) → dependency plan → 목차 편집 QA 순서로 진행한다. 원고의 절 제목은 blueprint의 절과 같아야 하고 본문에는 URL·출처 문구를 쓸 수 없으며, 장 편집 QA는 문체·스토리라인·사례 우선·읽기 흐름·장 도입과 마무리를 블록 근거로 판정한다. 출판 시 출처는 본문 위첨자 번호와 책 끝 ‘출처 및 참고자료’ 부록으로 옮겨진다. 이미 제작된 책 폴더는 바꾸지 않는다.

## 진행과 재개

동시 실행 정책은 **전체 Subagent 최대 8개·Writer 최대 4개**이며 주 Orchestrator는 제외한다. 예를 들어 Writer 4개+다른 역할 4개 또는 비Writer 8개를 허용한다. 실제 동시 수는 호스트의 자식 가용량이 더 작으면 그 한도로 제한한다. Writer 상한과 호스트 상한을 모두 검사하며, 예약과 중단 확인 전 작업도 센다.

개발 프로젝트의 `.claude/settings.json`은 env `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=8`, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`을 지정한다. 다른 책 제작 폴더에서는 그 폴더의 설정을 별도로 확인한다. 실행 중인 세션의 `Concurrent subagent limit reached` 오류가 설정 변경으로 즉시 해소된다고 가정하지 않는다. 전역 권한·모델 설정은 변경하지 않는다.

주 세션이 `next` → `dispatch` → Agent 도구 호출(`subagent_type: ebook-workflow:<역할>`, 새 컨텍스트, 백그라운드) → `record-spawn` → 완료 알림 관측 → `record-terminal` → `submit` 순서로 진행한다. Python CLI 자체가 서브에이전트를 실행하지 않는다. 단계 전환은 `advance`가 검증한다. 모든 payload는 JSON 파일이나 stdin으로 전달하며 명령 문자열에 원고를 끼워 넣지 않는다.

새 Claude Code 세션은 제작 폴더의 journal로 복구한다. `status`에서 phase, tasks, failures, decisions를 확인한다. 배정 직후 세션이 중단됐다면 호스트 목록을 확인하고 기존 Agent를 연결한다. spawn 자체가 일어나지 않았음이 확인된 경우에만 `reconcile`로 intent를 해제한다. 시간 초과만으로 살아 있는 Agent의 슬롯을 재사용하지 않는다.

`pause`는 신규 배정을 멈춘다. 이미 실행 중인 모델은 호스트에서 interrupt하고 종료를 확인해야 한다. JSON 오류는 stderr와 종료 코드 2로 반환된다. 실패한 명령 뒤에 다음 단계를 자동 실행하지 않는다.

## 검토·수정·승인

`publish`는 동결 원고에서 DOCX→PDF→페이지 이미지를 생성한다. 렌더된 모든 페이지를 실제로 확인한 기록을 `review`에 제출해야 최종 검토 대기로 바뀐다. 렌더러가 없거나 실행 정책이 막으면 차단하며 우회하지 않는다.

0.1.2에서 Word COM 종료의 참조 인수와 한글 오류 출력 처리를 수정했다. Windows 사용자 계정의 PowerShell에서 변환이 가능해도 제한된 실행 계정의 정책은 다를 수 있다. 기존 정책을 유지한 채 실행 가능한 사용자 세션에서 시험하며, 한 계정의 성공을 모든 실행 환경의 성공으로 보지 않는다. 목차 표제의 자기 포함, 각주 번호, 긴 표의 머리글 반복도 보완했다.

최종 사용자 승인에는 source=human, 실제 메시지 또는 행위의 event_id, 승인 문구, 정확한 manifest_hash가 필요하다. 이 값은 실제 사용자의 승인을 기록하는 용도다. Agent가 임의로 생성하면 안 된다. 승인하지 않으면 ready_for_final_review 상태가 유지된다. 수정 요청은 `revise`와 대상 작업의 재작업·영향 검사로 처리하고 새 출판 파일에 다시 승인을 받는다.

## 지원 범위와 한계

- 제출 파일의 해시는 Coordinator가 계산한다. 서브에이전트에는 해시 도구가 없으므로 manifest에 `content_hash`를 적지 않아도 되고, 적었다면 실제 파일과 같아야 한다.
- 공식 등록은 경로·해시·입력 버전·실행 기록·형식 검사를 거친다. 호스트 실행 증거 기록은 신뢰하는 주 Orchestrator의 책임이며 프로그램이 호스트 로그의 진위를 독립 인증하지 않는다.
- 역할별 파일·웹 제한은 현재 호스트에서 정책과 탐지 수준이다. 같은 OS 권한을 가진 악의적 Agent의 모든 파일 접근을 차단한다고 주장하지 않는다.
- 모델 입력과 금액은 관측할 수 있는 항목만 기록한다. 토큰 추정은 UTF-8 바이트 수/2에 25% 여유를 둔 휴리스틱이다. 과대·과소 추정 가능성이 있으며 실제 토크나이저 측정이나 상한 보장이 아니다. 중복 참조는 줄이되 필수 의미를 잘라내지 않는다.
- 작업 시도 횟수와 실행 시간은 기록만 하고 제한하지 않는다. 패킷·요약이 기준 토큰을 넘어도 막지 않고 `exceeded`로 표시한다(2026-10-22 사용자 결정). `baseline.json`의 해당 숫자는 참고값이다. 검색 요청 120회 제한, 원문 추가 조회(`request-context`)의 `max_tokens`, 사실 확인·QA 단계는 그대로 적용한다.
- **알려진 문제:** 사실 확인 관문은 근거 발췌의 `claim_id`가 원고 주장 목록의 ID와 같아야 통과한다. 조사와 집필이 서로 다른 ID를 붙이고 둘을 맞추는 절차가 없어, 맞는 사실도 `claim source locator mismatch`로 막힌다(2026-10-22 실제 제작에서 확인, 미해결).
- 검색 예산은 주 Orchestrator가 `reserve-search`로 예약한 요청을 제한한다. 호스트 내부에서 발생한 미관측 검색까지 기술적으로 통제한다고 주장하지 않는다.
- 통합 원고가 원본 장의 블록·순서를 바꾸면 통과하지 않는다. 내용 변경은 원본 장 수정·요약·QA 갱신을 먼저 거친다.
- Word/LibreOffice/글꼴 동작은 설치 환경에 따라 다르다. PDF 렌더·한글·긴 표·각주·링크·이미지의 시각 검증은 별도의 실제 시험이 필요하다.

설치·배포는 기존 지침과 설정을 보존하는 호스트 절차를 따른다. 압축 패키지는 두 Skill·역할·런타임·문서만 포함하고 실제 책·시험 자료·캐시·인증 파일은 제외한다. 공개 배포는 자동 수행하지 않는다.
