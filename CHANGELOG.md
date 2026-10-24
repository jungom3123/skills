# Changelog

## 2026-10-25 (2)
- launch-check: add items 20-24 (canonical/noindex, form consent/required/spam protection, HTTPS & redirect chain, lang/viewport/theme-color, mixed content) with edge-case fixtures and a network-free redirect test.
- design-check: add checks 5-12 (WCAG contrast incl. oklch colors, touch targets, type scale, accent count, radius/shadow steps, focus indicator, unsized media, duplicate CTAs); page-wide sampling with a `truncated` flag instead of a silent element cap.

## 2026-10-25
- Add `launch-check` skill: 19-item pre-launch checker (static Python script for build dirs and live URLs, plus browser checks for CTAs and speed).
- Add `design-check` skill: browser audit script and fix guide for user-flow order, pastel icon tiles, duotone icons and island UI.
