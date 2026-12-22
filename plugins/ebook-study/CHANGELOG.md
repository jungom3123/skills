# CHANGELOG

## 2026-12-22

- 0.1.1: 에이전트마다 모델과 effort를 지정했다. writer는 Opus `medium`, fact-checker와 illustrator는 Sonnet `medium`. 지정하지 않으면 대화 중인 모델과 effort(예: `xhigh`)를 그대로 물려받아 절마다 비용이 커진다.

## 2026-10-23

- `ebook-study` 0.1.0 구현: 스킬 `book`(단계 문서 6개), 에이전트 writer·fact-checker·illustrator, 스크립트 `bookfmt`·`build_docx`·`render_charts`·`fetch_commons`, 테스트·샘플 책 픽스처, 마켓플레이스 `ebook-study-dev`.
- Word 출력: 한글·영문 자동 간격을 꺼서 "ETF란"이 "ETF 란"처럼 보이지 않게 함. 표 머리글 행이 페이지 끝에 홀로 남지 않게 함. `images.md`의 `상태(…)` 머리글도 인식.
- 코드 리뷰 반영. `check-section`이 본문 내 출처 표기(URL, `(출처`, `[1]`, 링크)와 마커·refs 외 HTML 주석을 거부하고, `--revise`(분량 상한 생략)를 추가. `status`에 `outline_errors`(형식·장 번호·중복·빈 장) 추가. `book.md` 목표 글자 수는 첫 숫자만 사용.
- `build_docx.py --final`이 요약 누락·미체크 절도 실패 처리. 표 구분선은 머리글 다음 줄만 인정. webp 등 Word 미지원 그림은 검증 오류. 모든 스크립트가 예상치 못한 예외를 `reason: internal` JSON(종료코드 2)으로 출력.
- `render_charts.py`가 차트 스크립트마다 격리 모드(-I) 별도 프로세스·60초 제한으로 실행. Pretendard는 matplotlib가 family "Pretendard"로 찾을 때만 인정.
- `fetch_commons.py`: 라이선스 거부·작성자 없는 CC BY 계열은 종료코드 3, 실패 출력에 `reason`, 20MB 크기 제한, 리디렉션 후 Wikimedia 미디어 호스트 확인.
- 문서: README 권한 허용 예시, illustrator 안전 규칙·종료코드별 행동·제안만 모드, fact-checker 표 열(절·마커·근거 제목) 변경, 단계 문서 갱신.

## 2026-10-22

- 학습형 가벼운 전자책 플러그인 `ebook-study`의 설계 명세(SPEC.md) 작성. 목차 → 절마다 순서대로 설명(절당 writer 1회) → 질문 일괄 반영 → 마지막 사실 확인 → 장마다 이미지 → Word 조립. 기존 ebook-workflow와 분리된 독립 저장소.
