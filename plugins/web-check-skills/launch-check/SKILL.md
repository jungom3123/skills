---
name: launch-check
description: 웹사이트 출시 전 24개 항목 점검(첫 화면 CTA, 모바일 하단 고정 CTA, 고객 후기, FAQ 5개, 답변 소요 시간 안내, 감사 페이지, OG 태그, 고유 title, meta description, 내부 링크, 브레드크럼, 404, 이미지 alt, robots.txt, JSON-LD, 개인정보 처리방침, sitemap.xml, 파비콘, 이미지 최적화·속도, canonical·noindex, 폼 검증·스팸 방지·동의, HTTPS·리다이렉트, 기본 메타(lang·viewport·theme-color), mixed content). 사용자가 "출시 전 점검", "런칭 체크리스트", "배포 전에 사이트 확인", "SEO 점검", "OG 태그 있는지 봐줘", "사이트 오픈 전에 빠진 거 없는지" 등을 말하거나, 랜딩·홈페이지를 배포/공개하기 직전이라면 이 스킬을 사용한다. 로컬 빌드 폴더나 배포된 URL 모두 지원.
---

# 출시 전 웹사이트 점검

정적 검사 스크립트로 24개 항목을 자동 판정하고, 브라우저가 있어야 알 수 있는 항목(첫 화면 CTA, 모바일 고정 CTA, 실제 속도)은 브라우저로 직접 확인한다. 결과는 항목별 ✅/❌/⚠️ 표와 수정 우선순위로 보고한다.

## 1. 점검 대상 정하기

- **배포된 URL / 실행 중인 dev 서버** → URL 모드. 가장 정확하다(실제 404 상태 코드, robots.txt, 리다이렉트까지 보임).
- **정적 HTML 프로젝트** → 프로젝트 폴더 그대로.
- **프레임워크(Next.js, Astro, Vite 등)** → 소스에는 완성된 HTML이 없다. 빌드 산출물(`out/`, `dist/`, `build/`)을 쓰거나, dev 서버를 띄우고 URL 모드로 돌린다. SPA(클라이언트 렌더링)는 정적 HTML이 거의 비어 있으므로 URL 모드 결과도 FAIL이 과하게 나올 수 있다 — 그 경우 해당 항목을 브라우저에서 재확인하고 보고서에 명시한다.

대상이 불분명하면 사용자에게 URL인지 폴더인지 한 번만 묻는다.

## 2. 자동 검사 실행

```bash
python ~/.claude/skills/launch-check/scripts/launch_check.py <폴더 또는 URL> [--max-pages 40] [--json]
```

스크립트는 표준 라이브러리만 쓴다. URL 모드는 같은 도메인을 최대 `--max-pages`개까지 따라가며 수집한다.

결과 해석:
- ❌ FAIL: 없거나 깨짐. 출시 전 수정 대상.
- ⚠️ WARN: 있지만 부족하거나 휴리스틱이라 확신이 낮음. 직접 확인 후 판정을 확정한다.
- 👀 MANUAL: 브라우저 확인 필요(아래 3단계).

휴리스틱 항목(후기, FAQ, 답변 시간, 감사 페이지)은 문구 패턴으로 찾는다. FAIL이어도 실제로는 다른 표현으로 존재할 수 있으니, 해당 페이지 텍스트를 훑어보고 판정을 바로잡는다. 반대로 PASS여도 근거 문구가 엉뚱하면(예: "후기"가 푸터 링크 한 줄뿐) 강등한다.

## 3. 브라우저 확인 (항목 1, 2, 19)

사용자의 브라우저 선호(CLAUDE.md 등)를 따른다. 브라우저를 쓸 수 없으면 이 항목들은 MANUAL로 남기고 사용자가 직접 확인하도록 보고한다.

각 뷰포트(데스크톱 1440×900, 모바일 375×812)에서 페이지를 열고 아래 스크립트를 실행한다:

```js
(() => {
  const re = /문의|상담|신청|시작|무료|체험|구매|예약|가입|다운로드|견적|contact|get started|start|sign ?up|try|book|demo|buy|quote/i;
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const ctas = [...document.querySelectorAll('a,button,[role=button]')].filter(el => vis(el) && re.test(el.innerText));
  const aboveFold = ctas.filter(el => el.getBoundingClientRect().top < innerHeight)
    .map(el => ({ text: el.innerText.trim().slice(0, 30), top: Math.round(el.getBoundingClientRect().top), w: Math.round(el.offsetWidth), h: Math.round(el.offsetHeight) }));
  window.scrollTo(0, document.body.scrollHeight / 2);
  const sticky = [...document.querySelectorAll('body *')].filter(el => {
    const s = getComputedStyle(el); if (!['fixed', 'sticky'].includes(s.position) || !vis(el)) return false;
    const r = el.getBoundingClientRect(); return r.bottom >= innerHeight - 4 && r.top > innerHeight / 2 && el.querySelector('a,button');
  }).map(el => el.innerText.trim().slice(0, 40));
  window.scrollTo(0, 0);
  return { viewport: [innerWidth, innerHeight], aboveFold, stickyBottom: sticky };
})()
```

- **항목 1 (첫 화면 CTA)**: `aboveFold`가 두 뷰포트 모두에서 비어 있지 않고, 버튼이 눈에 띄게 크면(모바일 높이 44px 이상) PASS. 스크린샷으로 시각적 명확성도 본다.
- **항목 2 (모바일 하단 고정 CTA)**: 모바일 뷰포트에서 `stickyBottom`에 CTA가 있으면 PASS. 쿠키 배너·채팅 위젯만 잡혔다면 FAIL.
- **항목 19 (속도)**: 가능하면 `npx lighthouse <url> --only-categories=performance --form-factor=mobile --quiet --output=json` 또는 PageSpeed Insights로 LCP/CLS를 확인한다. 못 돌렸다면 "실측 안 함"이라고 명시한다.

## 4. 보고

이 형식으로 보고한다:

```
# 출시 전 점검 결과 — <대상>
요약: ✅ n · ❌ n · ⚠️ n · 👀 n (출시 가능 여부 한 줄)

## 먼저 고칠 것
1. <가장 치명적인 FAIL> — 왜 문제인지 한 줄, 어디를 어떻게 고치는지
...

## 전체 결과
| # | 항목 | 결과 | 근거 |
(24행 전체)

## 확인 못 한 것
- <MANUAL로 남은 항목과 이유>
```

우선순위 기준: 검색·공유를 막는 것(robots.txt 전체 차단, noindex/canonical 오류, https 미적용, title/OG 누락, 깨진 링크) > 전환을 막는 것(CTA, 감사 페이지, 문의 안내) > 법적 의무(개인정보 처리방침, 폼 동의 체크박스) > 품질 개선(alt, 이미지 최적화, 브레드크럼).

사용자가 수정까지 요청하면 FAIL부터 고치고, 고친 뒤 스크립트를 다시 돌려 결과가 바뀐 것을 확인한다.

## 항목별 합격 기준 (참고)

| # | 항목 | 합격 기준 |
|---|---|---|
| 1 | 첫 화면 CTA | 데스크톱·모바일 모두 스크롤 없이 CTA 보임 |
| 2 | 모바일 하단 고정 CTA | 모바일 스크롤 중 하단에 CTA 고정 |
| 3 | 활용 사례·후기 | 후기/사례 섹션 존재 |
| 4 | FAQ | 질문 5개 이상 (FAQPage 스키마 권장) |
| 5 | 답변 소요 시간 | "N시간/영업일 이내 답변" 류 문구 |
| 6 | 감사 페이지 | 문의 제출 후 이동하는 별도 페이지 |
| 7 | OG 태그 | 전 페이지 og:title/description/image, 이미지는 절대 URL·1200×630 권장 |
| 8 | title | 전 페이지 존재·중복 없음 |
| 9 | meta description | 전 페이지 존재, 50~160자, 중복 없음 |
| 10 | 내부 링크 | 깨진 링크·고아 페이지 없음 |
| 11 | 브레드크럼 | 홈 제외 하위 페이지에 표시 (BreadcrumbList 스키마 권장) |
| 12 | 404 | 없는 경로가 HTTP 404 + 사이트 디자인·홈 링크 |
| 13 | alt | 모든 img에 의미 있는 alt (장식용은 `alt=""`) |
| 14 | robots.txt | 존재, 전체 차단 아님, Sitemap 지정 |
| 15 | JSON-LD | 유효한 JSON, 홈에 Organization/WebSite 등 |
| 16 | 개인정보 처리방침 | 페이지 존재 + 푸터 등에서 링크 |
| 17 | sitemap.xml | 존재, 절대 URL |
| 18 | 파비콘 | `<link rel=icon>` 또는 /favicon.ico |
| 19 | 이미지·속도 | WebP/AVIF, 첫 이미지 외 lazy, 200KB 이하, LCP < 2.5s |
| 20 | canonical·noindex | 콘텐츠 페이지에 noindex 없음(감사·404는 제외), 페이지별 절대 URL canonical, 전부 한 URL로 모이지 않음 |
| 21 | 폼 검증·스팸 방지·동의 | required 필드, 개인정보 동의 체크박스+문구, 허니팟 또는 캡차, 오류 메시지(빈 값 제출로 브라우저 확인) |
| 22 | HTTPS·리다이렉트 | URL 모드 전용. http→https, 리다이렉트 2단계 이하, www/non-www 한쪽으로 통일 |
| 23 | 기본 메타 | `<html lang="ko">`, viewport 필수, theme-color 권장 |
| 24 | mixed content | https 페이지에서 http:// 이미지·스크립트·CSS·iframe·미디어 없음, og:image도 https |
