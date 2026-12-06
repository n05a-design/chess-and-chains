"""Contract tests for offline puzzle packs (puzzles/pack.py).

Pins the manifest and record validation of ``read_pack``/``write_pack``, the
revision compatibility rule and the read-only library boundary. Every pack is
built from the bundled, project-authored demo positions in a temporary folder.

SPDX-License-Identifier: MPL-2.0
"""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.chess import Move  # noqa: E402
from chess_and_chains.puzzles import pack as pack_module  # noqa: E402
from chess_and_chains.puzzles.model import ValidationStatus  # noqa: E402
from chess_and_chains.puzzles.pack import (  # noqa: E402
    PACK_SCHEMA,
    PackError,
    PackLibrary,
    PuzzlePack,
    load_demo_pack,
    read_pack,
    write_pack,
)

DEMO = load_demo_pack()


def base_records():
    return [puzzle.to_record() for puzzle in DEMO.puzzles]


class PackCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.directory = self.root / "pack"

    def write_raw(self, records, **manifest_changes):
        """Write a pack by hand so that invalid records can reach the reader."""
        self.directory.mkdir(parents=True, exist_ok=True)
        lines = [(record if isinstance(record, bytes) else
                  (json.dumps(record, sort_keys=True) + "\n").encode()) for record in records]
        body = b"".join(lines)
        ratings = [r["rating"] for r in records if isinstance(r, dict) and type(r.get("rating")) is int]
        manifest = {
            "schema": PACK_SCHEMA, "pack_id": "test-pack", "version": "1", "count": len(records),
            "sha256": hashlib.sha256(body).hexdigest(), "min_rating": min(ratings, default=1000),
            "source": "unit test", "license_note": "MPL-2.0", "created_utc": "2026-12-05T00:00:00+00:00",
            "demo": False,
        }
        manifest.update(manifest_changes)
        (self.directory / "puzzles.jsonl").write_bytes(body)
        manifest_bytes = manifest if isinstance(manifest, bytes) else json.dumps(manifest).encode()
        (self.directory / "manifest.json").write_bytes(manifest_bytes)

    def assertPackError(self, pattern):
        with self.assertRaisesRegex(PackError, pattern):
            read_pack(self.directory)


class WritePackTests(PackCase):
    def test_roundtrip_and_report(self):
        manifest = write_pack(self.directory, DEMO.puzzles, pack_id="test-pack", version="1",
                              source="unit test", license_note="MPL-2.0")
        loaded = read_pack(self.directory)
        self.assertEqual(loaded.manifest, manifest)
        self.assertEqual([p.puzzle_id for p in loaded.puzzles], [p.puzzle_id for p in DEMO.puzzles])
        self.assertEqual(manifest.min_rating, min(p.rating for p in DEMO.puzzles))
        self.assertEqual(sorted(p.name for p in self.directory.iterdir()), ["manifest.json", "puzzles.jsonl"])
        unvalidated = read_pack(self.directory, revalidate=False)
        self.assertTrue(all(p.validation is ValidationStatus.UNVALIDATED for p in unvalidated.puzzles))

    def test_empty_pack_uses_published_minimum(self):
        manifest = write_pack(self.directory, (), pack_id="empty-pack", version="1", source="s", license_note="l")
        self.assertEqual((manifest.count, manifest.min_rating), (0, 1000))
        self.assertEqual(read_pack(self.directory).puzzles, ())

    def test_rejections(self):
        first = DEMO.puzzles[0]
        for puzzles, kwargs, pattern in (
            (DEMO.puzzles, {"pack_id": "Bad_ID"}, "Invalid pack id"),
            (DEMO.puzzles, {"pack_id": "x"}, "Invalid pack id"),
            (DEMO.puzzles, {"version": "\ud800"}, "text metadata"),
            ((replace(first, rating=999),), {}, "Rating >= 1000"),
            ((replace(first, validation=ValidationStatus.UNVALIDATED),), {}, "validated"),
            ((first, first), {}, "Duplicate"),
        ):
            options = dict(pack_id="test-pack", version="1", source="s", license_note="l") | kwargs
            with self.subTest(pattern=pattern), self.assertRaisesRegex(PackError, pattern):
                write_pack(self.directory, puzzles, **options)
        self.assertFalse((self.directory / "manifest.json").exists())

    def test_size_limits(self):
        with patch.object(pack_module, "_RECORD_LIMIT", 10), self.assertRaisesRegex(PackError, "size limit"):
            write_pack(self.directory, DEMO.puzzles, pack_id="test-pack", version="1", source="s", license_note="l")
        with patch.object(pack_module, "_MANIFEST_LIMIT", 10), self.assertRaisesRegex(PackError, "manifest size"):
            write_pack(self.directory, DEMO.puzzles, pack_id="test-pack", version="1", source="s", license_note="l")

    def test_failed_atomic_write_leaves_no_temporary_file(self):
        target = self.root / "out" / "file.json"
        with patch.object(pack_module.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                pack_module._atomic_write(target, b"{}")
        self.assertEqual(list(target.parent.iterdir()), [])


class ReadPackManifestTests(PackCase):
    def test_manifest_rejections(self):
        records = base_records()
        for changes, pattern in (
            ({"schema": 2}, "schema"),
            ({"schema": "1"}, "schema"),
            ({"pack_id": "BAD"}, "pack id"),
            ({"pack_id": 5}, "pack id"),
            ({"source": 5}, "text metadata"),
            ({"count": -1}, "count"),
            ({"count": "5"}, "count"),
            ({"min_rating": 999}, "count, minimum rating"),
            ({"demo": "no"}, "demo flag"),
            ({"count": 4}, "count does not match"),
            ({"min_rating": 1001}, "minimum rating does not match"),
            ({"sha256": "0" * 64}, "checksum"),
            ({"unexpected": 1}, "."),
        ):
            with self.subTest(changes=changes):
                self.write_raw(records, **changes)
                if "unexpected" in changes:
                    read_pack(self.directory)   # unknown keys are ignored
                else:
                    self.assertPackError(pattern)

    def test_manifest_must_be_complete_json_utf8(self):
        self.write_raw(base_records())
        manifest = self.directory / "manifest.json"
        manifest.write_text("{", encoding="utf-8")
        self.assertPackError("not JSON")
        manifest.write_text("[]", encoding="utf-8")
        self.assertPackError("schema")
        manifest.write_text(json.dumps({"schema": PACK_SCHEMA, "pack_id": "test-pack"}), encoding="utf-8")
        self.assertPackError("Incomplete")
        manifest.write_bytes(b"\xff\xfe")
        self.assertPackError("UTF-8")
        manifest.write_bytes(b" " * (64 * 1024 + 1))
        self.assertPackError("manifest size")
        manifest.unlink()
        self.assertPackError("Cannot read pack")


class ReadPackRecordTests(PackCase):
    def mutate(self, **changes):
        record = base_records()[0]
        for key, value in changes.items():
            if value is KeyError:
                record.pop(key)
            else:
                record[key] = value
        self.write_raw([record])

    def test_record_rejections(self):
        for changes, pattern in (
            ({"id": ""}, "non-empty text id"),
            ({"id": "  "}, "non-empty text id"),
            ({"id": 5}, "non-empty text id"),
            ({"moves": "a7a6 d1d8"}, "number of moves"),
            ({"moves": ["a7a6"]}, "number of moves"),
            ({"moves": ["a7a6", 5]}, "UCI moves"),
            ({"themes": "mate"}, "theme"),
            ({"opening_tags": [1]}, "opening tags"),
            ({"fen": ""}, "text for fen"),
            ({"game_url": 5}, "text for game_url"),
            ({"rating": "1000"}, "integer puzzle rating"),
            ({"rating_deviation": -1}, "rating_deviation"),
            ({"plays": True}, "plays"),
            ({"popularity": 101}, "popularity"),
            ({"moves": ["a7a6", "d1d8", "g8h8"]}, "."),
            ({"moves": ["a7a6", "d1h5"]}, "line 1 is invalid"),
        ):
            with self.subTest(changes=changes):
                self.mutate(**changes)
                self.assertPackError(pattern)

    def test_record_level_structure(self):
        for record, pattern in ((b"[1]\n", "non-empty text id"), (b"{\n", "line 1 is invalid"),
                                (b"\xff\n", "line 1 is invalid")):
            with self.subTest(record=record):
                self.write_raw([record])
                self.assertPackError(pattern)

    def test_rating_floor_and_duplicate_ids(self):
        record = base_records()[0]
        self.write_raw([dict(record, rating=999)], min_rating=1000)
        self.assertPackError("below the rating minimum")
        self.write_raw([record, record])
        self.assertPackError("Duplicate puzzle id")

    def test_oversized_record_is_rejected(self):
        with patch.object(pack_module, "_RECORD_LIMIT", 20):
            self.write_raw(base_records())
            self.assertPackError("size limit")


class RevisionCompatibilityTests(unittest.TestCase):
    def test_incompatible_ids(self):
        first, second, *rest = DEMO.puzzles
        newer = PuzzlePack(DEMO.manifest, (replace(first, fen=first.fen), *rest))
        self.assertEqual(DEMO.incompatible_puzzle_ids(newer), (second.puzzle_id,))
        changed = PuzzlePack(DEMO.manifest, (replace(first, solution=(Move.from_uci("d1d7"),)), second, *rest))
        self.assertEqual(DEMO.incompatible_puzzle_ids(changed), (first.puzzle_id,))
        self.assertEqual(DEMO.incompatible_puzzle_ids(DEMO), ())
        other = PuzzlePack(replace(DEMO.manifest, pack_id="other"), DEMO.puzzles)
        with self.assertRaisesRegex(PackError, "same pack id"):
            DEMO.incompatible_puzzle_ids(other)

    def test_equivalent_fen_spelling_is_compatible(self):
        first, *rest = DEMO.puzzles
        respelled = first.fen.replace(" - 0 1", " - 0 1 ")
        newer = PuzzlePack(DEMO.manifest, (replace(first, fen=respelled), *rest))
        self.assertEqual(DEMO.incompatible_puzzle_ids(newer), ())


class LibraryBoundaryTests(PackCase):
    def setUp(self):
        super().setUp()
        self.library = PackLibrary(self.root / "packs")

    def test_reserved_and_invalid_ids_are_refused(self):
        for pack_id in ("demo", "Bad", "../escape", 5):
            with self.subTest(pack_id=pack_id), self.assertRaisesRegex(PackError, "reserved|Invalid"):
                self.library.load(pack_id)

    def test_missing_library_lists_nothing(self):
        self.assertEqual(self.library.ids(), ())

    def test_install_load_and_reject_empty_or_mismatched(self):
        write_pack(self.directory, DEMO.puzzles, pack_id="test-pack", version="1", source="s", license_note="l")
        installed = self.library.install(self.directory)
        self.assertEqual(self.library.ids(), ("test-pack",))
        self.assertEqual(self.library.load("test-pack").manifest, installed.manifest)
        empty = self.root / "empty"
        write_pack(empty, (), pack_id="empty-pack", version="1", source="s", license_note="l")
        with self.assertRaisesRegex(PackError, "at least one puzzle"):
            self.library.install(empty)
        # A pack whose manifest id disagrees with its folder is refused on load.
        moved = self.library.directory / "renamed-pack"
        (self.library.directory / "test-pack").rename(moved)
        with self.assertRaisesRegex(PackError, "does not match its local folder"):
            self.library.load("renamed-pack")

    def test_install_revision_requires_installed_pack_and_new_version(self):
        write_pack(self.directory, DEMO.puzzles, pack_id="test-pack", version="1", source="s", license_note="l")
        with self.assertRaisesRegex(PackError, "not installed"):
            self.library.install_revision("test-pack", self.directory)
        self.library.install(self.directory)
        with self.assertRaisesRegex(PackError, "different version"):
            self.library.install_revision("test-pack", self.directory)
        other = self.root / "other"
        write_pack(other, DEMO.puzzles, pack_id="other-pack", version="2", source="s", license_note="l")
        with self.assertRaisesRegex(PackError, "selected non-empty pack"):
            self.library.install_revision("test-pack", other)
        revision = self.root / "revision"
        write_pack(revision, DEMO.puzzles[:-1], pack_id="test-pack", version="2", source="s", license_note="l")
        with self.assertRaisesRegex(PackError, "new pack id"):
            self.library.install_revision("test-pack", revision)
        compatible = self.root / "compatible"
        write_pack(compatible, DEMO.puzzles, pack_id="test-pack", version="3", source="s", license_note="l")
        indexed = self.library.install_revision("test-pack", compatible)
        self.assertEqual(indexed.manifest.version, "3")
        self.assertEqual(self.library.open_catalog("test-pack").manifest.version, "3")

    def test_corrupt_active_revision_pointer_is_reported(self):
        write_pack(self.directory, DEMO.puzzles, pack_id="test-pack", version="1", source="s", license_note="l")
        self.library.install(self.directory)
        cache = self.library._catalog_root("test-pack")
        cache.mkdir(parents=True, exist_ok=True)
        active = cache / "active.json"
        for payload, pattern in ((b'{"generation": "zz"}', "Invalid active"), (b"[]", "Cannot read active"),
                                 (b"{", "Cannot read active")):
            with self.subTest(payload=payload):
                active.write_bytes(payload)
                with self.assertRaisesRegex(PackError, pattern):
                    self.library.load("test-pack")


if __name__ == "__main__":
    unittest.main()
