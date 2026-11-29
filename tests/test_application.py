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


class ChainLifecycleAndMetadataTests(unittest.TestCase):
    def test_vr1_prerequisites_saved_before_completion_and_dag_checked(self):
        from chess_and_chains.application.learning import TrainingCatalog
        from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
        from chess_and_chains.puzzles.training import ChainKind, TrainingChain

        with TemporaryDirectory() as folder:
            root = Path(folder)
            with closing(Database.open(root / "db.sqlite")) as db:
                demo = load_demo_pack().puzzles
                k1 = PuzzleKey(DEMO_PACK_ID, demo[0].puzzle_id)
                k2 = PuzzleKey(DEMO_PACK_ID, demo[1].puzzle_id)
                now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
                chain_a = TrainingChain("chain-a", "chain.a", "chain.a.goal", (k1,), kind=ChainKind.CURATED, selected_at=now)
                chain_b = TrainingChain("chain-b", "chain.b", "chain.b.goal", (k2,), prerequisites=("chain-a",), kind=ChainKind.CURATED, selected_at=now)
                tasks = TrainingCatalog(db, PackLibrary(root / "packs")).resolve((k1, k2))

                db.save_training_chain(chain_a, tasks)
                db.save_training_chain(chain_b, tasks)
                self.assertEqual(db.chain_eligibility("chain-b").status, "blocked")
                self.assertEqual(db.chain_eligibility("chain-b").missing_prerequisites, ("chain-a",))

                with self.assertRaises(ValueError):
                    chain_b.open(tasks, completed_chains=db.completed_training_chains())

                # Unknown prerequisite rejected
                bad = TrainingChain("chain-bad", "c.bad", "c.bad.g", (k1,), prerequisites=("nonexistent",))
                with self.assertRaises(ValueError):
                    db.save_training_chain(bad, tasks)

                # Complete chain_a -> chain_b becomes eligible
                sess_a = chain_a.open(tasks, completed_chains=db.completed_training_chains())
                sess_a.start_next(now)
                for idx, mv in enumerate(tasks[k1].puzzle.solution):
                    if idx % 2 == 0:
                        sess_a.current.submit(mv)
                sess_a.finish_current(now)
                db.save_training_checkpoint(sess_a.checkpoint(), expected_revision=0, hint_stage=0, catalog=tasks)
                self.assertEqual(db.chain_eligibility("chain-b").status, "eligible")
                sess_b = chain_b.open(tasks, completed_chains=db.completed_training_chains())
                self.assertFalse(sess_b.exhausted)

    def test_vr2_transactional_abort_and_restart_and_vr5_metadata_edit(self):
        from chess_and_chains.application.learning import TrainingCatalog
        from chess_and_chains.chess import Move
        from chess_and_chains.chess.endgames import LOCAL_ENDGAME_FIXTURES, endgame_exercise
        from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
        from chess_and_chains.puzzles.training import AttemptStatus, ChainKind, TrainingChain

        with TemporaryDirectory() as folder:
            root = Path(folder)
            with closing(Database.open(root / "db.sqlite")) as db:
                demo = load_demo_pack().puzzles
                k1 = PuzzleKey(DEMO_PACK_ID, demo[0].puzzle_id)
                k2 = PuzzleKey(DEMO_PACK_ID, demo[1].puzzle_id)
                now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
                chain = TrainingChain("chain-abort", "c.ab", "c.ab.g", (k1, k2), kind=ChainKind.CURATED, selected_at=now)
                tasks = TrainingCatalog(db, PackLibrary(root / "packs")).resolve((k1, k2))
                db.save_training_chain(chain, tasks)

                sess = chain.open(tasks)
                sess.start_next(now)
                for idx, mv in enumerate(tasks[k1].puzzle.solution):
                    if idx % 2 == 0:
                        sess.current.submit(mv)
                sess.finish_current(now)
                sess.start_next(now)  # active 2nd task, ungraded
                cp = sess.checkpoint()
                rev = db.save_training_checkpoint(cp, expected_revision=0, hint_stage=0, catalog=tasks)

                db.abort_training_session("chain-abort", expected_revision=rev, session_id=cp.session_id, aborted_at=now)
                self.assertIsNone(db.load_training_checkpoint("chain-abort"))
                outcomes = db.training_session_outcomes(chain_id="chain-abort")
                self.assertEqual(len(outcomes), 1)
                self.assertEqual(outcomes[0].outcome, "aborted")
                attempts = db.training_attempts()
                self.assertEqual(attempts[-1].status, AttemptStatus.ABANDONED)

                # V-R5: metadata edit keeps revision and content_sha256
                item = next(x for x in LOCAL_ENDGAME_FIXTURES if x.endgame_id == "local-kpk-promotion-underpromo")
                ex = endgame_exercise(item)
                saved = db.save_personal_exercise(ex)
                db.edit_personal_exercise_details(saved.exercise_id, title="Updated Title", note="Updated Note", expected_title="", expected_note="")
                reloaded = db.personal_exercise(PuzzleKey.personal(saved.exercise_id, saved.revision))
                self.assertEqual(reloaded.title, "Updated Title")
                self.assertEqual(reloaded.exercise.content_sha256, saved.content_sha256)


class CohortAndHistoryTests(unittest.TestCase):
    def test_vr3_comparable_cohorts_and_vr4_custom_periods_with_chain_outcomes(self):
        from datetime import timedelta
        from chess_and_chains.application.learning_analytics import (
            LearningFilter,
            cohort_rating_band,
            cohort_weakness_profile,
            compare_custom_periods,
        )
        from chess_and_chains.puzzles.training import AttemptStatus, PuzzleSource, TrainingAttempt
        from chess_and_chains.storage.database import ChainSessionOutcome

        base = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
        personal_key = PuzzleKey.personal("a" * 64, 1)
        attempts = [
            # First attempt of cat:1 in previous window, repeat in current window
            TrainingAttempt("att-1", PuzzleKey("pack1", "p1"), base, AttemptStatus.SOLVED, themes=("fork",), rating=1399),
            TrainingAttempt("att-2", PuzzleKey("pack1", "p1"), base + timedelta(days=5), AttemptStatus.SOLVED, mistakes=1, themes=("fork",), rating=1399),
            # Personal unrated attempt
            TrainingAttempt("att-3", personal_key, base + timedelta(days=5), AttemptStatus.SOLVED, themes=("fork",)),
            # 1400 boundary
            TrainingAttempt("att-4", PuzzleKey("pack1", "p2"), base + timedelta(days=5), AttemptStatus.REVEALED, themes=("pin",), rating=1400),
        ]
        self.assertEqual(cohort_rating_band(attempts[0]), "1000-1399")
        self.assertEqual(cohort_rating_band(attempts[2]), "unrated")
        self.assertEqual(cohort_rating_band(attempts[3]), "1400-1799")

        cohorts = cohort_weakness_profile(attempts)
        sources = {c.cohort.source for c in cohorts}
        self.assertEqual(sources, {PuzzleSource.CATALOG, PuzzleSource.PERSONAL})

        outcomes = (
            ChainSessionOutcome("s1", "c1", "completed_passed", (base + timedelta(days=1)).isoformat(), 1),
            ChainSessionOutcome("s2", "c1", "aborted", (base + timedelta(days=5)).isoformat(), 0),
            ChainSessionOutcome("s3", "c2", "completed_not_passed", (base + timedelta(days=5)).isoformat(), 2),
        )
        comp = compare_custom_periods(
            attempts,
            previous_start=base,
            current_start=base + timedelta(days=4),
            current_end=base + timedelta(days=7),
            learning_filter=LearningFilter(source=PuzzleSource.CATALOG),
            outcomes=outcomes,
        )
        self.assertEqual(comp.previous.performance.first_tasks, 1)
        self.assertEqual(comp.current.performance.first_tasks, 1)  # p1 repeat is NOT counted as first task!
        self.assertEqual(comp.previous_chains.completed_passed, 1)
        self.assertEqual(comp.current_chains.aborted, 1)
        self.assertEqual(comp.current_chains.completed_not_passed, 1)


class CoreRulesHardeningTests(unittest.TestCase):
    def test_rules_edge_cases_and_clock_bounds(self):
        from chess_and_chains.chess import ChessGame, ChessRules, Color, GameStatus, Move, parse_fen
        from chess_and_chains.game.clock import GameClock, TimeControl

        rules = ChessRules()

        # 1. Capture-promotion
        promo_state = parse_fen("4k2r/6P1/8/8/8/8/8/4K3 w - - 0 1")
        cap_promo = Move.from_uci("g7h8q")
        self.assertIn(cap_promo, rules.legal_moves(promo_state))
        after_promo = rules.apply(promo_state, cap_promo)
        self.assertEqual(rules.to_fen(after_promo).split()[2], "-")

        # 2. Horizontal en-passant pin (white king a5, white pawn d5, black pawn e5, black rook h5)
        ep_pin = parse_fen("4k3/8/8/K2pP2r/8/8/8/8 w - d6 0 1")
        self.assertNotIn(Move.from_uci("e5d6"), rules.legal_moves(ep_pin))

        # 3. Castling rights cleared on rook capture on a1/h1/a8/h8
        rook_cap = parse_fen("r3k2r/8/8/8/8/8/1B6/R3K2R w KQkq - 0 1")
        after_rook_cap = rules.apply(rook_cap, Move.from_uci("b2h8"))
        self.assertEqual(rules.to_fen(after_rook_cap).split()[2], "KQq")

        # 4. Checkmate beats 50/75-move draw at halfmove_clock == 150
        mate_state = parse_fen("6k1/6Q1/6K1/8/8/8/8/8 b - - 150 100")
        self.assertEqual(ChessGame(mate_state).outcome().status, GameStatus.CHECKMATE)

        # 5. K+N vs K+N is NOT automatic insufficient material (mate is legally possible)
        kn_kn = parse_fen("4k3/8/8/8/8/8/4N3/4K2n w - - 0 1")
        self.assertFalse(rules.insufficient_material(kn_kn))

        # 6. GameClock non-negative and pause/increment safety
        clock = GameClock(TimeControl(60_000, 2_000), Color.WHITE)
        clock.resume(1_000_000_000)
        clock.pause(5_000_000_000)
        self.assertEqual(clock.reading(999_000_000_000).remaining_ns(Color.WHITE), 56_000_000_000)
        clock.resume(10_000_000_000)
        self.assertEqual(clock.reading(200_000_000_000).remaining_ns(Color.WHITE), 0)


class BentoIntegrationContractTests(unittest.TestCase):
    def test_neutral_application_dtos_and_bento_points_without_tk(self):
        from contextlib import closing
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from chess_and_chains.application.commands import ApplicationBus, CommandContext, CommandId
        from chess_and_chains.application.library import LibraryKind, LibraryQuery, query_unified_library
        from chess_and_chains.application.navigation import WorkspaceArea
        from chess_and_chains.application.study_tools import (
            BentoPointData,
            bento_points_for_opening_moves,
            build_position_summary,
        )
        from chess_and_chains.application.viewmodels import build_dashboard_view
        from chess_and_chains.chess import ChessGame
        from chess_and_chains.chess.openings import OpeningExplorerView, OpeningMoveStat
        from chess_and_chains.chess.positions import PositionDraft
        from chess_and_chains.storage import Database

        with TemporaryDirectory() as folder:
            with closing(Database.open(Path(folder) / "db.sqlite")) as db:
                db.save_game(ChessGame(), mode="human-vs-human")
                pos = db.save_position(PositionDraft.empty(), title="Bento Pos")
                summary = build_position_summary(pos)
                self.assertEqual(summary.title, "Bento Pos")
                self.assertFalse(summary.valid)

                page = query_unified_library(db, LibraryQuery())
                self.assertEqual(page.total_count, 2)
                self.assertTrue(all(item.capabilities.can_open for item in page.entries))

                dash = build_dashboard_view(db, active_game_label="Current Game")
                self.assertEqual(dash.recent_games.total_count, 1)
                self.assertEqual(dash.recent_positions.total_count, 1)

                bus = ApplicationBus()
                bus.register(CommandId.PLAY_NEW, lambda ctx, payload=None: {"ok": True})
                res_ok = bus.dispatch(CommandId.PLAY_NEW, CommandContext(confirmed=True))
                self.assertEqual(res_ok, {"ok": True})

        explorer = OpeningExplorerView(
            position_key="start",
            initial_fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            path_uci=(),
            source_filter="all",
            color_perspective="white",
            max_plies=16,
            played_denominator=3,
            total_matching_games=3,
            moves=(
                OpeningMoveStat("e2e4", "e4", "t1", 3, 2, 1, 0, 0, 1.0, 3, 0, (), ()),
                OpeningMoveStat("d2d4", "d4", "t2", 0, 0, 0, 0, 0, None, 0, 1, (), ()),
            ),
            opening_names=(),
            sources=(),
        )
        points = bento_points_for_opening_moves(explorer)
        self.assertEqual(points[0], BentoPointData("e2e4", "e4", 1.0, 3))
        self.assertIsNone(points[1].value)


class ProductIntegrityNegativeTests(unittest.TestCase):
    def test_navigation_command_and_analytics_negative_contracts(self):
        from datetime import timedelta
        from chess_and_chains.application.commands import ApplicationBus, CommandAvailability, CommandContext, CommandId, CommandStatus
        from chess_and_chains.application.learning_analytics import LearningFilter, compare_custom_periods
        from chess_and_chains.application.navigation import AppRoute, NavigationState, OpenIntent, WorkspaceArea
        from chess_and_chains.puzzles.training import PuzzleSource

        self.assertFalse(hasattr(OpenIntent, "EDIT"))
        route, used_fallback = AppRoute.decode("{bad-json")
        self.assertTrue(used_fallback)
        self.assertEqual(route.area, WorkspaceArea.PLAY)
        with self.assertRaises(ValueError):
            AppRoute(WorkspaceArea.POSITION, OpenIntent.EDIT_COPY, revision=0)

        nav = NavigationState()
        nav.open(AppRoute(WorkspaceArea.POSITION, OpenIntent.EDIT_COPY, entity_kind="position", entity_id="pos-1", revision=1))
        self.assertTrue(nav.invalidate_entity("position", "pos-1"))
        self.assertEqual(nav.current.area, WorkspaceArea.PLAY)
        self.assertEqual(nav.stale_notice, "position:pos-1")

        bus = ApplicationBus()
        unknown = bus.dispatch(CommandId.PLAY_NEW, CommandContext())
        self.assertEqual(unknown.status, CommandStatus.ERROR)
        bus.register(
            CommandId.STUDY_OPEN,
            lambda _ctx, _payload: None,
            availability=lambda _ctx, _payload: CommandAvailability(False, "no-profile", "save.unavailable"),
        )
        blocked = bus.dispatch(CommandId.STUDY_OPEN, CommandContext())
        self.assertEqual(blocked.status, CommandStatus.BLOCKED)
        self.assertEqual(blocked.error.reason_code, "no-profile")

        base = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
        empty_comp = compare_custom_periods(
            (),
            previous_start=base,
            current_start=base + timedelta(days=3),
            current_end=base + timedelta(days=6),
            learning_filter=LearningFilter(source=PuzzleSource.PERSONAL),
        )
        self.assertIsNone(empty_comp.current.performance.first_clean_rate)
        self.assertIsNone(empty_comp.current.performance.repeat_clean_rate)

    def test_strict_e2e_verifier_rejects_missing_assets(self):
        from pathlib import Path
        import sys
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        scripts_dir = str(Path(__file__).resolve().parents[1] / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import verify_application_integration as vai

        with TemporaryDirectory() as tmp:
            with patch.object(vai, "offline", return_value=None):
                with self.assertRaisesRegex(RuntimeError, "BLOCKED"):
                    vai.verify(Path(tmp), None, None, None, strict=True)
