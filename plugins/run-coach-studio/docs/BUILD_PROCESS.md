# 제작 과정

## 1. 요구사항 재구성

초기 요구는 전체 일정, 개별 훈련 처방, 휴식일 관리, Excel·PDF 변환을 각각 담당하는 에이전트였습니다. 이를 그대로 분리하면 훈련 부하와 회복 판단이 서로 어긋날 수 있어 다음처럼 재구성했습니다.

- 프로필 정규화와 안전 분류를 모든 계획보다 먼저 실행
- 매크로 일정이 공통 제약과 주간 목표를 소유
- 세션, 회복·영양, 근력·회복력 에이전트는 같은 주간 계약 아래 수평 병렬 작업
- 부하·안전 감사와 목표·캘린더 감사를 독립적으로 병렬 수행
- 통합 에이전트가 충돌을 해결한 하나의 canonical plan만 게시 단계에 전달
- 게시자와 산출물 QA를 분리해 내용 생성과 파일 검증의 책임을 구분

## 2. 에이전트 계약

각 에이전트에는 `GOAL`, `STOP`, `EVIDENCE` 계약을 적용했습니다.

- `GOAL`: 해당 에이전트가 소유하는 단일 결과
- `STOP`: 결과가 충분하다고 판단할 수 있는 종료 조건
- `EVIDENCE`: 다음 에이전트가 검증할 수 있는 구조화된 근거

상세 계약은 `skills/create-running-program/references/agent-contracts.md`에 있습니다.

## 3. 안전 설계

안전 판단은 계획 생성 전 게이트와 생성 후 감사의 두 단계로 나눴습니다.

- 사전 게이트: `CLEAR`, `CAUTION`, `HOLD`, `EMERGENCY`
- 사후 감사: 급격한 부하 상승, 연속 고강도, 회복 부족, 목표일 역산 오류 확인
- 강도 표현: 페이스 숫자만 고정하지 않고 RPE와 talk test를 함께 제공
- 적응 규칙: 통증, 피로, 수면, 세션 완료율에 따라 다음 주 계획을 보수적으로 조정

## 4. 데이터와 게시 구조

`canonical-plan-schema.md`를 Excel과 PDF의 공통 소스로 사용합니다. 덕분에 두 문서에서 날짜, 세션, 안전 경고가 달라지는 문제를 줄였습니다.

Excel은 장기 관리와 기록에, PDF는 빠른 확인과 인쇄에 맞춰 정보 밀도를 다르게 설계하되 사실 데이터는 동일하게 유지합니다. export manifest에는 파일 이름, SHA-256, 생성 시점과 QA 결과를 기록합니다.

## 5. 구현 중 수정한 문제

- Windows 기본 코드페이지에서 `openai.yaml` 한글이 손상될 가능성을 발견해 UTF-8로 재생성
- 로컬 시간대에서 날짜가 하루 밀릴 수 있는 로직을 UTC date-only 계산으로 수정
- 휴식일·식단 에이전트를 독립 사일로가 아니라 회복·영양 lane으로 결합
- 산출물 생성 에이전트와 QA 에이전트를 분리해 파일 존재만으로 완료 처리하지 않도록 개선

## 6. 검증 절차

1. 공식 플러그인 manifest validator 실행
2. skill 구조, 참조 파일, 메타데이터 validator 실행
3. 샘플 프로필로 canonical plan과 Excel·PDF 생성
4. Excel 시트 구조, 수식, 인쇄 영역, 시각 렌더링 확인
5. PDF 4페이지를 이미지로 렌더링해 잘림·겹침·가독성 확인
6. 통증 및 위험 신호 입력이 훈련 처방보다 안전 조치를 우선하는지 forward safety test
7. ZIP과 샘플 파일의 SHA-256을 manifest와 대조

## 7. 최종 산출물

- 플러그인 소스: 저장소 루트의 `.codex-plugin/`, `skills/`
- 배포 번들: `dist/run-coach-studio.zip`
- Excel 샘플: `examples/run-coach-studio-sample-plan.xlsx`
- PDF 샘플: `examples/run-coach-studio-sample-plan.pdf`
- 내보내기 기록: `examples/sample-export-manifest.json`

