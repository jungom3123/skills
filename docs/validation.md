# 초기 배포 검증 기록

검증일: 2026-09-21. 이 보고서는 저장소 제작 과정에서 수행한 검사와 그 한계를 기록한다. `examples/`의 가상 완료 기록과 구분한다.

## 실제 실행

- Windows / Python 3.14.7에서 `python -m unittest discover -s tests -v` 실행.
- `python -m open_workflow validate examples/completed-run/run.json --gate complete` 실행.
- `python -m open_workflow message examples/escalation.json`, `python -m open_workflow seed examples/seed-rule.json` 실행.
- 실제 CLI subprocess로 신규 실행 초기화, 기존 디렉터리 덮어쓰기 방지, 미승인 초안 차단, 잘못된 JSON/명령 종료 코드 확인.
- 브라우저에서 SVG를 렌더링해 한글·전체 흐름·연결선·반응형 크기를 확인.
- Git diff와 추적 파일을 검토하고 원본 첨부 이미지·실제 실행 기록·환경변수·임시 파일을 제외.

## 검증 결과

로컬 테스트 66개 중 65개 통과, 1개 skip. Skip은 Windows 실행 계정이 심볼릭 링크 생성을 허용하지 않아 발생했다. 경로 이동, 절대경로, UNC, alternate data stream 거부는 별도 테스트에서 확인했다. 심볼릭 링크의 실제 생성·탈출 차단은 Linux CI에서 실행하도록 구성했다.

주요 회귀 범위: 질문 미해소, 승인 근거 누락, AC 커버리지 누락, 순환 의존, 자기 검수, 최신 반려 우선, 오래된 명세/결과 승인, 코드·테스트 근거 누락, 변경된 증거 해시, QA 실패/독립성, 권한 부족, 반복 실패, 예산 소진, Master 해결 기록, Seed 채택과 사용자 완료 확인.

## 한계

실제 여러 모델을 호출해 이 워크플로우 전체를 수행한 end-to-end 검증은 아니다. CLI는 운영 계약과 증거 일관성을 검사한다. 내용의 진실성, 실제 신원, 사용자 동의 여부, 코드의 의미적 정확성과 호스트 권한 강제는 별도 독립 검수 및 호스트 연동이 필요하다.

GitHub Actions는 Windows/Linux, Python 3.10/3.13에서 같은 검사를 실행하도록 구성했다. 실제 원격 실행 상태는 저장소의 Actions에서 확인한다.
