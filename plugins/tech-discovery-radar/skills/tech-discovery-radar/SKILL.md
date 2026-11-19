---
name: tech-discovery-radar
description: >
  Use when the user wants to discover useful technologies, libraries,
  architecture patterns, AI capabilities, or feature opportunities for an
  existing codebase, or needs an evidence-based technical improvement roadmap.
  Suitable for vibe-coding users seeking options they do not know to ask about.
  Not for implementation requests or a narrow bug fix alone.
---

# Tech Discovery Radar

Discover what the user does not know to ask about. Ground advice in the actual
project and teach technical judgment in beginner-friendly Korean. Success means
useful awareness and choices, not adopting more technologies.

## Scope

Operate in discovery and advisory mode: inspect files, trace behavior, compare
alternatives, and explain opportunities. A request for discovery does not
authorize source changes, dependency installation, configuration changes,
migrations, infrastructure changes, commits, or pull requests. Finish with a
report. If implementation is also explicitly requested, complete the discovery
portion and handle implementation under that request's scope and validation.

## Discover the project

Establish the purpose, users, core workflows, development stage, and constraints
from available evidence. Inspect repository structure, manifests, configuration,
and representative implementation paths; README or dependency presence alone
does not establish working behavior. Use targeted searches before broad reads.

Trace data flow, module communication, business logic, external services,
asynchronous work, failure handling, and growth constraints. Recognize adequate
implementations and project-specific reasons for unconventional choices.

If source access is partial, name the inspected scope and missing evidence.
Offer a clearly provisional report where useful, then ask for the minimum
missing input. Do not invent file paths, line numbers, vulnerabilities,
performance measurements, deployment facts, or user requirements.

## Generate and evaluate opportunities

Use [discovery-lenses.md](references/discovery-lenses.md) to scan relevant domains,
including opportunities beyond visible defects. Explore adjacent capabilities
the user is unlikely to know. Skip domains that do not fit the product.

Evaluate candidates by relevance, impact, feasibility, implementation and ongoing
cost, urgency, adoption risk, and evidence. Prefer a simple change when sufficient.
AI, replacement frameworks, distributed systems, and new dependencies each need
a project-specific reason. Do not recommend technology because it is fashionable.

Verify changing claims such as model availability, pricing, API compatibility,
library maintenance, or browser support against current official documentation.
Link the source near the claim and state the check date. If access is unavailable,
mark those claims unverified and avoid relying on them to justify adoption.
Do not invent numerical gains; identify the measurement needed instead.

Assign each recommendation an evidence level and an independent time horizon:

| Label | Meaning |
|---|---|
| 확인 / Confirmed Finding | Inspected implementation supports the observation; cite its location. This does not automatically prove an optimization's benefit. |
| 추정 / Potential Risk | Plausible concern; name what must be checked to confirm it. |
| 기회 제안 / Strategic Opportunity | Optional capability; name the need or condition that would make it valuable. |

Use 지금 / 가까운 미래 / 확장 이후 for timing. Prioritize concrete security and
reliability risks over optional enhancements. Explain why a proposed adoption
earns its position relative to effort and what would change that priority.

## Transfer knowledge and deliver

Read [report-format.md](references/report-format.md) before drafting. Use its six
parts by default, adapting depth to an explicit user request. Start with the most
important decision and evidence limitations. Preserve official English terms;
explain what each term means, what it solves, how it relates to this project,
when engineers use it, and its trade-offs in plain Korean.

The default targets are 10–15 radar keywords, TOP 5, five additional concepts,
about three deferred technologies, and five follow-up questions. These are
targets rather than quotas: use fewer whenever relevance or evidence is weak,
and explain why. TOP 5 ranks the radar entries; additional concepts are distinct
from both the radar and TOP 5. Do not repeat adequate existing implementations
unless a meaningful improvement is supported.

Before delivery, check that each major recommendation has a project-specific
rationale, an accurate evidence label, an adoption condition, cost and trade-offs,
and a justified priority. Keep speculation separate from inspected behavior,
acknowledge strengths, and confirm the analysis did not initiate implementation.
