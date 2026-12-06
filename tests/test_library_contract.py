"""Contract tests for the unified Library projection and its actions (application/library.py).

Covers query validation, all four entity kinds, metadata access and every
action branch for positions, repertoires and archived games. Each test uses
its own temporary SQLite profile.

SPDX-License-Identifier: MPL-2.0
"""
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.application.library import (  # noqa: E402
    LibraryAction,
    LibraryCapabilities,
    LibraryKind,
    LibraryQuery,
    LibraryRef,
    apply_library_action,
    library_metadata,
    query_unified_library,
    require_library_revision,
)
from chess_and_chains.chess import ChessGame, Color, INITIAL_FEN  # noqa: E402
from chess_and_chains.chess.positions import PositionDraft  # noqa: E402
from chess_and_chains.storage import Database, SessionConflict  # noqa: E402


class LibraryQueryValidationTests(unittest.TestCase):
    def test_invalid_queries_are_rejected(self):
        for kwargs, pattern in (
            ({"kinds": ()}, "at least one kind"),
            ({"sort_by": "random"}, "sort order"),
            ({"limit": 0}, "limit"),
            ({"limit": 201}, "limit"),
            ({"limit": True}, "limit"),
            ({"offset": -1}, "offset"),
            ({"snapshot": "abc"}, "snapshot"),
            ({"snapshot": "G" * 64}, "snapshot"),
            ({"text": "x" * 121}, "120"),
            ({"text": None}, "120"),
        ):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, pattern):
                LibraryQuery(**kwargs)

    def test_references_and_revisions(self):
        for entity_id in ("", "x" * 257, "a\x00b"):
            with self.subTest(entity_id=entity_id), self.assertRaisesRegex(ValueError, "reference"):
                LibraryRef(LibraryKind.GAME, entity_id)
        require_library_revision(None, 3)
        require_library_revision(3, 3)
        with self.assertRaises(SessionConflict):
            require_library_revision(2, 3)

    def test_capabilities_map_every_action(self):
        caps = LibraryCapabilities(True, True, False, True, False, True, False)
        self.assertEqual({action: caps.allows(action) for action in LibraryAction}, {
            LibraryAction.EDIT_METADATA: True, LibraryAction.DUPLICATE: False,
            LibraryAction.FAVORITE: True, LibraryAction.ARCHIVE: False,
            LibraryAction.DELETE: True, LibraryAction.EXPORT: False,
        })


class LibraryActionTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.db = self.enterContext(closing(Database.open(self.folder / "library.sqlite3")))

    def entry(self, kind, identity, **query):
        page = query_unified_library(self.db, LibraryQuery(kinds=(kind,), include_archived=True, **query))
        return next(item for item in page.entries if item.ref.entity_id == identity)

    def entries(self, **query):
        return query_unified_library(self.db, LibraryQuery(**query)).entries

    def test_position_actions_and_projection(self):
        valid = self.db.save_position(PositionDraft.from_fen(INITIAL_FEN), title="Opening", note="n", source="manual")
        draft = self.db.save_position(PositionDraft.empty(), title="Draft")
        valid_entry = self.entry(LibraryKind.POSITION, valid.position_id)
        draft_entry = self.entry(LibraryKind.POSITION, draft.position_id)
        self.assertEqual((valid_entry.status_tag, valid_entry.subtitle), ("ready", "valid · manual"))
        self.assertEqual((draft_entry.status_tag, draft_entry.title), ("draft", "Draft"))
        self.assertFalse(draft_entry.capabilities.can_export)
        self.assertFalse(valid_entry.capabilities.can_favorite)
        self.assertEqual(library_metadata(self.db, valid_entry), ("Opening", "n"))

        destination = self.folder / "opening.fen"
        apply_library_action(self.db, valid_entry, LibraryAction.EXPORT, destination=destination)
        self.assertIn(INITIAL_FEN.split()[0], destination.read_text(encoding="utf-8"))
        with self.assertRaisesRegex(ValueError, "Choose an export file"):
            apply_library_action(self.db, valid_entry, LibraryAction.EXPORT)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            apply_library_action(self.db, draft_entry, LibraryAction.FAVORITE)

        apply_library_action(self.db, valid_entry, LibraryAction.EDIT_METADATA, title="  Renamed  ", note="new")
        renamed = self.entry(LibraryKind.POSITION, valid.position_id)
        self.assertEqual(library_metadata(self.db, renamed), ("Renamed", "new"))
        with self.assertRaises(SessionConflict):
            apply_library_action(self.db, valid_entry, LibraryAction.ARCHIVE)   # stale revision

        apply_library_action(self.db, renamed, LibraryAction.DUPLICATE, title="Copy")
        apply_library_action(self.db, self.entry(LibraryKind.POSITION, valid.position_id), LibraryAction.ARCHIVE)
        self.assertTrue(self.entry(LibraryKind.POSITION, valid.position_id).archived)
        visible = [e.title for e in self.entries(kinds=(LibraryKind.POSITION,))]
        self.assertIn("Copy", visible)
        self.assertNotIn("Renamed", visible)

        archived = self.entry(LibraryKind.POSITION, valid.position_id)
        apply_library_action(self.db, archived, LibraryAction.DELETE)
        with self.assertRaisesRegex(KeyError, "no longer exists"):
            library_metadata(self.db, replace(archived, revision=None))

    def test_repertoire_actions(self):
        repertoire = self.db.repertoires.create("Italian", Color.WHITE)
        self.db.repertoires.save(repertoire)
        rid = repertoire.metadata.repertoire_id
        current = self.entry(LibraryKind.REPERTOIRE, rid)
        self.assertEqual(current.subtitle, "w · 0 edges")
        self.assertEqual(library_metadata(self.db, current)[0], "Italian")

        apply_library_action(self.db, current, LibraryAction.EDIT_METADATA, title="Italian Game", note="mainline")
        current = self.entry(LibraryKind.REPERTOIRE, rid)
        self.assertEqual(library_metadata(self.db, current), ("Italian Game", "mainline"))
        apply_library_action(self.db, current, LibraryAction.DUPLICATE, title="Italian copy")
        self.assertEqual(len(self.entries(kinds=(LibraryKind.REPERTOIRE,))), 2)

        destination = self.folder / "rep.pgn"
        apply_library_action(self.db, self.entry(LibraryKind.REPERTOIRE, rid), LibraryAction.EXPORT,
                             destination=destination)
        self.assertTrue(destination.exists())

        apply_library_action(self.db, self.entry(LibraryKind.REPERTOIRE, rid), LibraryAction.ARCHIVE)
        self.assertTrue(self.entry(LibraryKind.REPERTOIRE, rid).archived)
        self.assertEqual([e.title for e in self.entries(kinds=(LibraryKind.REPERTOIRE,))], ["Italian copy"])
        self.assertEqual(self.entries(kinds=(LibraryKind.REPERTOIRE,), favorites_only=True), ())
        apply_library_action(self.db, self.entry(LibraryKind.REPERTOIRE, rid), LibraryAction.DELETE)
        self.assertEqual(len(self.entries(kinds=(LibraryKind.REPERTOIRE,), include_archived=True)), 1)

    def test_game_actions_use_archive_labels(self):
        game = ChessGame()
        game.play_uci("e2e4")
        game.resign(Color.BLACK)
        game_id = self.db.save_game(game, mode="human-vs-human")
        identity = str(game_id)
        entry = self.entry(LibraryKind.GAME, identity)
        self.assertFalse(entry.capabilities.can_duplicate)
        with self.assertRaisesRegex(ValueError, "archive labels"):
            library_metadata(self.db, entry)
        with self.assertRaisesRegex(ValueError, "archive labels"):
            apply_library_action(self.db, entry, LibraryAction.EDIT_METADATA, title="x")

        apply_library_action(self.db, entry, LibraryAction.FAVORITE)
        with self.assertRaisesRegex(SessionConflict, "labels changed"):
            apply_library_action(self.db, entry, LibraryAction.FAVORITE)  # stale favorite flag
        favorite = self.entry(LibraryKind.GAME, identity)
        self.assertTrue(favorite.favorite)
        self.assertEqual([e.ref for e in self.entries(kinds=(LibraryKind.GAME,), favorites_only=True)],
                         [favorite.ref])

        destination = self.folder / "game.pgn"
        apply_library_action(self.db, favorite, LibraryAction.EXPORT, destination=destination)
        self.assertIn("1. e4", destination.read_text(encoding="utf-8"))
        apply_library_action(self.db, favorite, LibraryAction.DELETE)
        self.assertEqual(self.entries(kinds=(LibraryKind.GAME,)), ())

    def test_text_search_sort_and_pagination_across_kinds(self):
        self.db.save_position(PositionDraft.from_fen(INITIAL_FEN), title="Beta")
        self.db.studies.create("alpha study")
        repertoire = self.db.repertoires.create("Gamma", Color.BLACK)
        self.db.repertoires.save(repertoire)
        titles = [e.title for e in self.entries(sort_by="title_asc")]
        self.assertEqual(titles, ["alpha study", "Beta", "Gamma"])
        self.assertEqual([e.title for e in self.entries(text="gam")], ["Gamma"])
        self.assertEqual([e.title for e in self.entries(text="ALPHA")], ["alpha study"])
        first = query_unified_library(self.db, LibraryQuery(sort_by="title_asc", limit=2))
        self.assertTrue(first.has_more)
        second = query_unified_library(self.db, LibraryQuery(sort_by="title_asc", limit=2, offset=2,
                                                             snapshot=first.snapshot))
        self.assertEqual([e.title for e in second.entries], ["Gamma"])
        self.assertFalse(second.has_more)
        self.db.save_position(PositionDraft.empty(), title="Delta")
        with self.assertRaises(SessionConflict):
            query_unified_library(self.db, LibraryQuery(sort_by="title_asc", limit=2, offset=2,
                                                        snapshot=first.snapshot))


if __name__ == "__main__":
    unittest.main()
