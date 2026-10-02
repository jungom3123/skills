"""Fail-closed validation for this repository's finite schema vocabulary."""

import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath

from .contracts import CONTRACTS, GATES


def shape(value, schema, path="$", errors=None):
    """Validate only keywords used by our exported contracts, not arbitrary JSON Schema."""
    if errors is None:
        errors = []
    types = {"object": dict, "array": list, "string": str, "integer": int,
             "boolean": bool, "null": type(None)}
    expected = schema.get("type")
    if expected:
        choices = expected if isinstance(expected, list) else [expected]
        if not any(type(value) is types[t] for t in choices):
            errors.append(f"{path}: expected {expected}")
            return errors
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected constant {schema['const']}")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: invalid enum value")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}.{key}: required")
        for key, item in value.items():
            if key in schema.get("properties", {}):
                shape(item, schema["properties"][key], f"{path}.{key}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{key}: unknown field")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: too few items")
        if schema.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            errors.append(f"{path}: duplicate values")
        for i, item in enumerate(value):
            shape(item, schema.get("items", {}), f"{path}[{i}]", errors)
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: empty string")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: pattern mismatch")
        if schema.get("format") == "date-time":
            try:
                # fromisoformat can normalize offset minutes and, on newer Python, hour 24.
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T(?:[01][0-9]|2[0-3]):\d{2}:\d{2}(?:\.\d+)?"
                                    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value):
                    raise ValueError()
                if datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is None:
                    raise ValueError()
            except ValueError:
                errors.append(f"{path}: timezone-aware ISO timestamp required")
    if type(value) is int and value < schema.get("minimum", value):
        errors.append(f"{path}: below minimum")
    return errors


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result
    def bad_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),
                      object_pairs_hook=unique, parse_constant=bad_constant)


def safe_file(root, relative):
    """Reject traversal, drive paths, UNC, ADS and links escaping the evidence root."""
    if not relative or "\\" in relative or ":" in relative:
        raise ValueError(f"invalid relative path: {relative}")
    path = PurePosixPath(relative)
    if path.is_absolute() or PureWindowsPath(relative).drive or ".." in path.parts:
        raise ValueError(f"path outside run: {relative}")
    root = Path(root).resolve()
    target = (root / relative).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError(f"missing file or path outside run: {relative}")
    return target


def validate_rule(data):
    errors = shape(data, CONTRACTS["seed-rule"])
    if errors:
        return errors
    if data["status"] == "active" and (not data["adoption"]["approved"] or
                                         not data["adoption"]["reference"].strip()):
        errors.append("active Seed rule requires recorded user adoption")
    if data["id"] in data["supersedes"]:
        errors.append("Seed rule cannot supersede itself; use a different rule ID")
    return errors


def validate_message(data):
    version = data.get("schema_version") if isinstance(data, dict) else None
    if type(version) is not str or version not in {"1.0", "2.0"}:
        return ["unsupported message schema_version"]
    errors = shape(data, CONTRACTS["message-v2" if version == "2.0" else "message"])
    if errors:
        return errors
    routes = {
        "clarification": ({"master", "user"}, {"master", "user"}),
        "plan": ({"planner", "master"}, {"master", "plan_reviewer", "user"}),
        "assignment": ({"master"}, set(CONTRACTS["message"]["properties"]["recipient"]["properties"]["role"]["enum"]) - {"master", "user"}),
        "result": ({"planner", "worker", "qa_planner", "wiki_writer"}, {"master"}),
        "review": ({"plan_reviewer", "code_reviewer", "qa_reviewer", "docs_reviewer"}, {"master"}),
        "qa_result": ({"qa_executor"}, {"master"}),
        "escalation": (set(CONTRACTS["message"]["properties"]["sender"]["properties"]["role"]["enum"]) - {"user", "master"}, {"master"}),
        "decision": ({"master"}, set(CONTRACTS["message"]["properties"]["recipient"]["properties"]["role"]["enum"]) - {"master"}),
        "seed_proposal": ({"seed"}, {"master"}),
        "seed_adoption": ({"user"}, {"master"}),
        "completion": ({"master"}, {"user"}),
    }
    senders, recipients = routes[data["type"]]
    if data["sender"]["role"] not in senders or data["recipient"]["role"] not in recipients:
        errors.append("message type is not authorized for this role route")
    if data["sender"]["actor_id"] == data["recipient"]["actor_id"]:
        errors.append("sender and recipient must be independent identities")
    if version == "2.0":
        if ("qa_scenario_id" in data) != ("qa_revision" in data):
            errors.append("QA scenario and procedure revision must be supplied together")
        if data["type"] == "qa_result" and "qa_revision" not in data:
            errors.append("v2 QA result requires scenario and procedure revision")
        if data["type"] == "review" and data["sender"]["role"] != "code_reviewer":
            errors.append("v2 independent review route requires code_reviewer")
    return errors


def validate_run(data, root, gate="complete"):
    if gate not in GATES:
        return ["unsupported gate"]
    version = data.get("schema_version") if isinstance(data, dict) else None
    if version == "2.0":
        from .validation_v2 import validate_run_v2
        return validate_run_v2(data, root, gate)
    if version != "1.0":
        return ["unsupported run schema_version"]
    errors = shape(data, CONTRACTS["run"])
    if errors:
        return errors
    level = GATES.index(gate)

    def check(condition, message):
        if not condition:
            errors.append(message)

    def index(items, label, key="id"):
        ids = [x[key] for x in items]
        check(len(ids) == len(set(ids)), f"duplicate {label} IDs")
        return {x[key]: x for x in items}

    actors = index(data["actors"], "actor", "actor_id")
    reqs = index(data["requirements"], "requirement")
    criteria = index([c for r in reqs.values() for c in r["criteria"]], "criterion")
    criterion_req = {c["id"]: r["id"] for r in reqs.values() for c in r["criteria"]}
    tasks = index(data["tasks"], "task")
    evidence = index(data["evidence"], "evidence")
    index(data["qa_scenarios"], "QA")
    attempts = index(data["attempts"], "attempt")
    index(data["escalations"], "escalation")
    index(data["request"]["questions"], "question")

    def role(actor, expected):
        return actor in actors and actors[actor]["role"] == expected

    check(any(a["role"] == "master" for a in actors.values()), "Master actor required")
    check(any(a["role"] == "user" for a in actors.values()), "user actor required")

    def refs(ids, known, label):
        for ref in ids:
            check(ref in known, f"{label}: unknown reference {ref}")

    def kinds(ids):
        refs(ids, evidence, "evidence")
        return {evidence[i]["kind"] for i in ids if i in evidence}

    def approval(item, name, artifacts=False):
        check(item["approved"] and bool(item["reference"].strip()), f"{name}: user approval required")
        check(item["spec_revision"] == data["spec_revision"], f"{name}: stale spec approval")
        if artifacts:
            check(item["artifact_revision"] == data["artifact_revision"], f"{name}: stale artifact approval")

    for ev in evidence.values():
        check(ev["collected_by"] in actors, f"{ev['id']}: unknown collector")
        try:
            file = safe_file(root, ev["path"])
            check(hashlib.sha256(file.read_bytes()).hexdigest() == ev["sha256"], f"{ev['id']}: evidence hash mismatch")
        except (OSError, ValueError) as exc:
            errors.append(str(exc))

    # Historical failures cannot be hidden by removing a blocking status.
    required_escalations = []
    counts, signatures = Counter(), Counter()
    for attempt in data["attempts"]:
        task_id = attempt["task_id"]
        check(task_id in tasks, f"{attempt['id']}: unknown task")
        kinds(attempt["evidence_ids"])
        counts[task_id] += 1
        signatures[(task_id, attempt["signature"])] += 1
        if attempt["reason"] == "permission_denied":
            required_escalations.append((attempt["id"], "permission_denied"))
        if signatures[(task_id, attempt["signature"])] >= data["retry_policy"]["max_same_failure"]:
            required_escalations.append((attempt["id"], "repeated_failure"))
        if counts[task_id] >= data["retry_policy"]["max_task_failures"]:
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
            check("decision" in kinds(escalation["resolution_evidence"]), "escalation: decision evidence required")
            check(all(evidence[e]["collected_by"] == escalation["resolved_by"]
                      for e in escalation["resolution_evidence"]
                      if e in evidence and evidence[e]["kind"] == "decision"), "escalation: Master decision collector required")
    for aid, reason in required_escalations:
        check(any(aid in e["attempt_ids"] and e["reason"] == reason for e in data["escalations"]),
              f"{aid}: {reason} must escalate to Master")

    for q in data["request"]["questions"]:
        check(not q["blocking"] or bool(q["answer"].strip()), f"{q['id']}: unresolved blocking question")
    approval(data["request"]["approval"], "plan")

    # Reuse must be checked before dispatch, not deferred until completion.
    for applied in data["seed"]["applied_rules"]:
        try:
            rule = read_json(safe_file(root, applied["path"]))
            rule_errors = validate_rule(rule)
            errors.extend(rule_errors)
            if not rule_errors:
                check(rule["status"] == "active", "only active Seed rules may be reused")
                check(rule["id"] == applied["id"] and rule["version"] == applied["version"], "applied Seed rule/version mismatch")
        except (OSError, ValueError) as exc:
            errors.append(str(exc))

    if level < 1:
        return errors
    for task in tasks.values():
        refs(task["requirement_ids"], reqs, task["id"])
        refs(task["criteria_ids"], criteria, task["id"])
        refs(task["depends_on"], tasks, task["id"])
        check(role(task["owner"], "worker"), f"{task['id']}: worker owner required")
        for cid in task["criteria_ids"]:
            if cid in criteria:
                check(criterion_req[cid] in task["requirement_ids"], f"{task['id']}: criterion/requirement mismatch")
        for rid in task["requirement_ids"]:
            check(any(criterion_req.get(cid) == rid for cid in task["criteria_ids"]), f"{task['id']}: unrelated requirement {rid}")
        for dep in task["depends_on"]:
            if task["status"] in {"in_progress", "done"} and dep in tasks:
                check(tasks[dep]["status"] == "done", f"{task['id']}: dependency not done")
        check(task["status"] != "blocked", f"{task['id']}: blocked task")
        kinds(task["evidence_ids"])

    # Kahn traversal avoids recursion limits and rejects self-dependencies too.
    remaining = {key: set(task["depends_on"]) for key, task in tasks.items()}
    while remaining:
        ready = {key for key, deps in remaining.items() if not deps}
        if not ready:
            errors.append("task dependencies contain a cycle or unknown dependency")
            break
        remaining = {key: deps - ready for key, deps in remaining.items() if key not in ready}

    covered = {cid for t in tasks.values() for cid in t["criteria_ids"]}
    qa_covered = {cid for q in data["qa_scenarios"] for cid in q["criteria_ids"]}
    check(set(criteria) <= covered, "spec/TODO mismatch: uncovered acceptance criteria")
    check(set(criteria) <= qa_covered, "spec/QA mismatch: uncovered acceptance criteria")
    check({q["kind"] for q in data["qa_scenarios"]} == {"happy", "failure"}, "QA needs happy and failure scenarios")
    for q in data["qa_scenarios"]:
        refs(q["criteria_ids"], criteria, q["id"])
        kinds(q["evidence_ids"])

    writers = {t["owner"] for t in tasks.values()}

    def review(stage, reviewer_role, author_role):
        records = [r for r in data["reviews"] if r["gate"] == stage]
        check(bool(records), f"{stage}: review missing")
        if not records:
            return
        r = records[-1]
        check(r["decision"] == "approved", f"{stage}: latest review not approved")
        check(role(r["reviewer"], reviewer_role), f"{stage}: independent {reviewer_role} required")
        authors = {a for a, value in actors.items() if value["role"] == author_role}
        check(bool(authors), f"{stage}: author role {author_role} missing")
        check(r["reviewer"] not in authors | writers, f"{stage}: self review forbidden")
        check(r["spec_revision"] == data["spec_revision"], f"{stage}: stale spec review")
        if stage != "plan":
            check(r["artifact_revision"] == data["artifact_revision"], f"{stage}: stale artifact review")
        check("review" in kinds(r["evidence_ids"]), f"{stage}: review evidence required")
        check(all(evidence[e]["collected_by"] == r["reviewer"]
                  for e in r["evidence_ids"]
                  if e in evidence and evidence[e]["kind"] == "review"), f"{stage}: evidence must be recorded by reviewer")

    review("plan", "plan_reviewer", "planner")
    if level < 2:
        return errors
    for task in tasks.values():
        check(task["status"] == "done", f"{task['id']}: task not done")
        check({"code", "test"} <= kinds(task["evidence_ids"]), f"{task['id']}: code and test evidence required")
    review("build", "code_reviewer", "worker")
    if level < 3:
        return errors
    review("qa_plan", "qa_reviewer", "qa_planner")
    for q in data["qa_scenarios"]:
        check(q["result"] == "passed", f"{q['id']}: QA not passed")
        check(role(q["executor"], "qa_executor") and q["executor"] not in writers,
              f"{q['id']}: independent QA executor required")
        required_kinds = {"qa_log", "screenshot"} if data["qa_mode"] == "browser" else {"qa_log"}
        check(required_kinds <= kinds(q["evidence_ids"]), f"{q['id']}: QA evidence missing")
        check(all(evidence[e]["collected_by"] == q["executor"]
                  for e in q["evidence_ids"] if e in evidence), f"{q['id']}: evidence must be recorded by QA executor")
    if level < 4:
        return errors
    check(role(data["documentation"]["author"], "wiki_writer"), "Wiki author role required")
    check("document" in kinds(data["documentation"]["evidence_ids"]), "Wiki document evidence required")
    check(all(evidence[e]["collected_by"] == data["documentation"]["author"]
              for e in data["documentation"]["evidence_ids"]
              if e in evidence and evidence[e]["kind"] == "document"), "Wiki document evidence must be recorded by author")
    review("docs", "docs_reviewer", "wiki_writer")
    if level < 5:
        return errors
    check(data["seed"]["status"] in {"proposed", "no_change"} and bool(data["seed"]["summary"].strip()), "Seed review/summary required")
    check(any(a["role"] == "seed" for a in actors.values()), "Seed actor required")
    if data["seed"]["status"] == "proposed":
        check(bool(data["seed"]["proposal_paths"]), "Seed proposal paths required")
    for path in data["seed"]["proposal_paths"]:
        try:
            rule = read_json(safe_file(root, path))
            errors.extend(validate_rule(rule))
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    approval(data["acceptance"], "completion", artifacts=True)
    return errors
