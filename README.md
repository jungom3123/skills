# Shopping Review Writer

상품 설명 URL과 직접 겪은 사용 경험을 바탕으로 한국어 구매 후기를 작성하는 Codex 플러그인입니다.

리뷰는 서로 다른 다섯 가지 평가로 시작합니다. 각 점수는 `0.0/5.0`부터 `5.0/5.0`까지 한 자리 소수로 표시합니다.

## 입력

- 상품 설명 URL
- 실제 사용 경험
- 구매 쇼핑몰

상품 옵션, 사용 기간, 사이즈, 색상, 원하는 길이와 말투도 함께 줄 수 있습니다. 입력에 없는 배송 상태, 효능, 내구성이나 재구매 의사는 만들지 않습니다.

## 지원 방식

- 쿠팡: 빠르게 읽을 수 있는 구매 판단 정보 중심
- 네이버 쇼핑·스마트스토어: 옵션과 사용 맥락을 분명하게 작성
- 무신사: 사용자가 제공한 사이즈, 착용감, 소재 정보를 앞쪽에 배치
- 당근: 상품 후기와 거래 후기를 구분하고 개인정보 제거
- 기타 쇼핑몰: 작성 시점의 공식 규정과 리뷰 입력 화면을 확인

## 구성

```text
shopping-review-writer/
├── .codex-plugin/
│   └── plugin.json
└── skills/
    ├── write-shopping-review/
    │   ├── SKILL.md
    │   ├── agents/openai.yaml
    │   └── references/
    │       ├── platform-guidance.md
    │       └── rating-rubric.md
    └── anti-ai-slop-writing/
        ├── SKILL.md
        ├── agents/openai.yaml
        └── references/banned-words.md
```

`write-shopping-review`가 입력 확인, 상품 페이지 조사, 평점 선택과 쇼핑몰별 조정을 맡습니다. 모든 문장은 함께 들어 있는 `anti-ai-slop-writing`을 거쳐야 하며, 이 스킬을 불러오지 못하면 리뷰를 작성하지 않습니다.

## 사용 예

```text
이 상품 URL과 아래 경험으로 무신사 리뷰를 작성해줘.

URL: https://example.com/product
경험: 평소 270을 신고 이 제품도 270을 샀다. 발볼은 편했지만 첫날 뒤꿈치가 조금 쓸렸다. 사진보다 색이 약간 어둡고, 쿠션은 출퇴근용으로 만족스럽다.
```

출력의 첫 다섯 줄은 상품군과 경험에 맞는 평점이며, 이어지는 본문은 바로 붙여넣을 수 있는 형태로 작성됩니다.

## 검사

다음 검사를 통과한 상태로 게시합니다.

- `write-shopping-review` 스킬 유효성 검사
- `anti-ai-slop-writing` 스킬 유효성 검사
- 플러그인 매니페스트와 파일 구조 검사

현재 버전은 `0.1.0`입니다.
