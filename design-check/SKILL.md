---
name: design-check
description: 웹페이지 디자인 12개 항목을 점검(AUDIT)하거나 고친다(APPLY) — ① 유저 플로우 순서가 명확히 보이는지, ② 아이콘 뒤 파스텔 톤 배경 타일 제거, ③ 아이콘을 듀오톤 스타일로 통일, ④ 아일랜드 UI(떠 있는 둥근 카드·플로팅 내비) 걷어내기, ⑤ 텍스트 색 대비(WCAG), ⑥ 모바일 터치 영역 44px, ⑦ 타이포(글자 크기 단계·본문 크기·줄 길이), ⑧ 강조색 개수, ⑨ radius·그림자 단계, ⑩ 포커스 표시, ⑪ 이미지 크기 미지정(CLS), ⑫ 한 화면 CTA 중복. "디자인 점검", "디자인 체크리스트", "아이콘 파스텔 배경 빼줘", "듀오톤 아이콘", "아일랜드 UI 걷어내", "카드가 떠 있는 느낌 없애줘", "플로우 순서 잘 보이게", "색 대비", "터치 영역", "타이포 점검", "포커스 링", "CLS", "CTA 중복" 같은 요청이나, 랜딩·서비스 페이지의 디자인을 출시 전에 다듬을 때 이 스킬을 사용한다. 출시 전 기능·SEO 점검은 launch-check 스킬과 함께 쓴다.
---

# 디자인 점검 (12항목)

점검 대상은 렌더링된 페이지와 그 소스 코드 둘 다다. 색·모양·배치는 렌더링 결과로 판정하고, 수정은 소스에서 한다.

## 모드

- **AUDIT** (기본): "점검해줘", "확인해줘" → 항목별 판정과 근거, 수정안만 보고한다. 파일은 건드리지 않는다.
- **APPLY**: "고쳐줘", "빼줘", "통일해줘", "걷어내줘" → AUDIT 후 바로 수정하고, 같은 뷰포트로 다시 점검해 바뀐 것을 확인한다.

## 1. 준비

1. 페이지 URL(배포 URL 또는 dev 서버)과 소스 위치를 파악한다. 둘 중 하나만 있으면 있는 것으로 진행하고 못 본 쪽을 보고서에 적는다.
2. 프로젝트에 `DESIGN.md`나 디자인 토큰(Tailwind config, CSS 변수)이 있으면 먼저 읽는다. 수정할 때 색은 반드시 기존 토큰에서 고른다 — 새 색을 지어내면 이번엔 "토큰 밖 색"이라는 새 문제가 생긴다.

## 2. 측정

사용자의 브라우저 선호(CLAUDE.md 등)를 따른다. 데스크톱 1440×900, 모바일 375×812 두 뷰포트에서 각각:

1. 전체 페이지 스크린샷을 찍는다 — 파스텔·듀오톤·아일랜드는 결국 눈으로 보는 문제라 수치만으로 판정하지 않는다.
2. `scripts/design_audit.js` 전체를 페이지에서 실행해 JSON을 받는다.

브라우저 도구가 뷰포트 크기를 못 바꾸면(예: Aside REPL에는 `setViewportSize`가 없음) 같은 출처 페이지 안에 375×812 iframe을 만들어 그 안에서 실행한다:

```js
// page.evaluate(fn, [scriptSource, url]) 로 호출 — scriptSource는 design_audit.js 파일 내용 문자열
async ([src, url]) => {
  const fr = document.createElement('iframe');
  fr.style.cssText = 'width:375px;height:812px;border:0';
  document.body.appendChild(fr);
  await new Promise(r => { fr.onload = r; fr.src = url; });
  return fr.contentWindow.eval(src);
}
```

결과의 `sampling.truncated`가 true면(요소가 많아 일부 검사는 페이지 전체에서 균등 표집) 보고에 그 사실과 `sampled` 내용을 적는다.

스크립트 검증용 샘플은 `tests/bad.html`(12개 항목 모두 위반), `tests/good.html`(모두 통과)에 있다. 스크립트가 길어 `aside repl "..."` 인자로 직접 넣으면 Windows 인자 길이 제한에 걸린다 — 같은 출처에 파일로 복사해 두고 페이지 안에서 `fetch`로 읽어 `eval`한다.

⑩은 `el.focus()`를 호출했다가 원래 포커스·스크롤로 되돌리고, ⑥은 `innerWidth < 768`일 때만 동작한다(데스크톱은 `skipped`).

브라우저를 쓸 수 없으면 소스 정적 검사(아래 "소스에서 찾기")만 하고, 판정 신뢰도가 낮다고 명시한다.

## 3. 항목별 판정과 수정

### ① 유저 플로우 순서가 명확히 보이는가

사용자가 페이지를 훑을 때 "무엇을 → 어떤 순서로 → 마지막에 무엇을 하면 되는지"가 바로 읽혀야 한다.

판정:
- `1_flow.outline`(제목 순서)이 사용자의 결정 흐름을 따르는지 읽어본다. 랜딩이라면 대체로 문제/가치 → 작동 방식(단계) → 근거(후기·사례) → 가격/조건 → FAQ → 최종 CTA. 근거보다 가격이 먼저 나오거나, 단계 설명이 페이지 끝에 묻혀 있으면 FAIL.
- `stepGroups`: 단계형 콘텐츠가 있으면 `numbered`(번호 표시)와 `inOrder`(화면상 읽는 순서 = 번호 순서)가 둘 다 true여야 한다. 모바일에서 2열 그리드가 지그재그로 꺾여 `inOrder: false`가 되는 일이 흔하다.
- `reordered`: CSS `order`, `*-reverse`, `grid-auto-flow: dense`는 보이는 순서와 DOM 순서를 어긋나게 해서 키보드·스크린리더 사용자에게 순서가 뒤섞인다. 단계 영역 안에 있으면 FAIL.
- 단계 사이 연결(화살표·선·타임라인, `connectors`)이 없어도 번호와 순서가 명확하면 PASS. 연결 장치는 보너스.

수정:
- 섹션 순서를 결정 흐름에 맞게 재배치한다(콘텐츠는 바꾸지 않는다).
- 단계에는 `<ol>`과 눈에 띄는 번호(01, 02 / STEP 1)를 쓰고, 한 방향(데스크톱 가로, 모바일 세로 1열)으로만 흐르게 한다.
- 순서를 CSS `order`로 맞추지 말고 DOM 순서를 바꾼다.

### ② 아이콘 뒤 파스텔 톤 제거

아이콘을 연한 색 사각형·원 타일(예: `bg-blue-50 rounded-xl p-3`) 위에 올리는 패턴을 없앤다. 생성형 템플릿 느낌이 나는 대표적인 장식이다.

판정: `2_pastelIconTiles.count`가 0이면 PASS. 스크린샷에서 그라데이션·반투명 타일까지 눈으로 재확인한다(스크립트는 밝고 채도 있는 색과 그라데이션만 잡는다).

수정:
- 타일 요소의 배경·패딩·radius를 제거하고 아이콘만 남긴다. 래퍼가 정렬용으로만 남으면 래퍼 자체를 지운다.
- 타일이 차지하던 크기만큼 아이콘을 키우거나(예: 20→28px), 제목과의 간격을 다시 맞춰 레이아웃이 쪼그라들지 않게 한다.
- ③과 같이 하면 듀오톤의 연한 톤이 타일이 하던 "색 포인트" 역할을 대신한다.

### ③ 아이콘 듀오톤 스타일로 통일

듀오톤 = 한 색상의 진한 톤(선/주요 형태) + 같은 색의 연한 톤(면, 보통 불투명도 20~30%). 한 페이지의 아이콘은 한 세트·한 스타일·한 색 규칙이어야 한다.

판정 (`3_duotoneIcons`):
- `mixedLibraries: true` → FAIL (세트 혼용).
- `nonDuotone > 0` → FAIL. `byLibraryAndTone`에서 어떤 아이콘이 mono/multicolor인지 확인한다. 로고·SNS 브랜드 아이콘은 예외로 친다.
- `emojiAsIcons`가 있으면 FAIL — 이모지는 플랫폼마다 모양이 달라 통일이 불가능하다.
- `unknown`은 아이콘 폰트(`<i>`)라 톤을 못 잰 것이다. 스크린샷으로 판정한다.

수정 (작은 변경 우선):
1. 이미 쓰는 라이브러리에 듀오톤 변형이 있으면 그것으로 바꾼다 (Phosphor `weight="duotone"` / `ph-duotone`, Font Awesome Duotone — 단 FA Duotone은 유료 Pro).
2. 없으면(Lucide, Heroicons 등) 무료 MIT인 **Phosphor Icons duotone**으로 교체를 제안한다. 새 패키지 추가는 사용자에게 한 번 확인받는다.
3. 아이콘 수가 적고 인라인 SVG라면 패키지 없이 직접 만든다: 주요 형태 path를 복제해 `fill="currentColor" opacity="0.2"`로 뒤에 깔고, 위 레이어는 `stroke="currentColor"`.
- 색: 두 톤 모두 `currentColor` 하나에서 나오게 해 브랜드 primary 토큰 하나로 제어한다. 아이콘마다 다른 색을 주지 않는다.
- 크기·선 두께도 통일한다(예: 24px, stroke 1.5~2).

### ④ 아일랜드 UI 걷어내기

아일랜드 UI = 화면 가장자리에서 떨어져 떠 있는 둥근 컨테이너들. 대표적으로 (a) 위·옆에 여백을 두고 떠 있는 알약형 플로팅 내비/헤더(radius + 그림자 + blur), (b) 회색 배경 위에 큰 radius와 그림자로 떠 있는 섹션 카드·벤토 박스.

판정 (`4_islandUI`):
- `floatingBars`가 있으면 FAIL. 하단 고정 CTA 바도 떠 있는 알약형이면 포함한다(가장자리에 붙은 바는 해당 없음).
- `cards`: 섹션 수준(폭이 넓고 큰 radius·그림자) 카드가 여러 개 떠 있으면 FAIL. 가격표·후기처럼 작은 반복 카드 1세트는 스크린샷을 보고 판단한다 — 그림자·큰 radius로 "떠 있는" 느낌이면 FAIL, 평평하게 구획만 나누면 PASS.

수정:
- 헤더/내비: 화면 상단·좌우에 붙인다(`top: 0`, 좌우 여백 0, radius 0). 그림자 대신 하단 1px 보더(기존 border 토큰)로 구분한다. blur는 필요할 때만 남긴다.
- 섹션 카드: 섹션 자체를 카드로 감싸지 말고 전체 폭 배경으로 펼친다. 구분은 여백, 배경색 교대(기존 토큰 2개 이내), 1px 구분선으로 한다.
- 남는 카드는 그림자를 없애고 radius를 줄인다(≤ 8px 또는 기존 토큰의 작은 값). 테두리로 경계를 준다.
- 하단 고정 CTA는 가장자리에 붙은 전체 폭 바로 바꾼다(launch-check의 "모바일 하단 고정 CTA" 항목은 유지된다).

### ⑤ 텍스트 색 대비

`design:accessibility-review` 스킬과 겹치는 항목이다. design-check는 수치로 잴 수 있는 부분(`5_contrast`)만 맡는다.

판정: `5_contrast.fails`가 0이면 PASS. `items`는 나쁜 순이며 일반 글자 4.5:1, 큰 글자(≥24px, 또는 ≥18.66px+굵기 700) 3:1이 기준이다. `unknown`은 배경 이미지·그라데이션 위 글자라 못 잰 것 — 스크린샷으로 판정한다. `unknown`이 `checked`의 30% 이상이면 PASS가 아니라 MANUAL/WARN으로 보고한다. (oklch·color-mix 같은 색은 캔버스로 변환해 잰다.)

수정: 글자색을 기존 토큰 중 더 진한 값으로 올린다(예: gray-400 → gray-600). 새 색을 만들지 않는다. 브랜드색 위 흰 글자가 모자라면 배경 토큰을 한 단계 진하게 쓴다.

### ⑥ 터치 영역 (모바일만)

판정: `6_touchTargets.small`(너비 또는 높이 < 44px)과 `tooClose`(서로 8px 미만) 둘 다 비어야 PASS. 문장 속 인라인 링크는 제외된다. 데스크톱 결과는 `skipped`.

수정: `min-height: 44px; min-width: 44px`와 padding으로 키운다(보이는 크기를 못 키우면 padding으로 클릭 영역만 확장). 인접 타깃은 `gap: 8px` 이상.

### ⑦ 타이포그래피

판정 (`7_typography`):
- `steps` > 4 → FAIL (글자 크기 단계 4개 이하). `sizes`에서 어떤 크기가 몰려 있는지 본다.
- `longHeadings`가 있으면 FAIL (h1–h3가 3줄 이상).
- `smallBody.count` > 0 → FAIL (p/li 16px 미만).
- `longLines`가 있으면 FAIL (한글 한 줄 > 45자, 영문 > 75자 — 추정치).

수정: 흩어진 크기를 기존 토큰으로 ≤4단 스케일에 맞춘다. 본문은 16px 이상. 한글 본문 폭은 `max-width: 40em` 안팎(한 줄 35~45자). 제목은 문구를 줄이거나 폭을 넓혀 2줄 안으로.

### ⑧ 강조색 개수

판정: `8_colorCount.accentCount` ≤ 2면 PASS. `palette`(상위 12색)를 DESIGN.md/토큰과 대조해 토큰에 없는 색도 같이 보고한다.

수정: 튀는 강조색을 브랜드 토큰 1~2개로 흡수한다. 상태색(에러 빨강 등)은 의미가 있을 때만 남긴다.

### ⑨ radius·그림자 단계

판정: `9_radiusShadow.radiusSteps` ≤ 3(pill 제외), `shadowSteps` ≤ 2면 PASS.

수정: radius를 기존 토큰의 3단 이내(예: 4/8/pill)로, 그림자는 2종 이내로 정리한다. ④와 같이 하면 그림자는 대부분 사라진다.

### ⑩ 포커스 표시

`design:accessibility-review`와 겹치는 항목이며 design-check는 자동 측정 가능한 부분만 본다.

판정 (`10_focus`): `suppressedRules`(`:focus`에서 outline을 끄거나 투명으로 만들고 대체 없음)와 `noIndicator`(실제 포커스해도 보이는 변화 없음)가 모두 비어야 PASS. `tested === 0`이면 MANUAL. `docFocused: false`면 창 포커스가 없어 결과가 틀릴 수 있다. input/select/textarea는 부작용 때문에 실제 포커스는 안 하고 CSSOM 스캔만 한다(`formControlsSkipped`).

주의: ⑩은 다른 측정 후 **마지막에** 돌리고, 뷰포트를 바꾸거나 스크린샷을 찍기 전에 페이지를 새로고침한다. 직전에 마우스 클릭이 있었으면 프로그램 포커스가 `:focus-visible`을 건너뛰어 가짜 `noIndicator`가 나올 수 있다.

수정: `:focus-visible { outline: 2px solid <brand>; outline-offset: 2px }`. 대체 표시 없이 outline을 지우지 않는다. 마우스 클릭에서 링이 거슬리면 `:focus:not(:focus-visible)`에서만 끈다.

### ⑪ 이미지 크기 미지정 (CLS)

판정: `11_cls.unsizedCount`가 0이면 PASS. 이건 위험 신호일 뿐이고 실제 CLS 수치는 Lighthouse로 재야 한다.

수정: `<img width height>` 속성을 넣거나 CSS `aspect-ratio`를 준다.

### ⑫ 한 화면 CTA 중복

판정: `12_ctaDuplication.bands`가 비어야 PASS. 한 화면 높이 구간(band)에 같은 스타일의 CTA가 3개 이상이면 FAIL.

수정: 화면당 primary 1개만 남기고 나머지는 secondary(외곽선) 또는 텍스트 링크 스타일로 낮춘다.

## 소스에서 찾기

스크립트 결과의 요소 라벨(태그·클래스·텍스트)로 소스를 grep한다. 자주 쓰는 패턴:

| 항목 | 검색 패턴 (Tailwind / CSS) |
|---|---|
| ② 파스텔 타일 | `bg-\w+-(50\|100\|200)` 와 `rounded` + `p-\d` 가 아이콘을 감싸는 곳, CSS `background: #[eEfF]`... + `border-radius` |
| ③ 아이콘 세트 | `from ['"](lucide-react\|@heroicons\|react-icons\|@phosphor-icons)`, `class="(fa\|bi\|ri\|ph)[ -]`, 이모지 문자 |
| ④ 플로팅 바 | `(fixed\|sticky)` + `(top-[1-9]\|inset-x-[1-9]\|mx-\|mt-)` + `rounded-(xl\|2xl\|3xl\|full)` + `shadow` |
| ④ 아일랜드 카드 | `rounded-(2xl\|3xl\|\[2[0-9]px\])` + `shadow-(md\|lg\|xl\|2xl)`, CSS `border-radius: (1[6-9]\|[2-9]\d)px` + `box-shadow` |
| ⑤ 낮은 대비 | `text-gray-(300\|400)`, `text-slate-(300\|400)`, CSS `color: #(b\|c\|d)[0-9a-f]{2,5}` |
| ⑥ 작은 타깃 | `(h\|w)-([1-9]\|10)` 버튼, `p-0` 아이콘 버튼, `gap-[0-1]` |
| ⑦ 타이포 | `text-(xs\|sm)` (본문), `font-size: 1[0-5]px`, `text-\[\d+px\]` |
| ⑧ 색 | `(bg\|text\|border)-(red\|green\|purple\|orange\|pink\|teal)-\d`, 토큰 밖 `#[0-9a-f]{6}` |
| ⑨ radius·그림자 | `rounded-` 종류 수, `shadow-` 종류 수, `border-radius:`/`box-shadow:` 값 |
| ⑩ 포커스 | `outline-none`, `outline:\s*(none\|0)`, `:focus\s*\{` |
| ⑪ CLS | `<img` 중 `width=`/`height=` 없는 것, `<iframe`, `<video` |
| ⑫ CTA | 같은 `bg-` 클래스의 `<button`/`<a` 반복 |
| ① 순서 뒤집기 | `order-\d`, `flex-row-reverse`, `flex-col-reverse`, `grid-flow-dense`, CSS `order:` |

## 보고

```
# 디자인 점검 — <대상>
| # | 항목 | 데스크톱 | 모바일 | 근거 |
|---|---|---|---|---|
| ① | 유저 플로우 순서 | ✅/❌/⚠️ | ✅/❌/⚠️ | 제목 순서, 단계 번호·순서 |
| ② | 아이콘 파스텔 배경 | | | 타일 n개 (위치) |
| ③ | 듀오톤 통일 | | | 세트/톤 분포, 이모지 |
| ④ | 아일랜드 UI | | | 플로팅 바, 떠 있는 카드 n개 |
| ⑤ | 색 대비 | | | 실패 n개 (최저 비율), unknown n |
| ⑥ | 터치 영역 | | | 작은 타깃 n, 8px 미만 간격 n (데스크톱은 -) |
| ⑦ | 타이포 | | | 크기 단계 n, 긴 제목, 16px 미만 본문, 긴 줄 |
| ⑧ | 강조색 개수 | | | 색상 계열 n, 토큰 밖 색 |
| ⑨ | radius·그림자 | | | radius n단, 그림자 n종 |
| ⑩ | 포커스 | | | 억제 규칙, 표시 없는 요소 n |
| ⑪ | CLS 위험 | | | 크기 미지정 미디어 n (Lighthouse 미확인) |
| ⑫ | CTA 중복 | | | 같은 스타일 CTA 3개 이상인 구간 |

## 고칠 것 (우선순위순)
1. <파일:줄> — 무엇을 어떻게
## 확인 못 한 것
```

우선순위: ① 플로우(전환에 직결) > ⑤ 색 대비 > ⑩ 포커스(접근성) > ④ 아일랜드(전체 인상) > ② 파스텔 타일 > ③ 아이콘 통일 > ⑥ 터치 영역 > ⑦ 타이포 > ⑫ CTA 중복 > ⑧ 강조색 > ⑨ radius·그림자 > ⑪ CLS. 단 ②와 ③은 같은 아이콘을 건드리므로 한 번에 수정한다. ⑤·⑩은 `design:accessibility-review`와 겹치므로 전체 접근성 리뷰는 그쪽에 맡기고 여기서는 수치 항목만 다룬다.

APPLY 후에는 같은 두 뷰포트에서 스크린샷과 스크립트를 다시 돌려 수치(`count`, `nonDuotone`, `floatingBars`, `inOrder`, `fails`, `steps`, `accentCount`, `noIndicator` 등)가 바뀐 것을 보고에 넣는다.
