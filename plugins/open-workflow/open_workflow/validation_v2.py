"""Structural v2 gates; records cannot prove that a human actually ran an action."""

import hashlib
from collections import Counter

from .contracts import CONTRACTS, GATES
from .validation import read_json, safe_file, shape, validate_rule


def validate_run_v2(data, root, gate):
    errors = shape(data, CONTRACTS["run-v2"])
    if errors:
        return errors
    level = GATES.index(gate)
    behavior = data["change_type"] == "behavior"

    def check(condition, message):
        if not condition:
            errors.append(message)

    def index(items, label, key="id"):
        ids = [item[key] for item in items]
        check(len(ids) == len(set(ids)), f"duplicate {label} IDs")
        return {item[key]: item for item in items}

    actors = index(data["actors"], "actor", "actor_id")
    requirements = index(data["requirements"], "requirement")
    criteria = index([c for r in requirements.values() for c in r["criteria"]], "criterion")
    criterion_req = {c["id"]: r["id"] for r in requirements.values() for c in r["criteria"]}
    tasks = index(data["tasks"], "task")
    evidence = index(data["evidence"], "evidence")
    scenarios = index(data["qa_scenarios"], "QA")
    reviews = index(data["reviews"], "review")
    findings = index([f for r in data["reviews"] for f in r["findings"]], "finding")
    closures = index(data["finding_closures"], "finding closure", "finding_id")
    attempts = index(data["attempts"], "attempt")
    index(data["escalations"], "escalation")
    index(data["request"]["questions"], "question")

    def role(actor, wanted):
        return actor in actors and actors[actor]["role"] == wanted

    def refs(ids, known, label):
        for ref in ids:
            check(ref in known, f"{label}: unknown reference {ref}")

    def kinds(ids):
        refs(ids, evidence, "evidence")
        return {evidence[e]["kind"] for e in ids if e in evidence}

    def authored(ids, actor, kind, label, all_evidence=False):
        check(kind in kinds(ids), f"{label}: {kind} evidence required")
        check(all(evidence[e]["collected_by"] == actor for e in ids
                  if e in evidence and (all_evidence or evidence[e]["kind"] == kind)),
              f"{label}: evidence must be recorded by author")

    def executed(ids, kind, label):
        selected = [evidence[e] for e in ids if e in evidence and evidence[e]["kind"] == kind]
        check(bool(selected), f"{label}: {kind} execution evidence required")
        for ev in selected:
            check("execution" in ev and ev["execution"]["outcome"] == "passed",
                  f"{label}: passed execution record required")

    def approval(item, label, completion=False):
        check(item["approved"] and bool(item["reference"].strip()), f"{label}: user approval required")
        check(item["spec_revision"] == data["spec_revision"], f"{label}: stale spec approval")
        if completion:
            for field in ("implementation_revision", "docs_revision"):
                check(item[field] == data[field], f"{label}: stale {field} approval")

    check(any(a["role"] == "master" for a in actors.values()), "Master actor required")
    check(any(a["role"] == "user" for a in actors.values()), "user actor required")
    for ev in evidence.values():
        check(ev["collected_by"] in actors, f"{ev['id']}: unknown collector")
        check("sha256" not in ev or "path" in ev, f"{ev['id']}: hash requires file path")
        if "path" in ev:
            try:
                file = safe_file(root, ev["path"])
                if "sha256" in ev:
                    check(hashlib.sha256(file.read_bytes()).hexdigest() == ev["sha256"],
                          f"{ev['id']}: evidence hash mismatch")
            except (OSError, ValueError) as exc:
                errors.append(str(exc))
        if ev["kind"] == "code":
            check("git_ref" in ev or "path" in ev, f"{ev['id']}: code requires Git reference or file")
        # Git references are descriptive metadata, never executed or resolved as paths.
        if ev["kind"] in {"test", "qa_log"}:
            check("execution" in ev, f"{ev['id']}: command/action expected actual outcome required")

    counts, signatures = Counter(), Counter()
    required_escalations = []
    for attempt in data["attempts"]:
        task = attempt["task_id"]
        check(task in tasks, f"{attempt['id']}: unknown task")
        kinds(attempt["evidence_ids"])
        counts[task] += 1
        signatures[(task, attempt["signature"])] += 1
        if attempt["reason"] == "permission_denied":
            required_escalations.append((attempt["id"], "permission_denied"))
        if signatures[(task, attempt["signature"])] >= data["retry_policy"]["max_same_failure"]:
            required_escalations.append((attempt["id"], "repeated_failure"))
        if counts[task] >= data["retry_policy"]["max_task_failures"]:
            required_escalations.append((attempt["id"], "budget_exhausted"))
    for escalation in data["escalations"]:
        check(escalation["task_id"] in tasks, "escalation: unknown task")
        refs(escalation["attempt_ids"], attempts, "escalation")
        for aid in escalation["attempt_ids"]:
            if aid in attempts:
                check(attempts[aid]["task_id"] == escalation["task_id"], "escalation: task mismatch")
        check(escalation["status"] == "resolved", f"{escalation['id']}: unresolved escalation; Master decision required")
        if escalation["status"] == "resolved":
            check(role(escalation["resolved_by"], "master"), "escalation must be resolved by Master")
            check(escalation["master_decision"] in {"change_approach", "replan"}, "hold/ask_user/pending is not a resolution")
            authored(escalation["resolution_evidence"], escalation["resolved_by"], "decision", "escalation")
    for aid, reason in required_escalations:
        check(any(aid in e["attempt_ids"] and e["reason"] == reason for e in data["escalations"]),
              f"{aid}: {reason} must escalate to Master")

    for question in data["request"]["questions"]:
        check(not question["blocking"] or bool(question["answer"].strip()),
              f"{question['id']}: unresolved blocking question")
    approval(data["request"]["approval"], "plan")
    for applied in data["seed"]["applied_rules"]:
        try:
            rule = read_json(safe_file(root, applied["path"]))
            rule_errors = validate_rule(rule)
            errors.extend(rule_errors)
            if not rule_errors:
                check(rule["status"] == "active", "only active Seed rules may be reused")
                check(rule["id"] == applied["id"] and rule["version"] == applied["version"],
                      "applied Seed rule/version mismatch")
        except (OSError, ValueError) as exc:
            errors.append(str(exc))

    # All existing references are checked even before the gate that consumes them.
    writers = {task["owner"] for task in tasks.values()}
    for task in tasks.values():
        refs(task["requirement_ids"], requirements, task["id"])
        refs(task["criteria_ids"], criteria, task["id"])
        refs(task["depends_on"], tasks, task["id"])
        kinds(task["evidence_ids"])
        check(role(task["owner"], "worker" if behavior else "wiki_writer"),
              f"{task['id']}: {'worker' if behavior else 'wiki_writer'} owner required")
        for cid in task["criteria_ids"]:
            if cid in criteria:
                check(criterion_req[cid] in task["requirement_ids"], f"{task['id']}: criterion/requirement mismatch")
        for rid in task["requirement_ids"]:
            check(any(criterion_req.get(cid) == rid for cid in task["criteria_ids"]),
                  f"{task['id']}: unrelated requirement {rid}")
        for dep in task["depends_on"]:
            if task["status"] in {"done", "in_progress"} and dep in tasks:
                check(tasks[dep]["status"] == "done", f"{task['id']}: dependency not done")
        check(task["status"] != "blocked", f"{task['id']}: blocked task")
    remaining = {key: set(task["depends_on"]) for key, task in tasks.items()}
    while remaining:
        ready = {key for key, deps in remaining.items() if not deps}
        if not ready:
            errors.append("task dependencies contain a cycle or unknown dependency")
            break
        remaining = {key: deps - ready for key, deps in remaining.items() if key not in ready}
    for scenario in scenarios.values():
        refs(scenario["criteria_ids"], criteria, scenario["id"])
        kinds(scenario["evidence_ids"])
    for review in reviews.values():
        check(role(review["reviewer"], "code_reviewer") and review["reviewer"] not in writers,
              "build: independent code_reviewer required")
        check(review["readonly"], "build: reviewer must be readonly")
        authored(review["evidence_ids"], review["reviewer"], "review", "build review")
        if review["decision"] == "changes_requested":
            check(bool(review["findings"]), "build: rejection requires classified findings")
        if review["decision"] == "approved":
            check(not review["findings"], "build: approved review must have no findings")
        if review["decision"] == "approved_with_minor":
            check(bool(review["findings"]) and all(f["severity"] == "minor" for f in review["findings"]),
                  "build: approved_with_minor requires only minor findings")
    for closure in closures.values():
        check(closure["finding_id"] in findings, "closure: unknown finding reference")
        finding = findings.get(closure["finding_id"])
        if finding:
            check(finding["severity"] == "minor", "closure: blocking finding requires new independent review")
        check(closure["author"] in writers and role(closure["author"], "worker"),
              "closure: implementation author required")
        authored(closure["verification_evidence_ids"], closure["author"], "test", "closure verification")
        executed(closure["verification_evidence_ids"], "test", "closure verification")
    kinds(data["documentation"]["evidence_ids"])
    kinds(data["documentation"]["verification"]["evidence_ids"])
    if not behavior:
        check(not scenarios and not reviews and not closures, "docs_only: reviews, findings and QA must be empty")
        check(not any(e["kind"] in {"code", "test", "qa_log", "screenshot", "review"} for e in evidence.values()),
              "docs_only: behavioral evidence requires behavior change type")
    if level < 1:
        return errors
    check(set(criteria) <= {c for t in tasks.values() for c in t["criteria_ids"]},
          "spec/TODO mismatch: uncovered acceptance criteria")
    if behavior:
        check(set(criteria) <= {c for q in scenarios.values() for c in q["criteria_ids"]},
              "spec/QA mismatch: uncovered acceptance criteria")
        check({q["kind"] for q in scenarios.values()} == {"happy", "failure"},
              "QA needs happy and failure scenarios")
    if level < 2:
        return errors
    for task in tasks.values():
        check(task["status"] == "done", f"{task['id']}: task not done")
        if behavior:
            check({"code", "test"} <= kinds(task["evidence_ids"]), f"{task['id']}: code and test evidence required")
            authored(task["evidence_ids"], task["owner"], "code", task["id"])
            executed(task["evidence_ids"], "test", task["id"])
    if behavior:
        check(bool(data["reviews"]), "build: review missing")
        if data["reviews"]:
            latest = data["reviews"][-1]
            for field in ("spec_revision", "implementation_revision"):
                check(latest[field] == data[field], f"build: stale {field} review")
            for finding in latest["findings"]:
                closure = closures.get(finding["id"])
                check(finding["severity"] == "minor" and closure is not None,
                      f"{finding['id']}: unresolved finding; independent review required for blocking")
                if closure:
                    for field in ("spec_revision", "implementation_revision"):
                        check(closure[field] == data[field], f"{finding['id']}: stale closure")
            check(latest["decision"] == "approved" or (latest["decision"] == "approved_with_minor" and bool(latest["findings"]) and
                  all(f["severity"] == "minor" and f["id"] in closures for f in latest["findings"])),
                  "build: latest review not approved or locally closed minor findings")
    if level < 3:
        return errors
    for scenario in scenarios.values():
        sid = scenario["id"]
        check(scenario["result"] == "passed", f"{sid}: QA not passed")
        check(role(scenario["executor"], "qa_executor") and scenario["executor"] not in writers,
              f"{sid}: independent QA executor required")
        for current, result in (("spec_revision", "result_spec_revision"),
                                ("implementation_revision", "result_implementation_revision")):
            check(scenario[result] == data[current], f"{sid}: stale {current} QA result")
        check(scenario["result_qa_revision"] == scenario["qa_revision"], f"{sid}: stale procedure QA result")
        authored(scenario["evidence_ids"], scenario["executor"], "qa_log", sid, all_evidence=True)
        executed(scenario["evidence_ids"], "qa_log", sid)
        if data["qa_mode"] == "browser":
            check("screenshot" in kinds(scenario["evidence_ids"]), f"{sid}: QA evidence missing screenshot")
    if level < 4:
        return errors
    documentation = data["documentation"]
    check(role(documentation["author"], "wiki_writer"), "Wiki author role required")
    authored(documentation["evidence_ids"], documentation["author"], "document", "Wiki document")
    verification = documentation["verification"]
    authored(verification["evidence_ids"], documentation["author"], "document", "document verification")
    executed(verification["evidence_ids"], "document", "document verification")
    for field in ("spec_revision", "docs_revision"):
        check(verification[field] == data[field], f"documentation: stale {field} verification")
    if level < 5:
        return errors
    check(data["seed"]["status"] in {"proposed", "no_change"} and bool(data["seed"]["summary"].strip()),
          "Seed review/summary required")
    check(any(a["role"] == "seed" for a in actors.values()), "Seed actor required")
    if data["seed"]["status"] == "proposed":
        check(bool(data["seed"]["proposal_paths"]), "Seed proposal paths required")
    for path in data["seed"]["proposal_paths"]:
        try:
            errors.extend(validate_rule(read_json(safe_file(root, path))))
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    approval(data["acceptance"], "completion", completion=True)
    return errors
