"""Rebuild explicitly fictional, deterministic contract examples."""

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from open_workflow.__main__ import draft, draft_v1, write_json

ROOT = Path(__file__).resolve().parents[1] / "examples"


def main():
    run_dir = ROOT / "completed-run"
    (run_dir / "evidence").mkdir(parents=True, exist_ok=True)
    data = draft_v1("RUN-fictional-demo")
    data["request"].update(purpose="가상 인사 CLI의 입력 검증", audience="샘플 독자",
                           scope=["이름을 받으면 인사", "빈 이름 거부"],
                           out_of_scope=["실제 AI 호출"], constraints=["가상 기록; 실제 프로젝트 승인 아님"])
    data["request"]["questions"][0]["answer"] = "가상 답변: 이름에는 인사, 빈 입력에는 오류"
    for key in ("request",):
        data[key]["approval"].update(approved=True, reference="FICTIONAL approval for contract demonstration only")
    data["acceptance"].update(approved=True, reference="FICTIONAL acceptance; not an actual user response")
    data["requirements"][0].update(statement="사용자 이름으로 인사한다", criteria=[
        {"id": "AC-001", "description": "이름 입력 시 Hello, 이름을 반환"},
        {"id": "AC-002", "description": "빈 이름 입력은 ValueError"}])
    data["tasks"][0].update(title="인사 함수와 입력 검증 구현", criteria_ids=["AC-001", "AC-002"],
                             status="done", evidence_ids=["EV-code", "EV-test"])

    def ev(eid, kind, filename, content, actor):
        file = run_dir / "evidence" / filename
        file.write_text(content, encoding="utf-8", newline="\n")
        data["evidence"].append({"id": eid, "kind": kind, "path": f"evidence/{filename}",
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "collected_by": actor,
            "observation": "FICTIONAL fixture for validator testing; not a real agent execution"})

    ev("EV-code", "code", "greeting.py", '# Example source snapshot.\ndef greet(name):\n    if not name.strip():\n        raise ValueError("name required")\n    return f"Hello, {name.strip()}"\n', "worker-1")
    ev("EV-test", "test", "test-log.txt", "FICTIONAL test log\nassert greet('Ada') == 'Hello, Ada'\nassert empty input raises ValueError\n", "worker-1")
    for gate, actor in (("plan", "plan_reviewer-1"), ("build", "code_reviewer-1"),
                        ("qa_plan", "qa_reviewer-1"), ("docs", "docs_reviewer-1")):
        eid = f"EV-review-{gate}"
        ev(eid, "review", f"review-{gate}.md", f"# FICTIONAL {gate} review\n\nApproved for fixture demonstration only.\n", actor)
        data["reviews"].append({"gate": gate, "reviewer": actor, "decision": "approved",
            "spec_revision": 1, "artifact_revision": 1, "evidence_ids": [eid],
            "summary": "가상 검수 기록 — 실제 독립 에이전트 검수 아님"})
    for i, scenario in enumerate(data["qa_scenarios"], 1):
        eid = f"EV-qa-{i}"
        ev(eid, "qa_log", f"qa-{i}.txt", f"FICTIONAL QA case {i}: expected equals observed.\n", "qa_executor-1")
        scenario.update(criteria_ids=[f"AC-00{i}"], steps=["greet('Ada')" if i == 1 else "greet(' ')"] ,
                        expected="Hello, Ada" if i == 1 else "ValueError: name required",
                        result="passed", executor="qa_executor-1", evidence_ids=[eid])
    ev("EV-doc", "document", "wiki.md", "# Example greeting\n\nNonempty name returns a greeting; empty name raises ValueError.\n", "wiki_writer-1")
    data["documentation"]["evidence_ids"] = ["EV-doc"]
    data["seed"].update(status="no_change", summary="가상 예시이므로 새 운영 규칙을 채택하지 않음")
    write_json(run_dir / "run.json", data)
    write_json(ROOT / "seed-rule.json", {
        "schema_version": "1.0", "id": "SEED-001", "version": 1, "status": "proposed",
        "trigger": "QA에 필요한 권한을 개발 완료 후 처음 확인한 경우",
        "scope": ["브라우저 QA 프로젝트"], "rule": "기획 단계에서 QA 계정과 실행 환경 접근 가능 여부를 확인한다",
        "rationale": "개발 후 환경 차단을 줄이기 위한 가상 규칙 후보",
        "evidence_refs": ["FICTIONAL: no actual incident; replace before adoption"],
        "applies_when": "외부 계정 또는 권한이 필요한 QA", "does_not_apply_when": "계정 없는 순수 로컬 함수 테스트",
        "verification": "다음 3회 실행에서 QA 권한 차단 횟수 비교", "risks": "불필요한 권한을 미리 요청하지 않는다",
        "supersedes": [], "adoption": {"approved": False, "actor": "user", "reference": ""}})
    write_json(ROOT / "escalation.json", {
        "schema_version": "1.0", "message_id": "MSG-0002", "run_id": "RUN-fictional-demo",
        "type": "escalation", "sender": {"actor_id": "worker-1", "role": "worker"},
        "recipient": {"actor_id": "master-1", "role": "master"}, "timestamp": "2026-09-21T09:30:00+09:00",
        "correlation_id": "TODO-001", "causation_id": "MSG-0001", "spec_revision": 1, "artifact_revision": 1,
        "payload": {"task_id": "TODO-001", "summary": "가상 예시: 테스트 계정 접근 권한 부족으로 중단",
                    "artifact_refs": ["evidence/permission.log"], "details": {
                        "reason": "permission_denied", "attempts": 1, "failure_signature": "qa-account-403",
                        "impact": "QA 실행 불가", "required_permission": "테스트 계정 접근",
                        "options": ["승인된 다른 테스트 계정", "사용자에게 권한 요청", "보류"],
                        "recommendation": "ask_user", "resume_gate": "qa"}}})
    build_v2_examples()


def build_v2_examples():
    """Record examples are fictional; never assert this builder performed review or QA."""
    for change_type, directory in (("behavior", "completed-run-v2"), ("docs_only", "docs-only-run-v2")):
        run_dir = ROOT / directory
        run_dir.mkdir(parents=True, exist_ok=True)
        data = draft("RUN-fictional-" + change_type, change_type)
        data["request"].update(purpose="FICTIONAL fixture demonstrating v2 " + change_type,
            audience="Contract readers", scope=["Greeting behavior" if change_type == "behavior" else "Greeting documentation"],
            constraints=["FICTIONAL records; no actual consent, review or QA execution"])
        data["request"]["questions"][0]["answer"] = "FICTIONAL example answer"
        for item in (data["request"]["approval"], data["acceptance"]):
            item.update(approved=True, reference="FICTIONAL user consent for contract illustration only")
        data["requirements"][0].update(statement="FICTIONAL greeting example", criteria=[
            {"id": "AC-001", "description": "Nonempty input returns greeting" if change_type == "behavior" else "Documentation explains greeting and empty input"}])
        data["tasks"][0].update(title="FICTIONAL implementation" if change_type == "behavior" else "FICTIONAL document correction", status="done")
        observation = "FICTIONAL illustrative record, not evidence of actual agent execution"

        def ev(eid, kind, actor, execution=None, **extra):
            record = {"id": eid, "kind": kind, "collected_by": actor, "observation": observation, **extra}
            if execution:
                record["execution"] = execution
            data["evidence"].append(record)

        def execution(action, expected, actual):
            return {"action": action, "expected": expected, "actual": actual, "outcome": "passed"}

        if change_type == "behavior":
            ev("EV-code", "code", "worker-1", git_ref="fictional-commit:greeting.py")
            ev("EV-test", "test", "worker-1", execution("FICTIONAL python -m unittest", "2 tests pass", "FICTIONAL: 2 tests passed"))
            data["tasks"][0]["evidence_ids"] = ["EV-code", "EV-test"]
            ev("EV-review", "review", "code_reviewer-1")
            data["reviews"] = [{"id": "REV-001", "gate": "build", "reviewer": "code_reviewer-1", "readonly": True,
                "decision": "approved_with_minor", "spec_revision": 1, "implementation_revision": 1,
                "evidence_ids": ["EV-review"], "summary": "FICTIONAL readonly review: clarify error comment without changing behavior",
                "findings": [{"id": "FIND-001", "severity": "minor", "summary": "FICTIONAL comment wording correction"}]}]
            ev("EV-minor-verification", "test", "worker-1", execution("FICTIONAL inspect comment diff and rerun unit tests", "Behavior unchanged; tests pass", "FICTIONAL: comment only, tests pass"))
            data["finding_closures"] = [{"finding_id": "FIND-001", "author": "worker-1", "spec_revision": 1,
                "implementation_revision": 1, "fix_summary": "FICTIONAL clarified comment; semantics preserved so implementation revision stays 1",
                "verification_evidence_ids": ["EV-minor-verification"]}]
            for number, scenario in enumerate(data["qa_scenarios"], 1):
                eid = f"EV-qa-{number}"
                action = "FICTIONAL greet('Ada')" if number == 1 else "FICTIONAL greet(' ')"
                expected = "Hello, Ada" if number == 1 else "ValueError: name required"
                ev(eid, "qa_log", "qa_executor-1", execution(action, expected, "FICTIONAL: " + expected))
                scenario.update(steps=[action], expected=expected, result="passed", executor="qa_executor-1", evidence_ids=[eid])

        # A file is optional; this example keeps one to demonstrate optional path+hash.
        document = run_dir / "greeting.md"
        document.write_text("# FICTIONAL greeting example\n\nA nonempty name returns Hello, name. Empty input raises ValueError.\n", encoding="utf-8", newline="\n")
        ev("EV-doc", "document", "wiki_writer-1", path="greeting.md", sha256=hashlib.sha256(document.read_bytes()).hexdigest())
        ev("EV-doc-verification", "document", "wiki_writer-1", execution("FICTIONAL read rendered document and check both input cases", "Both behaviors described accurately", "FICTIONAL: both cases described accurately"))
        data["documentation"]["evidence_ids"] = ["EV-doc"]
        data["documentation"]["verification"]["evidence_ids"] = ["EV-doc-verification"]
        if change_type == "docs_only":
            data["tasks"][0]["evidence_ids"] = ["EV-doc", "EV-doc-verification"]
        data["seed"].update(status="no_change", summary="FICTIONAL example; no new rule adopted")
        write_json(run_dir / "run.json", data)


if __name__ == "__main__":
    main()
