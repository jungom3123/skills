# 단계 2. 초안

절마다 `ebook-study:writer`를 **1회씩, 엄격히 순차로** 호출한다. 병렬 호출 금지. 이 단계 동안 사용자에게 묻지 않는다.

## 루프

1. `"<PY>" "<SCRIPTS>/bookfmt.py" next "<BOOK>"` 실행.
   - `section`이 `null`이면 "마무리"로 간다.
2. Agent 도구로 `ebook-study:writer`를 호출한다. 프롬프트(값은 `next` 결과로 채움):

```
모드: draft
책 폴더: <BOOK 절대 경로>
이번 절: <section> <title>
장: <chapter>장. <chapter_title>
목표: <goal>
직전 절: <prev 또는 "없음(책의 첫 절)">
장의 마지막 절인가: <is_last_in_chapter>
이 장에 지금까지 들어간 이미지 마커 수: <image_markers_in_chapter>
출력: <BOOK>/sections/<section>.md, <BOOK>/summaries/<section>.md
```

3. `"<PY>" "<SCRIPTS>/bookfmt.py" check-section "<BOOK>" <section>` 실행.
   - 통과(`ok: true`) → `"<PY>" "<SCRIPTS>/bookfmt.py" mark "<BOOK>" <section>` → 사용자에게 한 줄만: `[<done+1>/<total>] <section> <title> 완료`
   - 실패(종료 코드 1) → 같은 프롬프트 끝에 아래를 붙여 **1회** 재시도하고 다시 검증한다.
     ```
     지난 시도가 검증에 실패했다. 아래 오류를 모두 고쳐 두 파일을 다시 써라.
     <errors 목록>
     ```
   - 재시도도 실패 → `mark` 하지 않고 멈춘다. 절 ID, 오류 목록, 파일 경로를 보고하고 "고친 뒤 '이어서'라고 하면 이 절부터 다시 합니다"라고 안내한다.
4. 1로 돌아간다.

메인은 writer가 쓴 원고나 요약을 읽지 않는다. 진행 메시지 외에 설명을 덧붙이지 않는다.

## 마무리

1. `"<PY>" "<SCRIPTS>/build_docx.py" "<BOOK>" --draft` 실행(이미지 자리는 회색 자리표시 문단으로 들어간다).
2. `book.md`의 `- [ ] 초안`을 `- [x] 초안`으로 바꾼다.
3. 사용자에게 보여준다:
   - 초안 Word: `<BOOK>/output/<slug>-초안.docx`
   - 절별 원고 폴더: `<BOOK>/sections/`
4. `steps/questions.md`를 읽고 체크포인트 ②로 간다.

## 이어하기

`초안`이 미완료면 위 루프를 그대로 시작한다. `next`가 첫 미체크 절을 돌려주므로, 중간에 끊겨 파일만 남은 절도 writer가 다시 쓴다.
