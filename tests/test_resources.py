"""Tests for central cross-platform ResourceManager and diagnostics."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from chess_and_chains.resources import (
    ENV_ENGINE_PATH,
    ENV_LM_STUDIO_MODEL,
    ENV_LM_STUDIO_URL,
    ENV_PUZZLE_PACK_DIR,
    ENV_RESOURCES_DIR,
    ResourceManager,
    ResourceStatus,
)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class ResourceManagerTests(unittest.TestCase):
    def test_unconfigured_resources_do_not_block(self) -> None:
        mgr = ResourceManager(environ={}, platform_name="win32")
        diag = mgr.diagnostics()
        self.assertEqual(diag["engine"].status, ResourceStatus.NOT_CONFIGURED)
        self.assertEqual(diag["puzzle_pack"].status, ResourceStatus.NOT_CONFIGURED)
        self.assertEqual(diag["ai_provider"].status, ResourceStatus.NOT_CONFIGURED)

    def test_disabled_ai_reports_disabled(self) -> None:
        mgr = ResourceManager(environ={}, ai_enabled=False)
        self.assertEqual(mgr.check_ai_provider().status, ResourceStatus.DISABLED)

    def test_priority_override_over_env_over_manifest_over_datalayout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_dir = root / "resources"
            res_dir.mkdir()
            sf_bin = res_dir / "sf.exe"
            sf_bin.write_bytes(b"fake-sf")
            override_bin = root / "override.exe"
            override_bin.write_bytes(b"override-sf")
            env_bin = root / "env.exe"
            env_bin.write_bytes(b"env-sf")

            pack_dir = res_dir / "pack"
            pack_dir.mkdir()
            (pack_dir / "manifest.json").write_text(json.dumps({"pack_id": "m", "count": 1}), encoding="utf-8")
            (pack_dir / "puzzles.jsonl").write_bytes(b"{}\n")

            manifest = {
                "resources": {
                    "stockfish_19": {
                        "windows_x86_64": {
                            "binary_path": "sf.exe",
                            "binary_sha256": _sha256(b"fake-sf"),
                            "release_tag": "sf_19",
                        }
                    },
                    "lichess": {
                        "pack_id": "lichess-core-20k",
                        "pack_dir": "pack",
                        "puzzles_sha256": _sha256(b"{}\n"),
                    },
                    "lm_studio": {
                        "base_url": "http://127.0.0.1:1234",
                        "model": "qwen/qwen3.8-27b",
                    },
                }
            }
            (res_dir / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")

            # 1. Manifest priority
            mgr_manifest = ResourceManager(
                environ={ENV_RESOURCES_DIR: str(res_dir)},
                platform_name="win32",
            )
            self.assertEqual(mgr_manifest.resolve_engine().path, sf_bin)
            self.assertEqual(mgr_manifest.check_engine(verify_hash=True).status, ResourceStatus.AVAILABLE)
            self.assertEqual(mgr_manifest.check_puzzle_pack(verify_hash=True).status, ResourceStatus.AVAILABLE)
            self.assertEqual(mgr_manifest.check_ai_provider().status, ResourceStatus.AVAILABLE)

            # 2. Env beats manifest
            mgr_env = ResourceManager(
                environ={
                    ENV_RESOURCES_DIR: str(res_dir),
                    ENV_ENGINE_PATH: str(env_bin),
                    ENV_LM_STUDIO_URL: "http://localhost:1234",
                    ENV_LM_STUDIO_MODEL: "custom-model",
                },
                platform_name="win32",
            )
            self.assertEqual(mgr_env.resolve_engine().path, env_bin)
            self.assertEqual(mgr_env.resolve_ai_provider().model, "custom-model")

            # 3. Override beats env
            mgr_override = ResourceManager(
                environ={ENV_ENGINE_PATH: str(env_bin)},
                engine_override=override_bin,
                platform_name="win32",
            )
            self.assertEqual(mgr_override.resolve_engine().path, override_bin)

    def test_corrupted_sha256_and_batch_script_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_dir = root / "res"
            res_dir.mkdir()
            sf = res_dir / "sf.exe"
            sf.write_bytes(b"actual")
            (res_dir / "MANIFEST.json").write_text(
                json.dumps({
                    "resources": {
                        "stockfish_19": {
                            "windows_x86_64": {
                                "binary_path": "sf.exe",
                                "binary_sha256": "0" * 64,
                            }
                        }
                    }
                }),
                encoding="utf-8",
            )
            mgr = ResourceManager(environ={ENV_RESOURCES_DIR: str(res_dir)}, platform_name="win32")
            self.assertEqual(mgr.check_engine(verify_hash=False).status, ResourceStatus.AVAILABLE)
            self.assertEqual(mgr.check_engine(verify_hash=True).status, ResourceStatus.CORRUPTED)

            bat = root / "evil.bat"
            bat.write_text("@echo off\n", encoding="utf-8")
            mgr_bat = ResourceManager(environ={}, engine_override=bat, platform_name="win32")
            self.assertEqual(mgr_bat.check_engine().status, ResourceStatus.INCOMPATIBLE)

    def test_malformed_manifest_handled_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res_dir = Path(tmp)
            (res_dir / "MANIFEST.json").write_text("{not-json", encoding="utf-8")
            mgr = ResourceManager(environ={ENV_RESOURCES_DIR: str(res_dir)}, platform_name="win32")
            self.assertIsNotNone(mgr.manifest_error)
            self.assertEqual(mgr.check_engine().status, ResourceStatus.NOT_CONFIGURED)

    def test_data_layout_fallback_for_puzzle_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            pack = data_dir / "puzzle_packs" / "lichess-core-20k"
            pack.mkdir(parents=True)
            (pack / "manifest.json").write_text(json.dumps({"pack_id": "lichess-core-20k", "count": 5}), encoding="utf-8")
            (pack / "puzzles.jsonl").write_text("{}\n", encoding="utf-8")

            mgr = ResourceManager(environ={}, data_dir=data_dir, platform_name="win32")
            diag = mgr.check_puzzle_pack()
            self.assertEqual(diag.status, ResourceStatus.AVAILABLE)
            self.assertEqual(diag.source, "data_layout")


if __name__ == "__main__":
    unittest.main()
