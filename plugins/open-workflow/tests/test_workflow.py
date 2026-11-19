import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from open_workflow.__main__ import draft_v1 as draft
from open_workflow.contracts import CONTRACTS, GATES, TEXT, identifier, schema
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

    def authored_evidence_matrix(self, ids, kind, gate, ownership_error, kind_error):
        original_ids = list(ids)
        correct_id = original_ids[0]
        wrong = dict(next(e for e in self.data["evidence"] if e["id"] == correct_id))
        self.assertEqual(wrong["kind"], kind)
        self.assertNotEqual(wrong["collected_by"], "worker-1")
        wrong.update(id=f"EV-wrong-{kind}", collected_by="worker-1")
        self.data["evidence"].append(wrong)
        cases = (
            ("mixed_collectors", [correct_id, wrong["id"]], ownership_error),
            ("wrong_collector_only", [wrong["id"]], ownership_error),
            ("unknown_reference", [correct_id, "EV-missing"], "unknown reference EV-missing"),
            ("missing_required_kind", ["EV-code"], kind_error),
            ("supporting_code", [correct_id, "EV-code"], None),
        )
        for case, references, error in cases:
            ids[:] = references
            for checked_gate in (gate, "complete"):
                with self.subTest(kind=kind, case=case, gate=checked_gate):
                    if error:
                        self.rejected(error, checked_gate)
                    else:
                        self.assertEqual(self.errors(checked_gate), [])
        ids[:] = original_ids
        self.data["evidence"].remove(wrong)

    def test_all_review_gates_enforce_authored_evidence_ownership(self):
        for review in self.data["reviews"]:
            stage = review["gate"]
            gate = "qa" if stage == "qa_plan" else stage
            with self.subTest(review=stage):
                self.authored_evidence_matrix(review["evidence_ids"], "review", gate,
                    f"{stage}: evidence must be recorded by reviewer", f"{stage}: review evidence required")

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

    def test_document_evidence_ownership_and_supporting_kinds(self):
        self.authored_evidence_matrix(self.data["documentation"]["evidence_ids"], "document", "docs",
            "Wiki document evidence must be recorded by author", "Wiki document evidence required")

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

    def test_resolution_evidence_ownership_and_supporting_kinds(self):
        self.resolve_permission()
        self.authored_evidence_matrix(self.data["escalations"][0]["resolution_evidence"], "decision", "intake",
            "Master decision collector required", "escalation: decision evidence required")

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
    def test_identifiers_require_exact_alphabet_and_end(self):
        for prefix in ("RUN", "MSG", "REQ", "AC", "TODO", "EV", "QA", "ATT", "ESC", "SEED"):
            base = f"{prefix}-A0_b-9"
            with self.subTest(prefix=prefix, value=base):
                self.assertEqual(shape(base, identifier(prefix)), [])
            for value in (base + "\n", base + "\r\n", f"{prefix}-A0\nb-9",
                          " " + base, base + " ", "\t" + base, base + "\t"):
                with self.subTest(prefix=prefix, value=value):
                    self.assertEqual(shape(value, identifier(prefix)), ["$: pattern mismatch"])

    def test_text_pattern_retains_search_semantics(self):
        for value in ("ordinary sentence", "line one\nline two", "  text  "):
            with self.subTest(value=value):
                self.assertEqual(shape(value, TEXT), [])
        self.assertEqual(shape(" \n\t", TEXT), ["$: pattern mismatch"])

    def test_identifier_newlines_rejected_in_real_records(self):
        cases = (
            ("run", "run_id", ROOT / "examples/completed-run/run.json"),
            ("message", "message_id", ROOT / "examples/escalation.json"),
            ("seed-rule", "id", ROOT / "examples/seed-rule.json"),
        )
        for contract, field, path in cases:
            with self.subTest(contract=contract):
                data = read_json(path)
                data[field] += "\n"
                self.assertEqual(shape(data, CONTRACTS[contract]), [f"$.{field}: pattern mismatch"])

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
        for value in ("tomorrow", "2026-09-21", "2026-09-21T09:00:00", "2026-99-99T00:00:00Z",
                      "2026-02-30T09:00:00Z", "2026-13-01T09:00:00Z", "2026-09-21T24:00:00Z"):
            with self.subTest(timestamp=value):
                data["timestamp"] = value
                self.assertEqual(validate_message(data), ["$.timestamp: timezone-aware ISO timestamp required"])

    def test_invalid_timestamp_offsets_fail_api_and_cli(self):
        data = read_json(ROOT / "examples/escalation.json")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "message.json"
            for offset in ("+00:60", "-00:60", "+01:99", "+24:00", "-24:00"):
                with self.subTest(offset=offset):
                    data["timestamp"] = "2026-09-21T09:00:00" + offset
                    errors = validate_message(data)
                    self.assertEqual(errors, ["$.timestamp: timezone-aware ISO timestamp required"])
                    path.write_text(json.dumps(data), encoding="utf-8")
                    result = self.cli("message", path)
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertEqual(json.loads(result.stdout), {"ok": False, "errors": errors})
                    self.assertEqual(result.stderr, "")

    def test_valid_timestamp_boundaries_pass_api_and_cli(self):
        data = read_json(ROOT / "examples/escalation.json")
        suffixes = ("Z", ".123456Z", "+09:00", "-05:30", "+23:59", "-23:59", "+00:00", "-00:00")
        timestamps = ["2026-09-21T09:00:00" + suffix for suffix in suffixes]
        timestamps.extend(("2026-09-21T00:00:00Z", "2026-09-21T23:59:59Z"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "message.json"
            for timestamp in timestamps:
                with self.subTest(timestamp=timestamp):
                    data["timestamp"] = timestamp
                    self.assertEqual(validate_message(data), [])
                    path.write_text(json.dumps(data), encoding="utf-8")
                    result = self.cli("message", path)
                    self.assertEqual(result.returncode, 0, result.stdout)
                    self.assertEqual(json.loads(result.stdout), {"ok": True, "errors": []})
                    self.assertEqual(result.stderr, "")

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

    def test_cli_rejects_newline_identifiers(self):
        cases = (
            ("validate", "run_id", ROOT / "examples/completed-run/run.json"),
            ("message", "message_id", ROOT / "examples/escalation.json"),
            ("seed", "id", ROOT / "examples/seed-rule.json"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "record.json"
            for command, field, source in cases:
                with self.subTest(command=command):
                    data = read_json(source)
                    data[field] += "\n"
                    path.write_text(json.dumps(data), encoding="utf-8")
                    result = self.cli(command, path)
                    expected = {"ok": False, "errors": [f"$.{field}: pattern mismatch"]}
                    if command == "validate":
                        expected["gate"] = "complete"
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertEqual(json.loads(result.stdout), expected)
                    self.assertEqual(result.stderr, "")

    def test_multiline_message_summary_passes_api_and_cli(self):
        data = read_json(ROOT / "examples/escalation.json")
        data["payload"]["summary"] = "line one\nline two"
        self.assertEqual(validate_message(data), [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "message.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = self.cli("message", path)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(json.loads(result.stdout), {"ok": True, "errors": []})
            self.assertEqual(result.stderr, "")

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
