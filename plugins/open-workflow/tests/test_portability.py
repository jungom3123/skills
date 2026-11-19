import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.install_skill import bundle_files, default_destination, install

ROOT = Path(__file__).resolve().parents[1]


class PortabilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.target = self.base / "personal skills" / "open-workflow"

    def launch(self, cwd, *args):
        # Avoid importing the checkout through PYTHONPATH or user Python packages.
        return subprocess.run([sys.executable, "-I", str(self.target / "scripts/workflow.py"), *map(str, args)],
                              cwd=cwd, encoding="utf-8", capture_output=True)

    def test_install_is_self_contained(self):
        result = install(self.target)
        self.assertEqual(result["status"], "installed")
        manifest = json.loads((self.target / "installation.json").read_text(encoding="utf-8"))
        for name, digest in manifest["managed_files"].items():
            self.assertEqual(hashlib.sha256((self.target / name).read_bytes()).hexdigest(), digest)
        for forbidden in (".git", ".github", ".env", "runs", "artifacts", "__pycache__"):
            self.assertFalse((self.target / forbidden).exists())

    def test_skill_links_resolve_in_installation(self):
        install(self.target)
        skill = (self.target / "SKILL.md").read_text(encoding="utf-8")
        for path in re.findall(r"\]\(([^)]+)\)", skill):
            self.assertTrue((self.target / path).is_file(), path)
            self.assertTrue((self.target / path).resolve().is_relative_to(self.target.resolve()))

    def test_two_unrelated_projects_keep_separate_runs(self):
        install(self.target)
        project_a = self.base / "project A"
        project_b = self.base / "한글 프로젝트 B"
        for project in (project_a, project_b):
            project.mkdir()
            (project / "AGENTS.md").write_text("existing project instructions", encoding="utf-8")
            (project / ".gitignore").write_text("original-ignore\n", encoding="utf-8")
            result = self.launch(project, "init", ".open-workflow/runs/first")
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertTrue((project / ".open-workflow/runs/first/run.json").is_file())
            self.assertEqual((project / "AGENTS.md").read_text(encoding="utf-8"), "existing project instructions")
            self.assertEqual((project / ".gitignore").read_text(encoding="utf-8"), "original-ignore\n")
        file_a = project_a / ".open-workflow/runs/first/run.json"
        data_a = json.loads(file_a.read_text(encoding="utf-8"))
        data_a["request"]["purpose"] = "A only"
        file_a.write_text(json.dumps(data_a), encoding="utf-8")
        data_b = json.loads((project_b / ".open-workflow/runs/first/run.json").read_text(encoding="utf-8"))
        self.assertNotEqual(data_a["request"]["purpose"], data_b["request"]["purpose"])
        self.assertFalse((self.target / ".open-workflow").exists())
        self.assertFalse((self.target / "open_workflow/__pycache__").exists())

    def test_launcher_checks_external_evidence_from_run_directory(self):
        install(self.target)
        project = self.base / "external"
        shutil.copytree(ROOT / "examples/completed-run", project / "run")
        result = self.launch(project, "validate", "run/run.json", "--gate", "complete")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        (project / "run/evidence/greeting.py").write_text("tampered", encoding="utf-8")
        failed = self.launch(project, "validate", "run/run.json", "--gate", "complete")
        self.assertEqual(failed.returncode, 1)
        self.assertIn("hash mismatch", failed.stdout)

    def test_external_draft_remains_unapproved(self):
        install(self.target)
        project = self.base / "external"
        project.mkdir()
        self.assertEqual(self.launch(project, "init", "run").returncode, 0)
        result = self.launch(project, "next", "run/run.json")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["next_gate"], "intake")

    def test_v2_modes_and_fixtures_work_outside_checkout(self):
        install(self.target)
        project = self.base / "외부 프로젝트 v2"
        project.mkdir()
        for change_type, fixture in (("behavior", "completed-run-v2"),
                                     ("docs_only", "docs-only-run-v2")):
            with self.subTest(change_type=change_type):
                result = self.launch(project, "init", change_type,
                                     "--change-type", change_type)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                data = json.loads((project / change_type / "run.json").read_text(encoding="utf-8"))
                self.assertEqual(data["schema_version"], "2.0")
                self.assertEqual(data["change_type"], change_type)
                self.assertNotIn("artifact_revision", data)
                shutil.copytree(ROOT / "examples" / fixture, project / fixture)
                checked = self.launch(project, "validate", f"{fixture}/run.json", "--gate", "complete")
                self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
                self.assertTrue(json.loads(checked.stdout)["ok"])
        self.assertFalse((self.target / ".open-workflow").exists())
        self.assertFalse((self.target / "open_workflow/__pycache__").exists())

    def test_reinstall_identical_is_noop(self):
        install(self.target)
        before = (self.target / "SKILL.md").stat().st_mtime_ns
        self.assertEqual(install(self.target)["status"], "already_installed")
        self.assertEqual((self.target / "SKILL.md").stat().st_mtime_ns, before)

    def test_reinstall_preserves_user_changes(self):
        install(self.target)
        file = self.target / "prompts/master.md"
        file.write_text("local customization", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            install(self.target)
        self.assertEqual(file.read_text(encoding="utf-8"), "local customization")

    def test_existing_unmanaged_directory_preserved(self):
        self.target.mkdir(parents=True)
        file = self.target / "notes.txt"
        file.write_text("personal notes", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            install(self.target)
        self.assertEqual(list(self.target.iterdir()), [file])

    def test_relocation_does_not_need_original_install_path(self):
        install(self.target)
        copied = self.base / "moved installation"
        shutil.copytree(self.target, copied)
        project = self.base / "project"
        project.mkdir()
        result = subprocess.run([sys.executable, "-I", str(copied / "scripts/workflow.py"), "init", "run"],
                                cwd=project, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((project / "run/run.json").is_file())

    def test_default_honors_codex_home(self):
        with patch.dict(os.environ, {"CODEX_HOME": str(self.base / "custom-codex")}):
            self.assertEqual(default_destination(), self.base / "custom-codex/skills/open-workflow")

    def test_bundle_rejects_missing_required_file(self):
        source = self.base / "incomplete-source"
        source.mkdir()
        for name in ("SKILL.md", "README.md", "CHANGELOG.md"):
            (source / name).write_text("text", encoding="utf-8")
        with self.assertRaises(ValueError):
            install(self.target, source)
        self.assertFalse(self.target.exists())

    def test_source_directory_cannot_be_install_destination(self):
        with self.assertRaises(ValueError):
            install(ROOT)


if __name__ == "__main__":
    unittest.main()
