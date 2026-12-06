"""Stage the platform offline bundle from the verified, pinned build resources.

The bundle is the exact directory that a product package embeds as
``offline/`` and that a source checkout discovers under
``build/offline-bundle/<platform-key>/``. It contains Stockfish 19, the
pinned NNUE, the ``lichess-core-20k`` pack, Stockfish license/source files and
``OFFLINE_RESOURCES_MANIFEST.json`` with SHA-256 values.

Steps: verify all pinned inputs (scripts/verify_offline_resources.py), extract
only the expected members into a temporary directory, revalidate the puzzle
pack, write the manifest and atomically replace the target directory. Nothing
is downloaded, uploaded or written outside the target directory.

Usage::

    python3 scripts/stage_offline_bundle.py [--platform macos-universal] [resource_dir]
"""

# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from chess_and_chains.puzzles.pack import PackError, read_pack  # noqa: E402
from chess_and_chains.resources.bundled import (  # noqa: E402
    BUNDLE_KIND,
    BUNDLE_MANIFEST,
    BUNDLE_SCHEMA,
    file_sha256,
    load_bundle,
    platform_key,
    verify_bundle,
)
import verify_offline_resources as resources  # noqa: E402

PLATFORMS = {
    "macos-universal": {"archive": "stockfish-macos-universal.tar.gz", "binary": "stockfish"},
    "windows-x86-64": {"archive": "stockfish-windows-x86-64-universal.zip", "binary": "stockfish.exe"},
}
LICENSE_NAMES = {"copying.txt", "copying", "license", "license.txt", "authors", "authors.txt", "readme.md"}
NNUE_NAME = "nn-1a298aa575a0.nnue"
SOURCE_ARCHIVE = "stockfish-sf_19-source.tar.gz"


def _members(archive_path: Path) -> list[tuple[str, int, callable]]:
    """Return (posix name, size, reader) for regular files in a tar or zip archive."""
    if archive_path.suffix == ".zip":
        archive = ZipFile(archive_path)
        return [(info.filename, info.file_size, lambda info=info: archive.read(info))
                for info in archive.infolist() if not info.is_dir()]
    archive = tarfile.open(archive_path, "r:gz")
    return [(member.name, member.size, lambda member=member: archive.extractfile(member).read())
            for member in archive.getmembers() if member.isfile()]


def _safe_name(name: str) -> PurePosixPath:
    pure = PurePosixPath(name)
    if pure.is_absolute() or ".." in pure.parts:
        raise ValueError(f"Unsafe archive member: {name}")
    return pure


def select_engine_member(members: list[tuple[str, int, callable]], binary: str) -> tuple[str, callable]:
    """Pick the single Stockfish executable: largest file named stockfish* that is not documentation."""
    candidates = []
    for name, size, reader in members:
        pure = _safe_name(name)
        base = pure.name.casefold()
        if not base.startswith("stockfish") or pure.suffix.casefold() in {".txt", ".md", ".nnue", ".html"}:
            continue
        if binary.endswith(".exe") and not base.endswith(".exe"):
            continue
        candidates.append((size, name, reader))
    if not candidates:
        raise ValueError("No Stockfish executable found in the archive.")
    candidates.sort(reverse=True)
    if len(candidates) > 1 and candidates[0][0] == candidates[1][0]:
        raise ValueError(f"Ambiguous Stockfish executables: {[c[1] for c in candidates[:3]]}")
    return candidates[0][1], candidates[0][2]


def stage(resource_dir: Path, key: str, target: Path, *, verify_inputs: bool = True) -> dict:
    manifest = resources.load_manifest()
    if verify_inputs:
        resources.verify(resource_dir, manifest)
    spec = PLATFORMS[key]
    expected_pack = manifest["puzzle_pack"]
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".stage-", dir=target.parent) as temp:
        out = Path(temp) / "bundle"
        engine_dir = out / "engine" / "stockfish"
        engine_dir.mkdir(parents=True)
        members = _members(resource_dir / spec["archive"])
        member_name, reader = select_engine_member(members, spec["binary"])
        binary = engine_dir / spec["binary"]
        binary.write_bytes(reader())
        binary.chmod(binary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        licenses = out / "licenses" / "stockfish"
        licenses.mkdir(parents=True)
        for name, _size, read in members:
            if _safe_name(name).name.casefold() in LICENSE_NAMES:
                (licenses / _safe_name(name).name).write_bytes(read())
        (out / "licenses" / "source").mkdir(parents=True)
        shutil.copy2(resource_dir / SOURCE_ARCHIVE, out / "licenses" / "source" / SOURCE_ARCHIVE)
        nnue = engine_dir / "nnue" / NNUE_NAME
        nnue.parent.mkdir()
        shutil.copy2(resource_dir / NNUE_NAME, nnue)
        pack_dir = out / "puzzles" / expected_pack["id"]
        pack_dir.mkdir(parents=True)
        with ZipFile(resource_dir / expected_pack["asset"]) as archive:
            for member in archive.namelist():
                pure = _safe_name(member)
                if len(pure.parts) == 2 and pure.parts[0] == expected_pack["id"] and not member.endswith("/"):
                    (pack_dir / pure.name).write_bytes(archive.read(member))
        pack = read_pack(pack_dir, revalidate=True)
        if pack.manifest.pack_id != expected_pack["id"] or len(pack.puzzles) != expected_pack["count"]:
            raise ValueError("Staged puzzle pack does not match the pinned resource manifest.")
        bundle_manifest = {
            "schema": BUNDLE_SCHEMA,
            "kind": BUNDLE_KIND,
            "platform": key,
            "resource_revision": manifest["resource_revision"],
            "engine": {
                "name": "Stockfish 19",
                "version": "19",
                "license": manifest["stockfish"]["license"],
                "executable": f"engine/stockfish/{spec['binary']}",
                "sha256": file_sha256(binary),
                "archive_member": member_name,
                "source_commit": manifest["stockfish"]["source_commit"],
                "nnue": f"engine/stockfish/nnue/{NNUE_NAME}",
                "nnue_sha256": file_sha256(nnue),
            },
            "puzzle_pack": {
                "id": expected_pack["id"],
                "version": expected_pack["version"],
                "count": expected_pack["count"],
                "license": expected_pack["license"],
                "directory": f"puzzles/{expected_pack['id']}",
                "puzzles_sha256": file_sha256(pack_dir / "puzzles.jsonl"),
            },
            "licenses": "licenses/",
            "runtime_dependency_on_cloud_storage": False,
        }
        (out / BUNDLE_MANIFEST).write_text(json.dumps(bundle_manifest, indent=2) + "\n", encoding="utf-8")
        problems = verify_bundle(load_bundle(out, platform_name="darwin" if key.startswith("macos") else "win32",
                                             machine="x86_64"), deep=True)
        if problems:
            raise ValueError("; ".join(problems))
        replace_directory(out, target)
    return bundle_manifest


def replace_directory(new: Path, target: Path) -> None:
    """Move the verified ``new`` bundle to ``target`` without losing the previous one.

    The previous bundle is parked next to the target and restored when the final
    rename fails, so a failed swap leaves the last working bundle in place. Once the
    new bundle is in place, a failing cleanup of the parked copy no longer matters.
    """
    if not target.exists():
        new.rename(target)
        return
    backup = target.with_name(target.name + ".previous")
    if backup.exists():
        shutil.rmtree(backup)
    target.rename(backup)
    try:
        new.rename(target)
    except BaseException as error:
        try:
            backup.rename(target)
        except OSError as restore_error:
            raise OSError(
                f"Replacing {target} failed ({error}); restoring the previous bundle also failed "
                f"({restore_error}). It is kept unchanged at {backup}."
            ) from error
        raise
    shutil.rmtree(backup, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("resource_dir", nargs="?", type=Path, help="verified build resource directory")
    parser.add_argument("--platform", choices=sorted(PLATFORMS), default=None,
                        help="bundle platform (default: this system)")
    parser.add_argument("--output", type=Path, default=None,
                        help="target directory (default: build/offline-bundle/<platform>)")
    args = parser.parse_args()
    key = args.platform or platform_key()
    if key not in PLATFORMS:
        parser.exit(2, f"No pinned Stockfish resource for platform {key!r}.\n")
    try:
        manifest = resources.load_manifest()
        root = resources.resolve_resource_dir(args.resource_dir, manifest)
        target = (args.output or REPO / "build" / "offline-bundle" / key).absolute()
        result = stage(root, key, target)
    except (OSError, ValueError, PackError, BadZipFile, tarfile.TarError) as error:
        parser.exit(1, f"Offline bundle staging failed: {error}\n")
    print(f"OK staged {key} bundle: {target}")
    print(f"   engine sha256 {result['engine']['sha256']}  ({result['engine']['archive_member']})")
    print(f"   puzzles {result['puzzle_pack']['count']}  sha256 {result['puzzle_pack']['puzzles_sha256']}")


if __name__ == "__main__":
    main()
