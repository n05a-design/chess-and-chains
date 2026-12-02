"""Verify the locally available, pinned release build inputs."""

# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from chess_and_chains.puzzles.pack import PackError, read_pack

MANIFEST = REPO / "packaging" / "offline-resources.json"


def verify(root: Path) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for name, metadata in manifest["assets"].items():
        path = root / name
        if path.stat().st_size != metadata["bytes"]:
            raise ValueError(f"{name}: file size does not match the manifest")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != metadata["sha256"]:
            raise ValueError(f"{name}: SHA-256 does not match the manifest")
        print(f"OK {digest}  {name}")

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
    parser.add_argument("resource_dir", type=Path)
    args = parser.parse_args()
    try:
        verify(args.resource_dir)
    except (OSError, ValueError, PackError) as error:
        parser.exit(1, f"Resource verification failed: {error}\n")


if __name__ == "__main__":
    main()
