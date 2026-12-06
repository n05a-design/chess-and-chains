"""Cross-platform resource discovery, integrity checks, and diagnostics.

Discovery priority (highest to lowest):
1. Explicit overrides passed by caller / user settings
2. Environment variables (CHESS_AND_CHAINS_*)
3. MANIFEST.json inside CHESS_AND_CHAINS_RESOURCES_DIR
4. Platform user DataLayout (puzzle_packs/, settings/registry)
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Mapping

ENV_RESOURCES_DIR = "CHESS_AND_CHAINS_RESOURCES_DIR"
ENV_ENGINE_PATH = "CHESS_AND_CHAINS_ENGINE_PATH"
ENV_PUZZLE_PACK_DIR = "CHESS_AND_CHAINS_PUZZLE_PACK_DIR"
ENV_LM_STUDIO_URL = "CHESS_AND_CHAINS_LM_STUDIO_URL"
ENV_LM_STUDIO_MODEL = "CHESS_AND_CHAINS_LM_STUDIO_MODEL"

_UNSET = object()
_FILE_ATTRIBUTE_OFFLINE = 0x1000
_FILE_ATTRIBUTE_RECALL_ON_OPEN = 0x00040000
_FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS = 0x00400000


class ResourceStatus(StrEnum):
    AVAILABLE = "available"
    NOT_CONFIGURED = "not_configured"
    NOT_FOUND = "not_found"
    INCOMPATIBLE = "incompatible"
    CORRUPTED = "corrupted"
    UNREACHABLE = "unreachable"
    ACTIVE = "active"
    BUSY = "busy"
    DISABLED = "disabled"


class ResourceKind(StrEnum):
    ENGINE = "engine"
    PUZZLE_PACK = "puzzle_pack"
    AI_PROVIDER = "ai_provider"


@dataclass(frozen=True, slots=True)
class ResourceDescriptor:
    kind: ResourceKind
    name: str
    path: Path | None = None
    endpoint: str | None = None
    model: str | None = None
    source: str = "none"
    version: str | None = None
    expected_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class ResourceDiagnostic:
    kind: ResourceKind
    name: str
    status: ResourceStatus
    path: Path | None = None
    endpoint: str | None = None
    model: str | None = None
    source: str = "none"
    version: str | None = None
    expected_sha256: str | None = None
    actual_sha256: str | None = None
    size_bytes: int | None = None
    is_cloud_placeholder: bool = False
    message: str = ""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def _is_cloud_placeholder(path: Path) -> bool:
    """Detect Windows OneDrive cloud-only placeholders without triggering hydration."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", 0)
    if attrs & (_FILE_ATTRIBUTE_OFFLINE | _FILE_ATTRIBUTE_RECALL_ON_OPEN | _FILE_ATTRIBUTE_RECALL_ON_DATA_ACCESS):
        return True
    if sys.platform == "win32" and attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400):
        # Reparse points in OneDrive with 0-byte or recall attributes are placeholders.
        if st.st_size == 0:
            return True
    return False


def _load_manifest(resources_dir: Path | None) -> tuple[dict | None, str | None]:
    if resources_dir is None:
        return None, None
    manifest_path = resources_dir / "MANIFEST.json"
    if not manifest_path.is_file():
        return None, f"MANIFEST.json not found in {resources_dir}"
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"Failed to parse MANIFEST.json: {exc}"
    if not isinstance(data, dict):
        return None, "MANIFEST.json root must be a JSON object."
    return data, None


class ResourceManager:
    """Discovers and validates optional local resources without blocking app startup."""

    def __init__(
        self,
        *,
        environ: Mapping[str, str] | None = None,
        data_dir: Path | None = None,
        resources_dir: Path | None = None,
        engine_override: Path | None = None,
        puzzle_pack_override: Path | None = None,
        ai_url_override: str | None = None,
        ai_model_override: str | None = None,
        ai_enabled: bool = True,
        platform_name: str | None = None,
        offline_bundle=_UNSET,
    ) -> None:
        self._env = os.environ if environ is None else environ
        self._data_dir = Path(data_dir) if data_dir is not None else None
        self._resources_dir = (
            Path(resources_dir)
            if resources_dir is not None
            else (Path(self._env[ENV_RESOURCES_DIR]) if self._env.get(ENV_RESOURCES_DIR) else None)
        )
        self._engine_override = Path(engine_override) if engine_override is not None else None
        self._puzzle_pack_override = Path(puzzle_pack_override) if puzzle_pack_override is not None else None
        self._ai_url_override = ai_url_override
        self._ai_model_override = ai_model_override
        self._ai_enabled = ai_enabled
        self._platform = platform_name or sys.platform
        self._manifest, self._manifest_error = _load_manifest(self._resources_dir)
        self._offline_bundle = _UNSET if offline_bundle is _UNSET else offline_bundle

    def _bundle(self):
        """The program-relative offline bundle, if any (cached, never downloads)."""
        if self._offline_bundle is _UNSET:
            from .bundled import discover_bundle

            lookup = discover_bundle(environ=self._env, platform_name=self._platform)
            self._offline_bundle = lookup.bundle if lookup.bundle is not None and not lookup.bundle.problems else None
        return self._offline_bundle

    @property
    def resources_dir(self) -> Path | None:
        return self._resources_dir

    @property
    def manifest_error(self) -> str | None:
        return self._manifest_error

    def resolve_engine(self) -> ResourceDescriptor:
        if self._engine_override is not None:
            return ResourceDescriptor(
                kind=ResourceKind.ENGINE,
                name="uci-engine",
                path=self._engine_override,
                source="override",
            )
        env_engine = self._env.get(ENV_ENGINE_PATH)
        if env_engine:
            return ResourceDescriptor(
                kind=ResourceKind.ENGINE,
                name="uci-engine",
                path=Path(env_engine).expanduser(),
                source=f"env:{ENV_ENGINE_PATH}",
            )
        if self._manifest is not None and self._resources_dir is not None:
            sf = (self._manifest.get("resources") or {}).get("stockfish_19") or {}
            if self._platform.startswith("win"):
                win_info = sf.get("windows_x86_64") or {}
                rel = win_info.get("binary_path")
                if rel:
                    return ResourceDescriptor(
                        kind=ResourceKind.ENGINE,
                        name="Stockfish 19",
                        path=(self._resources_dir / rel),
                        source="manifest:stockfish_19.windows_x86_64",
                        version=win_info.get("release_tag"),
                        expected_sha256=win_info.get("binary_sha256"),
                    )
            # The former macOS "external_onedrive_path" pointer was removed: the
            # product must never depend on a cloud-storage folder at runtime.
        bundle = self._bundle()
        if bundle is not None and bundle.engine is not None:
            return ResourceDescriptor(
                kind=ResourceKind.ENGINE,
                name=bundle.engine.name,
                path=bundle.engine.executable,
                source=f"bundle:{bundle.source}",
                version=bundle.engine.version,
                expected_sha256=bundle.engine.sha256,
            )
        return ResourceDescriptor(kind=ResourceKind.ENGINE, name="uci-engine", source="none")

    def resolve_puzzle_pack(self) -> ResourceDescriptor:
        if self._puzzle_pack_override is not None:
            return ResourceDescriptor(
                kind=ResourceKind.PUZZLE_PACK,
                name="puzzle-pack",
                path=self._puzzle_pack_override,
                source="override",
            )
        env_pack = self._env.get(ENV_PUZZLE_PACK_DIR)
        if env_pack:
            return ResourceDescriptor(
                kind=ResourceKind.PUZZLE_PACK,
                name="puzzle-pack",
                path=Path(env_pack).expanduser(),
                source=f"env:{ENV_PUZZLE_PACK_DIR}",
            )
        if self._manifest is not None and self._resources_dir is not None:
            lichess = (self._manifest.get("resources") or {}).get("lichess") or {}
            pack_dir = lichess.get("pack_dir")
            if pack_dir:
                return ResourceDescriptor(
                    kind=ResourceKind.PUZZLE_PACK,
                    name=lichess.get("pack_id", "lichess-core-20k"),
                    path=(self._resources_dir / pack_dir),
                    source="manifest:lichess",
                    expected_sha256=lichess.get("puzzles_sha256"),
                )
        bundle = self._bundle()
        if bundle is not None and bundle.puzzle_pack is not None:
            return ResourceDescriptor(
                kind=ResourceKind.PUZZLE_PACK,
                name=bundle.puzzle_pack.pack_id,
                path=bundle.puzzle_pack.directory,
                source=f"bundle:{bundle.source}",
                version=bundle.puzzle_pack.version,
                expected_sha256=bundle.puzzle_pack.puzzles_sha256,
            )
        if self._data_dir is not None:
            candidate = self._data_dir / "puzzle_packs" / "lichess-core-20k"
            if candidate.is_dir():
                return ResourceDescriptor(
                    kind=ResourceKind.PUZZLE_PACK,
                    name="lichess-core-20k",
                    path=candidate,
                    source="data_layout",
                )
        return ResourceDescriptor(kind=ResourceKind.PUZZLE_PACK, name="puzzle-pack", source="none")

    def resolve_ai_provider(self) -> ResourceDescriptor:
        if not self._ai_enabled:
            return ResourceDescriptor(kind=ResourceKind.AI_PROVIDER, name="lm-studio", source="disabled")
        url = self._ai_url_override or self._env.get(ENV_LM_STUDIO_URL)
        model = self._ai_model_override or self._env.get(ENV_LM_STUDIO_MODEL)
        source = "override" if (self._ai_url_override or self._ai_model_override) else (
            f"env:{ENV_LM_STUDIO_URL}" if self._env.get(ENV_LM_STUDIO_URL) else "none"
        )
        if self._manifest is not None:
            lm = (self._manifest.get("resources") or {}).get("lm_studio") or {}
            if not url and lm.get("base_url"):
                url = lm["base_url"]
                source = "manifest:lm_studio"
            if not model and lm.get("model"):
                model = lm["model"]
        if not url:
            return ResourceDescriptor(kind=ResourceKind.AI_PROVIDER, name="lm-studio", source="none")
        return ResourceDescriptor(
            kind=ResourceKind.AI_PROVIDER,
            name="lm-studio",
            endpoint=url,
            model=model,
            source=source,
        )

    def check_engine(self, *, verify_hash: bool = False) -> ResourceDiagnostic:
        desc = self.resolve_engine()
        if desc.path is None:
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.NOT_CONFIGURED,
                source=desc.source, message="No local engine configured.",
            )
        if not desc.path.exists():
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.NOT_FOUND,
                path=desc.path, source=desc.source, expected_sha256=desc.expected_sha256,
                message=f"Engine path not found: {desc.path}",
            )
        if _is_cloud_placeholder(desc.path):
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.UNREACHABLE,
                path=desc.path, source=desc.source, is_cloud_placeholder=True,
                message="Engine file is an unhydrated cloud placeholder.",
            )
        if not desc.path.is_file():
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.INCOMPATIBLE,
                path=desc.path, source=desc.source, message="Engine path is not a file.",
            )
        size = desc.path.stat().st_size
        if size == 0:
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.CORRUPTED,
                path=desc.path, source=desc.source, size_bytes=0, message="Engine file is empty.",
            )
        if self._platform.startswith("win") and desc.path.suffix.casefold() in {".bat", ".cmd"}:
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.INCOMPATIBLE,
                path=desc.path, source=desc.source, size_bytes=size,
                message="Batch scripts are not allowed as engine executables.",
            )
        actual_sha256: str | None = None
        if verify_hash:
            actual_sha256 = _sha256_file(desc.path)
            if desc.expected_sha256 and actual_sha256 != desc.expected_sha256.lower():
                return ResourceDiagnostic(
                    kind=desc.kind, name=desc.name, status=ResourceStatus.CORRUPTED,
                    path=desc.path, source=desc.source, expected_sha256=desc.expected_sha256,
                    actual_sha256=actual_sha256, size_bytes=size,
                    message="Engine binary SHA-256 mismatch.",
                )
        return ResourceDiagnostic(
            kind=desc.kind, name=desc.name, status=ResourceStatus.AVAILABLE,
            path=desc.path, source=desc.source, version=desc.version,
            expected_sha256=desc.expected_sha256, actual_sha256=actual_sha256,
            size_bytes=size, message="Engine ready.",
        )

    def check_puzzle_pack(self, *, verify_hash: bool = False) -> ResourceDiagnostic:
        desc = self.resolve_puzzle_pack()
        if desc.path is None:
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.NOT_CONFIGURED,
                source=desc.source, message="No puzzle pack configured.",
            )
        if not desc.path.is_dir():
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.NOT_FOUND,
                path=desc.path, source=desc.source, message=f"Puzzle pack directory not found: {desc.path}",
            )
        manifest_path = desc.path / "manifest.json"
        puzzles_path = desc.path / "puzzles.jsonl"
        if not manifest_path.is_file() or not puzzles_path.is_file():
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.CORRUPTED,
                path=desc.path, source=desc.source, message="Missing manifest.json or puzzles.jsonl.",
            )
        if _is_cloud_placeholder(puzzles_path):
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.UNREACHABLE,
                path=desc.path, source=desc.source, is_cloud_placeholder=True,
                message="puzzles.jsonl is an unhydrated cloud placeholder.",
            )
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.CORRUPTED,
                path=desc.path, source=desc.source, message=f"Invalid pack manifest.json: {exc}",
            )
        expected = desc.expected_sha256 or manifest.get("sha256")
        size = puzzles_path.stat().st_size
        actual_sha256: str | None = None
        if verify_hash:
            actual_sha256 = _sha256_file(puzzles_path)
            if expected and actual_sha256 != str(expected).lower():
                return ResourceDiagnostic(
                    kind=desc.kind, name=manifest.get("pack_id", desc.name),
                    status=ResourceStatus.CORRUPTED, path=desc.path, source=desc.source,
                    version=manifest.get("version"), expected_sha256=expected,
                    actual_sha256=actual_sha256, size_bytes=size,
                    message="puzzles.jsonl SHA-256 mismatch.",
                )
        return ResourceDiagnostic(
            kind=desc.kind, name=manifest.get("pack_id", desc.name),
            status=ResourceStatus.AVAILABLE, path=desc.path, source=desc.source,
            version=manifest.get("version"), expected_sha256=expected,
            actual_sha256=actual_sha256, size_bytes=size,
            message=f"Puzzle pack available ({manifest.get('count', '?')} puzzles).",
        )

    def check_ai_provider(self) -> ResourceDiagnostic:
        if not self._ai_enabled:
            return ResourceDiagnostic(
                kind=ResourceKind.AI_PROVIDER, name="lm-studio",
                status=ResourceStatus.DISABLED, source="disabled",
                message="Local AI provider is disabled.",
            )
        desc = self.resolve_ai_provider()
        if not desc.endpoint:
            return ResourceDiagnostic(
                kind=desc.kind, name=desc.name, status=ResourceStatus.NOT_CONFIGURED,
                source=desc.source, message="No local AI endpoint configured.",
            )
        return ResourceDiagnostic(
            kind=desc.kind, name=desc.name, status=ResourceStatus.AVAILABLE,
            endpoint=desc.endpoint, model=desc.model, source=desc.source,
            message="Local AI endpoint configured (network check deferred).",
        )

    def diagnostics(self, *, verify_hashes: bool = False) -> dict[str, ResourceDiagnostic]:
        return {
            "engine": self.check_engine(verify_hash=verify_hashes),
            "puzzle_pack": self.check_puzzle_pack(verify_hash=verify_hashes),
            "ai_provider": self.check_ai_provider(),
        }
