---
name: write-shopping-review
description: Create Korean post-purchase reviews from a product-description URL, the user's real experience, and the marketplace where the item was bought. Use for Coupang, Naver Shopping or Smart Store, Musinsa, Danggeun, and other online marketplaces when the user wants a paste-ready review that starts with five 0.0–5.0 ratings and follows current platform rules and reader context.
---

# Write Shopping Review

Create a factual, paste-ready Korean review. Treat the user's experience as the only source for personal claims.

## Required dependency

Invoke the bundled `anti-ai-slop-writing` skill before drafting any ratings or prose. Load its `SKILL.md` and `references/banned-words.md`, then apply every rule to the complete output.

If that skill cannot be loaded, stop and tell the user that the writing dependency is unavailable. Do not draft a fallback review.

## Collect inputs

Require all of the following:

- Product-description URL
- Marketplace name
- Real experience from purchase through use

Ask once for every missing required input. Also accept optional product option, size, color, use period, usage setting, preferred length, desired tone, and ratings.

Do not treat product-page copy as the user's experience. Never invent purchase status, delivery speed, packaging condition, measurements, durability, reactions, effects, compliments, repurchase intent, or comparison history.

## Inspect the sources

1. Open the exact product URL and capture only visible, relevant facts such as the product name, option, materials, stated functions, care method, and seller claims.
2. Identify the marketplace from the user's input. Do not infer it only from a redirected URL when the user names a different purchase channel.
3. Check the marketplace's current official review, content, advertising, prohibited-content, and privacy rules with available web tools. Prefer the marketplace's own help or policy pages.
4. If the product page needs login or blocks access, ask the user to paste the relevant description. If official rules cannot be checked, say so outside the paste-ready review and use the strict baseline in [platform-guidance.md](references/platform-guidance.md).

Do not copy seller wording at length. Separate seller claims from observed results, and omit claims the user did not personally verify.

## Choose and score five criteria

Read [rating-rubric.md](references/rating-rubric.md). Select exactly five criteria that fit the product and have support in the user's account.

Use one decimal place from `0.0` through `5.0`. Infer a score only when the user's words give a clear positive, mixed, or negative signal. Ask a short follow-up when a score would depend on a guess.

Do not calculate or print an overall average unless the user asks.

## Adapt to the marketplace

Read [platform-guidance.md](references/platform-guidance.md) and use the matching platform section. Treat audience notes as writing choices, not demographic facts. Current official rules override the reference file.

For an unlisted marketplace, inspect its official rules and visible review form, then match its field limits, tone, and review purpose. Never promise that a platform will approve a review.

## Draft

Start with this exact shape, replacing labels and scores:

```text
[평가 항목 1] 0.0/5.0
[평가 항목 2] 0.0/5.0
[평가 항목 3] 0.0/5.0
[평가 항목 4] 0.0/5.0
[평가 항목 5] 0.0/5.0

[후기 본문]
```

Keep the five ratings as the first five non-empty lines. Use concise labels that a shopper can understand without a legend.

Write the body in first person and ground each judgment in supplied experience. Mention a drawback plainly when the user reported one. Preserve the user's vocabulary, speech level, and degree of enthusiasm unless it conflicts with platform rules.

For incentivized, sponsored, gifted, or affiliate purchases, include the disclosure required by the platform and applicable law. Never disguise compensation or ask the user to do so.

## Final check

Before returning the draft:

1. Re-run the `anti-ai-slop-writing` self-check on the rating block and body.
2. Confirm that the output begins with exactly five scored items and every score has one decimal place.
3. Trace every personal claim to the user's input.
4. Remove health, performance, authenticity, seller, or durability claims that lack support.
5. Remove personal data, order numbers, contact details, abusive language, copied reviews, keyword stuffing, and instructions that manipulate review moderation.
6. Confirm that the tone and length fit the named marketplace and its current official rules.

Return the paste-ready rating block and review first. Put any access limitation or policy note after it under `검토 메모`, clearly outside the review.
