# 다른 프로젝트에서 재사용하기

1. 이 저장소를 clone한다. Python 3.10 이상에서 테스트를 실행한다.
2. 프로젝트 안에 `workflow/`를 만들고 `prompts`, `templates`, `schemas`, `docs`를 복사하거나 이 저장소의 특정 commit을 참조한다. 기존 `AGENTS.md`를 덮어쓰지 말고 필요한 규약만 명시적으로 병합한다.
3. [Master 프롬프트](../prompts/master.md)와 [요청서](../templates/start-request.md)를 AI 호스트에 전달한다. 모델 이름 대신 역할·권한·입출력 계약을 설정한다.
4. 이 저장소 루트에서 `python -m open_workflow init <실행경로>`를 실행한다. 실행 기록은 기본 `.gitignore`로 제외된다. 공유해야 하는 승인된 비밀 없는 기록만 명시적으로 추적한다.
5. 역할마다 별도 세션/에이전트를 만들고 검수자에 read-only 권한을 부여한다. 개발자와 검수자 actor ID를 구분한다. 독립 QA 환경과 테스트 계정을 준비한다.
6. JSON 메시지를 호스트 로그에 남기고 전달 전 `message` 검증을 수행한다. 완료 주장 전 `validate --gate complete`를 실행한다.
7. 다음 작업을 시작할 때 채택된 Seed 규칙을 검토한다.

## 범위 선택

- 문서 작업: 결과 산출물 snapshot을 `code` 종류의 증거로, 문서 생성/검사 결과를 `test` 증거로 등록한다. 현재 계약의 `code`는 구현 산출물 자리이므로 문서 snapshot도 여기에 둔다. `qa_mode`는 `cli`로 두고 실제 문서 검사 로그를 QA 증거로 남긴다. Wiki 설명서는 별도 `document` 증거다.
- CLI/API: 실제 명령/요청·응답 로그를 QA 증거로 보관한다.
- 웹/앱: `qa_mode: browser`로 설정하고 QA마다 screenshot 증거를 추가한다. 결과 관찰 로그와 before/after 비교를 함께 남긴다.

CLI가 수행하는 hash 검사는 실행 폴더 안의 증거에 한정된다. 별도 프로젝트의 현재 working tree와 snapshot의 동일성은 검수자가 commit/diff와 대조해야 한다. 이 확인을 누락하면 다른 코드 버전의 증거로 잘못 승인할 수 있다.

## 실제 자동 실행 엔진으로 확장하려면

`docs/protocol.md` 계약을 구현하는 host adapter를 별도 모듈로 추가한다. 모델 호출과 파일 수정 도구를 역할별로 제한하고, 이벤트 중복 제거·원자적 상태 갱신·신원 검증·사용자 승인·예산 카운터·실패 복구를 구현한다. 검수 통과 여부를 LLM의 자유 텍스트에서 추측하지 말고 검증된 JSON 판정으로 처리한다.
