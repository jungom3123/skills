# web-check-skills

Claude Code skills for checking a website before launch.

| Skill | What it checks |
|---|---|
| [`launch-check`](launch-check/SKILL.md) | 24 pre-launch items: above-the-fold CTA, sticky mobile CTA, testimonials, FAQ, response-time notice, thank-you page, OG tags, unique titles, meta descriptions, internal links, breadcrumbs, 404, image alt, robots.txt, JSON-LD, privacy policy, sitemap.xml, favicon, image optimization, canonical/noindex, form consent & spam protection, HTTPS & redirects, lang/viewport/theme-color, mixed content |
| [`design-check`](design-check/SKILL.md) | 12 design items: clear user-flow order, no pastel tiles behind icons, unified duotone icons, no island UI, WCAG contrast, touch targets, type scale, accent color count, radius/shadow steps, focus indicator, unsized media (CLS), duplicate CTAs |

## Install

Copy (or clone) the skill folders into `~/.claude/skills/`.

## Usage

```bash
python launch-check/scripts/launch_check.py <built-site-dir | https://url>
```

`design-check/scripts/design_audit.js` runs inside the page (browser devtools or a browser tool's JS eval) and returns JSON.

## Tests

```bash
python launch-check/tests/test_launch_check.py
```

`design-check/tests/bad.html` and `good.html` are fixtures for the browser script: `bad` should fail all 12 items, `good` should pass all 12.
