# Validation — 2026-10-16

## Verified

- The bundled `skill-creator/scripts/quick_validate.py` passed for the source skill
  and the installed global copy. PyYAML was installed only in a temporary work
  directory for validation, not added as a skill dependency.
- All package text files decoded as UTF-8. Relative Markdown links resolved.
  UI metadata met the short-description length constraint, contained the skill
  invocation in its default prompt, and left automatic selection enabled.
- The SVG parsed as XML with a viewBox, title, and description. A headless
  Microsoft Edge render at 1280 × 440 was visually inspected for layout and text.
- PowerShell copy installation succeeded in an isolated work directory.
  A second installation attempt was rejected by the existing-target guard,
  and the existing SKILL.md hash remained unchanged.
- The global copy at `C:/Users/Administrator/.codex/skills/tech-discovery-radar`
  contained four files matching the source files by SHA-256.

## Behavioral check

One fresh-context baseline agent and one independent skill-enabled agent
responded to the same scenario: a small, single-user HTML/JS todo app using
localStorage, with actual source inaccessible and no current vendor documents.
Both were restricted from changes and browsing.

The baseline acknowledged missing source but omitted per-candidate evidence
labels and the full cost, maintenance, and incremental-adoption detail for TOP 5.
The skill-enabled report supplied six sections, explicit per-candidate evidence
and unavailable-code labels, implementation and maintenance costs, adoption
conditions, distinct additional concepts, and conditional deferral advice.
It did not claim to have read project files or verified current vendor facts.
No implementation was initiated.

This is one qualitative scenario, not a statistical evaluation or a guarantee
that every model follows the instructions. No measured accuracy or performance
improvement is claimed.

## Not verified

- Codex UI discovery in a newly opened chat. Files were installed and validated;
  an in-app skill-list refresh was not observed.
- The macOS/Linux installation snippet on those operating systems.
- A real production-project analysis, runtime security assessment, or performance
  benchmark. The example report is explicitly fictional.
- GitHub's Mermaid rendering before publication. Diagram syntax was reviewed;
  the SVG banner was rendered locally.

The package contains instructions and references, without production executable
code. Structural checks do not establish the correctness of future technical
recommendations or enforce read-only filesystem access.
