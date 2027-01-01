"""Tests for the reproducible developer setup (scripts/dev_environment.py).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import tomllib
import unittest
from pathlib import Path, PurePosixPath, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("dev_environment", ROOT / "scripts" / "dev_environment.py")
dev_environment = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("dev_environment", dev_environment)
_SPEC.loader.exec_module(dev_environment)

_GATE_SPEC = importlib.util.spec_from_file_location("ci_checks_gate", ROOT / "scripts" / "ci_checks_gate.py")
ci_checks_gate = importlib.util.module_from_spec(_GATE_SPEC)
sys.modules.setdefault("ci_checks_gate", ci_checks_gate)
_GATE_SPEC.loader.exec_module(ci_checks_gate)


class CloudSyncDetectionTests(unittest.TestCase):
    def test_macos_onedrive_cloudstorage_is_detected(self):
        path = PurePosixPath("/Users/owner/Library/CloudStorage/OneDrive-Persönlich/Github/chess-and-chains")
        self.assertIsNotNone(dev_environment.cloud_sync_marker(path, environ={}))

    def test_icloud_and_dropbox_are_detected(self):
        for raw in (
            "/Users/owner/Library/Mobile Documents/com~apple~CloudDocs/chess-and-chains",
            "/Users/owner/Dropbox/chess-and-chains",
            "/Users/owner/Google Drive/My Drive/chess-and-chains",
        ):
            with self.subTest(raw=raw):
                self.assertIsNotNone(dev_environment.cloud_sync_marker(PurePosixPath(raw), environ={}))

    def test_windows_onedrive_folder_and_variable_are_detected(self):
        named = PureWindowsPath(r"C:\Users\owner\OneDrive - Firma\Github\chess-and-chains")
        self.assertIsNotNone(dev_environment.cloud_sync_marker(named, environ={}))
        redirected = PureWindowsPath(r"C:\Users\owner\Sync\Documents\chess-and-chains")
        marker = dev_environment.cloud_sync_marker(redirected, environ={"OneDrive": r"c:\users\OWNER\sync"})
        self.assertEqual(marker, "%OneDrive%")

    def test_recommended_locations_are_accepted(self):
        self.assertIsNone(dev_environment.cloud_sync_marker(
            PurePosixPath("/Users/owner/Developer/chess-and-chains"), environ={}))
        self.assertIsNone(dev_environment.cloud_sync_marker(
            PureWindowsPath(r"C:\dev\chess-and-chains"), environ={"OneDrive": r"C:\Users\owner\OneDrive"}))


class EnvironmentRuleTests(unittest.TestCase):
    def test_python_version_bounds(self):
        self.assertEqual(dev_environment.python_version_finding((3, 10)).level, "FEHLER")
        self.assertEqual(dev_environment.python_version_finding((3, 11)).level, "OK")
        self.assertEqual(dev_environment.python_version_finding((3, 14)).level, "OK")
        self.assertEqual(dev_environment.python_version_finding((3, 15)).level, "WARNUNG")

    def test_venv_interpreter_per_platform(self):
        base = Path("venv-root")
        self.assertEqual(dev_environment.venv_python(base, "win32"), base / "Scripts" / "python.exe")
        self.assertEqual(dev_environment.venv_python(base, "darwin"), base / "bin" / "python")


class DevDependencyContractTests(unittest.TestCase):
    def test_dev_extra_matches_ci_test_runner_pin(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        dev = pyproject["project"]["optional-dependencies"]["dev"]
        pytest_specs = [spec for spec in dev if spec.startswith("pytest")]
        self.assertEqual(len(pytest_specs), 1)
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        ci_pins = re.findall(r'pip install "(pytest[^"]+)"', workflow)
        self.assertEqual(ci_pins, [pytest_specs[0]])

    def test_dev_extra_matches_ci_lint_pin(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        dev = pyproject["project"]["optional-dependencies"]["dev"]
        ruff_specs = [spec for spec in dev if spec.startswith("ruff")]
        self.assertEqual(len(ruff_specs), 1)
        self.assertRegex(ruff_specs[0], r"^ruff==\d+\.\d+\.\d+$", "lint tool must be pinned exactly")
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'pip install "(ruff[^"]+)"', workflow), ruff_specs)
        self.assertIn("python -m ruff check --output-format=github .", workflow)

    def test_lint_gate_scope(self):
        ruff = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["ruff"]
        self.assertEqual(ruff["lint"]["select"], ["F", "E9"])
        self.assertNotIn("ignore", ruff["lint"], "document exceptions as targeted noqa, not global ignores")
        self.assertNotIn("per-file-ignores", ruff["lint"])
        # Only the checkpoint-managed Glide copies are excluded from the project gate.
        self.assertEqual(ruff["extend-exclude"], [
            "src/glide_shell", "src/glide_bento", "integrations/glide_shell/glide_layout_qa.py",
        ])

    def test_dev_extra_matches_ci_typecheck_pin(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        dev = pyproject["project"]["optional-dependencies"]["dev"]
        mypy_specs = [spec for spec in dev if spec.startswith("mypy")]
        self.assertEqual(len(mypy_specs), 1)
        self.assertRegex(mypy_specs[0], r"^mypy==\d+\.\d+\.\d+$", "typecheck tool must be pinned exactly")
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'pip install "(mypy[^"]+)"', workflow), mypy_specs)
        self.assertIn("python -m mypy", workflow)

    def test_typecheck_gate_scope(self):
        mypy_cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mypy"]
        self.assertEqual(mypy_cfg["python_version"], "3.11")
        self.assertEqual(
            mypy_cfg["files"],
            [
                "src/chess_and_chains/chess",
                "src/chess_and_chains/game",
                "src/chess_and_chains/engines",
                "src/chess_and_chains/puzzles",
            ],
        )

    def test_runtime_has_no_dependencies(self):
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(pyproject["project"].get("dependencies", []), [])

    def test_setup_guide_is_linked_from_entry_documents(self):
        guide = "docs/development/DEVELOPMENT_SETUP.md"
        self.assertTrue((ROOT / guide).is_file())
        for entry in ("START_HERE.md", "AGENTS.md", ".github/copilot-instructions.md", "CONTRIBUTING.md"):
            with self.subTest(entry=entry):
                self.assertIn("DEVELOPMENT_SETUP.md", (ROOT / entry).read_text(encoding="utf-8"))


class ChecksGateTests(unittest.TestCase):
    def test_workflow_defines_central_checks_gate_over_all_required_jobs(self):
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        self.assertIn("  checks-gate:\n", workflow)
        self.assertIn("    name: Checks gate\n", workflow)
        self.assertIn("    if: always()\n", workflow)
        self.assertIn("NEEDS_JSON: ${{ toJSON(needs) }}", workflow)
        self.assertIn("run: python3 scripts/ci_checks_gate.py", workflow)
        gate_section = workflow.split("  checks-gate:\n", 1)[1]
        needs_block = gate_section.split("    needs:\n", 1)[1].split("    steps:\n", 1)[0]
        listed_jobs = tuple(re.findall(r"^\s*-\s*([a-z0-9-]+)\s*$", needs_block, flags=re.MULTILINE))
        self.assertEqual(listed_jobs, ci_checks_gate.REQUIRED_JOBS)

    def test_evaluate_needs_requires_every_job_to_succeed(self):
        all_ok = {job: {"result": "success"} for job in ci_checks_gate.REQUIRED_JOBS}
        ok, problems = ci_checks_gate.evaluate_needs(all_ok)
        self.assertTrue(ok)
        self.assertEqual(problems, [])
        self.assertEqual(ci_checks_gate.main(json.dumps(all_ok)), 0)

        for bad_result in ("failure", "cancelled", "skipped", None):
            with self.subTest(bad_result=bad_result):
                payload = {job: {"result": "success"} for job in ci_checks_gate.REQUIRED_JOBS}
                payload["gui-native"] = {"result": bad_result}
                ok, problems = ci_checks_gate.evaluate_needs(payload)
                self.assertFalse(ok)
                self.assertTrue(any("gui-native" in item for item in problems))
                self.assertEqual(ci_checks_gate.main(json.dumps(payload)), 1)

    def test_evaluate_needs_rejects_missing_job_and_invalid_json(self):
        incomplete = {job: {"result": "success"} for job in ci_checks_gate.REQUIRED_JOBS[:-1]}
        ok, problems = ci_checks_gate.evaluate_needs(incomplete)
        self.assertFalse(ok)
        self.assertTrue(any("coverage" in item for item in problems))
        self.assertEqual(ci_checks_gate.main(""), 1)
        self.assertEqual(ci_checks_gate.main("{not-json"), 1)


if __name__ == "__main__":
    unittest.main()
