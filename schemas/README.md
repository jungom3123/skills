# 선택형 JSON contracts

현재 기본 운영은 대화/기존 작업 기록입니다. JSON/CLI를 선택한 새 실행은 v2이며 과거 v1 기록의 엄격 계약은 유지합니다.

| 파일 | 용도 |
| --- | --- |
| `run-v2.schema.json` | 0.4.0 선택형 경량 run: behavior/docs_only, revision 분리 |
| `message-v2.schema.json` | 선택형 v2 인계 |
| `run.schema.json` | 과거 v1 run의 엄격 검증 |
| `message.schema.json` | 과거 v1 인계의 검증 |
| `seed-rule.schema.json` | 선택형 Seed 후보와 사용자 채택 기록 |

`python -m open_workflow schemas`로 계약 원본에서 생성합니다. Draft 2020-12 형식이며 구조 검사는 일반 JSON Schema 도구에서도 가능합니다. 생성 전에 기존 파일과 계약 원본을 읽기 전용으로 비교해 오래된 파일을 검사 과정에서 덮어 가리지 않습니다.

내장 validator는 이 계약이 사용하는 키워드만 지원하며 외부 임의 스키마의 범용 엔진은 아닙니다. 관계·역할·revision·지적 해소·QA 실행 결과의 일관성은 CLI의 의미 검사를 함께 사용합니다. v2는 기본 증거에 파일/해시를 필수로 요구하지 않습니다. v1은 기존 파일/해시 조건을 유지합니다.

검증은 실제 신원·사용자 동의·도구 실행·의미적 정확성을 인증하지 않습니다. 메시지의 확장 details는 자동 실행 명령이 아닙니다. [운영 계약](../docs/protocol.md)
