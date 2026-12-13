# SPDX-License-Identifier: MPL-2.0
"""Discover the offline resource bundle that ships with Chess & Chains.

The bundle contains Stockfish 19, its NNUE network and the curated
``lichess-core-20k`` puzzle pack. It is located relative to the running
program, never relative to the current working directory, and never through
cloud-storage or private development paths.

Discovery order (first existing manifest wins):

1. ``CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR`` – explicit override for isolated
   development or acceptance environments. An invalid override is reported
   and does not fall back silently to another bundle.
2. Frozen product package (PyInstaller): ``<_MEIPASS>/offline`` and, for a
   macOS ``.app``, ``Contents/Resources/offline`` next to the executable.
3. Source checkout: ``build/offline-bundle/<platform-key>`` below the
   repository root, as staged by ``scripts/stage_offline_bundle.py``.

This module is Tk-free and performs no network access.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform as _platform
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from threading import Event
from typing import Mapping

BUNDLE_MANIFEST = "OFFLINE_RESOURCES_MANIFEST.json"
BUNDLE_KIND = "chess-and-chains-offline-bundle"
BUNDLE_SCHEMA = 1
BUNDLE_DIRNAME = "offline"
ENV_OFFLINE_BUNDLE_DIR = "CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR"

_SHA256_HEX = frozenset("0123456789abcdef")


class BundleError(ValueError):
    """The offline bundle manifest or its files are invalid."""


def platform_key(platform_name: str | None = None, machine: str | None = None) -> str | None:
    """Return the bundle platform key for the running system, or ``None``."""
    name = platform_name or sys.platform
    arch = (machine if machine is not None else _platform.machine()).casefold()
    if name == "darwin":
        return "macos-universal"
    if name.startswith("win") and arch in {"amd64", "x86_64", "x64"}:
        return "windows-x86-64"
    if name.startswith("linux") and arch in {"x86_64", "amd64"}:
        return "linux-x86-64"
    return None


def is_product_package(frozen: bool | None = None) -> bool:
    """True when running from a frozen product package rather than source."""
    return bool(getattr(sys, "frozen", False) if frozen is None else frozen)


@dataclass(frozen=True, slots=True)
class BundledEngine:
    name: str
    version: str
    license_id: str
    executable: Path
    sha256: str
    nnue: Path | None = None
    nnue_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class BundledPuzzlePack:
    pack_id: str
    version: str
    count: int
    directory: Path
    puzzles_sha256: str


@dataclass(frozen=True, slots=True)
class OfflineBundle:
    root: Path
    source: str
    platform: str
    resource_revision: str
    engine: BundledEngine | None = None
    puzzle_pack: BundledPuzzlePack | None = None
    problems: tuple[str, ...] = field(default=())

    @property
    def usable(self) -> bool:
        return not self.problems and self.engine is not None and self.puzzle_pack is not None


@dataclass(frozen=True, slots=True)
class BundleLookup:
    """Result of discovery: a bundle, or the reasons why none was found."""

    bundle: OfflineBundle | None
    searched: tuple[tuple[str, Path], ...]
    error: str | None = None


def _sha256_text(value: object, label: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or not set(value.lower()) <= _SHA256_HEX:
        raise BundleError(f"{label} must be a SHA-256 hex digest.")
    return value.lower()


def _relative(root: Path, value: object, label: str) -> Path:
    if not isinstance(value, str) or not value or "\\" in value or "\0" in value:
        raise BundleError(f"{label} must be a relative POSIX path.")
    pure = PurePosixPath(value)
    if pure.is_absolute() or any(part in {"", ".", ".."} for part in pure.parts):
        raise BundleError(f"{label} must stay inside the bundle.")
    return root.joinpath(*pure.parts)


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BundleError(f"{label} must be a nonempty string.")
    return value


def load_bundle(root: Path, *, source: str = "explicit", platform_name: str | None = None,
                machine: str | None = None) -> OfflineBundle:
    """Parse ``root/OFFLINE_RESOURCES_MANIFEST.json`` without hashing large files."""
    root = Path(root).absolute()
    manifest_path = root / BUNDLE_MANIFEST
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise BundleError(f"{BUNDLE_MANIFEST} not found.") from error
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise BundleError(f"Cannot read {BUNDLE_MANIFEST}: {error}") from error
    if not isinstance(data, dict) or data.get("kind") != BUNDLE_KIND or data.get("schema") != BUNDLE_SCHEMA:
        raise BundleError("Unsupported offline bundle manifest.")
    key = platform_key(platform_name, machine)
    bundle_platform = _text(data.get("platform"), "platform")
    problems: list[str] = []
    if key is None or bundle_platform != key:
        problems.append(f"Bundle platform {bundle_platform!r} does not match this system ({key or 'unsupported'}).")
    engine_data = data.get("engine")
    pack_data = data.get("puzzle_pack")
    if not isinstance(engine_data, dict) or not isinstance(pack_data, dict):
        raise BundleError("The bundle must describe an engine and a puzzle pack.")
    nnue = engine_data.get("nnue")
    engine = BundledEngine(
        name=_text(engine_data.get("name"), "engine.name"),
        version=_text(engine_data.get("version"), "engine.version"),
        license_id=_text(engine_data.get("license"), "engine.license"),
        executable=_relative(root, engine_data.get("executable"), "engine.executable"),
        sha256=_sha256_text(engine_data.get("sha256"), "engine.sha256"),
        nnue=_relative(root, nnue, "engine.nnue") if nnue is not None else None,
        nnue_sha256=_sha256_text(engine_data.get("nnue_sha256"), "engine.nnue_sha256") if nnue is not None else None,
    )
    count = pack_data.get("count")
    if type(count) is not int or count <= 0:
        raise BundleError("puzzle_pack.count must be a positive integer.")
    pack = BundledPuzzlePack(
        pack_id=_text(pack_data.get("id"), "puzzle_pack.id"),
        version=_text(pack_data.get("version"), "puzzle_pack.version"),
        count=count,
        directory=_relative(root, pack_data.get("directory"), "puzzle_pack.directory"),
        puzzles_sha256=_sha256_text(pack_data.get("puzzles_sha256"), "puzzle_pack.puzzles_sha256"),
    )
    return OfflineBundle(
        root=root, source=source, platform=bundle_platform,
        resource_revision=_text(data.get("resource_revision"), "resource_revision"),
        engine=engine, puzzle_pack=pack, problems=tuple(problems),
    )


def _source_root(module_file: str | os.PathLike[str] | None = None) -> Path | None:
    """Repository root for a source checkout (``src/chess_and_chains/resources``)."""
    here = Path(module_file or __file__).resolve()
    try:
        repo = here.parents[3]
    except IndexError:
        return None
    if (repo / "src" / "chess_and_chains").is_dir() and (repo / "pyproject.toml").is_file():
        return repo
    return None


def bundle_candidates(
    *,
    environ: Mapping[str, str] | None = None,
    frozen: bool | None = None,
    meipass: str | None = None,
    executable: str | None = None,
    module_file: str | None = None,
    platform_name: str | None = None,
    machine: str | None = None,
) -> tuple[tuple[str, Path], ...]:
    """Ordered candidate directories. Only program-relative locations are used."""
    env = os.environ if environ is None else environ
    candidates: list[tuple[str, Path]] = []
    override = env.get(ENV_OFFLINE_BUNDLE_DIR)
    if override:
        return ((f"env:{ENV_OFFLINE_BUNDLE_DIR}", Path(override).expanduser()),)
    if is_product_package(frozen):
        base = meipass if meipass is not None else getattr(sys, "_MEIPASS", None)
        if base:
            candidates.append(("package", Path(base) / BUNDLE_DIRNAME))
        exe = Path(executable or sys.executable).resolve()
        # macOS: Chess & Chains.app/Contents/MacOS/<exe> -> Contents/Resources/offline
        candidates.append(("package", exe.parent.parent / "Resources" / BUNDLE_DIRNAME))
        candidates.append(("package", exe.parent / BUNDLE_DIRNAME))
    else:
        repo = _source_root(module_file)
        key = platform_key(platform_name, machine)
        if repo is not None and key is not None:
            candidates.append(("source", repo / "build" / "offline-bundle" / key))
    unique: list[tuple[str, Path]] = []
    seen: set[Path] = set()
    for origin, path in candidates:
        if path not in seen:
            seen.add(path)
            unique.append((origin, path))
    return tuple(unique)


def discover_bundle(**kwargs) -> BundleLookup:
    """Find the first candidate with a manifest. Never downloads or creates files."""
    platform_name = kwargs.get("platform_name")
    machine = kwargs.get("machine")
    searched = bundle_candidates(**kwargs)
    for origin, path in searched:
        if not (path / BUNDLE_MANIFEST).is_file():
            if origin.startswith("env:"):
                return BundleLookup(None, searched, f"{ENV_OFFLINE_BUNDLE_DIR} has no {BUNDLE_MANIFEST}.")
            continue
        try:
            return BundleLookup(load_bundle(path, source=origin, platform_name=platform_name, machine=machine), searched)
        except BundleError as error:
            return BundleLookup(None, searched, str(error))
    return BundleLookup(None, searched, None)


class BundleCancelled(Exception):
    """Cooperative cancellation; never return a partially computed digest."""


def file_sha256(path: Path, *, cancel_event: Event | None = None) -> str:
    digest = hashlib.sha256()
    if cancel_event is not None and cancel_event.is_set():
        raise BundleCancelled()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            if cancel_event is not None and cancel_event.is_set():
                raise BundleCancelled()
            digest.update(chunk)
    if cancel_event is not None and cancel_event.is_set():
        raise BundleCancelled()
    return digest.hexdigest()


def verify_bundle(bundle: OfflineBundle, *, deep: bool = False) -> tuple[str, ...]:
    """Return integrity problems. ``deep`` hashes every file (slow, worker thread only)."""
    problems = list(bundle.problems)
    engine, pack = bundle.engine, bundle.puzzle_pack
    checks: list[tuple[str, Path, str | None]] = []
    if engine is not None:
        checks.append(("engine", engine.executable, engine.sha256))
        if engine.nnue is None or engine.nnue_sha256 is None:
            problems.append("The bundled engine has no verified NNUE resource.")
        else:
            checks.append(("nnue", engine.nnue, engine.nnue_sha256))
    if pack is not None:
        checks.append(("puzzle manifest", pack.directory / "manifest.json", None))
        checks.append(("puzzles", pack.directory / "puzzles.jsonl", pack.puzzles_sha256))
    for label, path, expected in checks:
        try:
            info = path.stat()
        except OSError:
            problems.append(f"Missing bundled {label}: {path.name}")
            continue
        if not path.is_file() or info.st_size == 0:
            problems.append(f"Bundled {label} is empty or not a file: {path.name}")
            continue
        if label == "engine" and os.name != "nt" and not os.access(path, os.X_OK):
            problems.append("Bundled engine is not executable.")
        if deep and expected is not None:
            try:
                actual = file_sha256(path)
            except OSError as error:
                problems.append(f"Cannot read bundled {label}: {error}")
                continue
            if actual != expected:
                problems.append(f"Bundled {label} SHA-256 mismatch: {path.name}")
    return tuple(problems)
