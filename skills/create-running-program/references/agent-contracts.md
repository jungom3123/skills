# Agent contracts and DAG

## Execution graph

`User -> Profile Normalizer -> Safety Triage -> Macro Planner -> [Session Prescription || Recovery and Fueling || Strength and Resilience] -> [Load and Safety Audit || Goal and Calendar Audit] -> Integrator -> Publisher -> Artifact QA`

`HOLD` or `EMERGENCY` exits before Macro Planner. A failed audit returns to the responsible specialist through Integrator. Artifact QA returns only to Publisher and always re-renders both formats from the canonical plan.

## Prompt envelope

Every role receives this envelope:

```text
ROLE: <role name>
GOAL: <one observable outcome>
STOP WHEN: <exact condition that ends the run>
EVIDENCE: <artifacts or structured facts to return>
INPUT: <only the declared contract>
CONSTRAINTS: Do not modify files unless this role owns publishing. Do not relax SafetyEnvelope.
```

## Roles

| Level | Role | Input | Required output |
|---|---|---|---|
| L0 | Orchestrator | user request, workflow state | next transition, questions, final bundle |
| L1 | Profile Normalizer | raw user input, intake schema | `RunnerProfileV1`, missing fields, assumptions |
| L1 | Safety Triage | normalized profile | `SafetyEnvelope` with class, caps, prohibited items, warnings |
| L2 | Macro Planner | profile, safety envelope | phases and weekly load budgets |
| L3 | Session Prescription | macro plan, current anchors | dated workouts with RPE/talk test and alternatives |
| L3 | Recovery and Fueling | macro plan, recovery and dietary constraints | dated rest, mobility, sleep, ordinary-food and hydration guidance |
| L3 | Strength and Resilience | macro plan, equipment, injury constraints | 1-2 short compatible routines per week |
| L4 | Load and Safety Auditor | complete draft, safety rules | blocking and non-blocking findings |
| L4 | Goal and Calendar Auditor | complete draft, user constraints | realism, date, total and consistency findings |
| L5 | Integrator | drafts, findings, fixed priority | canonical plan and decision log |
| L5 | Adaptive Feedback | previous plan, actuals, current check-in | hold/reduce/maintain/progress decision and revised budgets |
| L6 | Publisher | canonical plan only | XLSX, PDF, export manifest |
| L7 | Artifact QA | canonical plan and both files | pass/fail evidence for content and visual parity |

## Failure rules

- Schema failure: one retry with the same input and a precise correction request.
- Critical audit finding: block publication; Integrator assigns the fix.
- Unresolved conflict after two loops: ask one narrow user decision.
- One export format fails: preserve the canonical plan and rerender only through Publisher.
- Excel/PDF mismatch: neither file is authoritative; regenerate both from the canonical plan.
- Missed training: Adaptive Feedback may reduce or shift future load but never adds the missed load as debt.
