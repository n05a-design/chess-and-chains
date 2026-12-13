# SPDX-License-Identifier: MPL-2.0
"""Native studies through the real TaskQueue and a temporary SQLite profile."""

from concurrent.futures import CancelledError
from contextlib import closing
import gc
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Event, enumerate as live_threads
import traceback
from unittest.mock import patch

from chess_and_chains.application.study_tools import load_study
from chess_and_chains.chess.studies import StudyGame, _cached_notation
from chess_and_chains.chess.study_pgn import parse_study_pgn
from chess_and_chains.storage import DataLayout, StorageError
from chess_and_chains.storage.profile_lock import acquire_profile_lock
from chess_and_chains.ui.app import ChessApp
from chess_and_chains.ui.study_dialog import StudyDialog
from scripts.benchmark_study_restore import make_study
from tests.test_app_integration import AppTestCase


class AsyncStudyTests(AppTestCase):
    def setUp(self):
        # The previous unittest case keeps its root reachable during its own
        # cleanup. Now that it has returned, collect those widget cycles on Tk's
        # thread before allocating a study tree on the worker, as launch() does.
        gc.collect()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.layout = DataLayout(Path(directory.name))
        errors = []
        self.addCleanup(self.assertEqual, errors, [])
        unraisable = patch.object(sys, "unraisablehook", lambda failure: errors.append(str(failure.exc_value)))
        unraisable.start()
        self.addCleanup(unraisable.stop)
        self.make_app(data_layout=self.layout)
        self.root.report_callback_exception = lambda *exc: errors.append("".join(traceback.format_exception(*exc)))
        self.repo = self.app.db.studies

    def create(self, title="Study", pgn="1. e4 (1. d4) e5 *"):
        games = parse_study_pgn(pgn).games
        study, ids = self.repo.create_from_import(title, games)
        return study, ids, games

    def wait_ready(self, editor, game_id, *, timeout=10.0):
        self.pump_until(lambda: editor.game is not None and editor._load_request is None, timeout=timeout)
        self.assertEqual(editor.game.game_id, game_id)

    def hold_worker(self, game_id):
        """Park a selected worker at delivery regardless of machine speed."""
        started, release, cancelled = Event(), Event(), Event()
        self.addCleanup(release.set)

        def gated(request, checkpoint):
            result = load_study(request, checkpoint)
            if request.game_id == game_id and not started.is_set():
                started.set()
                if not release.wait(5):
                    raise AssertionError("Study gate not released")
                try:
                    checkpoint()
                except CancelledError:
                    cancelled.set()
                    raise
            return result

        patcher = patch("chess_and_chains.ui.study_dialog.load_study", gated)
        patcher.start()
        self.addCleanup(patcher.stop)
        return started, release, cancelled

    def test_language_preview_keeps_the_queued_study_and_selected_node(self):
        workspace = self.app.open_study_workspace()
        editor = workspace.editor
        study, (game_id,), _ = self.create()
        started, release, cancelled = self.hold_worker(game_id)
        workspace.open_study(study.study_id, game_id=game_id)
        self.pump_until(started.is_set)
        request = editor._load_request
        self.app.apply_appearance(locale="de", persist=False)
        self.assertIs(editor._load_request, request)
        self.assertFalse(cancelled.is_set())
        self.assertEqual(editor.t.locale, "de")
        self.assertEqual(editor.cancel_load_button.cget("text"), self.app.t("study.load_cancel"))
        release.set()
        self.wait_ready(editor, game_id)
        node_id = editor.node_id
        revision = editor.study.revision
        route = self.app.navigation.current
        self.app.revert_appearance_preview()
        self.assertEqual((editor.game.game_id, editor.node_id, editor.study.revision), (game_id, node_id, revision))
        self.assertEqual(self.app.navigation.current, route)

    def test_large_study_shows_valid_board_before_full_tree_and_tk_remains_responsive(self):
        # Create the empty editor first. Its default open must not race the
        # explicit request or warm the notation cache before the gate is active.
        workspace = self.app.open_study_workspace()
        editor = workspace.editor
        game = make_study(3)
        self.assertEqual(len(game.nodes), 9323)
        study, (game_id,) = self.repo.create_from_import("Large study", (game,))
        _cached_notation.cache_clear()
        entered, release = Event(), Event()
        self.addCleanup(release.set)
        compute = StudyGame._compute_notation
        show_board = editor.board.set_position
        first_board = []

        def gated_compute(game):
            entered.set()
            if not release.wait(5):
                raise AssertionError("Validation gate not released")
            return compute(game)

        def observe_board(state, *args):
            show_board(state, *args)
            if state is not None and not first_board:
                first_board.append((editor._load_request is not None, editor.tree.exists(game.nodes[-1].node_id)))

        with (patch.object(StudyGame, "_compute_notation", gated_compute),
              patch.object(editor.board, "set_position", observe_board)):
            workspace.open_study(study.study_id, game_id=game_id, node_id=game.nodes[-1].node_id)
            self.pump_until(entered.is_set)
            heartbeat = Event()
            editor.scope.after(0, heartbeat.set)
            self.pump_until(heartbeat.is_set)
            self.assertIsNone(editor.game)
            self.assertIsNone(editor.board._state)
            self.assertEqual(editor.status.cget("text"), self.app.t("study.loading"))
            self.assertTrue(all("disabled" in button.state() for button in editor._game_controls))
            self.assertIsNone(self.repo.get(study.study_id).selected_node)
            release.set()
            # Coverage traces the cold validation of every branch. Responsive
            # Tk dispatch is asserted independently above.
            self.wait_ready(editor, game_id, timeout=45.0)

        self.assertEqual(first_board, [(True, False)])
        self.assertEqual(editor.node_id, game.nodes[-1].node_id)
        self.assertTrue(all(editor.tree.exists(node.node_id) for node in game.nodes))
        self.assertEqual(editor.tree.selection(), (editor.node_id,))
        self.assertEqual(self.repo.get(study.study_id).selected_node, editor.node_id)
        self.assertEqual(self.app.navigation.current.anchor, f"{game_id}/{editor.node_id}")

    def test_rapid_study_then_game_switch_keeps_only_last_selection(self):
        first, (game_a,), _ = self.create("A")
        second, (game_b, game_c), games = self.create("B", '[Event "One"]\n\n1. c4 *\n\n[Event "Two"]\n\n1. d4 d5 *')
        started, release, cancelled = self.hold_worker(game_a)
        editor = StudyDialog(self.app, study_id=first.study_id)
        self.assertTrue(started.wait(5))
        obsolete = editor._load_job
        editor.open_study(second.study_id, game_id=game_b)
        target = games[1].nodes[-1].node_id
        editor.open_study(second.study_id, game_id=game_c, node_id=target)
        release.set()
        self.wait_ready(editor, game_c)
        self.assertTrue(cancelled.is_set())
        self.assertEqual(obsolete.state, "cancelled")
        self.assertEqual(editor.node_id, target)
        self.assertIsNone(self.repo.get(first.study_id).selected_game)
        self.assertEqual(self.repo.get(second.study_id).selected_game, game_c)
        editor.window.destroy()

    def test_changed_revision_and_deleted_study_reject_delivered_snapshot(self):
        for delete in (False, True):
            with self.subTest(delete=delete):
                study, (game_id,), _ = self.create()
                started, release = Event(), Event()

                def gated(request, checkpoint):
                    result = load_study(request, checkpoint)
                    started.set()
                    if not release.wait(5):
                        raise AssertionError("Revision gate not released")
                    return result

                with patch("chess_and_chains.ui.study_dialog.load_study", gated):
                    editor = StudyDialog(self.app, study_id=study.study_id)
                    try:
                        self.assertTrue(started.wait(5))
                        if delete:
                            self.repo.delete(study)
                        else:
                            self.repo.update(study, title="Revised")
                    finally:
                        release.set()
                    self.pump_until(lambda: editor._load_request is None)
                    self.assertIsNone(editor.game)
                    self.assertEqual(editor.status.cget("text"), self.app.t("study.load_changed"))
                    if not delete:
                        self.assertIsNone(self.repo.get(study.study_id).selected_node)
                        editor.open_study(study.study_id, game_id=game_id)
                        self.wait_ready(editor, game_id)
                    editor.window.destroy()

    def test_workspace_switch_and_immediate_return_resume_exact_anchor(self):
        study, (game_id,), (game,) = self.create()
        anchor = game.nodes[-1].node_id
        started, release, cancelled = self.hold_worker(game_id)
        workspace = self.app.open_study_workspace(study.study_id, game_id=game_id, node_id=anchor)
        editor = workspace.editor
        self.assertTrue(started.wait(5))
        self.app.show_home()
        self.assertIsNone(editor._load_request)
        self.assertIsNone(editor.game)
        self.assertIsNone(self.repo.get(study.study_id).selected_node)
        self.assertEqual(self.app._desktop.current, "home")
        self.app.open_study_workspace()
        release.set()
        self.wait_ready(editor, game_id)
        self.assertTrue(cancelled.is_set())
        self.assertEqual(editor.node_id, anchor)

    def test_invalid_moves_and_sqlite_error_can_retry(self):
        study, (game_id,), (game,) = self.create()
        node = game.nodes[1]
        with closing(sqlite3.connect(self.layout.database)) as writer, writer:
            writer.execute("UPDATE study_nodes SET move='e2e5' WHERE game_id=? AND node_id=?", (game_id, node.node_id))
        editor = StudyDialog(self.app, study_id=study.study_id)
        self.pump_until(lambda: editor._load_request is None)
        self.assertIsNone(editor.game)
        self.assertIsNone(self.repo.get(study.study_id).selected_game)
        self.assertEqual(editor.status.cget("text"), self.app.t("study.load_failed"))
        with closing(sqlite3.connect(self.layout.database)) as writer, writer:
            writer.execute("UPDATE study_nodes SET move=? WHERE game_id=? AND node_id=?",
                           (node.move.to_uci(), game_id, node.node_id))
        with patch("chess_and_chains.storage.studies.sqlite3.connect", side_effect=sqlite3.OperationalError("locked")):
            editor._open_game()
            self.pump_until(lambda: editor._load_request is None)
        self.assertIsNone(editor.game)
        self.assertEqual(editor.status.cget("text"), self.app.t("study.load_failed"))
        editor._open_game()
        self.wait_ready(editor, game_id)
        editor.window.destroy()

    def test_close_reopen_restores_selection_and_annotations_using_one_worker(self):
        study, (game_id,), (game,) = self.create(
            pgn="1. e4 (1. d4 $1 {Queen pawn [%cal Gd2d4] [%csl Rd4]}) e5 *",
        )
        target = game.children()[game.root.node_id][1].node_id
        started, release, cancelled = self.hold_worker(game_id)
        editor = StudyDialog(self.app, study_id=study.study_id)
        self.assertTrue(started.wait(5))
        job = editor._load_job
        editor.window.destroy()
        release.set()
        self.pump_until(lambda: job.state == "cancelled")
        self.assertTrue(cancelled.is_set())
        queue = self.app._study_queue
        for index in range(3):
            editor = StudyDialog(self.app, study_id=study.study_id)
            if index == 0:
                editor.open_study(study.study_id, game_id=game_id, node_id=target)
                editor._flip_board()
            self.wait_ready(editor, game_id)
            self.assertIs(self.app._study_queue, queue)
            self.assertEqual(editor.node_id, target)
            self.assertIn("Queen pawn", editor.notes.cget("text"))
            self.assertIn("$1", editor.notes.cget("text"))
            self.assertEqual(len(editor.board._arrows), 1)
            self.assertEqual(len(editor.board._squares), 1)
            self.assertEqual(editor.board._orientation, "black" if index == 0 else "white")
            self.assertEqual(editor.tree.get_children(game.root.node_id),
                             tuple(node.node_id for node in game.children()[game.root.node_id]))
            editor.window.destroy()
            self.assertTrue(editor.scope.closed)
            self.assertIsNone(editor._load_callback)

    def test_native_loading_feedback_cancel_and_settings_after_navigation(self):
        study, (game_id,), (game,) = self.create()
        self.root.deiconify()
        workspace = self.app.open_study_workspace()
        editor = workspace.editor
        for width, height, theme, locale in ((860, 700, "light", "en"), (1280, 800, "dark", "de")):
            with self.subTest(size=(width, height), theme=theme, locale=locale):
                self.root.geometry(f"{width}x{height}")
                self.app.apply_appearance(theme_id=theme, locale=locale)
                self.app.open_study_workspace(study.study_id, game_id=game_id, node_id=game.nodes[-1].node_id)
                self.root.update_idletasks()
                # ttk may return a Tk screen distance instead of a Python int.
                labels = (editor.status, editor.notes)
                for label in labels:
                    label.configure(wraplength="2m")
                sidebar = editor.notes.master
                sidebar.event_generate("<Configure>", width=sidebar.winfo_width())
                for label in labels:
                    self.assertEqual(label.winfo_pixels(str(label.cget("wraplength"))), sidebar.winfo_width())
                self.assertTrue(editor.status.winfo_ismapped())
                self.assertEqual(editor.status.cget("text"), self.app.t("study.loading"))
                self.assertTrue(editor.cancel_load_button.winfo_ismapped())
                self.assertEqual(editor.cancel_load_button.cget("text"), self.app.t("study.load_cancel"))
                self.assertLessEqual(editor.cancel_load_button.winfo_rootx() + editor.cancel_load_button.winfo_width(),
                                     self.root.winfo_rootx() + self.root.winfo_width())
                editor.cancel_load_button.invoke()
                self.assertEqual(editor.status.cget("text"), self.app.t("study.load_cancelled"))
                self.assertIsNone(self.repo.get(study.study_id).selected_node)
                self.app.show_home()
                settings = self.app.open_settings("appearance")
                self.assertTrue(settings.dialog.winfo_exists())
                settings.close()
                self.app.open_study_workspace()
        editor._open_game(node_id=game.nodes[-1].node_id)
        self.wait_ready(editor, game_id)

    def test_shutdown_cancels_active_validation_and_releases_sqlite_and_profile(self):
        tree = make_study(3)
        study, (game_id,) = self.repo.create_from_import("Shutdown study", (tree,))
        _cached_notation.cache_clear()
        before = set(live_threads())
        started, release, cancelled = Event(), Event(), Event()
        compute = StudyGame._compute_notation

        def blocked(game):
            started.set()
            if not release.wait(5):
                raise AssertionError("Shutdown gate not released")
            try:
                return compute(game)
            except CancelledError:
                cancelled.set()
                raise

        with patch.object(StudyGame, "_compute_notation", blocked):
            self.app.open_study_workspace(study.study_id, game_id=game_id)
            try:
                self.assertTrue(started.wait(5))
                self.app.close()
                self.assertFalse(self.app._resources_released)
                with self.assertRaises(StorageError):
                    acquire_profile_lock(self.layout.root, exclusive=True)
            finally:
                release.set()
            timeout = self.root.after(5000, self.root.quit)
            self.root.mainloop()
            if not self.app._resources_released:
                self.root.after_cancel(timeout)
            self.assertTrue(self.app._resources_released)
        self.assertTrue(cancelled.is_set())
        with self.assertRaises(sqlite3.ProgrammingError):
            self.repo.get(study.study_id)
        self.assertFalse(any(t.name.startswith("glide-shell-task-") for t in set(live_threads()) - before))
        with closing(acquire_profile_lock(self.layout.root, exclusive=True)):
            with closing(sqlite3.connect(self.layout.database)) as reader:
                self.assertEqual(reader.execute("PRAGMA integrity_check").fetchone(), ("ok",))
        from tests.tk_support import create_root

        restarted = ChessApp(create_root(self), data_layout=self.layout)
        self.addCleanup(restarted.close)
        self.assertEqual(restarted.db.studies.get(study.study_id).title, "Shutdown study")
