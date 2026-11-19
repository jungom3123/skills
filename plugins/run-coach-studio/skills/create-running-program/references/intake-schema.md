# Intake contract

Collect only what changes the plan. Use ISO dates and explicit units.

## Required

- locale, timezone, distance unit, preferred language
- age or age band; under 18 requires guardian/qualified-coach context
- goal type, distance, target event/date, optional target time, plan start and duration
- recent 4-6 weeks: weekly runs, distance, duration, longest run, typical session RPE, interruptions
- current pain/injury, pain site and severity, gait change, weight-bearing ability
- known cardiovascular, metabolic, renal, or respiratory condition; current activity restriction
- recent exercise-related chest pressure, fainting/near-fainting, unusual severe breathlessness, palpitations with dizziness
- current fever/systemic illness, recent surgery/hospitalization, pregnancy/postpartum restrictions when applicable
- medications that may affect exercise response or fluid balance: yes/no/unknown only; do not request names unless needed
- available days, maximum session time, fixed rest days, terrain/equipment, climate constraints
- usual sleep duration/quality, fatigue 0-10, life stress 0-10
- food allergy/intolerance and dietary, religious, or ethical restrictions

Allow `unknown` and `prefer_not_to_answer`. Missing safety-critical answers prevent high-intensity or long-run personalization.

## Optional

- recent race or time-trial result
- measured resting/max heart rate and device source
- strength-training history, prior recurring injuries, preferred surfaces
- height/weight only if the user requests body-mass-dependent nutrition estimates
- travel, shift work, altitude/heat adaptation
- menstrual function changes, unexplained weight change, recurrent bone stress injury, persistent fatigue or frequent illness as non-diagnostic low-energy-availability signals

## Normalization rules

- Preserve the user's raw statement beside every normalized value.
- Record each assumption with impact and confidence.
- Use recent completed training, not aspirational mileage, as baseline.
- If distance and duration conflict, retain both and flag the conflict.
- Convert units for calculations but preserve the preferred display unit.
- Ask only questions whose answers can change safety class, load budget, dates, or dietary exclusions.
