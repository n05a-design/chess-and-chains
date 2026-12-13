# SPDX-License-Identifier: MPL-2.0
"""Package 3.4: offline bundle discovery and first-start provisioning (Tk-free)."""
from __future__ import annotations

import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack, write_pack
from chess_and_chains.resources.bundled import (
    BUNDLE_KIND,
    BUNDLE_MANIFEST,
    ENV_OFFLINE_BUNDLE_DIR,
    BundleError,
    bundle_candidates,
    discover_bundle,
    file_sha256,
    load_bundle,
    platform_key,
    verify_bundle,
)
from chess_and_chains.resources.provisioning import BUNDLED_ORIGIN, provision, self_check

_FAKE_ENGINE = """#!{python}
import sys
for raw in sys.stdin:
    command = raw.strip()
    if command == "uci":
        print("id name Stockfish 19", flush=True)
        print("id author the Stockfish developers", flush=True)
        print("option name EvalFile type string default nn-default.nnue", flush=True)
        print("uciok", flush=True)
    elif command == "isready":
        print("readyok", flush=True)
    elif command == "quit":
        break
"""

KEY = platform_key()


def write_fake_engine(target: Path) -> None:
    """Write a real executable fake UCI engine without arguments.

    POSIX: a shebang script. Windows: the same script as a zip appended to the
    standard distlib console launcher that pip uses for every console script.
    """
    source = _FAKE_ENGINE.format(python=sys.executable)
    if os.name != "nt":
        target.write_text(source, encoding="utf-8")
        target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return
    import io
    import zipfile
    from pip._vendor.distlib.scripts import ScriptMaker

    launcher = ScriptMaker(None, None)._get_launcher("t")
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("__main__.py", source.split("\n", 1)[1])
    shebang = f'#!"{sys.executable}"\r\n'.encode("utf-8")
    target.write_bytes(launcher + shebang + payload.getvalue())


def build_bundle(root: Path, *, platform: str | None = KEY, pack_version: str = "1") -> Path:
    """Create a minimal valid bundle with a fake UCI engine and the demo puzzles."""
    engine = root / "engine" / "stockfish" / ("stockfish.exe" if os.name == "nt" else "stockfish")
    engine.parent.mkdir(parents=True, exist_ok=True)
    write_fake_engine(engine)
    nnue = root / "engine" / "stockfish" / "nnue" / "nn-test.nnue"
    nnue.parent.mkdir(parents=True, exist_ok=True)
    nnue.write_bytes(b"fake network")
    pack_dir = root / "puzzles" / "lichess-core-20k"
    puzzles = load_demo_pack().puzzles
    write_pack(pack_dir, puzzles, pack_id="lichess-core-20k", version=pack_version,
               source="fixture", license_note="CC0 test fixture")
    manifest = {
        "schema": 1, "kind": BUNDLE_KIND, "platform": platform, "resource_revision": "test",
        "engine": {
            "name": "Stockfish 19", "version": "19", "license": "GPL-3.0-or-later",
            "executable": f"engine/stockfish/{engine.name}", "sha256": file_sha256(engine),
            "nnue": "engine/stockfish/nnue/nn-test.nnue", "nnue_sha256": file_sha256(nnue),
        },
        "puzzle_pack": {
            "id": "lichess-core-20k", "version": pack_version, "count": len(puzzles),
            "directory": "puzzles/lichess-core-20k", "puzzles_sha256": file_sha256(pack_dir / "puzzles.jsonl"),
        },
    }
    (root / BUNDLE_MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    return root


class BundleDiscoveryTests(unittest.TestCase):
    def test_platform_keys(self):
        self.assertEqual(platform_key("darwin", "arm64"), "macos-universal")
        self.assertEqual(platform_key("darwin", "x86_64"), "macos-universal")
        self.assertEqual(platform_key("win32", "AMD64"), "windows-x86-64")
        self.assertEqual(platform_key("linux", "x86_64"), "linux-x86-64")
        self.assertIsNone(platform_key("win32", "ARM64"))

    def test_source_candidate_is_repository_relative_not_cwd(self):
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                candidates = bundle_candidates(environ={}, frozen=False, platform_name="darwin", machine="arm64")
            finally:
                os.chdir(previous)
        self.assertEqual(len(candidates), 1)
        origin, path = candidates[0]
        self.assertEqual(origin, "source")
        self.assertEqual(path.parts[-3:], ("build", "offline-bundle", "macos-universal"))
        self.assertTrue((path.parents[2] / "pyproject.toml").is_file())

    def test_frozen_candidates_cover_meipass_and_macos_app_resources(self):
        exe = "/Applications/Chess & Chains.app/Contents/MacOS/Chess & Chains"
        candidates = bundle_candidates(environ={}, frozen=True, meipass="/tmp/_MEI123", executable=exe)
        paths = [str(path) for _, path in candidates]
        self.assertEqual(paths[0], str(Path("/tmp/_MEI123/offline")))
        resources = Path(exe).resolve().parent.parent / "Resources" / "offline"
        self.assertIn(str(resources), paths)
        self.assertTrue(all(origin == "package" for origin, _ in candidates))

    def test_environment_override_wins_and_invalid_override_does_not_fall_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            lookup = discover_bundle(environ={ENV_OFFLINE_BUNDLE_DIR: tmp}, frozen=False)
        self.assertIsNone(lookup.bundle)
        self.assertIn(ENV_OFFLINE_BUNDLE_DIR, lookup.error)
        self.assertEqual(len(lookup.searched), 1)

    @unittest.skipIf(KEY is None, "unsupported test platform")
    def test_valid_bundle_loads_with_absolute_paths_inside_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = build_bundle(Path(tmp))
            lookup = discover_bundle(environ={ENV_OFFLINE_BUNDLE_DIR: str(root)})
            bundle = lookup.bundle
            self.assertIsNotNone(bundle)
            self.assertTrue(bundle.usable)
            self.assertTrue(bundle.engine.executable.is_absolute())
            self.assertEqual(bundle.engine.executable.parent.parent.parent, root.absolute())
            self.assertEqual(verify_bundle(bundle, deep=True), ())

    def test_paths_escaping_the_bundle_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = build_bundle(Path(tmp))
            data = json.loads((root / BUNDLE_MANIFEST).read_text())
            for bad in ("../stockfish", "/usr/bin/stockfish", "engine\\stockfish.exe", ""):
                data["engine"]["executable"] = bad
                (root / BUNDLE_MANIFEST).write_text(json.dumps(data))
                with self.subTest(path=bad), self.assertRaises(BundleError):
                    load_bundle(root)

    def test_foreign_platform_bundle_is_reported_not_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = build_bundle(Path(tmp), platform="windows-x86-64")
            bundle = load_bundle(root, platform_name="darwin", machine="arm64")
        self.assertFalse(bundle.usable)
        self.assertIn("does not match", bundle.problems[0])

    @unittest.skipIf(KEY is None, "unsupported test platform")
    def test_damaged_files_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = build_bundle(Path(tmp))
            bundle = load_bundle(root)
            bundle.engine.nnue.write_bytes(b"tampered")
            self.assertTrue(any("nnue" in p for p in verify_bundle(bundle, deep=True)))
            bundle.engine.executable.unlink()
            self.assertTrue(any("Missing bundled engine" in p for p in verify_bundle(bundle)))


@unittest.skipIf(KEY is None, "unsupported test platform")
class ProvisioningTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.bundle_root = build_bundle(base / "install" / "offline")
        self.registry_path = base / "profile" / "engines.sqlite3"
        self.registry_path.parent.mkdir(parents=True)
        self.library = PackLibrary(base / "profile" / "packs")

    def tearDown(self):
        self._tmp.cleanup()

    def _provision(self, selected=None, last_pack=None, root=None):
        registry = EngineRegistry(self.registry_path)
        bundle = load_bundle(root or self.bundle_root)
        return registry, provision(bundle, registry, self.library, selected_profile_id=selected,
                                   last_pack_id=last_pack, timeout=10)

    def test_fresh_profile_gets_ready_engine_and_full_pack_without_user_action(self):
        registry, result = self._provision()
        self.assertTrue(result.ok, result.problems)
        self.assertTrue(result.select_engine)
        self.assertTrue(result.select_pack)
        config = registry.launch_configuration(result.engine_profile_id)
        self.assertFalse(config.is_mock)
        self.assertEqual(config.source, BUNDLED_ORIGIN)
        nnue = load_bundle(self.bundle_root).engine.nnue
        self.assertIn(("EvalFile", str(nnue)), config.approved_options)
        catalog = self.library.open_catalog("lichess-core-20k")
        self.assertEqual(len(catalog.puzzles), len(load_demo_pack().puzzles))

    def test_second_start_is_idempotent(self):
        registry, first = self._provision()
        registry, second = self._provision(selected=first.engine_profile_id, last_pack="lichess-core-20k")
        self.assertTrue(second.ok, second.problems)
        self.assertEqual(first.engine_profile_id, second.engine_profile_id)
        self.assertFalse(second.select_pack)
        self.assertEqual(len([p for p in registry.profiles() if p.origin == BUNDLED_ORIGIN]), 1)

    def test_second_start_reports_tampered_nnue_even_after_successful_probe(self):
        registry, first = self._provision()
        self.assertTrue(first.ok, first.problems)
        nnue = load_bundle(self.bundle_root).engine.nnue
        nnue.write_bytes(b"changed after approval")
        _, second = self._provision(selected=first.engine_profile_id, last_pack=first.pack_id)
        self.assertIsNone(second.engine_profile_id)
        self.assertFalse(second.select_engine)
        self.assertTrue(any("NNUE SHA-256" in problem for problem in second.problems))

    def test_explicit_alternative_engine_is_kept(self):
        registry = EngineRegistry(self.registry_path)
        other = registry.register(sys.executable, arguments=("-c", "pass"), display_name="My engine")
        registry, result = self._provision(selected=other.engine_id)
        self.assertTrue(result.ok, result.problems)
        self.assertFalse(result.select_engine)

    def test_moved_app_preserves_previous_approval_for_saved_games(self):
        from chess_and_chains.resources.provisioning import matches_bundled_relocation

        registry, first = self._provision()
        old_reference = registry.launch_configuration(first.engine_profile_id).session_reference()
        moved = Path(self._tmp.name) / "install-v2" / "offline"
        original_hash = file_sha256(
            load_bundle(self.bundle_root).engine.executable
        )
        self.bundle_root.parent.rename(moved.parent)
        self.assertEqual(
            file_sha256(load_bundle(moved).engine.executable),
            original_hash,
        )
        registry, second = self._provision(selected=first.engine_profile_id, root=moved)
        self.assertTrue(second.ok, second.problems)
        self.assertTrue(second.select_engine)
        self.assertNotEqual(first.engine_profile_id, second.engine_profile_id)
        self.assertTrue(matches_bundled_relocation(registry, old_reference, second.engine_profile_id))
        self.assertFalse(matches_bundled_relocation(registry, old_reference + "0", second.engine_profile_id))
        with self.assertRaises(ValueError):
            registry.verified_configuration(first.engine_profile_id)

    def test_tampered_engine_is_rejected_and_never_replaced_by_mock(self):
        engine = load_bundle(self.bundle_root).engine.executable
        engine.write_bytes(engine.read_bytes() + b"\n# changed\n")
        registry, result = self._provision()
        self.assertIsNone(result.engine_profile_id)
        self.assertFalse(result.select_engine)
        self.assertTrue(any("SHA-256" in p for p in result.problems))
        self.assertFalse(any(p.is_mock for p in registry.profiles()))
        self.assertEqual(result.pack_id, "lichess-core-20k")

    def test_corrupted_pack_is_rejected(self):
        puzzles = self.bundle_root / "puzzles" / "lichess-core-20k" / "puzzles.jsonl"
        puzzles.write_bytes(puzzles.read_bytes()[:-20])
        _, result = self._provision()
        self.assertIsNone(result.pack_id)
        self.assertTrue(any("puzzle" in p.casefold() for p in result.problems))
        self.assertEqual(self.library.ids(), ())

    def test_user_selected_local_pack_is_kept(self):
        _, result = self._provision(last_pack="my-own-pack")
        self.assertEqual(result.pack_id, "lichess-core-20k")
        self.assertFalse(result.select_pack)
        _, again = self._provision(last_pack=DEMO_PACK_ID)
        self.assertTrue(again.select_pack)

    def test_read_only_install_directory_is_supported(self):
        for path in sorted(self.bundle_root.rglob("*"), reverse=True):
            path.chmod(path.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
        self.bundle_root.chmod(self.bundle_root.stat().st_mode & ~stat.S_IWUSR)
        try:
            _, result = self._provision()
            self.assertTrue(result.ok, result.problems)
        finally:
            for path in [self.bundle_root, *self.bundle_root.rglob("*")]:
                path.chmod(path.stat().st_mode | stat.S_IWUSR)

    def test_cancel_during_engine_hash_leaves_registry_unchanged(self):
        from unittest.mock import Mock
        from chess_and_chains.engines.registry import EngineRegistry
        from chess_and_chains.resources.bundled import load_bundle
        from chess_and_chains.resources.provisioning import provision_engine

        registry = EngineRegistry(Path(self._tmp.name) / "engines.json")
        token = Mock()
        token.is_set.side_effect = [False, False, True]
        result = provision_engine(load_bundle(self.bundle_root), registry, None, cancel_event=token)
        self.assertEqual(result, (None, False, ()))
        self.assertEqual(registry.profiles(), ())

    def test_provision_stops_cleanly_when_cancelled(self):
        from threading import Event
        from chess_and_chains.engines.registry import EngineRegistry
        from chess_and_chains.resources.bundled import load_bundle
        from chess_and_chains.resources.provisioning import provision

        bundle = load_bundle(self.bundle_root)
        registry = EngineRegistry(Path(self._tmp.name) / "engines.json")
        cancel_event = Event()
        cancel_event.set()
        result = provision(
            bundle,
            registry,
            self.library,
            selected_profile_id=None,
            last_pack_id=None,
            cancel_event=cancel_event,
        )
        self.assertIsNone(result.pack_id)
        self.assertEqual(result.problems, ())
        self.assertEqual(self.library.ids(), ())


if __name__ == "__main__":
    unittest.main()


class SelfCheckTests(unittest.TestCase):
    """``--offline-check``: packaging smoke test that never writes a profile."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = build_bundle(Path(self._tmp.name) / "offline")

    def tearDown(self):
        self._tmp.cleanup()

    def _cli(self, bundle_dir: Path):
        import subprocess

        src = Path(__file__).resolve().parents[1] / "src"
        env = {**os.environ, "PYTHONPATH": str(src), ENV_OFFLINE_BUNDLE_DIR: str(bundle_dir),
               "CHESS_AND_CHAINS_DATA_DIR": str(Path(self._tmp.name) / "profile")}
        return subprocess.run([sys.executable, "-m", "chess_and_chains", "--offline-check"],
                              env=env, capture_output=True, text=True, timeout=60)

    def test_valid_bundle_passes_with_ready_engine_and_full_pack(self):
        report = self_check(discover_bundle(environ={ENV_OFFLINE_BUNDLE_DIR: str(self.root)}), timeout=10)
        self.assertTrue(report["ok"], report["problems"])
        self.assertEqual(report["engine"]["status"], "ready")
        self.assertEqual(report["puzzle_pack"]["id"], "lichess-core-20k")

    def test_missing_bundle_fails(self):
        report = self_check(discover_bundle(environ={ENV_OFFLINE_BUNDLE_DIR: str(self.root.parent / "none")}))
        self.assertFalse(report["ok"])
        self.assertTrue(report["problems"])

    def test_tampered_nnue_fails_before_engine_launch(self):
        nnue = load_bundle(self.root).engine.nnue
        nnue.write_bytes(b"other network")
        report = self_check(discover_bundle(environ={ENV_OFFLINE_BUNDLE_DIR: str(self.root)}))
        self.assertFalse(report["ok"])
        self.assertNotIn("engine", report)

    def test_cli_exit_codes_and_no_profile_writes(self):
        completed = self._cli(self.root)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertTrue(json.loads(completed.stdout)["ok"])
        self.assertFalse((Path(self._tmp.name) / "profile").exists())
        failed = self._cli(self.root.parent / "none")
        self.assertEqual(failed.returncode, 2, failed.stdout + failed.stderr)


class StagingTests(unittest.TestCase):
    """scripts/stage_offline_bundle.py with synthetic resources (no real Stockfish)."""

    def test_stage_builds_a_verified_platform_bundle(self):
        import importlib.util
        import io
        import tarfile
        import zipfile
        from unittest.mock import patch

        repo = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("stage_offline_bundle", repo / "scripts" / "stage_offline_bundle.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            res = Path(tmp) / "resources"
            res.mkdir()
            with tarfile.open(res / "stockfish-macos-universal.tar.gz", "w:gz") as archive:
                for name, data in (("stockfish/stockfish-macos-universal", b"\x7fELF" + b"0" * 4000),
                                   ("stockfish/Copying.txt", b"GPL"), ("stockfish/AUTHORS", b"authors"),
                                   ("stockfish/README.md", b"readme")):
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            (res / "nn-1a298aa575a0.nnue").write_bytes(b"net")
            (res / "stockfish-sf_19-source.tar.gz").write_bytes(b"source")
            pack_src = Path(tmp) / "pack"
            puzzles = load_demo_pack().puzzles
            write_pack(pack_src, puzzles, pack_id="lichess-core-20k", version="v1", source="fixture", license_note="CC0")
            with zipfile.ZipFile(res / "pack.zip", "w") as archive:
                for name in ("manifest.json", "puzzles.jsonl"):
                    archive.write(pack_src / name, f"lichess-core-20k/{name}")
            manifest = {
                "resource_revision": "test",
                "stockfish": {"license": "GPL-3.0-or-later", "source_commit": "abc"},
                "puzzle_pack": {"id": "lichess-core-20k", "version": "v1", "count": len(puzzles),
                                "license": "CC0-1.0", "asset": "pack.zip"},
            }
            target = Path(tmp) / "out" / "macos-universal"
            with patch.object(module.resources, "load_manifest", return_value=manifest):
                result = module.stage(res, "macos-universal", target, verify_inputs=False)
            self.assertEqual(result["engine"]["archive_member"], "stockfish/stockfish-macos-universal")
            bundle = load_bundle(target, platform_name="darwin", machine="arm64")
            self.assertTrue(bundle.usable)
            self.assertEqual(verify_bundle(bundle, deep=True), ())
            self.assertTrue((target / "licenses" / "stockfish" / "Copying.txt").is_file())
            self.assertTrue((target / "licenses" / "source" / "stockfish-sf_19-source.tar.gz").is_file())
            self.assertFalse(any(p.name.startswith(".stage-") for p in target.parent.iterdir()))


def _load_staging_module():
    import importlib.util

    repo = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("stage_offline_bundle", repo / "scripts" / "stage_offline_bundle.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BundleReplacementTests(unittest.TestCase):
    """Final swap of a staged bundle: a failure must never lose the previous bundle."""

    @classmethod
    def setUpClass(cls):
        cls.module = _load_staging_module()

    def _dirs(self, tmp: str) -> tuple[Path, Path]:
        target = Path(tmp) / "macos-universal"
        target.mkdir()
        (target / "marker").write_text("old", encoding="utf-8")
        new = Path(tmp) / ".stage-x" / "bundle"
        new.mkdir(parents=True)
        (new / "marker").write_text("new", encoding="utf-8")
        return new, target

    def test_successful_replacement_installs_new_bundle_and_drops_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            new, target = self._dirs(tmp)
            self.module.replace_directory(new, target)
            self.assertEqual((target / "marker").read_text(encoding="utf-8"), "new")
            self.assertFalse(target.with_name(target.name + ".previous").exists())
            self.assertFalse(new.exists())

    def test_first_staging_without_previous_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            new, target = self._dirs(tmp)
            shutil.rmtree(target)
            self.module.replace_directory(new, target)
            self.assertEqual((target / "marker").read_text(encoding="utf-8"), "new")

    def test_failed_final_rename_restores_previous_bundle(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            new, target = self._dirs(tmp)
            real_rename = Path.rename

            def rename(self_path, destination):
                if self_path == new:
                    raise PermissionError("target locked")
                return real_rename(self_path, destination)

            with patch.object(Path, "rename", rename), self.assertRaises(PermissionError):
                self.module.replace_directory(new, target)
            self.assertEqual((target / "marker").read_text(encoding="utf-8"), "old")
            self.assertFalse(target.with_name(target.name + ".previous").exists())
            self.assertEqual((new / "marker").read_text(encoding="utf-8"), "new")

    def test_failed_restore_keeps_previous_bundle_and_names_its_location(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            new, target = self._dirs(tmp)
            backup = target.with_name(target.name + ".previous")
            real_rename = Path.rename

            def rename(self_path, destination):
                if self_path in (new, backup):
                    raise PermissionError("locked")
                return real_rename(self_path, destination)

            with patch.object(Path, "rename", rename), self.assertRaises(OSError) as caught:
                self.module.replace_directory(new, target)
            self.assertIn(str(backup), str(caught.exception))
            self.assertEqual((backup / "marker").read_text(encoding="utf-8"), "old")
            # The next staging run must not delete the only remaining copy.
            self.module.replace_directory(new, target)
            self.assertEqual((backup / "marker").read_text(encoding="utf-8"), "old")
            self.assertEqual((target / "marker").read_text(encoding="utf-8"), "new")

    def test_failed_backup_cleanup_does_not_fail_a_completed_swap(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            new, target = self._dirs(tmp)
            real_rmtree = shutil.rmtree

            def rmtree(path, ignore_errors=False, **kwargs):
                if Path(path).name.endswith(".previous"):
                    if ignore_errors:
                        return None
                    raise PermissionError("busy")
                return real_rmtree(path, ignore_errors=ignore_errors, **kwargs)

            with patch.object(self.module.shutil, "rmtree", rmtree):
                self.module.replace_directory(new, target)
            self.assertEqual((target / "marker").read_text(encoding="utf-8"), "new")
