# 예시 사용

이 폴더의 승인, 검수, 테스트/QA 로그는 **가상 fixture**입니다. 실제 사용자 승인이나 실제 독립 에이전트 실행 증거가 아닙니다. 실제 작업에 복사해 승인 근거로 쓰지 마세요.

```sh
python -m open_workflow validate examples/completed-run/run.json --gate complete
python -m open_workflow message examples/escalation.json
python -m open_workflow seed examples/seed-rule.json
```

완료 예시는 모든 구조 조건이 맞는 데이터를 보여줍니다. 테스트에서는 이 복사본의 질문·ID·역할·revision·증거를 일부러 훼손해 검증기가 잘못된 완료를 차단하는지 확인합니다.

예시 재생성: `python scripts/build_examples.py`. 실제 실행 폴더에서 이 명령을 데이터 생성 용도로 쓰지 마세요.
