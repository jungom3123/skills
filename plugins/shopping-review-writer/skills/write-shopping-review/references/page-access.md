# Product-page access ladder

Use the first method that yields reliable product information. Stop when access controls require evasion.

## Permitted sequence

1. Open the exact URL with the available web reader and follow ordinary redirects.
2. Open the URL in the interactive in-app browser so the page can run normal JavaScript and use the user's existing signed-in session. Let the user complete login or CAPTCHA themselves.
3. Follow an official canonical, mobile, print, share, or accessibility page only when the site links to it or documents it.
4. Read public structured data already delivered by the page, including JSON-LD, Open Graph fields, and visible embedded product data.
5. Use the marketplace's public official API, product feed, or share metadata only when the endpoint is documented or openly available and no private credential is needed.
6. Search the exact product code, model name, and option on the same official marketplace or manufacturer domain. Cross-check identity before using any fact.
7. Ask the user for screenshots or pasted product details. Read supplied screenshots with image tools and keep listing-only facts separate from personal experience.

When the exact listing stays blocked, a manufacturer page may supply model-wide specifications. Do not use another seller's option, price, bundle, stock, delivery promise, or promotion as if it came from the provided listing.

## Prohibited methods

Do not:

- Solve or outsource CAPTCHA challenges
- Bypass login, paywalls, regional restrictions, or access-control checks
- Rotate proxies, spoof device identity, or change user agents to evade bot detection
- Harvest, forge, replay, or extract anti-bot tokens, cookies, API keys, or signed requests
- Use hidden private APIs or credentials taken from page scripts
- Overload the site with repeated requests
- Use mirrors or archives for the purpose of defeating a current restriction

Do not claim success when only a search snippet or a different seller page was available.

## Reporting a limitation

Keep the review paste-ready, then add a separate note:

```text
검토 메모
제공된 상품 페이지는 접근 제한으로 직접 확인하지 못했습니다. 아래 후기는 사용자가 제공한 경험과 동일 모델로 확인된 공식 제조사 정보만 사용했습니다. 정확한 옵션·구성품은 게시 전에 확인해 주세요.
```

Shorten or adapt the note to match what was and was not verified.
