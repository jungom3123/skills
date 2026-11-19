---
name: book
description: 주제 하나로 처음 배우는 사람용 설명형 공부책(.docx)을 만든다. 목차 → 절마다 순서대로 집필 → 질문 반영 → 사실 확인 → 장마다 그림 → Word. "전자책 만들어줘", "공부책 만들어줘", "~로 책 써줘", "ebook-study", "공부책 이어서", "책 이어서 만들어줘" 같은 요청에 사용한다.
argument-hint: "<주제> | 이어서 [책 폴더]"
---

# ebook-study: 공부책 만들기

너는 이 스킬을 실행하는 **메인 세션**이다. 흐름을 진행하고 스크립트를 실행하고 서브에이전트에 일을 맡긴다.

## 절대 규칙

- 원고 본문은 직접 쓰지 않는다. 집필·수정은 `ebook-study:writer`, 사실 확인은 `ebook-study:fact-checker`, 그림은 `ebook-study:illustrator`가 한다. 메인은 파일 **경로**만 넘긴다.
- 원고(`sections/*.md`) 내용을 메인 컨텍스트로 읽지 않는다. 예외: 사실 확인 승인 항목 치환, 승인된 이미지 마커 줄 추가·삭제.
- 목차 승인 전에는 집필하지 않는다. 목차 승인 후 초안이 끝날 때까지 사용자에게 아무것도 묻지 않는다.
- 사용자에게는 짧게 말한다. 표·경로·다음 행동만 보여준다.
- 단계에 들어갈 때 해당 `steps/<단계>.md`를 읽고 그대로 따른다. 미리 읽지 않는다.

## 경로와 명령

- `BASE` = 이 스킬이 로드될 때 표시되는 "Base directory for this skill" 경로.
- `SCRIPTS` = `BASE/../../scripts`를 절대 경로로 정리한 값. `PLUGIN` = `BASE/../..`.
- `PY` = `%USERPROFILE%\.ebook-study\venv\Scripts\python.exe`의 절대 경로(예: `C:\Users\<사용자>\.ebook-study\venv\Scripts\python.exe`).
- `BOOK` = 책 폴더 절대 경로 = `<cwd>/<slug>`.
- 모든 경로는 따옴표로 감싼다(공백 가능). 예: `"<PY>" "<SCRIPTS>/bookfmt.py" next "<BOOK>"`.
- 스크립트는 JSON을 출력한다. 종료 코드 0 = 정상, 1 = 검증 오류(`{"errors":[...]}`), 2 = 사용법·환경 오류 또는 예상치 못한 오류(`"reason": "internal"`, 사용자에게 보여주고 중단). `fetch_commons.py get`만 3 = 라이선스 때문에 사용 불가(illustrator가 다른 후보를 찾음)이고, 2는 `reason`(`network`/`usage`/`internal`)으로 구분한다.
- 서브에이전트 프롬프트에는 `BOOK`(필요하면 `PY`, `SCRIPTS`)을 절대 경로로 적는다. 서브에이전트는 부모 대화를 모른다.

## 0. 환경 점검 (매번 시작할 때)

1. `PY` 파일이 있는지 확인한다. 없으면 아래를 안내하고 **중단**한다.
   ```
   py -3 -m venv %USERPROFILE%\.ebook-study\venv
   %USERPROFILE%\.ebook-study\venv\Scripts\pip install -r "<PLUGIN>\requirements.txt"
   %USERPROFILE%\.ebook-study\venv\Scripts\python "<PLUGIN>\scripts\build_docx.py" . --check
   ```
   Pretendard 폰트가 시스템에 설치돼 있어야 한다는 점도 함께 알린다. 자세한 내용은 저장소 README.
2. `"<PY>" "<SCRIPTS>/build_docx.py" "<BOOK 또는 cwd>" --check`를 실행한다(책 폴더가 아직 없으면 cwd). 실패하면 출력된 문제를 보여주고 중단한다.
3. cwd가 플러그인 저장소 안이면(cwd가 `PLUGIN` 아래이거나, cwd 또는 상위 폴더에 `.claude-plugin/marketplace.json`과 `plugins/ebook-study`가 있으면) 중단하고 책을 만들 다른 폴더에서 다시 실행해 달라고 요청한다.

## 1. 시작 (새 책)

인자나 요청에서 주제·독자·분량을 뽑는다. 빠진 것만 **한 메시지에** 묻는다.

- 주제: 무엇을 공부할지.
- 독자: 예) "투자 처음인 직장인".
- 분량: 짧게(30000자) / 보통(60000자, 기본) / 길게(100000자).

답을 받으면:

1. `slug` = 주제를 짧게 줄인 폴더 이름(공백은 `-`, 파일 이름 금지 문자 제거). 같은 폴더가 있으면 `-2`, `-3`을 붙인다.
2. `<cwd>/<slug>/`를 만들고 `book.md`를 정확히 아래 형식으로 쓴다. 톤 기본값은 "친근한 존댓말 설명체". 절당 목표 글자 수는 목차 승인 때 다시 계산하므로 처음엔 2500.
   ```
   # <책 제목>
   - 주제: <주제>
   - 독자: <독자>
   - 톤: <톤>
   - 분량: 보통 (60000자)
   - 절당 목표 글자 수: 2500

   ## 진행
   - [ ] 목차 승인
   - [ ] 초안
   - [ ] 질문 반영
   - [ ] 사실 확인
   - [ ] 이미지
   - [ ] Word
   ```
3. `steps/outline.md`를 읽고 목차 단계로 간다.

## 단계와 체크포인트

| book.md 항목 | 단계 파일 | 체크포인트(사용자 차례) |
|---|---|---|
| 목차 승인 | `steps/outline.md` | ① 목차 수정 요청 또는 "승인" |
| 초안 | `steps/draft.md` | 없음(자동 진행, 끝나면 초안 .docx 경로 안내) |
| 질문 반영 | `steps/questions.md` | ② 질문을 한 번에 제출(채팅 또는 `questions.md`), 없으면 "질문 없음" |
| 사실 확인 | `steps/factcheck.md` | ③ 반영할 항목 승인 |
| 이미지 | `steps/images.md` | ④ 교체·삭제 요청 또는 "확인" |
| Word | `steps/assemble.md` | ⑤ "완료" 또는 특정 절 수정 요청 |

- 단계가 끝나면 메인이 Edit로 `book.md`의 해당 줄을 `- [x] …`로 바꾼다. 절 체크박스는 `bookfmt.py mark`로만 바꾼다.
- 체크포인트에서는 기다린다. 체크포인트가 아닌 곳에서는 묻지 않고 다음 단계로 넘어간다.
- 언제든 `"<PY>" "<SCRIPTS>/bookfmt.py" status "<BOOK>"`로 진행 상황을 확인할 수 있다.

## 이어하기

`/ebook-study:book 이어서 [책 폴더]` 또는 "책 이어서" 요청일 때:

1. 책 폴더를 정한다. 인자로 받은 폴더 → 없으면 cwd 아래에서 `book.md`가 있는 폴더를 찾는다. 여럿이면 목록을 보여주고 고르게 한다.
2. 환경 점검(0단계)을 한다.
3. `bookfmt.py status`를 실행해 `book.md`의 **첫 미완료 항목**을 찾고, 그 단계 파일을 읽어 그 파일의 "이어하기" 규칙대로 재개한다.
   - 초안: `outline.md`의 첫 미체크 절부터(`bookfmt.py next`).
   - 질문 반영 / 사실 확인 / 이미지: `questions.md` / `factcheck.md` / `images.md` 표의 상태 열로 남은 행부터.
4. 사용자에게 "<단계>부터 이어갑니다" 한 줄만 알리고 진행한다.

## 실패 처리 공통

- 서브에이전트 결과는 파일과 스크립트 검증으로만 판단한다. 보고 문장을 믿지 않는다.
- 같은 작업은 오류 목록을 붙여 **1회만** 재시도한다. 또 실패하면 체크하지 않고 멈춰서 원인(오류 목록, 파일 경로)을 보고한다.
- 종료 코드 2(환경·사용법 오류)는 재시도하지 않고 바로 보고한다.
