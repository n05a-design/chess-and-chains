# SPDX-License-Identifier: MPL-2.0
"""Paket 4.1: native build pipeline contracts (Tk-free, no PyInstaller needed)."""
from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging"))

import build_native  # noqa: E402


class TargetLayoutTests(unittest.TestCase):
    def test_offline_bundle_lands_where_the_app_discovers_it(self):
        dist = Path("/dist")
        mac = build_native.TARGETS["macos"]
        self.assertEqual(mac.offline_dir(dist), dist / "Chess & Chains.app/Contents/Resources/offline")
        self.assertEqual(mac.executable(dist).parent.parent / "Resources" / "offline", mac.offline_dir(dist))
        win = build_native.TARGETS["windows"]
        self.assertEqual(win.offline_dir(dist), win.executable(dist).parent / "offline")
        self.assertEqual(win.executable(dist).name, "ChessAndChains.exe")

    def test_bundle_platforms_match_staging_keys(self):
        self.assertEqual(build_native.TARGETS["macos"].bundle_platform, "macos-universal")
        self.assertEqual(build_native.TARGETS["windows"].bundle_platform, "windows-x86-64")


class CommandTests(unittest.TestCase):
    def test_pyinstaller_collects_every_shipped_package(self):
        command = build_native.pyinstaller_command(build_native.TARGETS["windows"], Path("/stage"))
        for package in build_native.PACKAGES:
            self.assertIn(package, [command[i + 1] for i, arg in enumerate(command) if arg == "--collect-data"])
        self.assertIn("--windowed", command)
        self.assertIn("--onedir", command)
        self.assertEqual(command[-1], str(build_native.ENTRY))
        self.assertNotIn("--add-data", command, "offline data is copied after the build, not embedded")

    def test_output_inside_repository_is_rejected(self):
        with self.assertRaises(SystemExit):
            build_native.validate_output(ROOT / "build" / "native")
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(build_native.validate_output(Path(directory)), Path(directory).resolve())

    def test_cross_builds_are_refused(self):
        other = next(key for key in build_native.TARGETS if key != build_native.host_target())
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(SystemExit):
            build_native.build(other, Path(directory), offline_bundle=None, require_offline=False)

    def test_toolchain_is_pinned(self):
        pins = build_native.pinned_requirements()
        self.assertRegex(pins["pyinstaller"], r"^\d+\.\d+\.\d+$")
        self.assertIn("pyinstaller-hooks-contrib", pins)


class OfflineManifestTests(unittest.TestCase):
    def _write(self, directory: Path, **overrides) -> Path:
        data = {"schema": 1, "kind": build_native.BUNDLE_KIND, "platform": "windows-x86-64",
                "engine": {}, "puzzle_pack": {}, **overrides}
        (directory / build_native.BUNDLE_MANIFEST).write_text(json.dumps(data), encoding="utf-8")
        return directory

    def test_platform_and_kind_are_enforced(self):
        target = build_native.TARGETS["windows"]
        with tempfile.TemporaryDirectory() as directory:
            root = self._write(Path(directory))
            self.assertEqual(build_native.load_offline_manifest(root, target)["platform"], "windows-x86-64")
            with self.assertRaises(SystemExit):
                build_native.load_offline_manifest(root, build_native.TARGETS["macos"])
            self._write(root, kind="other")
            with self.assertRaises(SystemExit):
                build_native.load_offline_manifest(root, target)


class InstallerScriptTests(unittest.TestCase):
    ISS = (ROOT / "packaging" / "windows" / "chess-and-chains.iss").read_text(encoding="utf-8")

    def test_installer_contract(self):
        self.assertRegex(self.ISS, r"AppId=\{\{[0-9A-F-]{36}\}")
        for directive in ("PrivilegesRequired=lowest", "ArchitecturesInstallIn64BitMode=x64compatible",
                          "DefaultDirName={autopf}\\Chess & Chains", "UninstallDisplayIcon={app}\\ChessAndChains.exe"):
            self.assertIn(directive, self.ISS)
        self.assertIn('Name: "{app}\\offline"', self.ISS, "upgrades replace the offline revision")

    def test_installer_never_removes_the_profile_or_hardcodes_paths(self):
        self.assertNotRegex(self.ISS, r"(?i)\[UninstallDelete\]")
        code = "\n".join(line for line in self.ISS.splitlines() if not line.lstrip().startswith(";"))
        self.assertNotRegex(code, r"(?i)localappdata|userappdata|C:\\\\Users|/Users/")
        for define in ("AppVersion", "SourceDir", "OutputDir", "OutputBaseFilename", "RepoRoot"):
            self.assertIn(f"#ifndef {define}", self.ISS)

    def test_build_script_passes_all_required_defines(self):
        source = (ROOT / "packaging" / "build_native.py").read_text(encoding="utf-8")
        for define in re.findall(r"#ifndef (\w+)", self.ISS):
            self.assertIn(f"/D{define}=", source)


class WorkflowTests(unittest.TestCase):
    def test_public_ci_uploads_receipts_only(self):
        workflow = (ROOT / ".github" / "workflows" / "native-builds.yml").read_text(encoding="utf-8")
        paths = re.findall(r"path: (.+)", workflow)
        self.assertEqual(paths, ["${{ runner.temp }}/cc-native/*.receipt.json"])
        self.assertNotIn("contents: write", workflow)


if __name__ == "__main__":
    unittest.main()
