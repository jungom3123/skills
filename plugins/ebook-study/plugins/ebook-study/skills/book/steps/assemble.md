# 단계 6. Word 조립

## 빌드

`"<PY>" "<SCRIPTS>/build_docx.py" "<BOOK>" --final` 실행.

- 성공 → `output/<slug>.docx` 경로를 받아 체크포인트 ⑤로.
- 실패(종료 코드 1) → 오류 목록을 그대로 보여주고 메시지별로 고친 뒤 다시 빌드한다.
  - `미해결 이미지 마커 <ID> (상태: …)` → `steps/images.md`에서 그 ID 처리.
  - `이미지 <ID>: 이미지 파일이 없습니다` / `파일 경로가 없습니다` / `책 폴더 밖 경로라 사용할 수 없습니다` / `Word에 넣을 수 없는 이미지 형식입니다` → 그 행을 `교체요청`으로 바꾸고 `steps/images.md`에서 그 ID만 다시 처리.
  - `<N>장에 완료된 이미지가 없습니다` → `steps/images.md`의 "그림 0개인 장" 절차.
  - `outline.md에서 체크되지 않은 절입니다(초안 미완료): <절 ID>` → `steps/draft.md` 루프를 다시 돈다(`next`가 그 절을 돌려준다).
  - `절 파일이 없습니다: sections/<절 ID>.md` / `요약 파일이 없습니다: summaries/<절 ID>.md` → 그 절이 체크돼 있으면 사용자에게 알리고 `outline.md`에서 그 절의 `[x]`를 `[ ]`로 되돌린 뒤 `steps/draft.md` 루프로 그 절만 다시 쓴다.
  - `<절 ID>: 이미지 마커 …`(마커 형식 오류) → `bookfmt.py check-section "<BOOK>" <절 ID> --revise`로 확인하고 그 마커 줄의 형식만 바로잡는다(문장 재작성 금지).
- 종료 코드 2 → 환경 문제. 출력을 보여주고 멈춘다.

## 체크포인트 ⑤

보여준다: 최종 Word `<BOOK>/output/<slug>.docx`. 그리고 "Word에서 열면 목차가 갱신됩니다(묻는 창이 뜨면 '예')." 한 줄. 묻는다: "'완료'라고 하시거나, 고칠 절과 내용을 알려 주세요."

- "완료" → `book.md`의 `- [ ] Word`를 `[x]`로 바꾸고 최종 경로를 한 번 더 알린 뒤 끝낸다.
- 특정 절 수정 요청 → 절마다:
  1. `sections/NN-SS.md`를 `history/NN-SS.vN.md`로 셸 복사.
  2. `ebook-study:writer`를 `모드: revise`로 호출하고 `반영할 질문:` 자리에 `- 수정 요청 (본문): <사용자 요청>`을 넣는다.
  3. `"<PY>" "<SCRIPTS>/bookfmt.py" check-section "<BOOK>" <NN-SS> --revise` → 실패 시 오류 목록을 붙여 1회 재시도, 또 실패면 보고.
  4. 새 숫자·날짜 등이 들어갔다면 그 장만 fact-checker로 다시 확인할지 묻는다.
  그다음 "빌드"부터 다시 한다.

## 이어하기

`Word`가 미완료면 "빌드"부터.
