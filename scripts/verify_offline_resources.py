"""Verify the locally available, pinned release build inputs."""

# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections.abc import Mapping
from pathlib import Path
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


def read_sha256sums(root: Path, expected_names: set[str]) -> dict[str, str]:
    sums_path = root / "SHA256SUMS.txt"
    if not sums_path.is_file():
        raise FileNotFoundError(f"SHA256SUMS.txt not found in resource directory {root}")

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
            or "/" in name
            or "\\" in name
            or name not in expected_names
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
    return checksums


def verify_assets(root: Path, assets: dict) -> None:
    if not root.is_dir():
        raise FileNotFoundError(
            f"resource directory not found: {root}; set {RESOURCE_DIR_ENV} "
            "or pass a resource directory"
        )
    checksums = read_sha256sums(root, set(assets))
    for name, metadata in assets.items():
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(f"{name}: required resource is missing from {root}")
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
    verify_assets(root, manifest["assets"])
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
