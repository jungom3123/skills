import argparse
import json
import re
import sys
from pathlib import Path

from .contracts import CONTRACTS, GATES, ROLES, schema
from .validation import read_json, validate_message, validate_rule, validate_run


def draft_v1(run_id):
    approval = {"approved": False, "actor": "user", "spec_revision": 1,
                "artifact_revision": 1, "reference": ""}
    return {
        "schema_version": "1.0", "run_id": run_id, "spec_revision": 1,
        "artifact_revision": 1, "qa_mode": "cli",
        "request": {"purpose": "사용자와 확인할 목적", "audience": "확인할 사용자",
                    "scope": ["확인할 범위"], "out_of_scope": [], "constraints": [],
                    "questions": [{"id": "Q-001", "question": "완료 기준은 무엇인가요?",
                                   "answer": "", "blocking": True}], "approval": dict(approval)},
        "actors": [{"actor_id": f"{role}-1", "role": role} for role in ROLES],
        "requirements": [{"id": "REQ-001", "statement": "확인할 요구사항",
                          "criteria": [{"id": "AC-001", "description": "관찰 가능한 수용 기준"}]}],
        "tasks": [{"id": "TODO-001", "title": "승인 후 배정할 작업", "requirement_ids": ["REQ-001"],
                   "criteria_ids": ["AC-001"], "depends_on": [], "owner": "worker-1",
                   "allowed_paths": ["src/"], "status": "pending", "evidence_ids": []}],
        "evidence": [], "reviews": [],
        "qa_scenarios": [{"id": f"QA-00{i}", "criteria_ids": ["AC-001"], "kind": kind,
                          "steps": ["구체적 입력과 행동을 작성"], "expected": "관찰 가능한 기대 결과",
                          "result": "pending", "executor": "", "evidence_ids": []}
                         for i, kind in enumerate(("happy", "failure"), 1)],
        "documentation": {"author": "wiki_writer-1", "evidence_ids": []},
        "retry_policy": {"max_same_failure": 2, "max_task_failures": 3},
        "attempts": [], "escalations": [],
        "seed": {"status": "pending", "summary": "", "proposal_paths": [], "applied_rules": []},
        "acceptance": dict(approval)}


def draft(run_id, change_type="behavior"):
    """Create a v2 draft; existing v1 records are never migrated implicitly."""
    if type(change_type) is not str or change_type not in {"behavior", "docs_only"}:
        raise ValueError("unsupported change type")
    data = draft_v1(run_id)
    data.pop("artifact_revision")
    data.update(schema_version="2.0", change_type=change_type,
                implementation_revision=1, docs_revision=1, finding_closures=[])
    for approval in (data["request"]["approval"], data["acceptance"]):
        approval.pop("artifact_revision")
        approval.update(implementation_revision=1, docs_revision=1)
    for scenario in data["qa_scenarios"]:
        scenario.update(qa_revision=1, result_spec_revision=1,
                        result_implementation_revision=1, result_qa_revision=1)
    data["actors"] = [actor for actor in data["actors"] if actor["role"] not in
                      {"plan_reviewer", "qa_reviewer", "docs_reviewer"}]
    data["documentation"]["verification"] = {"spec_revision": 1, "docs_revision": 1, "evidence_ids": []}
    if change_type == "docs_only":
        data["qa_scenarios"] = []
        data["tasks"][0].update(owner="wiki_writer-1", allowed_paths=["docs/"])
        data["actors"] = [actor for actor in data["actors"] if actor["role"] not in
                          {"worker", "code_reviewer", "qa_planner", "qa_executor"}]
    return data


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create v2 runs and validate v2 or historical v1 contracts and evidence")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create a new unapproved run; never overwrite")
    init.add_argument("directory", type=Path)
    init.add_argument("--change-type", choices=("behavior", "docs_only"), default="behavior")
    validate = commands.add_parser("validate", help="Check cumulative stage gates")
    validate.add_argument("file", type=Path)
    validate.add_argument("--gate", choices=GATES, default="complete")
    for name in ("next", "message", "seed"):
        commands.add_parser(name).add_argument("file", type=Path)
    commands.add_parser("schemas", help="Regenerate checked-in JSON Schema files")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            # mkdir(exist_ok=False) is atomic and rejects existing directories and symlinks.
            args.directory.mkdir(parents=True, exist_ok=False)
            run_id = "RUN-" + (re.sub(r"[^A-Za-z0-9_-]", "-", args.directory.name) or "new")
            write_json(args.directory / "run.json", draft(run_id, args.change_type))
            (args.directory / "evidence").mkdir()
            (args.directory / "request.md").write_text("# 사용자 요청\n\n목적, 질문과 답변, 승인 근거를 기록하세요.\n", encoding="utf-8")
            result = {"ok": True, "created": str(args.directory), "state": "intake_required"}
        elif args.command == "schemas":
            target = Path(__file__).resolve().parent.parent / "schemas"
            target.mkdir(exist_ok=True)
            for name in CONTRACTS:
                write_json(target / f"{name}.schema.json", schema(name))
            result = {"ok": True, "schemas": list(CONTRACTS)}
        else:
            data = read_json(args.file)
            if args.command == "message":
                errors = validate_message(data)
            elif args.command == "seed":
                errors = validate_rule(data)
            elif args.command == "next":
                for gate in GATES:
                    errors = validate_run(data, args.file.parent, gate)
                    if errors:
                        break
                result = {"ok": not errors, "next_gate": gate if errors else "complete",
                          "errors": errors, "automatic_dispatch": False}
            else:
                errors = validate_run(data, args.file.parent, args.gate)
            if args.command != "next":
                result = {"ok": not errors, "errors": errors}
                if args.command == "validate":
                    result["gate"] = args.gate
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1
    except (OSError, ValueError, RecursionError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
