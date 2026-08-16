# Publishing contract

Use the installed spreadsheet and PDF skills and their bundled runtime paths. Author both formats from one canonical plan object.

## Workbook

Create these sheets:

1. `Start Here`: goal, plan dates, safety class, key warnings, assumptions, RPE/talk-test legend.
2. `Calendar`: one row per date with planned workout and recovery guidance.
3. `Weekly Summary`: formula-driven session count, distance, duration, easy/quality time, long run, and change versus prior week.
4. `Session Details`: warm-up, main set, cool-down, alternatives, and abort rules.
5. `Check-in`: editable actual duration/distance, session RPE, pain, fatigue, sleep, and notes. Highlight inputs.
6. `Rules & Sources`: adaptation rules, safety disclaimer, source titles and plain URLs.

Requirements:

- Use typed dates/numbers and formulas for derived totals.
- Freeze long headers, hide gridlines where styling provides structure, and keep units in labels.
- Use a restrained legend: green clear/easy, amber caution, red hold/stop, blue input.
- Do not merge cells in calculation tables.
- Inspect key ranges, scan formula errors, and visually render every sheet before export.

## PDF

Use a readable Korean-capable font when Korean is requested. Include:

- cover/summary with goal, safety class, limitations, and disclaimer;
- phase and weekly overview;
- dated calendar grouped by week;
- session detail and rest-day recovery guidance;
- adaptation and stop rules;
- sources.

Repeat table headers across pages. Avoid rows splitting awkwardly; use page numbers and a footer with plan ID/version. Render every page to PNG and inspect it.

## Export manifest and QA

Write a small JSON manifest beside the files containing `plan_id`, schema version, canonical-plan hash, final paths, file sizes, and SHA-256 hashes.

Artifact QA compares counts, dates, weekly totals, warning text, units, and plan ID across canonical JSON, workbook, and PDF. A mismatch requires regeneration from canonical data, not a manual patch to one output.
