"""Meaningful gate regressions for v2, including real CLI subprocesses."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from open_workflow.__main__ import draft
from open_workflow.contracts import GATES
from open_workflow.validation import read_json, validate_message, validate_run

ROOT = Path(__file__).resolve().parents[1]


class V2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "run"
        shutil.copytree(ROOT / "examples/completed-run-v2", self.root)
        self.data = read_json(self.root / "run.json")

    def errors(self, gate="complete"):
        return validate_run(self.data, self.root, gate)

    def rejected(self, fragment, gate="complete"):
        errors = self.errors(gate)
        self.assertTrue(any(fragment in error for error in errors), errors)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "open_workflow", *map(str, args)],
                              cwd=ROOT, capture_output=True, encoding="utf-8")

    def cli_data(self, command="validate", gate="complete"):
        file = self.root / "run.json"
        file.write_text(json.dumps(self.data), encoding="utf-8")
        return self.cli(command, file, *(["--gate", gate] if command == "validate" else []))

    def evidence(self, eid):
        return next(ev for ev in self.data["evidence"] if ev["id"] == eid)

    def doc_fixture(self):
        self.data = read_json(ROOT / "examples/docs-only-run-v2/run.json")

    def test_both_v2_fixtures_pass_every_gate(self):
        for kind in ("completed-run-v2", "docs-only-run-v2"):
            data = read_json(ROOT / "examples" / kind / "run.json")
            for gate in GATES:
                with self.subTest(kind=kind, gate=gate):
                    self.assertEqual(validate_run(data, ROOT / "examples" / kind, gate), [])

    def test_local_minor_closure_without_another_review(self):
        self.assertEqual(len(self.data["reviews"]), 1)
        self.assertEqual(self.data["reviews"][0]["decision"], "approved_with_minor")
        self.assertEqual(self.errors(), [])
        result = self.cli_data()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])
        self.data["finding_closures"] = []
        self.rejected("unresolved finding", "build")

    def test_closure_requires_passed_verification_by_implementation_author(self):
        ev = self.evidence("EV-minor-verification")
        ev["execution"]["outcome"] = "failed"
        self.rejected("passed execution", "build")
        ev["execution"]["outcome"] = "passed"
        ev["collected_by"] = "code_reviewer-1"
        self.rejected("recorded by author", "build")
        ev["collected_by"] = "worker-1"
        self.data["finding_closures"][0]["author"] = "code_reviewer-1"
        self.rejected("implementation author", "build")

    def test_blocking_findings_cannot_be_locally_closed(self):
        review = self.data["reviews"][0]
        review["decision"] = "changes_requested"
        review["findings"][0]["severity"] = "blocking"
        self.rejected("blocking finding requires new independent review", "build")
        self.data["finding_closures"] = []
        self.rejected("latest review not approved", "build")
        approved = copy.deepcopy(review)
        approved.update(id="REV-002", decision="approved", findings=[])
        self.data["reviews"].append(approved)
        self.assertEqual(self.errors(), [])

    def test_latest_rejection_blocks_even_with_minor_closure(self):
        rejection = copy.deepcopy(self.data["reviews"][0])
        rejection.update(id="REV-002", decision="changes_requested")
        rejection["findings"][0]["id"] = "FIND-002"
        self.data["reviews"].append(rejection)
        closure = copy.deepcopy(self.data["finding_closures"][0])
        closure["finding_id"] = "FIND-002"
        self.data["finding_closures"].append(closure)
        self.rejected("latest review not approved", "build")

    def test_review_classification_is_finite_and_readonly(self):
        review = self.data["reviews"][0]
        review["readonly"] = False
        self.rejected("readonly", "build")
        review["readonly"] = True
        review["findings"][0]["severity"] = "author_decides"
        self.rejected("invalid enum")

    def test_minor_findings_cannot_hide_in_plain_approval(self):
        self.data["reviews"][0]["decision"] = "approved"
        self.rejected("approved review must have no findings", "build")
        self.data["reviews"][0]["decision"] = "approved_with_minor"
        self.data["reviews"][0]["findings"] = []
        self.rejected("requires only minor findings", "build")

    def test_implementation_revision_invalidates_reviews_closures_and_qa(self):
        self.data["implementation_revision"] = 2
        self.rejected("stale implementation_revision review", "build")
        self.rejected("stale closure", "build")
        self.rejected("stale implementation_revision QA result", "qa")

    def test_spec_revision_invalidates_review_and_qa(self):
        self.data["spec_revision"] = 2
        self.data["request"]["approval"]["spec_revision"] = 2
        self.rejected("stale spec_revision review", "build")
        self.rejected("stale spec_revision QA result", "qa")

    def test_one_qa_procedure_change_invalidates_only_its_result(self):
        self.data["qa_scenarios"][0]["qa_revision"] = 2
        self.assertEqual(self.errors("build"), [])
        errors = self.errors("qa")
        self.assertEqual(errors, ["QA-001: stale procedure QA result"])
        result = self.cli_data(gate="qa")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["errors"], errors)
        self.data["qa_scenarios"][0]["result_qa_revision"] = 2
        self.assertEqual(self.errors(), [])

    def test_recording_qa_result_does_not_invalidate_other_scenario(self):
        first = self.data["qa_scenarios"][0]
        first["result"] = "failed"
        self.assertEqual(self.errors("qa"), ["QA-001: QA not passed"])
        first["result"] = "passed"
        self.assertEqual(self.errors(), [])

    def test_docs_edits_do_not_invalidate_review_or_qa(self):
        self.data["docs_revision"] = 2
        self.assertEqual(self.errors("qa"), [])
        self.rejected("stale docs_revision verification", "docs")
        self.data["documentation"]["verification"]["docs_revision"] = 2
        self.assertEqual(self.errors("docs"), [])
        self.rejected("stale docs_revision approval")
        self.data["acceptance"]["docs_revision"] = 2
        self.assertEqual(self.errors(), [])

    def test_optional_files_and_hashes_are_checked_if_supplied(self):
        doc = self.evidence("EV-doc")
        del doc["sha256"]
        self.assertEqual(self.errors(), [])
        del doc["path"]
        self.assertEqual(self.errors(), [])
        doc["sha256"] = "0" * 64
        self.rejected("hash requires file path")
        doc["path"] = "missing.md"
        self.rejected("missing file")
        doc["path"] = "greeting.md"
        self.rejected("hash mismatch")
        doc["sha256"] = hashlib.sha256((self.root / "greeting.md").read_bytes()).hexdigest()
        self.assertEqual(self.errors(), [])

    def test_malicious_optional_file_paths_fail_api_and_cli(self):
        doc = self.evidence("EV-doc")
        for value in ("../outside", "/absolute", "C:/secret", "evidence/file:ads", "\\\\server\\share", "folder\\file"):
            with self.subTest(path=value):
                doc["path"] = value
                self.assertTrue(self.errors())
                result = self.cli_data()
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, "")

    def test_code_needs_a_git_reference_or_existing_file(self):
        ev = self.evidence("EV-code")
        del ev["git_ref"]
        self.rejected("Git reference or file", "build")
        ev["path"] = "greeting.md"
        self.assertEqual(self.errors(), [])
        for value in ("", " ", "\n\t"):
            with self.subTest(reference=value):
                ev["git_ref"] = value
                self.assertTrue(self.errors())

    def test_git_ranges_urls_and_unicode_are_descriptive_metadata(self):
        ev = self.evidence("EV-code")
        for value in ("abc123..def456", "main...feature", "main@{0}",
                      "https://github.com/example/repo/compare/abc123...def456",
                      "abc123:src/한글 파일.py", "git diff main -- src/file with spaces.py"):
            with self.subTest(reference=value):
                ev["git_ref"] = value
                self.assertEqual(self.errors("build"), [])
                result = self.cli_data(gate="build")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue(json.loads(result.stdout)["ok"])

    def test_unknown_refs_duplicates_and_dependency_cycles(self):
        original = copy.deepcopy(self.data)
        mutations = (
            (lambda: self.data["tasks"][0]["depends_on"].append("TODO-missing"), "unknown reference"),
            (lambda: self.data["tasks"][0]["depends_on"].append("TODO-001"), "cycle"),
            (lambda: self.data["tasks"][0]["evidence_ids"].append("EV-missing"), "unknown reference"),
            (lambda: self.data["finding_closures"][0].update(finding_id="FIND-missing"), "unknown finding"),
            (lambda: self.data["evidence"].append(copy.deepcopy(self.data["evidence"][0])), "duplicate evidence"),
        )
        for mutate, expected in mutations:
            with self.subTest(error=expected):
                self.data = copy.deepcopy(original)
                mutate()
                self.rejected(expected)

    def test_failed_or_missing_action_records_cannot_pass(self):
        ev = self.evidence("EV-test")
        del ev["execution"]
        self.rejected("command/action expected actual outcome")
        ev["execution"] = {"action": "python -m unittest", "expected": "pass", "actual": "failure", "outcome": "failed"}
        self.rejected("passed execution", "build")
        ev["execution"]["actual"] = ""
        self.rejected("empty string")

    def test_real_qa_remains_separate_from_implementation_author(self):
        scenario = self.data["qa_scenarios"][0]
        scenario["executor"] = "worker-1"
        self.evidence("EV-qa-1")["collected_by"] = "worker-1"
        self.rejected("independent QA executor", "qa")
        scenario["executor"] = "qa_executor-1"
        self.rejected("recorded by author", "qa")

    def test_docs_only_requires_actual_author_document_verification(self):
        self.doc_fixture()
        self.assertEqual(self.errors(), [])
        self.data["documentation"]["verification"]["evidence_ids"] = []
        self.rejected("document verification", "docs")
        self.data["documentation"]["verification"]["evidence_ids"] = ["EV-doc-verification"]
        self.evidence("EV-doc-verification")["execution"]["outcome"] = "failed"
        self.rejected("passed execution", "docs")
        self.evidence("EV-doc-verification")["execution"]["outcome"] = "passed"
        self.evidence("EV-doc-verification")["collected_by"] = "worker-1"
        self.rejected("recorded by author", "docs")

    def test_behavior_cannot_silently_claim_docs_only(self):
        self.data["change_type"] = "docs_only"
        self.rejected("behavioral evidence requires behavior")
        self.rejected("reviews, findings and QA must be empty")
        self.doc_fixture()
        self.data["evidence"].append({"id": "EV-test", "kind": "test", "collected_by": "wiki_writer-1",
            "observation": "Behavioral test slipped into docs-only", "execution": {
                "action": "run code", "expected": "pass", "actual": "pass", "outcome": "passed"}})
        self.rejected("behavioral evidence requires behavior")

    def test_permissions_retries_and_master_resolution(self):
        self.data["attempts"].append({"id": "ATT-1", "task_id": "TODO-001", "signature": "403",
            "reason": "permission_denied", "evidence_ids": ["EV-test"]})
        self.rejected("permission_denied must escalate", "intake")
        self.data["evidence"].append({"id": "EV-decision", "kind": "decision", "collected_by": "master-1", "observation": "Use approved alternate local environment"})
        self.data["escalations"].append({"id": "ESC-1", "task_id": "TODO-001", "reason": "permission_denied",
            "attempt_ids": ["ATT-1"], "summary": "Master changes environment", "resume_gate": "qa", "status": "resolved",
            "master_decision": "change_approach", "resolved_by": "master-1", "resolution_evidence": ["EV-decision"]})
        self.assertEqual(self.errors(), [])
        self.data["escalations"][0]["master_decision"] = "ask_user"
        self.rejected("not a resolution")
        self.data["escalations"][0]["master_decision"] = "change_approach"
        self.data["attempts"].append({"id": "ATT-2", "task_id": "TODO-001", "signature": "403",
            "reason": "permission_denied", "evidence_ids": ["EV-test"]})
        self.rejected("ATT-2: permission_denied must escalate", "intake")
        self.rejected("repeated_failure must escalate", "intake")

    def test_seed_adoption_and_user_consent_retained(self):
        self.data["request"]["approval"]["approved"] = False
        self.rejected("plan: user approval", "intake")
        self.data["request"]["approval"]["approved"] = True
        self.data["acceptance"]["approved"] = False
        self.rejected("completion: user approval")
        self.data["acceptance"]["approved"] = True
        shutil.copyfile(ROOT / "examples/seed-rule.json", self.root / "seed.json")
        self.data["seed"]["applied_rules"] = [{"id": "SEED-001", "version": 1, "path": "seed.json", "reason": "reuse"}]
        self.rejected("only active Seed", "intake")

    def test_unsupported_versions_types_and_artifact_revision_fail_closed(self):
        for key, value in (("schema_version", "3.0"), ("schema_version", "1.1"),
                           ("change_type", "quick"), ("implementation_revision", True)):
            with self.subTest(key=key, value=value):
                old = self.data[key]
                self.data[key] = value
                self.assertTrue(self.errors())
                self.data[key] = old
        self.data["artifact_revision"] = 1
        self.rejected("unknown field")
        self.assertEqual(validate_run([], self.root), ["unsupported run schema_version"])
        self.assertEqual(validate_run(self.data, self.root, "bad"), ["unsupported gate"])

    def test_cli_init_defaults_v2_and_docs_only_is_explicit(self):
        for change in ("behavior", "docs_only"):
            target = Path(self.tmp.name) / change
            result = self.cli("init", target, *([] if change == "behavior" else ["--change-type", change]))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            data = read_json(target / "run.json")
            self.assertEqual(data["schema_version"], "2.0")
            self.assertEqual(data["change_type"], change)
            self.assertNotIn("artifact_revision", data)
            self.assertEqual(bool(data["qa_scenarios"]), change == "behavior")
            self.assertEqual(self.cli("next", target / "run.json").returncode, 1)
        target = Path(self.tmp.name) / "unsupported"
        self.assertEqual(self.cli("init", target, "--change-type", "unknown").returncode, 2)
        self.assertFalse(target.exists())
        self.assertEqual(self.cli("init", target, "--schema-version", "1.0").returncode, 2)

    def test_cli_next_and_legacy_v1_semantics(self):
        result = self.cli_data("next")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["next_gate"], "complete")
        legacy = read_json(ROOT / "examples/completed-run/run.json")
        self.assertEqual(validate_run(legacy, ROOT / "examples/completed-run"), [])
        legacy["reviews"] = [r for r in legacy["reviews"] if r["gate"] != "plan"]
        self.assertIn("plan: review missing", validate_run(legacy, ROOT / "examples/completed-run"))
        self.assertEqual(draft("RUN-new")["schema_version"], "2.0")

    def test_v2_message_revision_and_role_validation(self):
        message = read_json(ROOT / "examples/escalation.json")
        message.pop("artifact_revision")
        message.update(schema_version="2.0", implementation_revision=1, docs_revision=1)
        self.assertEqual(validate_message(message), [])
        message.update(type="qa_result", sender={"actor_id": "qa_executor-1", "role": "qa_executor"})
        self.assertTrue(validate_message(message))
        message.update(qa_scenario_id="QA-001", qa_revision=1)
        self.assertEqual(validate_message(message), [])
        del message["qa_revision"]
        self.assertTrue(validate_message(message))
        message["schema_version"] = "3.0"
        self.assertEqual(validate_message(message), ["unsupported message schema_version"])

    def test_invalid_version_types_fail_cleanly_in_api_and_cli(self):
        for version in ([], {}, True, None, 2):
            with self.subTest(version=version):
                self.data["schema_version"] = version
                self.assertEqual(self.errors(), ["unsupported run schema_version"])
                result = self.cli_data()
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, "")
                message = {"schema_version": version}
                self.assertEqual(validate_message(message), ["unsupported message schema_version"])
                (self.root / "message.json").write_text(json.dumps(message), encoding="utf-8")
                result = self.cli("message", self.root / "message.json")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, "")

    def test_supporting_evidence_preserves_selected_kind_ownership(self):
        self.data["reviews"][0]["evidence_ids"].append("EV-code")
        self.data["documentation"]["evidence_ids"].append("EV-test")
        self.data["finding_closures"][0]["verification_evidence_ids"].append("EV-review")
        self.assertEqual(self.errors(), [])
        self.evidence("EV-review")["collected_by"] = "worker-1"
        self.rejected("recorded by author", "build")
        self.evidence("EV-review")["collected_by"] = "code_reviewer-1"
        self.evidence("EV-doc")["collected_by"] = "worker-1"
        self.rejected("recorded by author", "docs")
        self.evidence("EV-doc")["collected_by"] = "wiki_writer-1"
        self.data["qa_scenarios"][0]["evidence_ids"].append("EV-test")
        self.rejected("recorded by author", "qa")

    def test_master_resolution_allows_worker_failure_log_as_support(self):
        self.data["attempts"].append({"id": "ATT-1", "task_id": "TODO-001", "signature": "403",
            "reason": "permission_denied", "evidence_ids": ["EV-test"]})
        self.data["evidence"].append({"id": "EV-decision", "kind": "decision", "collected_by": "master-1", "observation": "Use approved alternate environment"})
        self.data["escalations"].append({"id": "ESC-1", "task_id": "TODO-001", "reason": "permission_denied",
            "attempt_ids": ["ATT-1"], "summary": "Master changes environment", "resume_gate": "qa", "status": "resolved",
            "master_decision": "change_approach", "resolved_by": "master-1", "resolution_evidence": ["EV-decision", "EV-test"]})
        self.assertEqual(self.errors(), [])
        self.evidence("EV-decision")["collected_by"] = "worker-1"
        self.rejected("recorded by author", "intake")


if __name__ == "__main__":
    unittest.main()
