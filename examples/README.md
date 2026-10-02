# 예시 사용

[일반 경량 작업](lightweight.md)은 JSON이나 실행 폴더 없이 현재 대화에 기록하는 **가상 예시**입니다. 기본 운영은 이 경로를 사용합니다. 실제 승인이나 실제 검사 결과로 복사하지 마세요.

JSON/CLI를 선택할 때 `init --change-type behavior|docs_only`로 v2 초안을 만들 수 있습니다. 아래는 **가상 실행 이름의 명령 예시**이며 검증 성공을 주장하지 않습니다.

```sh
python -m open_workflow init .open-workflow/runs/fictional-example --change-type behavior
python -m open_workflow next .open-workflow/runs/fictional-example/run.json
```

`completed-run-v2/`와 `docs-only-run-v2/`는 선택형 v2의 가상 fixture다. 실제 승인·실행 근거로 사용하지 않는다.

`completed-run/`, `escalation.json`, `seed-rule.json`은 과거 v1 계약의 **가상 fixture**입니다. 승인·검수·QA 로그는 실제 실행 증거가 아닙니다. v1의 네 독립 승인과 파일/해시 요구는 역사적 검증 용도로 그대로 유지하며 현재 작업의 기본 절차로 복사하지 않습니다.

```sh
python -m open_workflow validate examples/completed-run/run.json --gate complete
python -m open_workflow message examples/escalation.json
python -m open_workflow seed examples/seed-rule.json
```

이 명령은 fixture의 구조를 검사합니다. fixture 재생성은 `python scripts/build_examples.py`이며 실제 프로젝트의 승인이나 검사 결과를 생성하는 용도로 쓰지 않습니다.
