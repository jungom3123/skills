# 독립 읽기 전용 코드 검수 보고서

- 검수자 / 구현자와 독립된 실행 컨텍스트:
- 현재 요구·구현 기준 / 실제 검토 파일·검사:
- 확인한 수용 기준 / 근거 / 미확인 항목:
- 판정: approved / approved_with_minor / changes_requested

| 지적 ID / 위치 | severity | 문제와 영향 | 작성자 요구 수정 | 확인 방법 |
| --- | --- | --- | --- | --- |
| 작성 | minor 또는 blocking | 작성 | 작성 | 작성 |

`approved`는 지적 없음, `approved_with_minor`는 하나 이상의 minor만 있고 작성자가 수정·확인해야 하는 상태입니다. `changes_requested`는 새 독립 검수가 필요하며 작성자 해소 기록만으로 통과하지 않습니다.

minor는 의미 보존 오탈자·서식·주석뿐입니다. API·인증·데이터·배포·테스트 기대값·에이전트 지침이나 동작 변경은 blocking입니다. 검수자는 대상 수정/자동 수정 없이 별도 보고서만 작성합니다.

작성자 해소 기록: 지적 ID, 수정자, 변경 요약, 실제 확인 근거. minor만 수정하면 반복 독립 검수가 필요 없습니다. blocking은 수정·자체 검사 후 새 독립 검수합니다. 선택형 v2에서는 spec_revision/implementation_revision과 finding_closures의 확인 증거를 연결합니다.
