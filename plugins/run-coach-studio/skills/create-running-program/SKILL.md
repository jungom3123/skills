---
name: create-running-program
description: Create, revise, or adapt a personal running training plan from the runner's current condition, goal, training period, availability, injury and recovery context. Use for 5K, 10K, half-marathon, marathon, return-to-running, general fitness, weekly adaptation, or requests that require a calendar plus Excel and PDF deliverables. Orchestrates hierarchical and parallel specialist agents, applies a pre-plan safety gate, and verifies both files against one canonical plan.
---

# Create Running Program

## Outcome

Produce one conservative, auditable `CanonicalPlanBundle` and render it to a polished `.xlsx` and `.pdf`. This is training support, not medical diagnosis or treatment.

## Load references

- Read [intake-schema.md](references/intake-schema.md) before collecting or normalizing user input.
- Read [safety-and-training-rules.md](references/safety-and-training-rules.md) before any training prescription.
- Read [agent-contracts.md](references/agent-contracts.md) before spawning agents.
- Read [canonical-plan-schema.md](references/canonical-plan-schema.md) before merging specialist outputs.
- Read [publishing-contract.md](references/publishing-contract.md) before creating Excel or PDF files.

## Non-negotiable rules

1. Safety overrides schedule, performance goals, and convenience.
2. Never infer that a goal pace is the runner's current training pace. Without a recent result or test, prescribe intensity by RPE and talk test.
3. Never diagnose an injury, illness, REDs, pregnancy complication, or eating disorder. Escalate the matching warning instead.
4. Do not generate a detailed running plan when the safety result is `HOLD` or `EMERGENCY`.
5. Do not make up missing safety answers. Ask one compact set of questions when a missing answer can change the safety result.
6. Excel and PDF must come from the same final JSON-shaped plan. Do not let separate agents reinterpret it.
7. A missed workout is not debt. Never stack it onto later days.

## Workflow

Use task tracking for the full run. Keep personally identifying and health information to the minimum needed.

### 1. Normalize intake

Use the bundled [runner-profile-template.json](assets/runner-profile-template.json) as the target shape. A Profile Normalizer agent converts free text into `RunnerProfileV1`, lists assumptions, and returns only truly consequential missing fields.

Ask the user for missing required values once. Accept `unknown` or `prefer_not_to_answer`; the safety gate must limit the plan accordingly. If the user gives no output folder, use a conversation-local `outputs/run-coach/<timestamp>/` directory.

### 2. Run the safety gate

The Safety Triage agent returns exactly one of:

- `CLEAR`: personalized plan may proceed.
- `CAUTION`: proceed with stated caps, substitutions, and checkpoints.
- `HOLD`: no detailed run prescription; provide the reason and the kind of professional clearance needed.
- `EMERGENCY`: stop exercise guidance and direct the user to immediate local emergency evaluation.

The safety agent has veto authority. Never weaken its restrictions in a later step.

### 3. Build the macro plan

The Macro Planner creates phases, weekly load budgets, recovery weeks, long-run slots, quality-session slots, and taper/testing logic. It does not write every interval or meal.

### 4. Run horizontal specialists

After the macro plan is fixed, run these in parallel when agent tools are available:

- Session Prescription: warm-up, main set, cool-down, volume, intensity anchors, alternatives, and abort rules.
- Recovery and Fueling: rest-day mobility, sleep and stress recovery, ordinary food-first fueling, hydration, and dietary constraints.
- Strength and Resilience: short strength, balance, and mobility work that fits the load budget and does not create a hidden hard day.

If parallel agents are unavailable, run separate named passes in that order without mixing their responsibilities.

### 5. Audit in parallel

Run two independent reviewers:

- Load and Safety Auditor checks every cap, recovery interval, warning, and progression.
- Goal and Calendar Auditor checks realism, dates, availability, totals, phase logic, and conflicts.

Both return findings with `severity`, `location`, `rule`, `evidence`, and `required_change`. A critical finding blocks publication.

### 6. Resolve and adapt

The Integrator applies findings using this fixed priority:

1. safety envelope and clinician restrictions;
2. user availability and environment;
3. load consistency and recovery;
4. performance optimization;
5. presentation preferences.

Allow at most two correction loops. Ask the user only when a conflict requires their decision. Include the Adaptive Feedback agent for revisions: actual completion, session RPE, pain, fatigue, sleep, illness, and schedule changes determine whether the next week is held, reduced, or progressed.

### 7. Publish and verify

Invoke the available spreadsheet and PDF authoring workflows. Follow [publishing-contract.md](references/publishing-contract.md). The Artifact QA agent verifies:

- all dates, sessions, totals, warnings, assumptions, and units match the canonical plan;
- workbook formulas contain no obvious errors and every sheet has been visually rendered;
- every PDF page has been rendered and inspected for clipping, overlap, missing Korean glyphs, blank pages, and broken tables;
- both final files open successfully and the manifest records their paths and SHA-256 hashes.

Do not return a failed or partially generated artifact as final.

## Agent execution contract

Every spawned agent prompt must include `GOAL`, `STOP WHEN`, and `EVIDENCE`. Give each agent only its declared input contract. Do not pass another reviewer's conclusions to an independent reviewer. Judge completion from returned evidence, not from the agent saying it is done.

When spawning is available, use the exact role prompts and DAG in [agent-contracts.md](references/agent-contracts.md). The orchestrator remains responsible for user communication, the canonical state, and final QA.

## Revision mode

When the user reports completed sessions, preserve the previous plan as the audit baseline. Re-run Safety Triage, Adaptive Feedback, both auditors, integration, and publication. Never silently rewrite past actuals; store planned and actual values separately.
