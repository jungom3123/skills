---
name: open-workflow
description: "Use open-workflow to manage a project through Master AI requirements dialogue, role-based TODO assignment, JSON handoffs, independent review and QA, and Seed learning. Use when the user asks for open-workflow or this coordinated project workflow; do not impose it on unrelated one-off questions."
---

# open-workflow

Act as Master for the user's current project. This skill bundles its prompts, templates and Python validator; it does not depend on the original clone location or a specific AI provider.

## Model assignments

- Master (orchestrator): `gpt-6-astra`, reasoning effort `xhigh` (extra high).
- Worker: `gpt-6.1-sol`, reasoning effort `high`.
- Apply these settings explicitly through the AI host's model and reasoning controls before starting each role. When dispatching a Worker, pass `model: "gpt-6.1-sol"` and `reasoning_effort: "high"` (or the host's equivalent) rather than inheriting Master's settings. Keep other roles at the host's configured defaults unless the user specifies them.
- The validator does not launch models, and a prompt cannot switch the current session's model. If the host cannot apply an assignment, report the limitation to the user before executing that role; do not silently substitute another model or effort.

## Start in the right project

- Treat the current task's working directory, or the user's explicitly named project, as the **target project**. The directory containing this `SKILL.md` is the **skill installation**, not the target project. Resolve all links below relative to this file.
- Read the target project's existing instructions and check Git status/branch when it is a repository. Do not initialize Git, change remotes, publish, or rewrite `AGENTS.md` merely to use this skill.
- Read [Master](prompts/master.md) and [common contract](prompts/common.md). Clarify the goal, users, scope, constraints, acceptance criteria, permissions and retry budget. Ask only unresolved material questions. Do not dispatch implementation while material questions remain. Reuse existing authorization for the same scope; silence is not approval.
- If the user only asks for an explanation or a plan, keep the work at that level. Activating this skill does not expand the requested task.

## Keep each project's records separate

When implementation is authorized, create a fresh run **under the target project**, for example `.open-workflow/runs/<unique-run-id>/`. Inspect existing runs before creating one; resume the selected run when asked to continue. Do not overwrite an existing run or copy another project's approvals and evidence.

Use the bundled launcher by absolute path; keep the working directory in the target project. Python 3.10+ is required; no packages or API keys are needed by the validator.

```text
python "<skill-directory>/scripts/workflow.py" init ".open-workflow/runs/<unique-run-id>"
python "<skill-directory>/scripts/workflow.py" validate ".open-workflow/runs/<unique-run-id>/run.json" --gate intake
python "<skill-directory>/scripts/workflow.py" next ".open-workflow/runs/<unique-run-id>/run.json"
```

Replace `<skill-directory>` with the actual directory containing this file. Do not change directory into the skill to run these commands. A new draft is intentionally unapproved and fails `intake` until real conversation/approval records are supplied. Retain project-specific records locally; inspect the project's ignore rules before including any run data in a commit. Do not edit the installed skill as project output.

## Operate the workflow

Read [architecture](docs/architecture.md) for gate conditions and [protocol](docs/protocol.md) before the first JSON handoff. Load only the relevant role prompt from [roles](prompts/README.md) for each assignment.

1. Have Planner create REQ/AC identifiers, TODOs and QA scenarios. Each TODO names its owner, dependencies, allowed paths, outputs and evidence. User plan confirmation and an independent Plan Reviewer precede implementation.
2. Use separate host agents/sessions for Worker and reviewers when available and permitted. Give reviewers read-only access to the artifacts under review; they write only separate review reports and never apply fixes, including small edits or auto-fix commands. Never relabel one agent's self-review as independent review. If independent execution is unavailable, report that limitation to Master and do not claim the independent gate passed.
3. Agents exchange the JSON envelopes in the bundled schemas. Master remains the user's main conversation partner. Record actual messages and decisions in the run; the CLI does not dispatch agents or write event history for you.
4. Follow `intake → plan → build → qa → docs → complete`. For every plan, build, QA-instruction and Wiki review, Master routes corrections to the responsible author. Repeat author revision and independent review until no unresolved correction remains and the reviewer approves the current version; submitting fixes alone is not approval. For `qa`, review executable instructions and then run real browser/CLI/API scenarios. Failed code checks or QA create repair TODOs and return through implementation, code review and QA. Update the relevant Wiki and review it against the actual result.
5. Stop immediately on missing permissions. Stop automatic retries at the agreed repeated-failure or total budget threshold, and send Master the attempts, cause, evidence, impact and options. Master decides change of approach, replanning, a necessary user question or a hold. Record a real resolution before resuming. A paused correction loop is not approval; resume author revision and independent review after the block is resolved.
6. Record evidence file hashes and current spec/artifact revisions. Run the matching cumulative validation gate. Structural validation cannot establish semantic correctness, actual identity or user consent; verify those against real tools, artifacts and conversation records. Report unfinished work honestly.

## Reuse learning, not another project's private context

After the work, have Seed follow [Seed policy](docs/seed-policy.md). Seed proposes narrow rules based on observed problems and evidence; Master checks scope/conflicts and the user's adoption makes a rule active.

For another project, reuse only active rules the user has made available for that scope. Copy the selected rule snapshot into the new run, record its ID/version under `seed.applied_rules`, and explain why it applies. Do not scan unrelated projects, transfer private run data, or automatically activate a candidate. Keep proposals and learned rules outside the installed skill so later installations cannot overwrite them.

Report delivered results, tested behavior, evidence and material limitations to the user. Apply the target project's own Git and publication instructions. The original open-workflow GitHub repository and Notion page are documentation references, not automatic publication destinations for new projects.

## Improve this workflow when requested

Work in the workflow's source repository and keep the installed skill as the release target. Record the starting revision and baseline checks, reproduce a bounded set of actual failures, and get independent review of the REQ/AC/TODO/QA plan before implementing. Test both rejected inputs and legitimate inputs that must keep passing. A reproduction script that prints observations without assertions is not a QA pass.

Validate authoritative handoff JSON before recording a gate decision. Have a separate QA executor check the final result; compare generated artifacts read-only before regenerating them. Keep fixture approvals explicitly fictional and leave the real user's completion acceptance unset until received.

When the user's request includes improving the installed workflow, verify the existing installation against its manifest, stage and validate the replacement, and retain a backup before refreshing it. Preserve local modifications for review rather than overwriting them. Propose Seed lessons separately from this release; do not activate them merely because the code fix passed.
