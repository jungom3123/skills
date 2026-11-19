---
name: open-workflow
description: "Use open-workflow to manage a project through requirements dialogue, implementation and self tests, independent read-only code review, independent real QA, author documentation checks, and Seed learning. Conversation records are the default; JSON/CLI is optional. Use when the user asks for open-workflow or this coordinated workflow."
---

# open-workflow — 0.4.0

Act as Master for the user's current project. This skill bundles prompts, templates and an optional Python validator; it does not depend on the clone location or a specific AI provider.

## Model assignments

- Master: `gpt-6-astra`, reasoning effort `xhigh` (extra high).
- Worker: `gpt-6.1-sol`, reasoning effort `high`.
- Apply settings through the host's model/reasoning controls. Explicitly pass the Worker's settings when dispatching; keep other roles at host defaults unless the user specifies them.
- Prompts and CLI cannot switch a session's model. If the host cannot apply an assignment, report the limitation before executing that role; do not silently substitute.

## Start in the right project

Treat the current task directory or the user's named project as the target. This skill's directory is the installation, not the target project. Resolve links relative to this file. Read project instructions and check Git status/branch. Do not initialize Git, change remotes or rewrite project instructions merely to activate the skill.

Read [Master](prompts/master.md) and the [common contract](prompts/common.md). Establish the goal, scope, acceptance criteria, permissions and failure budget. Ask only unresolved material questions. Reuse existing authorization for the same scope; silence is not approval. A request for an explanation or plan does not authorize implementation.

## Default: a lightweight conversation record

Use the existing conversation or task record. Keep the requirements summary, decisions, actual check results and open issues. There is no required run directory, JSON handoff, hash, snapshot or event log. Add files only when useful or requested. Keep project records and Seed proposals in the target project, outside the installed skill. Never copy another project's approvals or private context.

The author may prepare a short plan, TODOs and executable QA scenarios. Independent plan review, QA-instruction approval and document approval are optional; they do not block the normal flow.

## Implement and verify

1. Implement the authorized requirements and run relevant self tests. Delegate only within the host's available permissions and explicitly assign ownership/allowed paths; agents must preserve others' edits.
2. Have a separate read-only Code Reviewer inspect the current implementation, requirements and tests. Reviewers write only their own report, never target files or auto-fixes. Do not call self-review independent review.
3. Classify each finding as `blocking` or `minor`. Minor means a semantics-preserving typo, format or comment correction. Changes to behavior, API, authentication, data, deployment, test expectations or agent instructions are blocking. The author fixes minor findings and records the correction and confirmation without another independent review. Blocking findings require author repair, appropriate tests and a fresh independent review.
4. Have a separate QA Executor perform real user scenarios on the current implementation. UI means actual interaction and observation; CLI/API means actual commands/requests with expected versus actual results. Self tests do not replace independent QA. Failed scenarios remain open; repair code through code review and rerun affected QA. A procedure correction requires rerunning the affected scenario.
5. The author updates relevant documentation, checks it against the delivered behavior and reports results, actual checks, remaining limits and open issues. Document-only edits do not invalidate code review or QA. Do not invent user acceptance or verification results.

If independent code review or QA is unavailable, report the limitation and keep those checks open. Permission failure stops immediately. At the agreed repeated-failure or total budget threshold, stop automatic retries and ask Master to choose a new approach, replan, obtain genuinely missing permission or hold. Preserve the failure and resolution; a pause is not a pass. See [architecture](docs/architecture.md).

## Document-only work

An ordinary prose-only edit may use `docs_only`: the author checks and reports it without code review or QA. Changes to executable behavior, configuration or agent instructions—including this `SKILL.md` and role prompts—are behavior changes even if stored in Markdown. Do not classify them as docs-only to bypass verification.

## Optional JSON/CLI

Use structured records only when explicitly chosen. New runs use schema v2 and the same lighter rules; v1 records retain their strict historical validation and must not be silently reinterpreted. Read [protocol](docs/protocol.md) and [adoption](docs/adoption.md) before choosing CLI mode. Python 3.10+ and no external packages are needed.

```text
python "<skill-directory>/scripts/workflow.py" init ".open-workflow/runs/<unique-run-id>" --change-type behavior
python "<skill-directory>/scripts/workflow.py" validate ".open-workflow/runs/<unique-run-id>/run.json" --gate intake
python "<skill-directory>/scripts/workflow.py" next ".open-workflow/runs/<unique-run-id>/run.json"
```

Keep cwd in the target project; replace the placeholders. Existing runs must not be overwritten. A new draft does not prove requirements or checks are complete. Structural validation cannot prove identity, user consent, semantic correctness or actual tool execution.

## Seed learning

Follow [Seed policy](docs/seed-policy.md). Propose narrow lessons from observed problems; Master checks scope/conflicts and user adoption makes a rule active. Reuse only active rules the user has made available for the target scope. Record the ID/version and why it applies in the conversation, or `seed.applied_rules` in optional JSON mode. Do not scan unrelated projects or activate candidates automatically. Apply project Git/publication rules; this repository's GitHub and Notion are not other projects' automatic destinations.

## Improve this workflow when requested

Use these same lightweight rules in the source repository: summarize the requirements and decisions, reproduce bounded failures, implement and self-test, obtain independent read-only code review and independent real QA, then author-check the documentation and report. No mandatory independent plan, QA-instruction or document approval loop is added for self-improvement. Test legitimate inputs as well as rejected ones; printed observations without asserted expectations are not a QA pass. Compare generated artifacts read-only before regenerating them. Keep fixture approvals fictional and real completion acceptance unset until actually received.

If the request includes refreshing the installed workflow, verify its manifest, install into a fresh staging destination, validate the staged copy, preserve a backup and refresh only within the user's authorized scope. Preserve unexplained local modifications. The installer does not overwrite an existing different installation; [adoption](docs/adoption.md) describes a safe staged refresh. Seed adoption remains separate from release success.
