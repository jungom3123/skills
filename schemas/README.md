# JSON contracts

`python -m open_workflow schemas`로 `open_workflow/contracts.py`에서 생성합니다. Draft 2020-12 형식이며 일반 JSON Schema 도구에서도 구조를 검증할 수 있습니다.

내장 validator는 이 계약이 사용하는 `type`, `const`, `enum`, `properties`, `required`, `additionalProperties`, `items`, `minItems`, `uniqueItems`, `minLength`, `pattern`, `minimum`, `format: date-time`만 구현합니다. 외부 임의 스키마를 입력받는 범용 JSON Schema 엔진이 아닙니다. 계약에 새 키워드를 추가할 때 validator와 테스트를 함께 확장해야 합니다.

관계·역할·버전·단계 통과·증거 hash는 JSON Schema만으로 검증되지 않으므로 CLI semantic 검사도 실행해야 합니다. 단일 메시지 payload.details는 확장용이며 호스트가 명령으로 자동 실행해서는 안 됩니다.
