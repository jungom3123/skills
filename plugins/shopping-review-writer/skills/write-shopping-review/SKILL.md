---
name: write-shopping-review
description: Create detailed Korean post-purchase reviews from a product-description URL, the user's real experience, and the marketplace where the item was bought. Use for Coupang, Naver Shopping or Smart Store, Musinsa, Danggeun, and other online marketplaces when the user wants a paste-ready review that starts with five 0.0–5.0 ratings, draws useful context from verified product-page facts, handles ordinary page-access failures through permitted fallback sources, and follows current platform rules.
---

# Write Shopping Review

Create a factual, detailed, paste-ready Korean review. Treat the user's experience as the only source for personal claims, and use verified page facts to explain the product context without turning seller statements into personal experience.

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

1. Read [page-access.md](references/page-access.md), then follow its access ladder for the exact product URL.
2. Capture only verified, relevant facts such as the product name, option, dimensions, weight, materials, components, stated functions, compatibility, care method, and seller claims.
3. Record the source of each fact. Mark seller statements as `판매 페이지 안내` or equivalent when the wording could be mistaken for an observed result.
4. Identify the marketplace from the user's input. Do not infer it only from a redirected URL when the user names a different purchase channel.
5. Check the marketplace's current official review, content, advertising, prohibited-content, and privacy rules with available web tools. Prefer the marketplace's own help or policy pages.
6. Read [platform-limits.md](references/platform-limits.md). If that file marks the named marketplace's maximum as unverified, check the current official review form or help page once. If it still cannot be verified, tell the user and ask for the maximum before drafting the review.

Do not copy seller wording at length. Separate seller claims from observed results. Omit unverifiable claims, and never imply that a specification came from the exact listing when it came from a manufacturer page or another official source.

If the exact listing remains inaccessible after the permitted access ladder, continue only with the user's experience and independently verified official facts that clearly match the same product and option. Put the limitation in `검토 메모`. Ask the user for screenshots or pasted text when the exact option, composition, or listing-only detail would change the review.

## Choose and score five criteria

Read [rating-rubric.md](references/rating-rubric.md). Select exactly five criteria that fit the product and have support in the user's account.

Use one decimal place from `0.0` through `5.0`. Infer a score only when the user's words give a clear positive, mixed, or negative signal. Ask a short follow-up when a score would depend on a guess.

Do not calculate or print an overall average unless the user asks.

## Adapt to the marketplace

Read [platform-guidance.md](references/platform-guidance.md) and use the matching platform section. Treat audience notes as writing choices, not demographic facts. Current official rules override the reference file.

For an unlisted marketplace, inspect its official rules and visible review form, then match its field limits, tone, and review purpose. Never promise that a platform will approve a review.

## Draft

Read [review-expansion.md](references/review-expansion.md). Unless the user or platform sets a shorter limit, target roughly 900–1,500 Korean characters for a normal product review when the sources contain enough distinct facts.

Apply the verified or user-confirmed character limit to the entire paste-ready block, including the five rating lines, blank lines, and review body. Count Unicode characters after drafting. Apply the safety buffer defined in [platform-limits.md](references/platform-limits.md) unless the user asks to use nearly all available space. If the draft is too long, remove the least useful page context first; do not remove a material drawback or alter the user's experience.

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

Write personal observations in first person and ground each judgment in supplied experience. Use verified product details to add selection context, explain how a specification relates to the user's use case, or help another shopper decide whether the same option fits. Mention a drawback plainly when the user reported one. Preserve the user's vocabulary, speech level, and degree of enthusiasm unless it conflicts with platform rules.

Do not lengthen the review by repeating a benefit, stacking vague praise, or paraphrasing the user's sentence several times. Every paragraph must add a new fact, condition, comparison supplied by the user, tradeoff, or purchase-decision implication.

For incentivized, sponsored, gifted, or affiliate purchases, include the disclosure required by the platform and applicable law. Never disguise compensation or ask the user to do so.

## Final check

Before returning the draft:

1. Re-run the `anti-ai-slop-writing` self-check on the rating block and body.
2. Confirm that the output begins with exactly five scored items and every score has one decimal place.
3. Trace every personal claim to the user's input.
4. Remove health, performance, authenticity, seller, or durability claims that lack support.
5. Remove personal data, order numbers, contact details, abusive language, copied reviews, keyword stuffing, and instructions that manipulate review moderation.
6. Confirm that the tone and length fit the named marketplace and its current official rules.
7. Confirm that page-derived facts are traceable, accurately qualified, and not written as the user's own observations.
8. Confirm that each paragraph adds information instead of padding the word count.
9. Count the entire paste-ready block and confirm that it is below the verified or user-confirmed maximum. Do not guess an unknown platform limit.

Return the paste-ready rating block and review first. Put any access limitation or policy note after it under `검토 메모`, clearly outside the review.
