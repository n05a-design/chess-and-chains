"""Tests for Application Command System, ViewModels, and Error Contracts (F25.1, F25.2, F25.6).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from chess_and_chains.application.commands import (
    ApplicationBus,
    CommandAvailability,
    CommandContext,
    CommandId,
    CommandResult,
    CommandStatus,
    ConfirmationPrompt,
)
from chess_and_chains.application.errors import (
    SHUTDOWN_SEQUENCE,
    ErrorCategory,
    RecoveryAction,
    map_exception,
)
from chess_and_chains.application.viewmodels import ViewStatus, build_dashboard_view
from chess_and_chains.chess import ChessGame, Color, FenError
from chess_and_chains.chess.positions import PositionDraft
from chess_and_chains.engines.bot import EngineConfigError
from chess_and_chains.engines.uci import UCIEngine
from chess_and_chains.puzzles.training import PuzzleKey
from chess_and_chains.storage import Database
from chess_and_chains.storage.studies import StudyConflict


class ApplicationCommandTests(unittest.TestCase):
    def test_headless_dispatch_unknown_availability_and_confirmation(self):
        bus = ApplicationBus()
        ctx = CommandContext(profile_id="local", entity_id="study:1", expected_revision=2)

        # Unregistered command
        unknown = bus.dispatch(CommandId.STUDY_OPEN, ctx)
        self.assertEqual(unknown.status, CommandStatus.ERROR)
        self.assertEqual(unknown.error.category, ErrorCategory.UNAVAILABLE_SOURCE)

        calls = []

        def confirm_handler(context: CommandContext, payload):
            if not context.confirmed:
                return CommandResult(
                    status=CommandStatus.NEEDS_CONFIRMATION,
                    command_id=CommandId.PROFILE_RESTORE,
                    confirmation=ConfirmationPrompt("confirm-restore", "restore.confirm", context.entity_id),
                )
            calls.append((context.entity_id, context.expected_revision))
            return CommandResult(status=CommandStatus.OK, command_id=CommandId.PROFILE_RESTORE, data=True)

        bus.register(
            CommandId.PROFILE_RESTORE,
            confirm_handler,
            availability=lambda c, _p: CommandAvailability(c.expected_revision == 2, "stale-rev", "error.conflict"),
        )

        # Needs confirmation -> no mutation
        pending = bus.dispatch(CommandId.PROFILE_RESTORE, ctx)
        self.assertEqual(pending.status, CommandStatus.NEEDS_CONFIRMATION)
        self.assertEqual(calls, [])

        # Blocked when stale revision
        blocked = bus.dispatch(CommandId.PROFILE_RESTORE, CommandContext(entity_id="study:1", expected_revision=1, confirmed=True))
        self.assertEqual(blocked.status, CommandStatus.BLOCKED)
        self.assertEqual(calls, [])

        # Confirmed with matching revision -> executes once
        ok = bus.dispatch(CommandId.PROFILE_RESTORE, CommandContext(entity_id="study:1", expected_revision=2, confirmed=True))
        self.assertEqual(ok.status, CommandStatus.OK)
        self.assertEqual(calls, [("study:1", 2)])


class ApplicationErrorTests(unittest.TestCase):
    def test_error_mapping_and_shutdown_order(self):
        conflict = map_exception(StudyConflict("stale"), entity_id="s1", expected_revision=3)
        self.assertEqual(conflict.category, ErrorCategory.CONFLICT)
        self.assertIn(RecoveryAction.RELOAD, conflict.recovery_actions)

        fen_err = map_exception(FenError("bad fen"))
        self.assertEqual(fen_err.category, ErrorCategory.INVALID_INPUT)

        eng_err = map_exception(EngineConfigError("missing"))
        self.assertEqual(eng_err.category, ErrorCategory.ENGINE_UNAVAILABLE)

        self.assertEqual(SHUTDOWN_SEQUENCE[0], "lock_actions")
        self.assertEqual(SHUTDOWN_SEQUENCE[-1], "destroy_ui")


class ApplicationViewModelTests(unittest.TestCase):
    def test_dashboard_view_empty_and_populated_without_uci(self):
        with TemporaryDirectory() as folder:
            with closing(Database.open(Path(folder) / "db.sqlite")) as db:
                now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
                with patch.object(UCIEngine, "_send", side_effect=AssertionError("UCI must not run for dashboard")):
                    empty_view = build_dashboard_view(db, as_of=now)
                    self.assertEqual(empty_view.recent_games.status, ViewStatus.EMPTY)
                    self.assertEqual(empty_view.notices[0].status, ViewStatus.EMPTY)
                    self.assertIsNone(empty_view.learning.overall.solve_rate)

                    db.save_game(ChessGame(), mode="human-vs-human")
                    db.save_position(PositionDraft.empty(), title="Entwurf")
                    db.studies.create("Studie 1")
                    db.repertoires.create("Rep 1", Color.WHITE)

                    pop_view = build_dashboard_view(db, as_of=now)
                    self.assertEqual(pop_view.recent_games.total_count, 1)
                    self.assertEqual(pop_view.recent_studies.total_count, 1)
                    self.assertEqual(pop_view.recent_positions.total_count, 1)
                    self.assertEqual(pop_view.recent_repertoires.total_count, 1)
                    self.assertEqual(pop_view.recent_positions.items[0].subtitle, "draft")


class NavigationAndLibraryTests(unittest.TestCase):
    def test_navigation_route_roundtrip_fallback_and_invalidation(self):
        from chess_and_chains.application.navigation import AppRoute, NavigationState, OpenIntent, WorkspaceArea

        route = AppRoute(WorkspaceArea.STUDY, OpenIntent.INSPECT, "study", "s1", "node-2", 3)
        decoded, fallback = AppRoute.decode(route.encode())
        self.assertFalse(fallback)
        self.assertEqual(decoded, route)

        bad, bad_fallback = AppRoute.decode("{not-json")
        self.assertTrue(bad_fallback)
        self.assertEqual(bad.area, WorkspaceArea.PLAY)

        nav = NavigationState()
        nav.open(route)
        self.assertTrue(nav.invalidate_entity("study", "s1"))
        self.assertEqual(nav.current.area, WorkspaceArea.PLAY)
        self.assertEqual(nav.stale_notice, "study:s1")

    def test_unified_library_queries_all_kinds_and_literal_wildcards(self):
        from chess_and_chains.application.library import LibraryKind, LibraryQuery, query_unified_library

        with TemporaryDirectory() as folder:
            with closing(Database.open(Path(folder) / "db.sqlite")) as db:
                db.save_game(ChessGame(), mode="human-vs-human")
                db.save_position(PositionDraft.empty(), title="100%_Match")
                db.studies.create("100%_Match")
                db.repertoires.create("Sicilian", Color.BLACK)

                all_page = query_unified_library(db, LibraryQuery(sort_by="title_asc", limit=2, offset=0))
                self.assertEqual(all_page.total_count, 4)
                self.assertEqual(len(all_page.entries), 2)
                self.assertTrue(all_page.has_more)

                page2 = query_unified_library(db, LibraryQuery(sort_by="title_asc", limit=2, offset=2))
                self.assertEqual(len(page2.entries), 2)
                self.assertFalse(page2.has_more)

                literal = query_unified_library(db, LibraryQuery(text="%_Match"))
                self.assertEqual(literal.total_count, 2)
                self.assertEqual({e.ref.kind for e in literal.entries}, {LibraryKind.POSITION, LibraryKind.STUDY})
