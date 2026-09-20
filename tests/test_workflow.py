import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from open_workflow.__main__ import draft
from open_workflow.contracts import CONTRACTS, GATES, schema
from open_workflow.validation import read_json, safe_file, shape, validate_message, validate_rule, validate_run

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "run"
        shutil.copytree(ROOT / "examples/completed-run", self.root)
        self.data = read_json(self.root / "run.json")

    def errors(self, gate="complete"):
        return validate_run(self.data, self.root, gate)

    def rejected(self, fragment, gate="complete"):
        errors = self.errors(gate)
        self.assertTrue(any(fragment in error for error in errors), errors)

    def test_complete_fixture_passes_all_gates(self):
        for gate in GATES:
            with self.subTest(gate=gate):
                self.assertEqual(self.errors(gate), [])

    def test_unapproved_draft_is_blocked(self):
        self.data = draft("RUN-new")
        self.rejected("unresolved blocking", "intake")
        self.rejected("user approval required", "intake")

    def test_blocking_question(self):
        self.data["request"]["questions"][0]["answer"] = "   "
        self.rejected("unresolved blocking", "intake")

    def test_optional_question_may_remain(self):
        self.data["request"]["questions"][0].update(answer="", blocking=False)
        self.assertEqual(self.errors(), [])

    def test_plan_confirmation_required(self):
        self.data["request"]["approval"]["approved"] = False
        self.rejected("user approval required")

    def test_approval_reference_required(self):
        self.data["request"]["approval"]["reference"] = " "
        self.rejected("user approval required")

    def test_spec_change_invalidates_reviews(self):
        self.data["spec_revision"] = 2
        self.rejected("stale spec approval")
        self.rejected("stale spec review")

    def test_code_change_invalidates_downstream_reviews(self):
        self.data["artifact_revision"] = 2
        self.rejected("stale artifact review")
        self.rejected("stale artifact approval")

    def test_missing_criterion_in_todo(self):
        self.data["tasks"][0]["criteria_ids"] = ["AC-001"]
        self.rejected("spec/TODO mismatch", "plan")

    def test_missing_criterion_in_qa(self):
        self.data["qa_scenarios"][1]["criteria_ids"] = ["AC-001"]
        self.rejected("spec/QA mismatch", "plan")

    def test_unknown_requirement(self):
        self.data["tasks"][0]["requirement_ids"] = ["REQ-missing"]
        self.rejected("unknown reference REQ-missing")

    def test_wrong_criterion_parent(self):
        self.data["requirements"].append({"id": "REQ-002", "statement": "Second", "criteria": [{"id": "AC-003", "description": "Third"}]})
        self.data["tasks"][0]["criteria_ids"].append("AC-003")
        self.rejected("criterion/requirement mismatch")

    def test_duplicate_ids(self):
        for key in ("tasks", "requirements", "evidence", "actors", "qa_scenarios"):
            with self.subTest(key=key):
                original = copy.deepcopy(self.data)
                self.data[key].append(copy.deepcopy(self.data[key][0]))
                self.rejected("duplicate")
                self.data = original

    def test_self_dependency(self):
        self.data["tasks"][0]["depends_on"] = ["TODO-001"]
        self.rejected("cycle")

    def test_multi_node_cycle(self):
        second = copy.deepcopy(self.data["tasks"][0])
        second.update(id="TODO-002", depends_on=["TODO-001"])
        self.data["tasks"].append(second)
        self.data["tasks"][0]["depends_on"] = ["TODO-002"]
        self.rejected("cycle")

    def test_missing_dependency(self):
        self.data["tasks"][0]["depends_on"] = ["TODO-missing"]
        self.rejected("unknown reference TODO-missing")

    def test_dependency_must_be_done(self):
        second = copy.deepcopy(self.data["tasks"][0])
        second.update(id="TODO-002", status="pending")
        self.data["tasks"].append(second)
        self.data["tasks"][0]["depends_on"] = ["TODO-002"]
        self.rejected("dependency not done")

    def test_owner_must_be_worker(self):
        self.data["tasks"][0]["owner"] = "master-1"
        self.rejected("worker owner required")

    def test_self_review(self):
        self.data["reviews"][1]["reviewer"] = "worker-1"
        self.rejected("self review forbidden")

    def test_latest_rejection_overrides_old_approval(self):
        review = copy.deepcopy(self.data["reviews"][1])
        review["decision"] = "changes_requested"
        self.data["reviews"].append(review)
        self.rejected("latest review not approved")

    def test_missing_gate_review(self):
        self.data["reviews"] = [r for r in self.data["reviews"] if r["gate"] != "qa_plan"]
        self.rejected("qa_plan: review missing", "qa")

    def test_review_evidence_collector(self):
        self.data["reviews"][1]["evidence_ids"] = self.data["reviews"][0]["evidence_ids"]
        self.rejected("evidence must be recorded by reviewer")

    def test_pending_todo_not_done(self):
        self.data["tasks"][0]["status"] = "pending"
        self.rejected("task not done", "build")

    def test_blocked_task_cannot_advance(self):
        self.data["tasks"][0]["status"] = "blocked"
        self.rejected("blocked task", "plan")

    def test_code_and_tests_required(self):
        self.data["tasks"][0]["evidence_ids"] = ["EV-code"]
        self.rejected("code and test evidence required", "build")

    def test_unknown_evidence(self):
        self.data["tasks"][0]["evidence_ids"] = ["EV-missing"]
        self.rejected("unknown reference EV-missing")

    def test_tampered_evidence(self):
        (self.root / "evidence/greeting.py").write_text("changed", encoding="utf-8")
        self.rejected("hash mismatch")

    def test_missing_evidence_file(self):
        self.data["evidence"][0]["path"] = "evidence/missing.py"
        self.rejected("missing file")

    def test_path_traversal(self):
        for path in ("../outside.txt", "C:/secret.txt", "//server/share", "evidence/a:stream", "evidence\\a.txt", "/etc/passwd"):
            with self.subTest(path=path):
                self.data["evidence"][0]["path"] = path
                self.assertTrue(self.errors())

    def test_symlink_escape(self):
        outside = Path(self.tmp.name) / "outside.txt"
        outside.write_text("outside")
        link = self.root / "evidence/link.txt"
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest("host does not allow symlink creation")
        with self.assertRaises(ValueError):
            safe_file(self.root, "evidence/link.txt")

    def test_qa_must_be_independent(self):
        self.data["qa_scenarios"][0]["executor"] = "worker-1"
        self.rejected("independent QA")

    def test_qa_failure(self):
        self.data["qa_scenarios"][1]["result"] = "failed"
        self.rejected("QA not passed", "qa")

    def test_both_qa_flows_required(self):
        self.data["qa_scenarios"][1]["kind"] = "happy"
        self.rejected("happy and failure", "plan")

    def test_browser_requires_screenshot(self):
        self.data["qa_mode"] = "browser"
        self.rejected("QA evidence missing", "qa")

    def test_qa_evidence_identity(self):
        self.data["evidence"][6]["collected_by"] = "worker-1"
        self.rejected("evidence must be recorded by QA executor")

    def test_wiki_evidence_required(self):
        self.data["documentation"]["evidence_ids"] = []
        self.rejected("Wiki document evidence")

    def add_attempt(self, number=1, reason="execution_failed", signature="test-error"):
        self.data["attempts"].append({"id": f"ATT-{number}", "task_id": "TODO-001",
            "signature": signature, "reason": reason, "evidence_ids": ["EV-test"]})

    def test_permission_failure_escalates_immediately(self):
        self.add_attempt(reason="permission_denied")
        self.rejected("permission_denied must escalate", "intake")

    def test_repeated_failure_escalates(self):
        self.add_attempt(1)
        self.add_attempt(2)
        self.rejected("repeated_failure must escalate")

    def test_budget_exhausted_with_distinct_errors(self):
        for i in range(1, 4):
            self.add_attempt(i, signature=str(i))
        self.rejected("budget_exhausted must escalate")

    def escalation(self, status="open", decision="pending", actor=""):
        return {"id": "ESC-1", "task_id": "TODO-001", "reason": "permission_denied",
                "attempt_ids": ["ATT-1"], "summary": "need access", "resume_gate": "build",
                "status": status, "master_decision": decision, "resolved_by": actor,
                "resolution_evidence": []}

    def test_open_escalation_blocks_even_without_threshold(self):
        self.add_attempt()
        self.data["escalations"].append(self.escalation())
        self.rejected("unresolved escalation")

    def test_worker_cannot_resolve_escalation(self):
        self.add_attempt(reason="permission_denied")
        self.data["escalations"].append(self.escalation("resolved", "change_approach", "worker-1"))
        self.rejected("resolved by Master")

    def test_waiting_for_user_is_not_resolved(self):
        self.add_attempt(reason="permission_denied")
        self.data["escalations"].append(self.escalation("resolved", "ask_user", "master-1"))
        self.rejected("not a resolution")

    def resolve_permission(self):
        self.add_attempt(reason="permission_denied")
        path = self.root / "evidence/decision.txt"
        path.write_text("FICTIONAL permission resolution", encoding="utf-8")
        self.data["evidence"].append({"id": "EV-decision", "kind": "decision", "path": "evidence/decision.txt",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "collected_by": "master-1", "observation": "resolved"})
        esc = self.escalation("resolved", "change_approach", "master-1")
        esc["resolution_evidence"] = ["EV-decision"]
        self.data["escalations"].append(esc)

    def test_master_resolution_allows_resume(self):
        self.resolve_permission()
        self.assertEqual(self.errors(), [])

    def test_old_resolution_does_not_hide_new_failure(self):
        self.resolve_permission()
        self.add_attempt(2, reason="permission_denied")
        self.rejected("ATT-2: permission_denied must escalate")

    def test_seed_review_required(self):
        self.data["seed"]["status"] = "pending"
        self.rejected("Seed review/summary required")

    def test_seed_proposal_file_required(self):
        self.data["seed"]["status"] = "proposed"
        self.rejected("Seed proposal paths required")

    def test_unadopted_seed_blocked_before_dispatch(self):
        shutil.copyfile(ROOT / "examples/seed-rule.json", self.root / "seed.json")
        self.data["seed"]["applied_rules"] = [{"id": "SEED-001", "version": 1, "path": "seed.json", "reason": "example"}]
        self.rejected("only active Seed", "intake")

    def test_user_completion_required(self):
        self.data["acceptance"]["approved"] = False
        self.rejected("completion: user approval required")

    def test_ill_typed_records_fail_cleanly(self):
        for key, value in (("actors", None), ("tasks", "bad"), ("spec_revision", True), ("qa_mode", "unknown")):
            with self.subTest(key=key):
                original = copy.deepcopy(self.data)
                self.data[key] = value
                self.assertTrue(self.errors())
                self.data = original

    def test_unknown_field_rejected(self):
        self.data["auto_approve"] = True
        self.rejected("unknown field")

    def test_master_actor_required(self):
        self.data["actors"] = [a for a in self.data["actors"] if a["role"] != "master"]
        self.rejected("Master actor required", "intake")

    def test_user_actor_required(self):
        self.data["actors"] = [a for a in self.data["actors"] if a["role"] != "user"]
        self.rejected("user actor required", "intake")

    def test_decision_collector_must_be_master(self):
        self.resolve_permission()
        self.data["evidence"][-1]["collected_by"] = "worker-1"
        self.rejected("Master decision collector required")


class ContractTests(unittest.TestCase):
    def test_exported_schemas_match_source(self):
        for name in CONTRACTS:
            self.assertEqual(read_json(ROOT / f"schemas/{name}.schema.json"), schema(name))

    def test_only_supported_schema_keywords(self):
        supported = {"type", "const", "enum", "properties", "required", "additionalProperties", "items",
                     "minItems", "uniqueItems", "minLength", "pattern", "minimum", "format"}
        def visit(s):
            self.assertFalse(set(s) - supported)
            for child in s.get("properties", {}).values():
                visit(child)
            if "items" in s:
                visit(s["items"])
        for contract in CONTRACTS.values():
            visit(contract)

    def test_valid_message(self):
        self.assertEqual(validate_message(read_json(ROOT / "examples/escalation.json")), [])

    def test_worker_cannot_assign(self):
        data = read_json(ROOT / "examples/escalation.json")
        data["type"] = "assignment"
        self.assertIn("not authorized", " ".join(validate_message(data)))

    def test_bad_timestamp(self):
        data = read_json(ROOT / "examples/escalation.json")
        for value in ("tomorrow", "2026-09-21", "2026-09-21T09:00:00", "2026-99-99T00:00:00Z"):
            data["timestamp"] = value
            self.assertTrue(validate_message(data))

    def test_seed_proposal_allowed(self):
        self.assertEqual(validate_rule(read_json(ROOT / "examples/seed-rule.json")), [])

    def test_seed_activation_requires_user(self):
        rule = read_json(ROOT / "examples/seed-rule.json")
        rule["status"] = "active"
        self.assertTrue(validate_rule(rule))
        rule["adoption"].update(approved=True, reference="recorded user adoption")
        self.assertEqual(validate_rule(rule), [])

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.json"
            file.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_json(file)

    def test_nonstandard_json_numbers_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "bad.json"
            file.write_text('{"a": NaN}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_json(file)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "open_workflow", *map(str, args)],
                              cwd=ROOT, encoding="utf-8", capture_output=True)

    def test_init_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "new"
            first = self.cli("init", target)
            self.assertEqual(first.returncode, 0, first.stderr)
            before = (target / "run.json").read_bytes()
            second = self.cli("init", target)
            self.assertEqual(second.returncode, 1)
            self.assertEqual((target / "run.json").read_bytes(), before)
            checked = self.cli("validate", target / "run.json", "--gate", "intake")
            self.assertEqual(checked.returncode, 1)
            self.assertFalse(json.loads(checked.stdout)["ok"])

    def test_next_complete(self):
        result = self.cli("next", ROOT / "examples/completed-run/run.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["next_gate"], "complete")

    def test_cli_malformed_file_clean_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{broken", encoding="utf-8")
            result = self.cli("validate", path)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout)["ok"])
            self.assertNotIn("Traceback", result.stderr)

    def test_cli_bad_gate(self):
        result = self.cli("validate", ROOT / "examples/completed-run/run.json", "--gate", "anything")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
