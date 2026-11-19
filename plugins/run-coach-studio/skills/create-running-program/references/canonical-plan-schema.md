# Canonical plan contract

The canonical plan is the only source for publishing. Use schema version `1.0`.

## Top level

```json
{
  "schema_version": "1.0",
  "plan_id": "string",
  "generated_at": "ISO-8601",
  "language": "ko",
  "units": {"distance": "km", "weight": "kg"},
  "profile": {},
  "assumptions": [],
  "safety": {},
  "goal_assessment": {},
  "phases": [],
  "weeks": [],
  "sessions": [],
  "adaptation_rules": [],
  "decision_log": [],
  "sources": []
}
```

## Weekly record

Each week has `week`, ISO `start_date`, `phase`, `target_distance`, `target_duration_min`, `easy_minutes`, `quality_minutes`, `long_run_minutes`, `strength_sessions`, `recovery_focus`, and formula-checkable totals.

## Session record

Each calendar date has exactly one primary record:

- identity: `date`, `week`, `day`, `kind`, `objective`, `status`
- prescription: `duration_min`, optional `distance`, `rpe_min`, `rpe_max`, `talk_test`, optional pace/heart-rate anchor
- structure: `warmup`, `main_set`, `cooldown`
- recovery: `mobility`, `sleep_focus`, `fueling`, `hydration`
- constraints: `surface`, `equipment`, `alternative`, `abort_rules`
- actuals, initially null: `actual_duration_min`, `actual_distance`, `session_rpe`, `pain`, `fatigue`, `notes`

Rest days are explicit session records with `kind: rest` and useful recovery guidance. Never encode rest as an absent date.

## Validation invariants

- Dates fall within the plan and map to exactly one week.
- Weekly totals equal session totals within the chosen distance/time basis.
- `HOLD` or `EMERGENCY` contains zero running sessions.
- Every run has RPE, talk test, warm-up/cool-down, alternative, and abort rules.
- Hard days are not adjacent unless an explicit experienced-runner rationale survives both audits.
- Allergens and restrictions never appear in food examples.
- Every assumption and warning is visible in both outputs.
- Planned and actual values are separate; past actuals are immutable in revision mode.
