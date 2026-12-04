"""Verify the locally available, pinned release build inputs."""

# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections.abc import Mapping
from pathlib import Path
from pathlib import PureWindowsPath
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from chess_and_chains.puzzles.pack import PackError, read_pack

MANIFEST = REPO / "packaging" / "offline-resources.json"
RESOURCE_DIR_ENV = "CHESS_AND_CHAINS_BUILD_RESOURCES_DIR"


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def resolve_resource_dir(
    resource_dir: Path | None,
    manifest: dict,
    environ: Mapping[str, str] | None = None,
) -> Path:
    environment = os.environ if environ is None else environ
    configured = environment.get(RESOURCE_DIR_ENV)
    if resource_dir is not None:
        candidate = resource_dir.expanduser()
    elif configured:
        candidate = Path(configured).expanduser()
    else:
        candidate = Path(manifest["relative_build_root"])
    if not candidate.is_absolute():
        candidate = REPO / candidate
    return candidate.resolve()


def _is_local_source_archive_entry(name: str, contract: Mapping[str, object]) -> bool:
    commit_prefix = contract.get("local_only_source_archive_commit_prefix")
    archive_suffixes = contract.get("local_only_source_archive_suffixes", [])
    return (
        isinstance(commit_prefix, str)
        and bool(commit_prefix)
        and commit_prefix in name
        and isinstance(archive_suffixes, list)
        and any(name.lower().endswith(str(suffix).lower()) for suffix in archive_suffixes)
    )


def _is_local_only_checksum_entry(name: str, contract: Mapping[str, object]) -> bool:
    return (
        name in contract.get("local_only_checksum_entries", [])
        or _is_local_source_archive_entry(name, contract)
    )


def _resource_file(root: Path, name: str) -> Path:
    root_path = root.resolve(strict=True)
    path = root_path / name
    resolved = path.resolve(strict=True)
    if resolved.parent != root_path:
        raise ValueError(f"{name}: resource path resolves outside the resource directory")
    if not resolved.is_file():
        raise FileNotFoundError(f"{name}: checksum entry is not a regular file")
    return resolved


def read_sha256sums(
    root: Path,
    expected_names: set[str],
    resource_path_contract: Mapping[str, object] | None = None,
) -> dict[str, str]:
    sums_path = root / "SHA256SUMS.txt"
    if not sums_path.is_file():
        raise FileNotFoundError(f"SHA256SUMS.txt not found in resource directory {root}")

    contract = resource_path_contract or {}
    checksums: dict[str, str] = {}
    lines = sums_path.read_text(encoding="utf-8").splitlines()
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        fields = line.split(maxsplit=1)
        if len(fields) != 2:
            raise ValueError(f"SHA256SUMS.txt:{line_number}: expected SHA-256 and filename")
        digest, name = fields
        if name.startswith("*"):
            name = name[1:]
        if (
            not re.fullmatch(r"[0-9a-fA-F]{64}", digest)
            or not name
            or name in {".", ".."}
            or "/" in name
            or "\\" in name
            or ":" in name
            or "\0" in name
            or PureWindowsPath(name).is_absolute()
            or (
                name not in expected_names
                and not _is_local_only_checksum_entry(name, contract)
            )
        ):
            raise ValueError(f"SHA256SUMS.txt:{line_number}: invalid or unexpected entry")
        if name in checksums:
            raise ValueError(f"SHA256SUMS.txt:{line_number}: duplicate entry for {name}")
        checksums[name] = digest.lower()

    missing = expected_names - checksums.keys()
    if missing:
        raise ValueError(
            "SHA256SUMS.txt is missing manifest resources: " + ", ".join(sorted(missing))
        )
    local_archives = [
        name for name in checksums if _is_local_source_archive_entry(name, contract)
    ]
    if len(local_archives) > 1:
        raise ValueError("SHA256SUMS.txt may list at most one local historical source archive")
    return checksums


def verify_assets(
    root: Path,
    assets: dict,
    resource_path_contract: Mapping[str, object] | None = None,
) -> None:
    if not root.is_dir():
        raise FileNotFoundError(
            f"resource directory not found: {root}; set {RESOURCE_DIR_ENV} "
            "or pass a resource directory"
        )
    contract = (
        load_manifest()["resource_path_contract"]
        if resource_path_contract is None
        else resource_path_contract
    )
    checksums = read_sha256sums(root, set(assets), contract)
    root = root.resolve(strict=True)

    for name, listed_digest in checksums.items():
        if name in assets:
            continue
        path = _resource_file(root, name)
        with path.open("rb") as source:
            actual_digest = hashlib.file_digest(source, "sha256").hexdigest()
        if actual_digest != listed_digest:
            raise ValueError(f"{name}: SHA-256 does not match SHA256SUMS.txt")
        print(f"OK local-only {actual_digest}  {name}")

    for name, metadata in assets.items():
        path = _resource_file(root, name)
        if path.stat().st_size != metadata["bytes"]:
            raise ValueError(f"{name}: file size does not match the manifest")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != metadata["sha256"]:
            raise ValueError(f"{name}: SHA-256 does not match the manifest")
        if digest != checksums[name]:
            raise ValueError(f"{name}: SHA-256 does not match SHA256SUMS.txt")
        print(f"OK {digest}  {name}")


def verify(root: Path, manifest: dict | None = None) -> None:
    manifest = load_manifest() if manifest is None else manifest
    verify_assets(root, manifest["assets"], manifest["resource_path_contract"])
    expected = manifest["puzzle_pack"]
    with TemporaryDirectory() as temp, ZipFile(root / expected["asset"]) as archive:
        pack_root = Path(temp)
        for name in ("manifest.json", "puzzles.jsonl"):
            member = f"{expected['id']}/{name}"
            (pack_root / name).write_bytes(archive.read(member))
        pack = read_pack(pack_root, revalidate=True)
        if (
            pack.manifest.pack_id != expected["id"]
            or pack.manifest.version != expected["version"]
            or pack.manifest.demo
            or pack.manifest.min_rating != expected["minimum_rating"]
            or len(pack.puzzles) != expected["count"]
        ):
            raise ValueError("Unexpected product puzzle package metadata or count")
    print(f"OK {expected['id']}: {expected['count']} validated puzzles")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "resource_dir",
        nargs="?",
        type=Path,
        help=f"resource directory (overrides {RESOURCE_DIR_ENV})",
    )
    args = parser.parse_args()
    try:
        manifest = load_manifest()
        root = resolve_resource_dir(args.resource_dir, manifest)
        verify(root, manifest)
    except (OSError, ValueError, PackError, BadZipFile) as error:
        parser.exit(1, f"Resource verification failed: {error}\n")


if __name__ == "__main__":
    main()
