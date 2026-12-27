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


class InstallerRequirementTests(unittest.TestCase):
    """A required Windows installer never degrades silently to a ZIP."""

    def _resolve(self, target, iscc, **flags):
        from unittest.mock import patch

        with patch.object(build_native, "find_iscc", return_value=iscc):
            return build_native.resolve_installer(target, **flags)

    def test_default_windows_build_keeps_the_zip_fallback(self):
        self.assertIsNone(self._resolve("windows", None, installer=True, require_installer=False))
        iscc = Path("C:/Inno Setup 6/ISCC.exe")
        self.assertEqual(self._resolve("windows", iscc, installer=True, require_installer=False), iscc)

    def test_required_installer_fails_when_inno_setup_is_missing(self):
        with self.assertRaises(SystemExit) as caught:
            self._resolve("windows", None, installer=True, require_installer=True)
        self.assertIn("ISCC.exe", str(caught.exception))

    def test_required_installer_uses_inno_setup_when_present(self):
        iscc = Path("C:/Inno Setup 6/ISCC.exe")
        self.assertEqual(self._resolve("windows", iscc, installer=True, require_installer=True), iscc)

    def test_required_installer_is_rejected_where_it_cannot_apply(self):
        for target, installer in (("macos", True), ("linux", True), ("windows", False)):
            with self.subTest(target=target, installer=installer), self.assertRaises(SystemExit):
                self._resolve(target, Path("ISCC.exe"), installer=installer, require_installer=True)

    def test_no_installer_and_require_installer_are_mutually_exclusive(self):
        import contextlib
        import io

        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            build_native.main(["/tmp/out", "--no-installer", "--require-installer"])
        self.assertEqual(caught.exception.code, 2)

    def test_missing_inno_setup_fails_before_the_pyinstaller_run(self):
        from unittest.mock import patch

        with patch.object(build_native, "host_target", return_value="windows"), \
                patch.object(build_native, "find_iscc", return_value=None), \
                patch.object(build_native, "check_toolchain", side_effect=AssertionError("toolchain reached")), \
                self.assertRaises(SystemExit):
            build_native.build("windows", Path("/tmp/out"), offline_bundle=None, require_offline=False,
                               require_installer=True)

    def test_windows_ci_job_requires_the_installer(self):
        workflow = (ROOT / ".github" / "workflows" / "native-builds.yml").read_text(encoding="utf-8")
        self.assertIn('installer_flag="--require-installer"', workflow)
        self.assertIn("$installer_flag", workflow)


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


class LicenseNoticeTests(unittest.TestCase):
    PYTHON_LICENSE_TEXT = (
        "PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2\n"
        "Copyright (c) 2001-2026 Python Software Foundation; All Rights Reserved.\n"
        "Permission to use, copy, modify, and distribute Python is hereby granted.\n"
    )
    TCL_LICENSE_TEXT = (
        "This software is copyrighted by the Regents of the University of California, "
        "Sun Microsystems, Inc., Scriptics Corporation, ActiveState Corporation and other parties. "
        "Tcl license terms and redistribution permission apply.\n"
    )
    TK_LICENSE_TEXT = (
        "This software is copyrighted by the Regents of the University of California, "
        "Sun Microsystems, Inc., Scriptics Corporation, ActiveState Corporation, Apple Inc. "
        "and other parties. Tk DFARs 252.227-7013 (b) (3) license terms apply.\n"
    )

    def _fake_pyinstaller(self, root: Path):
        import types

        copying = root / "pyinstaller-6.22.3.dist-info" / "COPYING.txt"
        copying.parent.mkdir(parents=True, exist_ok=True)
        copying.write_text("PyInstaller GPL license notice text.\n" * 4, encoding="utf-8")
        return types.SimpleNamespace(
            files=[Path("pyinstaller-6.22.3.dist-info/COPYING.txt")],
            locate_file=lambda item: root / item,
        )

    def _fake_tcl_cls(self, library: Path, version: str = "9.0"):
        class _FakeTcl:
            def eval(self, script: str) -> str:
                if script == "info library":
                    return str(library)
                if script == "info tclversion":
                    return version
                raise AssertionError(f"Unexpected Tcl script: {script}")

        return _FakeTcl

    def _setup_tcltk_frameworks(self, base: Path, *, version: str = "9.0") -> Path:
        tcl_terms = base / f"Frameworks/Tcl.framework/Versions/{version}/Resources/license.terms"
        tk_terms = base / f"Frameworks/Tk.framework/Versions/{version}/Resources/license.terms"
        tcl_terms.parent.mkdir(parents=True, exist_ok=True)
        tk_terms.parent.mkdir(parents=True, exist_ok=True)
        tcl_terms.write_text(self.TCL_LICENSE_TEXT, encoding="utf-8")
        tk_terms.write_text(self.TK_LICENSE_TEXT, encoding="utf-8")
        tcl_scripts = tcl_terms.parent / "Scripts"
        tcl_scripts.mkdir(parents=True, exist_ok=True)
        return tcl_scripts

    def _run_copy(
        self,
        root: Path,
        base: Path,
        *,
        stdlib: Path | None = None,
        prefix: Path | None = None,
        version_info=None,
        tcl_library: Path | None = None,
        tcl_version: str = "9.0",
        project_files: tuple[Path, ...] = (),
        python_system_doc_roots: tuple[Path, ...] = (),
        tcltk_system_doc_roots: tuple[tuple[Path, str], ...] = (),
    ):
        import types
        from unittest.mock import patch

        import license_notices

        fake_dist = self._fake_pyinstaller(root)
        destination = root / "out-licenses"
        lib = tcl_library or (base / "Frameworks/Tcl.framework/Versions/9.0/Resources/Scripts")
        ver = version_info or types.SimpleNamespace(major=3, minor=14, micro=5)
        with patch.object(sys, "base_prefix", str(base)), \
                patch.object(sys, "prefix", str(prefix or base)), \
                patch.object(sys, "version_info", ver), \
                patch.object(license_notices, "_PYTHON_SYSTEM_DOC_ROOTS", python_system_doc_roots), \
                patch.object(license_notices, "_TCLTK_SYSTEM_DOC_ROOTS", tcltk_system_doc_roots), \
                patch.object(
                    license_notices.sysconfig,
                    "get_path",
                    side_effect=lambda key: str(stdlib) if key == "stdlib" and stdlib else None,
                ), \
                patch.object(license_notices, "distribution", return_value=fake_dist), \
                patch.object(license_notices.tkinter, "Tcl", self._fake_tcl_cls(lib, tcl_version)):
            return destination, *license_notices.copy_notices_with_provenance(
                destination, project_files=project_files,
            )

    def test_legacy_base_prefix_and_framework_docs_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Case 1a: Windows / root LICENSE.txt
            base_win = root / "win-python"
            (base_win / "LICENSE.txt").parent.mkdir(parents=True)
            (base_win / "LICENSE.txt").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            tcl_win = base_win / "tcl/tcl9.0"
            tcl_win.mkdir(parents=True)
            (base_win / "tcl/license.terms").write_text(self.TCL_LICENSE_TEXT, encoding="utf-8")
            dest, hashes, prov = self._run_copy(root, base_win, tcl_library=tcl_win)
            self.assertIn("Python-LICENSE.txt", hashes)
            self.assertEqual(prov["Python-LICENSE.txt"]["origin"], "python:base_prefix")
            self.assertEqual(prov["Tcl-license.terms"]["origin"], "tcl:shared-tcltk-root")
            self.assertEqual(prov["Tk-license.terms"]["origin"], "tk:shared-tcltk-root")
            self.assertTrue((dest / "Python-LICENSE.txt").is_file())

            # Case 1b: Legacy macOS Resources/English.lproj/Documentation/license.html
            base_docs = root / "mac-docs-python"
            html = base_docs / "Resources/English.lproj/Documentation/license.html"
            html.parent.mkdir(parents=True)
            html.write_text(f"<html><body>{self.PYTHON_LICENSE_TEXT}</body></html>", encoding="utf-8")
            tcl_scripts = self._setup_tcltk_frameworks(base_docs)
            _, hashes_docs, prov_docs = self._run_copy(root, base_docs, tcl_library=tcl_scripts)
            self.assertIn("Python-license.html", hashes_docs)
            self.assertEqual(prov_docs["Python-license.html"]["origin"], "python:framework-docs")

    def test_sysconfig_stdlib_and_missing_framework_docs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "Python.framework/Versions/3.14"
            # Empty Resources/English.lproj simulates Python.org 3.14.5 without HTML docs
            (base / "Resources/English.lproj").mkdir(parents=True)
            stdlib = root / "custom-stdlib"
            stdlib.mkdir(parents=True)
            (stdlib / "LICENSE.txt").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            tcl_scripts = self._setup_tcltk_frameworks(base)

            dest, hashes, prov = self._run_copy(root, base, stdlib=stdlib, tcl_library=tcl_scripts)
            self.assertEqual(prov["Python-LICENSE.txt"]["origin"], "python:sysconfig-stdlib")
            self.assertEqual(
                (dest / "Python-LICENSE.txt").read_text(encoding="utf-8"),
                self.PYTHON_LICENSE_TEXT,
            )
            self.assertEqual(len(hashes["Python-LICENSE.txt"]), 64)

    def test_version_independent_and_venv_resolution(self):
        import types

        for major, minor in ((3, 11), (3, 15)):
            with self.subTest(version=f"{major}.{minor}"), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                base = root / f"Python.framework/Versions/{major}.{minor}"
                venv = root / "build-venv"
                venv.mkdir(parents=True)
                stdlib = base / f"lib/python{major}.{minor}"
                stdlib.mkdir(parents=True)
                (stdlib / "LICENSE.txt").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
                tcl_scripts = self._setup_tcltk_frameworks(base)
                ver = types.SimpleNamespace(major=major, minor=minor, micro=0)
                _, hashes, prov = self._run_copy(
                    root, base, prefix=venv, version_info=ver, tcl_library=tcl_scripts,
                )
                self.assertIn("Python-LICENSE.txt", hashes)
                self.assertEqual(prov["Python-LICENSE.txt"]["origin"], "python:base-stdlib")

    def test_homebrew_formula_license_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            formula = root / "Cellar/python@3.14/3.14.11"
            base = formula / "Frameworks/Python.framework/Versions/3.14"
            base.mkdir(parents=True)
            (formula / "LICENSE").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            tcl_root = root / "Cellar/tcl-tk/9.1.0"
            tcl_lib = tcl_root / "lib/tcl9.1"
            tk_lib = tcl_root / "lib/tk9.1"
            tcl_lib.mkdir(parents=True)
            tk_lib.mkdir(parents=True)
            (tcl_root / "license.terms").write_text(self.TCL_LICENSE_TEXT, encoding="utf-8")

            _, hashes, prov = self._run_copy(root, base, tcl_library=tcl_lib, tcl_version="9.1")
            self.assertIn("Python-LICENSE", hashes)
            self.assertEqual(prov["Python-LICENSE"]["origin"], "python:homebrew-formula")
            self.assertEqual(prov["Tcl-license.terms"]["origin"], "tcl:shared-tcltk-root")
            self.assertEqual(prov["Tk-license.terms"]["origin"], "tk:shared-tcltk-root")

    def test_missing_license_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "empty-python"
            base.mkdir(parents=True)
            tcl_scripts = self._setup_tcltk_frameworks(base)
            # Only fail if the host does not accidentally satisfy /usr/share/doc/pythonX.Y
            import types

            ver = types.SimpleNamespace(major=99, minor=99, micro=0)
            with self.assertRaises(FileNotFoundError) as caught:
                self._run_copy(root, base, version_info=ver, tcl_library=tcl_scripts)
            self.assertIn("Python", str(caught.exception))

    def test_empty_and_foreign_license_candidates_are_rejected(self):
        import types

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "bad-python"
            stdlib = base / "lib/python99.98"
            stdlib.mkdir(parents=True)
            # Empty root LICENSE.txt and unrelated short/foreign stdlib LICENSE
            (base / "LICENSE.txt").write_text("", encoding="utf-8")
            (stdlib / "LICENSE").write_text(
                "MIT License\nCopyright (c) 2026 Someone Else.\nPermission is hereby granted "
                "to use this unrelated utility library without restriction.\n",
                encoding="utf-8",
            )
            tcl_scripts = self._setup_tcltk_frameworks(base)
            ver = types.SimpleNamespace(major=99, minor=98, micro=0)
            with self.assertRaises(FileNotFoundError) as caught:
                self._run_copy(root, base, stdlib=stdlib, version_info=ver, tcl_library=tcl_scripts)
            self.assertIn("rejected invalid candidates", str(caught.exception))

            # Adding a valid fallback succeeds after skipping invalid higher-priority files
            (stdlib / "LICENSE.txt").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            _, hashes, prov = self._run_copy(
                root, base, stdlib=stdlib, version_info=ver, tcl_library=tcl_scripts,
            )
            self.assertIn("Python-LICENSE.txt", hashes)
            self.assertEqual(prov["Python-LICENSE.txt"]["origin"], "python:sysconfig-stdlib")

    def test_tcl_and_tk_framework_notices_stay_distinct_and_match_receipt(self):
        import hashlib

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "Python.framework/Versions/3.14"
            stdlib = base / "lib/python3.14"
            stdlib.mkdir(parents=True)
            (stdlib / "LICENSE.txt").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            tcl_scripts = self._setup_tcltk_frameworks(base)
            project_license = root / "LICENSE"
            project_license.write_text("Mozilla Public License Version 2.0", encoding="utf-8")

            dest, hashes, prov = self._run_copy(
                root, base, stdlib=stdlib, tcl_library=tcl_scripts, project_files=(project_license,),
            )
            tcl_text = (dest / "Tcl-license.terms").read_text(encoding="utf-8")
            tk_text = (dest / "Tk-license.terms").read_text(encoding="utf-8")
            self.assertIn("252.227-7013", tk_text)
            self.assertIn("Apple Inc.", tk_text)
            self.assertNotIn("Apple Inc.", tcl_text)
            self.assertNotEqual(hashes["Tcl-license.terms"], hashes["Tk-license.terms"])
            self.assertEqual(prov["Tcl-license.terms"]["origin"], "tcl:framework")
            self.assertEqual(prov["Tk-license.terms"]["origin"], "tk:framework")

            for name, expected_sha in hashes.items():
                with (dest / name).open("rb") as stream:
                    actual_sha = hashlib.file_digest(stream, "sha256").hexdigest()
                self.assertEqual(actual_sha, expected_sha)
                self.assertEqual(prov[name]["sha256"], expected_sha)

            artifact = root / "dummy.dmg"
            artifact.write_bytes(b"dmg")
            result = build_native.BuildResult("macos", root, artifact, root / "r.json", {})
            receipt = build_native.build_receipt(
                result,
                version="0.4.1",
                pyinstaller="6.22.3",
                offline=None,
                notices=hashes,
                signing="ad-hoc-internal-build",
                notice_provenance=prov,
            )
            self.assertEqual(receipt["license_notices_sha256"], hashes)
            self.assertEqual(receipt["license_notices_provenance"], prov)

    def test_windows_tcl_shared_nested_license_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "hostedtoolcache/windows/Python/3.14.11/x64"
            base.mkdir(parents=True)
            (base / "LICENSE.txt").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            tcl_lib = base / "tcl/tcl9.0"
            tk_lib = base / "tcl/tk9.0"
            tcl_lib.mkdir(parents=True)
            tk_lib.mkdir(parents=True)
            # Only tk9.0/license.terms exists (no tcl/license.terms, no tcl9.0/license.terms)
            (tk_lib / "license.terms").write_text(self.TK_LICENSE_TEXT, encoding="utf-8")

            dest, hashes, prov = self._run_copy(root, base, tcl_library=tcl_lib, tcl_version="9.0")
            self.assertEqual(prov["Python-LICENSE.txt"]["origin"], "python:base_prefix")
            self.assertEqual(prov["Tk-license.terms"]["origin"], "tk:runtime-library")
            self.assertEqual(prov["Tcl-license.terms"]["origin"], "tcl:shared-tcltk-root")
            self.assertEqual(hashes["Tcl-license.terms"], hashes["Tk-license.terms"])
            self.assertTrue((dest / "Tcl-license.terms").is_file())

    def test_linux_system_doc_fallback_isolated(self):
        import types

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / "usr-python"
            tcl_lib = root / "usr/share/tcltk/tcl8.6"
            tcl_lib.mkdir(parents=True)
            base.mkdir(parents=True)
            sys_doc = root / "sys-doc"
            (sys_doc / "python3.14").mkdir(parents=True)
            (sys_doc / "tcl8.6").mkdir(parents=True)
            (sys_doc / "tk8.6").mkdir(parents=True)
            (sys_doc / "python3.14/copyright").write_text(self.PYTHON_LICENSE_TEXT, encoding="utf-8")
            (sys_doc / "tcl8.6/copyright").write_text(self.TCL_LICENSE_TEXT, encoding="utf-8")
            (sys_doc / "tk8.6/copyright").write_text(self.TK_LICENSE_TEXT, encoding="utf-8")

            ver = types.SimpleNamespace(major=3, minor=14, micro=0)
            _, _, prov = self._run_copy(
                root,
                base,
                version_info=ver,
                tcl_library=tcl_lib,
                tcl_version="8.6",
                python_system_doc_roots=(sys_doc,),
                tcltk_system_doc_roots=((sys_doc, "copyright"),),
            )
            self.assertEqual(prov["Python-copyright"]["origin"], "python:system-doc")
            self.assertEqual(prov["Tcl-license.terms"]["origin"], "tcl:system-doc")
            self.assertEqual(prov["Tk-license.terms"]["origin"], "tk:system-doc")

            # Active runtime shared root takes precedence over host system docs
            (base / "tcl").mkdir(parents=True)
            (base / "tcl/license.terms").write_text(self.TCL_LICENSE_TEXT, encoding="utf-8")
            _, _, prov_runtime = self._run_copy(
                root,
                base,
                version_info=ver,
                tcl_library=tcl_lib,
                tcl_version="8.6",
                python_system_doc_roots=(sys_doc,),
                tcltk_system_doc_roots=((sys_doc, "copyright"),),
            )
            self.assertEqual(prov_runtime["Tcl-license.terms"]["origin"], "tcl:shared-tcltk-root")
            self.assertEqual(prov_runtime["Tk-license.terms"]["origin"], "tk:shared-tcltk-root")


class WorkflowTests(unittest.TestCase):
    def test_public_ci_uploads_receipts_only(self):
        workflow = (ROOT / ".github" / "workflows" / "native-builds.yml").read_text(encoding="utf-8")
        paths = re.findall(r"path: (.+)", workflow)
        self.assertEqual(paths, ["${{ runner.temp }}/cc-native/*.receipt.json"])
        self.assertNotIn("contents: write", workflow)


class ShutdownProbeProcessCheckTests(unittest.TestCase):
    def test_posix_process_check_ignores_self_and_fails_closed(self):
        import types
        from unittest.mock import patch

        sys.path.insert(0, str(ROOT / "scripts"))
        import probe_native_shutdown

        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "stockfish"
            exe.write_text("", encoding="utf-8")
            resolved = str(exe.resolve())
            current_pid = 4242
            ps_stdout = (
                f"  PID COMMAND\n"
                f" {current_pid} {resolved} --self\n"
                f" 9001 {resolved} --uci\n"
                f" 9002 /usr/bin/python3 other.py\n"
            )
            fake_ok = types.SimpleNamespace(returncode=0, stdout=ps_stdout)
            with patch.object(probe_native_shutdown.os, "name", "posix"), \
                    patch.object(probe_native_shutdown.os, "getpid", return_value=current_pid), \
                    patch.object(probe_native_shutdown.subprocess, "run", return_value=fake_ok):
                self.assertEqual(
                    probe_native_shutdown.lingering_bundle_engines(exe),
                    [f"9001 {resolved} --uci"],
                )

            fake_fail = types.SimpleNamespace(returncode=1, stdout="")
            with patch.object(probe_native_shutdown.os, "name", "posix"), \
                    patch.object(probe_native_shutdown.subprocess, "run", return_value=fake_fail):
                with self.assertRaises(RuntimeError):
                    probe_native_shutdown.lingering_bundle_engines(exe)

    def test_windows_cim_and_tasklist_fallback_fail_closed(self):
        import json
        import types
        from unittest.mock import patch

        sys.path.insert(0, str(ROOT / "scripts"))
        import probe_native_shutdown

        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / "stockfish-windows-x86-64.exe"
            exe.write_text("", encoding="utf-8")
            resolved = str(exe.resolve())
            current_pid = 5150

            # List JSON from PowerShell Get-CimInstance
            cim_list = json.dumps([
                {"ProcessId": current_pid, "ExecutablePath": resolved, "CommandLine": resolved},
                {"ProcessId": 7777, "ExecutablePath": resolved.upper(), "CommandLine": f'"{resolved}"'},
                {"ProcessId": 8888, "ExecutablePath": "C:\\Windows\\notepad.exe", "CommandLine": "notepad"},
            ])
            with patch.object(probe_native_shutdown.os, "name", "nt"), \
                    patch.object(probe_native_shutdown.os, "getpid", return_value=current_pid), \
                    patch.object(
                        probe_native_shutdown.subprocess,
                        "run",
                        return_value=types.SimpleNamespace(returncode=0, stdout=cim_list),
                    ):
                matches = probe_native_shutdown.lingering_bundle_engines(exe)
                self.assertEqual(len(matches), 1)
                self.assertTrue(matches[0].startswith("7777 "))

            # Single-object JSON from PowerShell ConvertTo-Json
            cim_single = json.dumps(
                {"ProcessId": 7778, "ExecutablePath": resolved, "CommandLine": None}
            )
            with patch.object(probe_native_shutdown.os, "name", "nt"), \
                    patch.object(probe_native_shutdown.os, "getpid", return_value=current_pid), \
                    patch.object(
                        probe_native_shutdown.subprocess,
                        "run",
                        return_value=types.SimpleNamespace(returncode=0, stdout=cim_single),
                    ):
                matches = probe_native_shutdown.lingering_bundle_engines(exe)
                self.assertEqual(matches, [f"7778 {resolved}"])

            # Fallback to tasklist when PowerShell is unavailable
            tasklist_csv = f'"{exe.name}","9999","Console","1","12,000 K"\n"cmd.exe","1234","Console","1","2,000 K"\n'
            side_effects = [
                OSError("no powershell"),
                OSError("no pwsh"),
                types.SimpleNamespace(returncode=0, stdout=tasklist_csv),
            ]
            with patch.object(probe_native_shutdown.os, "name", "nt"), \
                    patch.object(probe_native_shutdown.os, "getpid", return_value=current_pid), \
                    patch.object(probe_native_shutdown.subprocess, "run", side_effect=side_effects):
                matches = probe_native_shutdown.lingering_bundle_engines(exe)
                self.assertEqual(matches, [f"9999 {exe.name}"])

            # Fail-closed when both PowerShell and tasklist fail
            with patch.object(probe_native_shutdown.os, "name", "nt"), \
                    patch.object(
                        probe_native_shutdown.subprocess,
                        "run",
                        side_effect=[OSError("no powershell"), OSError("no pwsh"), OSError("no tasklist")],
                    ):
                with self.assertRaises(RuntimeError):
                    probe_native_shutdown.lingering_bundle_engines(exe)


if __name__ == "__main__":
    unittest.main()
