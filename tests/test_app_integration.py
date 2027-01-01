"""Tk app integration: mock-bot vertical slice, non-blocking UI, puzzles, storage.

Runs a real Tk root (withdrawn). The bot is the project-owned mock UCI
engine in a subprocess; this is not a test against a real chess engine.
"""
from dataclasses import replace
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
import unittest
from contextlib import ExitStack, closing
from pathlib import Path
from tkinter import ttk
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from chess_and_chains import DISPLAY_VERSION  # noqa: E402
from chess_and_chains.chess import Color, DrawClaim, GameStatus, Move, Piece, PieceType, parse_square, to_fen  # noqa: E402
from chess_and_chains.engines.bot import EngineConfig, UCIBot  # noqa: E402
from chess_and_chains.engines.mock_engine import ENGINE_NAME  # noqa: E402
from chess_and_chains.game.clock import TimeControl  # noqa: E402
from chess_and_chains.game import BotStatus, GameSetup  # noqa: E402
from chess_and_chains.puzzles import load_demo_pack, write_pack  # noqa: E402
from chess_and_chains.storage import DataLayout, StorageError, load_settings, update_settings  # noqa: E402
from chess_and_chains.storage.profile_lock import acquire_profile_lock  # noqa: E402
from chess_and_chains.ui.app import ChessApp, EngineDialog  # noqa: E402
from chess_and_chains.ui.branding import brand_image  # noqa: E402
from chess_and_chains.ui.board import screen_cell  # noqa: E402
from chess_and_chains.ui.dialogs import PositionDialog  # noqa: E402
from chess_and_chains.ui.replay import ReplayDialog  # noqa: E402
from chess_and_chains.ui.text_board import TextBoardDialog  # noqa: E402
from chess_and_chains.ui.theme import RoundedButton  # noqa: E402
from chess_and_chains.ui.pieces import (  # noqa: E402
    PIECE_FALLBACK_SIZES,
    PIECE_FILE_NAMES,
    GeometricTestPieces,
    OwnerSvgPieces,
    validate_svg_piece_set,
)
from tests.tk_support import create_root  # noqa: E402


class PackTaskLifecycleTests(unittest.TestCase):
    def make_app(self):
        app = ChessApp.__new__(ChessApp)
        app._closed = False
        app._pack_loading = False
        app._pack_cancel_event = None
        app._pack_queue = Mock()
        app.puzzle_pack_button = Mock()
        app._set_pack_feedback = Mock()
        app.t = Mock(return_value="message")
        return app

    def test_only_accepted_task_owns_cancellation(self):
        app = self.make_app()
        accepted = threading.Event()
        rejected = threading.Event()
        app._pack_queue.submit.return_value = object()
        app._start_pack_task(Mock(), cancel_event=accepted)
        app._start_pack_task(Mock(), cancel_event=rejected)
        self.assertIs(app._pack_cancel_event, accepted)
        app._pack_loading = False
        app._pack_queue.submit.return_value = None
        app._start_pack_task(Mock(), cancel_event=rejected)
        self.assertIs(app._pack_cancel_event, accepted)

    def test_folder_chooser_does_not_replace_running_token(self):
        app = self.make_app()
        app.root = Mock()
        app._pack_library = Mock()
        accepted = threading.Event()
        app._pack_cancel_event = accepted
        app._pack_loading = True
        with patch("chess_and_chains.ui.app.filedialog.askdirectory", return_value="pack"):
            app._pick_pack_folder()
        self.assertIs(app._pack_cancel_event, accepted)
        app._pack_queue.submit.assert_not_called()

    def test_signal_before_app_initialization_is_not_lost(self):
        from chess_and_chains.ui import app as module

        host = Mock()
        instance = Mock()
        instance._closed = True
        handlers = {}

        def register(sig, handler):
            handlers[sig] = handler

        def run(build, *, mainloop):
            handlers[module.signal.SIGTERM](module.signal.SIGTERM, None)
            return build(Mock())

        host.run.side_effect = run
        with patch.object(module, "create_app_host", return_value=host), \
                patch.object(module, "ChessApp", return_value=instance), \
                patch.object(module, "discover_bundle"), \
                patch.object(module.signal, "signal", side_effect=register):
            module.launch(data_layout=Mock())
        instance.request_shutdown.assert_called_once()
        instance._start_shutdown_signal_poll.assert_called_once()

    def test_closed_callback_never_touches_widget(self):
        app = self.make_app()
        app._closed = True
        app._pack_cancel_event = threading.Event()
        app._finish_pack_task(RuntimeError("late callback"))
        app.puzzle_pack_button.configure.assert_not_called()
        self.assertIsNone(app._pack_cancel_event)


def mock_factory(delay_ms=0, mode="normal"):
    created = []

    def factory(preset, _settings):
        bot = UCIBot(EngineConfig.mock(mode, delay_ms=delay_ms), preset)
        created.append(bot)
        return bot

    factory.created = created
    return factory


def _png_size(name: str) -> tuple[int, int]:
    """Width/height of a generated brand PNG (aspect follows the current Logo 01 master)."""
    from chess_and_chains.ui.branding import asset_bytes

    header = asset_bytes(name)[16:24]
    return int.from_bytes(header[:4], "big"), int.from_bytes(header[4:], "big")


def _hex_rgb(value: str) -> tuple[int, int, int]:
    return (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))


class AppTestCase(unittest.TestCase):
    def make_app(self, *, tk_dpi=None, **kwargs):
        self.root = create_root(self)
        if tk_dpi is not None:
            original_scaling = self.root.tk.call("tk", "scaling")
            self.root.tk.call("tk", "scaling", tk_dpi / 72)
        kwargs.setdefault("locale", "en")
        self.app = ChessApp(self.root, **kwargs)
        self.addCleanup(self.app.close)
        if tk_dpi is not None:
            self.addCleanup(self.root.tk.call, "tk", "scaling", original_scaling)
        return self.app

    def pump_until(self, predicate, timeout=10.0):
        reached = False
        check_job = None

        def check():
            nonlocal reached, check_job
            check_job = None
            reached = bool(predicate())
            if reached:
                self.root.quit()
            else:
                # Self-reference is intentional; `del check` below breaks the cycle after the loop.
                check_job = self.root.after(5, check)  # noqa: F821

        stop_job = self.root.after(int(timeout * 1000), self.root.quit)
        check_job = self.root.after(0, check)
        try:
            self.root.mainloop()
        finally:
            self.root.after_cancel(stop_job)
            if check_job is not None:
                self.root.after_cancel(check_job)
            # Break the recursive callback's cycle while still on the Tk thread.
            del check
        self.assertTrue(reached, "condition not reached while pumping Tk events")

    def pump_for(self, seconds):
        deadline = time.monotonic() + seconds
        self.pump_until(lambda: time.monotonic() >= deadline, timeout=seconds + 1)

    def pump_idle(self, timeout=2.0):
        """Drain queued startup/redraw idle callbacks inside a bounded mainloop."""
        settled = False

        def mark_settled():
            nonlocal settled
            settled = True

        idle_job = self.root.after_idle(mark_settled)
        try:
            self.pump_until(lambda: settled, timeout=timeout)
        finally:
            if not settled:
                try:
                    self.root.after_cancel(idle_job)
                except tk.TclError:
                    pass


class NativeShutdownTests(AppTestCase):
    def test_incomplete_worker_preserves_profile_until_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            started = threading.Event()
            release = threading.Event()
            cancelled = threading.Event()
            errors = []
            app.root.report_callback_exception = lambda *exc: errors.append(exc)

            def blocked_worker():
                started.set()
                if not release.wait(5):
                    raise AssertionError("test worker was not released")

            app._start_pack_task(blocked_worker, cancel_event=cancelled)
            try:
                self.assertTrue(started.wait(5))
                app.close()
                app.close()
                self.assertTrue(cancelled.is_set())
                self.assertTrue(app.root.winfo_exists())
                self.assertFalse(app._resources_released)
                self.assertEqual(app.db.list_games(), [])
                with self.assertRaises(StorageError):
                    acquire_profile_lock(layout.root, exclusive=True)
                self.assertIsNone(app._pack_queue.submit(lambda: None))
            finally:
                release.set()
                self.wait_for_shutdown(app)
            self.assertEqual(errors, [])
            with self.assertRaises(sqlite3.ProgrammingError):
                app.db.list_games()
            with closing(acquire_profile_lock(layout.root, exclusive=True)):
                pass


    def wait_for_shutdown(self, app):
        deadline = time.monotonic() + 5.0
        while not app._resources_released and time.monotonic() < deadline:
            app.root.update()
            time.sleep(0.01)
        self.assertTrue(app._resources_released)

    def test_close_after_first_layout_leaves_no_tk_callback_errors(self):
        """Configure events of a mapped, laid-out window must not touch destroyed widgets.

        Found by the native Windows shutdown probe (Tk 9): the board selector
        reflow raised ``can't determine container window`` while the root was
        being destroyed. Only a window that has been laid out and mapped
        receives those events, so the app is pumped before it is closed.
        """
        errors = []
        with tempfile.TemporaryDirectory() as folder:
            app = self.make_app(data_layout=DataLayout(Path(folder)))
            app.root.report_callback_exception = lambda _kind, error, _tb: errors.append(str(error))
            self.pump_for(0.4)
            app.close()
            self.wait_for_shutdown(app)
        self.assertEqual(errors, [])

    def test_finished_pack_load_repaints_visible_start_page(self):
        """A pack swap updates visible resource status without rebuilding the entire Start page."""
        from chess_and_chains.application.home_dashboard import CatalogueState

        with tempfile.TemporaryDirectory() as folder:
            app = self.make_app(data_layout=DataLayout(Path(folder)))
            app.show_home()
            home = app._desktop.view("home")
            demo = app.pack
            catalogue = replace(demo, manifest=replace(demo.manifest, pack_id="test-catalogue", demo=False))
            self.assertIs(home.catalogue_state, CatalogueState.DEMO)
            with (patch.object(home, "refresh_resources", wraps=home.refresh_resources) as refresh_resources,
                  patch.object(home, "refresh", wraps=home.refresh) as full_refresh):
                app._finish_pack_task(catalogue)
                refresh_resources.assert_called_once_with()
                full_refresh.assert_not_called()
                self.assertIs(home.catalogue_state, CatalogueState.READY)
                self.assertEqual(home.device_rows["catalogue"][2].cget("text"), app.t("home.device.ready"))

                app.show_board()
                app._finish_pack_task(demo)
                refresh_resources.assert_called_once_with()
                self.assertIs(home.catalogue_state, CatalogueState.READY, "hidden Start page must not be refreshed")
            app.show_home()
            self.assertIs(home.catalogue_state, CatalogueState.DEMO)
            app.close()
            self.wait_for_shutdown(app)

    def test_three_app_roots_close_with_work_in_progress(self):
        from chess_and_chains.resources.bundled import BundleLookup
        from chess_and_chains.ui.app import launch

        errors = []

        def tk_error(error_type, error, _traceback):
            errors.append(f"{error_type.__name__}: {error}")

        def unraisable(details):
            errors.append(str(details.exc_value))

        with tempfile.TemporaryDirectory() as folder, \
                patch("chess_and_chains.ui.app.discover_bundle", return_value=BundleLookup(None, ())), \
                patch.object(sys, "unraisablehook", unraisable):
            for index in range(3):
                layout = DataLayout(Path(folder) / str(index))
                app = launch(mainloop=False, data_layout=layout)
                app.root.report_callback_exception = tk_error
                started = threading.Event()
                cancelled = threading.Event()
                pack = app.pack

                def work():
                    started.set()
                    if not cancelled.wait(5):
                        raise RuntimeError("Provisioning cancellation was not signalled")
                    return pack

                app._start_pack_task(work, cancel_event=cancelled)
                try:
                    self.assertTrue(started.wait(5))
                finally:
                    app.close()
                    self.wait_for_shutdown(app)
                self.assertTrue(cancelled.is_set())
                self.assertFalse(any(t.name.startswith("glide-shell-task-") for t in threading.enumerate()))
                with closing(sqlite3.connect(layout.database)) as db:
                    self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                del app
            self.assertEqual(errors, [])

    @unittest.skipUnless(sys.platform == "darwin", "Aqua Tk signal handling is macOS-specific")
    def test_sigterm_uses_host_shutdown_after_aqua_tk_starts(self):
        code = """
import os
import signal
from chess_and_chains.ui import app

create_host = app.create_app_host

def host_with_signal():
    host = create_host()
    host.on_ready = lambda root: root.after(0, os.kill, os.getpid(), signal.SIGTERM)
    return host

app.create_app_host = host_with_signal
instance = app.launch()
assert instance._resources_released
print("Host shutdown complete")
"""
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), CHESS_AND_CHAINS_DATA_DIR=folder)
            env.pop("CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR", None)
            completed = subprocess.run(
                [sys.executable, "-B", "-c", code], cwd=ROOT, env=env,
                capture_output=True, text=True, timeout=30, check=False,
            )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("Host shutdown complete", completed.stdout)


class PromotionUiTests(AppTestCase):
    def test_keyboard_promotion_counts_one_target_and_accepts_return(self):
        app = self.make_app(locale="de")
        app.controller.new_game(GameSetup(initial_fen="4k3/P7/8/8/8/8/8/4K3 w - - 0 1"))
        self.root.deiconify()
        self.root.update()
        app.board.focus_force()
        self.root.update()

        keys = ("Left",) * 4 + ("Up",) * 5 + ("Return",)
        for key in keys:
            app.board.event_generate(f"<{key}>")
        self.assertEqual(app.interaction_text.get(), "a7 ausgewählt · 1 legales Zielfeld")
        app.board.event_generate("<Up>")

        deadline = time.monotonic() + 5
        focused_rook = False
        pending = None

        def choose_rook():
            nonlocal focused_rook, pending
            pending = None
            dialog = next(child for child in self.root.winfo_children() if isinstance(child, tk.Toplevel))
            rook = next(child for child in dialog.winfo_children()
                        if isinstance(child, (tk.Button, RoundedButton)) and child.cget("text") == "Turm")
            if time.monotonic() >= deadline:
                dialog.destroy()
            elif not rook.winfo_viewable():
                pending = self.root.after(10, choose_rook)
            elif self.root.focus_get() is not rook:
                rook.focus_force()
                pending = self.root.after(10, choose_rook)
            else:
                focused_rook = True
                # Aqua can still be processing focus events from the new toplevel.
                rook.event_generate("<Return>", when="tail")
                pending = self.root.after(1000, dialog.destroy)

        pending = self.root.after(0, choose_rook)
        try:
            app.board.event_generate("<Return>")
        finally:
            if pending is not None:
                self.root.after_cancel(pending)
        self.assertTrue(focused_rook, "the mapped promotion button never received keyboard focus")
        self.assertEqual(app.game.moves, [Move.from_uci("a7a8r")])

    def test_promotion_choice_does_not_apply_to_a_replaced_game(self):
        app = self.make_app(locale="en")
        setup = GameSetup(initial_fen="4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
        app.controller.new_game(setup)
        choices = tuple(move for move in app.board._legal_moves if move.from_square == parse_square("a7"))
        self.assertEqual(len(choices), 4)
        selected = []

        def replace_and_select():
            dialog = app.promotion_dialog
            app.controller.new_game(setup)
            dialog.promotion_buttons["Rook"].invoke()
            selected.append(True)

        self.root.after(0, replace_and_select)
        app._on_move_requested(choices)
        self.assertEqual(selected, [True])
        self.assertEqual(app.game.moves, [])

    def test_promotion_dialog_applies_a_legal_underpromotion(self):
        app = self.make_app()
        app.controller.new_game(GameSetup(initial_fen="4k3/P7/8/8/8/8/8/4K3 w - - 0 1"))
        choices = tuple(move for move in app.board._legal_moves if move.from_square == parse_square("a7"))
        invoked = []

        def choose_rook():
            dialog = next(child for child in self.root.winfo_children() if isinstance(child, tk.Toplevel))
            try:
                rook = next(child for child in dialog.winfo_children()
                            if isinstance(child, (tk.Button, RoundedButton)) and child.cget("text") == "Rook")
                rook.invoke()
                invoked.append(True)
            finally:
                if dialog.winfo_exists():
                    dialog.destroy()

        self.root.after(0, choose_rook)
        app._on_move_requested(choices)
        self.assertTrue(invoked)
        self.assertEqual(app.game.moves, [Move.from_uci("a7a8r")])
        self.assertEqual(app.controller.view().san_moves, ("a8=R+",))
        app._undo()
        self.assertEqual(app.game.moves, [])
        app._redo()
        self.assertEqual(app.game.moves, [Move.from_uci("a7a8r")])


class DrawClaimTests(AppTestCase):
    def test_dead_position_ends_game_and_disables_move_entry(self):
        app = self.make_app(locale="de")
        app.controller.new_game(GameSetup(initial_fen="8/8/8/8/8/8/1rk5/K7 b - - 0 1"))
        app._play_move(Move.from_uci("b2a2"))
        self.assertEqual(app.panel_text.get(), "Remis durch tote Stellung")
        self.assertEqual(app.board._legal_moves, ())
        self.assertEqual(app.resign_button.cget("state"), tk.DISABLED)
        app._undo()
        self.assertEqual(app.panel_text.get(), "Schwarz am Zug")
        self.assertIn(Move.from_uci("b2a2"), app.board._legal_moves)

    def test_claim_by_declared_move_preserves_position_and_supports_undo(self):
        app = self.make_app()
        for uci in ("g1f3", "g8f6", "f3g1", "f6g8", "g1f3", "g8f6", "f3g1"):
            app._play_move(Move.from_uci(uci))
        before = app.game.state
        self.assertFalse(app.game.outcome().claimable_draws)
        self.assertEqual(app.claim_button.cget("state"), tk.NORMAL)
        with patch.object(app, "_choose_item", return_value=0) as chooser:
            app.claim_button.invoke()
        self.assertEqual(chooser.call_args.args[1], ["Threefold repetition by declaring Ng8"])
        self.assertIs(app.game.state, before)
        self.assertEqual(len(app.game.moves), 7)
        self.assertEqual(app.game.outcome().status, GameStatus.DRAW_CLAIMED)
        app._undo()
        self.assertEqual(app.game.outcome().status, GameStatus.ACTIVE)
        app._redo()
        self.assertEqual(app.game.outcome().status, GameStatus.DRAW_CLAIMED)


class BotVerticalSliceTests(AppTestCase):
    def test_default_product_path_does_not_start_mock_without_development_selection(self):
        app = self.make_app()
        app.mode_var.set("human-vs-bot-white")
        with patch("chess_and_chains.ui.app.resolve_engine_config", return_value=(EngineConfig.mock(), None)):
            app._new_game()
            self.assertIsNotNone(app.interaction_text.get())
            self.assertIsNone(app.controller.provider)
            dialog = EngineDialog(app)
            dialog.use_mock()
            app._new_game()
        self.assertTrue(app.settings.development_mock)
        self.assertTrue(app.controller.provider.is_mock)

    def test_closing_engine_dialog_cancels_pending_tk_poll(self):
        app = self.make_app()
        dialog = EngineDialog(app)
        with patch.object(EngineConfig, "from_path", return_value=EngineConfig.mock()):
            with patch("chess_and_chains.ui.app.threading.Thread"):
                dialog.test()
        pending = dialog._probe_job
        self.assertIsNotNone(pending)
        dialog.window.destroy()
        self.assertIsNone(dialog._probe_job)
        with self.assertRaises(tk.TclError):
            self.root.tk.call("after", "info", pending)

    def test_engine_dialog_reports_readiness_and_handles_exit_after_uciok(self):
        app = self.make_app()
        for mode, expected in (("normal", ENGINE_NAME), ("crash-on-ready", "Engine test failed")):
            with self.subTest(mode=mode):
                dialog = EngineDialog(app)
                with patch("chess_and_chains.ui.app.EngineConfig") as dialog_config:
                    # Replace the entry's executable choice without patching the registry worker.
                    dialog_config.from_path.return_value = EngineConfig.mock(mode)
                    dialog.test()
                self.assertEqual(dialog.test_button.cget("state"), tk.DISABLED)
                self.pump_until(lambda: dialog.test_button.cget("state") == tk.NORMAL)
                self.assertIn(expected, dialog.status_var.get())
                dialog.window.destroy()
        self.assertIsNone(app.settings.engine_path)

    def test_user_move_bot_reply_and_ui_update(self):
        factory = mock_factory()
        app = self.make_app(provider_factory=factory)
        app.start_game("human-vs-bot-white")
        self.assertIn("YOU PLAY WHITE", app.header_mode_text.get())
        self.assertIn("MOCK", app.header_mode_text.get())
        app._play_move(Move.from_uci("e2e4"))
        self.pump_until(lambda: len(app.game.moves) == 2)
        view = app.controller.view()
        self.assertTrue(view.human_to_move)
        self.assertEqual(app.move_list.size(), 1)
        self.assertIn("e4", app.move_list.get(0))
        self.assertIn("not a real chess AI", app.bot_text.get())
        # Board shows the bot's move and only domain-legal moves for the human.
        self.assertEqual(app.board._state, app.game.state)
        self.assertTrue(all(m in app.game.rules.legal_moves(app.game.state) for m in app.board._legal_moves))

    def test_tk_event_loop_keeps_running_while_bot_thinks(self):
        app = self.make_app(provider_factory=mock_factory(delay_ms=600))
        app.start_game("human-vs-bot-white")
        # Drain queued startup idle callbacks (initial layout / button draw) inside
        # the bounded mainloop rather than calling unbounded root.update(), which can
        # stall indefinitely on macOS Aqua Tk 8.6 with a withdrawn root.
        self.pump_idle(timeout=2.0)
        self.assertEqual(app.board._state, app.game.state)
        self.assertTrue(app.controller.view().human_to_move)

        start = time.monotonic()
        app._play_move(Move.from_uci("d2d4"))
        self.assertLess(time.monotonic() - start, 0.3, "human move must return before the bot answers")
        self.assertEqual(app.controller.view().bot_status, BotStatus.THINKING)
        self.assertIn("thinking", app.bot_text.get())
        self.assertEqual(app.board._legal_moves, (), "board is locked while the bot thinks")
        thinking_gaps: list[float] = []
        reply_gap: float | None = None
        last = time.monotonic()

        def bot_replied():
            nonlocal last, reply_gap
            now = time.monotonic()
            gap = now - last
            last = now
            done = len(app.game.moves) == 2
            if done:
                reply_gap = gap
            else:
                thinking_gaps.append(gap)
            return done

        self.pump_until(bot_replied)
        self.assertGreaterEqual(len(thinking_gaps), 10, "Tk loop must keep ticking while bot thinks")
        self.assertLess(
            max(thinking_gaps),
            0.25,
            f"Tk loop stalled while engine computed (max_thinking={max(thinking_gaps):.3f}s, "
            f"reply_gap={reply_gap:.3f}s, ticks={len(thinking_gaps)})",
        )
        self.assertIsNotNone(reply_gap)
        assert reply_gap is not None
        self.assertLess(
            reply_gap,
            0.25,
            f"Tk loop stalled while adopting bot reply (reply_gap={reply_gap:.3f}s, "
            f"max_thinking={max(thinking_gaps):.3f}s, ticks={len(thinking_gaps)})",
        )

        redraw_start = time.monotonic()
        self.pump_idle(timeout=2.0)
        redraw_elapsed = time.monotonic() - redraw_start
        self.assertLess(
            redraw_elapsed,
            0.25,
            f"Post-reply redraw stalled Tk idle settlement (redraw={redraw_elapsed:.3f}s)",
        )
        view = app.controller.view()
        self.assertEqual(view.bot_status, BotStatus.IDLE)
        self.assertTrue(view.human_to_move)
        self.assertEqual(app.board._state, app.game.state)
        self.assertTrue(bool(app.board._legal_moves), "board must be unlocked after bot reply")

    def test_bot_plays_white_and_board_orients_for_black(self):
        app = self.make_app(provider_factory=mock_factory())
        app.start_game("human-vs-bot-black")
        self.assertEqual(app.orientation, "black")
        self.pump_until(lambda: len(app.game.moves) == 1)
        self.assertEqual(app.game.state.turn, Color.BLACK)

    def test_undo_during_thinking_and_new_game_discards_stale_move(self):
        app = self.make_app(provider_factory=mock_factory(delay_ms=400))
        app.start_game("human-vs-bot-white")
        app._play_move(Move.from_uci("e2e4"))
        app._undo()
        self.assertEqual(app.game.moves, [])
        app.start_game("human-vs-human")
        self.pump_for(0.8)
        self.assertEqual(app.game.moves, [])
        self.assertIn("TWO PLAYERS", app.header_mode_text.get())

    def test_engine_crash_shows_error_and_retry_button(self):
        app = self.make_app(provider_factory=mock_factory(mode="crash"))
        app.start_game("human-vs-bot-white")
        app._play_move(Move.from_uci("e2e4"))
        self.pump_until(lambda: app.controller.view().bot_status is BotStatus.ERROR)
        self.assertIn("Bot problem", app.bot_text.get())
        self.assertEqual(app.retry_bot_button.cget("state"), tk.NORMAL)
        self.assertEqual(len(app.game.moves), 1)

    def test_close_terminates_engine_process(self):
        factory = mock_factory(delay_ms=3000)
        app = self.make_app(provider_factory=factory)
        app.start_game("human-vs-bot-black")
        self.pump_until(lambda: factory.created and factory.created[0]._engine is not None
                        and factory.created[0]._engine.running)
        engine = factory.created[0]._engine
        start = time.monotonic()
        app.close()
        self.assertLess(time.monotonic() - start, 3.0)
        self.assertFalse(engine.running)

    def test_resign_ends_game(self):
        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=True):
            app._resign()
        self.assertIs(app.game.outcome().status, GameStatus.RESIGNED)
        self.assertIn("wins by resignation", app.panel_text.get())

    def test_resigning_to_lone_king_displays_draw(self):
        app = self.make_app()
        app.controller.new_game(GameSetup(initial_fen="4k3/8/8/8/8/8/4P3/4K3 b - - 0 1"))
        app._play_move(Move.from_uci("e8d7"))
        with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=True):
            app.resign_button.invoke()
        self.assertIn("Draw after resignation", app.panel_text.get())
        self.assertTrue(app._current_pgn().endswith("1/2-1/2"))

    def test_resigning_a_rook_to_a_lone_bishop_names_the_real_reason(self):
        app = self.make_app()
        app.controller.new_game(GameSetup(initial_fen="4k3/8/8/2b5/8/8/8/R3K3 b - - 0 1"))
        app._play_move(Move.from_uci("c5e7"))
        with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=True):
            app.resign_button.invoke()
        self.assertIn("Draw after resignation. The opponent cannot checkmate.", app.panel_text.get())


class CapturedMaterialUiTests(AppTestCase):
    def setUp(self) -> None:
        self.make_app(locale="de")

    def test_14_app_material_bars_initial_state(self) -> None:
        """Beide Materialanzeigen sind im Brettbereich initial vorhanden und leer."""
        self.assertTrue(hasattr(self.app, "top_material_bar"))
        self.assertTrue(hasattr(self.app, "bottom_material_bar"))
        self.assertEqual(self.app.top_material_bar.player_color, Color.BLACK)
        self.assertEqual(self.app.bottom_material_bar.player_color, Color.WHITE)
        top_mat = self.app.top_material_bar.material
        bot_mat = self.app.bottom_material_bar.material
        self.assertIsNotNone(top_mat)
        self.assertIsNotNone(bot_mat)
        assert top_mat is not None and bot_mat is not None
        self.assertEqual(top_mat.captures, ())
        self.assertEqual(bot_mat.captures, ())
        self.assertIsNone(top_mat.advantage)
        self.assertIsNone(bot_mat.advantage)

    def test_15_app_material_bars_capture_and_orientation_flip(self) -> None:
        """Schlagzug und Brettdrehung: Anzeigen tauschen ihre Positionen exakt."""
        # 1. e4 d5 2. exd5
        self.app.controller.play_human(Move.from_uci("e2e4"))
        self.app.controller.play_human(Move.from_uci("d7d5"))
        self.app.controller.play_human(Move.from_uci("e4d5"))
        self.root.update_idletasks()

        # Normal orientation ("white"):
        # top = Black (0 captures, no advantage)
        # bottom = White (captured black pawn, +1 advantage)
        self.assertEqual(self.app.top_material_bar.player_color, Color.BLACK)
        self.assertEqual(self.app.bottom_material_bar.player_color, Color.WHITE)
        self.assertIsNone(self.app.top_material_bar.material.advantage)
        self.assertEqual(self.app.bottom_material_bar.material.advantage, 1)
        self.assertEqual(len(self.app.bottom_material_bar.material.captures), 1)

        # Flip board
        self.app._flip_board()
        self.root.update_idletasks()
        self.assertEqual(self.app.orientation, "black")
        # In black orientation:
        # top = White (captured black pawn, +1 advantage)
        # bottom = Black (0 captures, no advantage)
        self.assertEqual(self.app.top_material_bar.player_color, Color.WHITE)
        self.assertEqual(self.app.bottom_material_bar.player_color, Color.BLACK)
        self.assertEqual(self.app.top_material_bar.material.advantage, 1)
        self.assertIsNone(self.app.bottom_material_bar.material.advantage)

        # Flip back
        self.app._flip_board()
        self.root.update_idletasks()
        self.assertEqual(self.app.top_material_bar.player_color, Color.BLACK)
        self.assertEqual(self.app.bottom_material_bar.player_color, Color.WHITE)

    def test_16_app_material_undo_and_redo(self) -> None:
        """Undo und Redo im GUI aktualisieren die Materialanzeigen."""
        self.app.controller.play_human(Move.from_uci("e2e4"))
        self.app.controller.play_human(Move.from_uci("d7d5"))
        self.app.controller.play_human(Move.from_uci("e4d5"))
        self.root.update_idletasks()

        self.assertEqual(self.app.bottom_material_bar.material.advantage, 1)

        # Undo
        self.app.controller.undo()
        self.root.update_idletasks()
        self.assertIsNone(self.app.bottom_material_bar.material.advantage)
        self.assertEqual(self.app.bottom_material_bar.material.captures, ())

        # Redo
        self.app.controller.redo()
        self.root.update_idletasks()
        self.assertEqual(self.app.bottom_material_bar.material.advantage, 1)
        self.assertEqual(len(self.app.bottom_material_bar.material.captures), 1)

    def test_17_replay_dialog_material_tracking(self) -> None:
        """ReplayDialog zeigt den Materialstand an jedem Zugschritt."""
        self.app.controller.play_human(Move.from_uci("e2e4"))
        self.app.controller.play_human(Move.from_uci("d7d5"))
        self.app.controller.play_human(Move.from_uci("e4d5"))

        dialog = ReplayDialog(
            self.app.root,
            self.app.game,
            self.app.t,
            self.app._board_artwork,
            self.app.board.renderer,
            self.app.orientation,
            theme=self.app.theme,
        )
        try:
            # At start (index 0)
            dialog.show(0)
            self.assertIsNone(dialog.bottom_material_bar.material.advantage)
            self.assertEqual(dialog.bottom_material_bar.material.captures, ())

            # At index 3 (after exd5)
            dialog.show(3)
            self.assertEqual(dialog.bottom_material_bar.material.advantage, 1)
            self.assertEqual(len(dialog.bottom_material_bar.material.captures), 1)
        finally:
            dialog.destroy()


class SessionRecoveryUiTests(AppTestCase):
    def test_game_menu_draw_offer_requires_opponent_confirmation(self):
        app = self.make_app(locale="de")
        with patch("chess_and_chains.ui.app.messagebox.askyesno", side_effect=(False, True)) as ask:
            app._offer_draw()
            ask.assert_not_called()
            app._play_move(Move.from_uci("e2e4"))
            app._play_move(Move.from_uci("e7e5"))
            app._offer_draw()
            self.assertIs(app.game.outcome().status, GameStatus.ACTIVE)
            self.assertIn("Schwarz", ask.call_args.args[1])
            app._offer_draw()
        self.assertEqual(app.panel_text.get(), "Remis durch Vereinbarung.")

    def test_autosave_conflict_keeps_both_lines_after_local_archive_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            app.start_game("human-vs-human")
            app._play_move(Move.from_uci("e2e4"))
            with type(app.db).open(layout.database) as other:
                base, newer = other.load_session()
                newer.play_uci("e7e5")
                other.compare_and_save_session(replace(base, timeline=newer.timeline()), other.session_payload())
            app._play_move(Move.from_uci("d7d5"))
            self.assertTrue(app._session_conflict)
            with patch("chess_and_chains.ui.app.messagebox.askyesnocancel", return_value=None):
                app._resume_session()
            self.assertEqual(app.game.moves[-1], Move.from_uci("d7d5"))
            with patch("chess_and_chains.ui.app.messagebox.askyesnocancel", return_value=True):
                app._resume_session()
            self.assertFalse(app._session_conflict)
            self.assertEqual(app.game.moves[-1], Move.from_uci("e7e5"))
            game_id, *_ = app.db.list_games()[0]
            self.assertEqual(app.db.load_game(game_id).moves[-1], Move.from_uci("d7d5"))
            app.close()

    def test_replacing_unavailable_engine_requires_confirmation_and_archives_history(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            registrations = []
            for seed in (1, 2):
                fixture = EngineConfig.mock(seed=seed)
                profile = app.engine_registry.register(
                    fixture.command[0], arguments=fixture.command[1:], display_name=f"Fixture {seed}", origin="fixture",
                )
                registrations.append((profile.engine_id, app.engine_registry.probe(profile.engine_id).reference()))
            first, replacement = registrations
            app._store_settings(engine_profile_id=first[0])
            app.start_game("human-vs-bot-white", time_control=TimeControl(60_000))
            app._play_move(Move.from_uci("e2e4"))
            self.pump_until(lambda: len(app.game.moves) == 2)
            app.engine_registry.remove(first[0])
            app._store_settings(engine_profile_id=replacement[0])
            app.close()

            resumed = self.make_app(data_layout=layout)
            self.assertTrue(resumed._session_blocked)
            with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=False):
                resumed._resume_session()
            self.assertEqual(resumed.db.load_session()[0].engine_ref, first[1])
            with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=True):
                resumed._resume_session()
            saved = resumed.db.load_game(resumed._save_game())
            change, = saved.session_snapshot.engine_changes
            self.assertEqual(saved.session_snapshot.engine_provenance.engine_id, replacement[0])
            self.assertEqual(change.previous_engine.engine_id, first[0])
            self.assertTrue(change.previous_engine.effective_options)
            self.assertEqual((change.previous, change.replacement, change.ply), (first[1], replacement[1], 2))
            self.assertEqual(saved.bot_color, "b")
            self.assertFalse(resumed.controller.view().clock_running)
            resumed.close()

    def test_confirmed_discard_remains_inactive_after_reopening(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            app._play_move(Move.from_uci("e2e4"))
            with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=True):
                app._discard_session()
            self.assertEqual(app.db.load_session()[0].session_phase.value, "discarded")
            self.assertEqual(app.game.moves, [])
            app.close()
            reopened = self.make_app(data_layout=layout)
            self.assertEqual(reopened.game.moves, [])
            self.assertEqual(reopened.db.load_session()[0].session_phase.value, "discarded")
            reopened.close()

    def test_registry_profile_restarts_timed_bot_session_with_same_reference(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            fixture = EngineConfig.mock()
            profile = app.engine_registry.register(fixture.command[0], arguments=fixture.command[1:], origin="fixture")
            checked = app.engine_registry.probe(profile.engine_id)
            app._store_settings(engine_profile_id=profile.engine_id)
            app.start_game("human-vs-bot-white", time_control=TimeControl(60_000, 2000))
            app._play_move(Move.from_uci("e2e4"))
            self.pump_until(lambda: len(app.game.moves) == 2)
            app.close()

            reopened = self.make_app(data_layout=layout)
            self.assertEqual(reopened.db.load_session()[0].engine_ref, checked.reference())
            self.assertEqual(reopened.controller.setup.bot_color, Color.BLACK)
            self.assertFalse(reopened.controller.view().clock_running)
            self.assertEqual(len(reopened.game.moves), 2)
            reopened.close()

    def test_startup_resumes_autosave_with_redo_without_library_entry(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            app.start_game("human-vs-human")
            app._play_move(Move.from_uci("e2e4"))
            app._play_move(Move.from_uci("e7e5"))
            app._undo()
            self.assertEqual(app.db.list_games(), [])
            app.close()

            resumed = self.make_app(data_layout=layout)
            self.assertEqual(resumed.game.moves, [Move.from_uci("e2e4")])
            self.assertTrue(resumed.controller.view().can_redo)
            resumed._redo()
            self.assertEqual(resumed.game.moves, [Move.from_uci("e2e4"), Move.from_uci("e7e5")])
            resumed.close()


    def test_bot_resume_preserves_color_and_does_not_fall_back_to_other_engine(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            factory = mock_factory()
            app = self.make_app(data_layout=layout, provider_factory=factory)
            app.start_game("human-vs-bot-black")
            self.pump_until(lambda: len(app.game.moves) == 1)
            app.close()
            with type(app.db).open(layout.database) as db:
                saved, _ = db.load_session()
                self.assertEqual(saved.session_phase.value, "interrupted")

            # The app refuses the mismatched identity, then permits an explicit retry.
            resumed = self.make_app(data_layout=layout, provider_factory=factory)
            self.assertEqual(resumed.controller.setup.bot_color, Color.WHITE)
            self.assertEqual(resumed.orientation, "black")
            self.assertEqual(resumed.db.load_session()[0], saved)
            self.assertEqual(resumed.game.timeline().moves, saved.timeline.moves)
            resumed.close()
            with patch.object(ChessApp, "_engine_reference", return_value="other engine"):
                blocked = self.make_app(data_layout=layout, provider_factory=factory)
            self.assertTrue(blocked._session_blocked)
            self.assertEqual(blocked.game.moves, [])
            self.assertEqual(blocked.db.load_session()[0], saved)
            blocked._resume_session()
            self.assertFalse(blocked._session_blocked)
            self.assertEqual(blocked.controller.setup.bot_color, Color.WHITE)
            blocked.close()

    def test_library_continues_saved_bot_game_without_mutating_saved_record(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            factory = mock_factory()
            app = self.make_app(data_layout=layout, provider_factory=factory)
            app.start_game("human-vs-bot-white")
            before = app.db.load_game(app._save_game())
            app.start_game("human-vs-human")
            app._continue_saved_game(before)
            self.assertEqual(app.controller.setup.bot_color, Color.BLACK)
            self.assertEqual(app.db.load_game(before.id), before)
            app.close()


    def test_custom_clock_rejects_invalid_input_then_starts_with_entered_values(self):
        app = self.make_app()

        def fill_dialog(_root, dialog):
            frame, = dialog.winfo_children()
            initial, increment = [widget for widget in frame.winfo_children() if isinstance(widget, ttk.Entry)]
            start, _cancel = [widget for widget in frame.winfo_children() if isinstance(widget, ttk.Button)]
            initial.delete(0, "end")
            initial.insert(0, "0")
            start.invoke()
            self.assertTrue(dialog.winfo_exists())
            self.assertIsNone(app.controller.setup.time_control)
            initial.delete(0, "end")
            initial.insert(0, "42")
            increment.delete(0, "end")
            increment.insert(0, "7")
            start.invoke()

        with patch.object(app, "_choose_item", side_effect=lambda _title, labels, _confirm: len(labels) - 1), patch(
            "chess_and_chains.ui.dialogs.modal_session.wait_modal", side_effect=fill_dialog,
        ):
            app._new_timed_game()
        self.assertEqual(app.controller.setup.time_control, TimeControl(42_000, 7000))
        self.assertTrue(app.controller.view().clock_running)

    def test_timeout_updates_native_status_and_archives_pgn_termination(self):
        with tempfile.TemporaryDirectory() as folder:
            app = self.make_app(data_layout=DataLayout(Path(folder)), locale="de")
            now = 0
            app.controller._now = lambda: now
            app.controller.new_game(GameSetup(initial_fen="7k/8/5K2/6Q1/8/8/8/8 b - - 0 1",
                                              time_control=TimeControl(1000)))
            now = 1_000_000_000
            app.controller.poll()
            self.assertEqual(app.panel_text.get(), "Weiß gewinnt auf Zeit.")
            row = app.db.load_game(app._save_game())
            self.assertEqual(row.result, "1-0")
            self.assertEqual(dict(row.pgn_tags)["Termination"], "time forfeit")
            self.assertEqual(dict(row.pgn_tags)["TimeControl"], "1")
            self.assertEqual(row.session_snapshot.clock.current.remaining_ms(Color.BLACK), 0)
            session, _ = app.db.load_session()
            self.assertEqual(session.clock.current.remaining_ms(Color.BLACK), 0)
            self.assertEqual(session.timeline.result, "1-0")
            app.close()

    def test_timed_archive_replays_frozen_clocks_and_continues_with_redo(self):
        with tempfile.TemporaryDirectory() as folder:
            app = self.make_app(data_layout=DataLayout(Path(folder)), locale="en")
            now = 0
            app.controller._now = lambda: now
            app.start_game("human-vs-human", time_control=TimeControl(60_000, 2000))
            now += 1_250_000_000
            app._play_move(Move.from_uci("e2e4"))
            now += 3_500_000_000
            app._play_move(Move.from_uci("e7e5"))
            app._undo()
            archived = app.db.load_game(app._save_game())
            self.assertEqual(dict(archived.pgn_tags)["TimeControl"], "60+2")
            self.assertEqual(archived.session_snapshot.clock.positions[2].remaining_ms(Color.BLACK), 58_500)
            self.assertEqual(archived.clock_annotations, (60_750,))
            self.assertEqual(archived.timed_play_duration.total_seconds(), 4.75)
            with patch.object(app, "_open_replay") as replay:
                app._open_saved_replay(archived)
            (game,), kwargs = replay.call_args
            dialog = ReplayDialog(self.root, game, app.t, app.board._artwork, app.board.renderer, "white", **kwargs)
            try:
                self.assertIn("White 1:00.000", dialog.status.cget("text"))
                dialog.show(1)
                now += 5_000_000_000
                self.assertIn("White 1:00.750", dialog.status.cget("text"))
                self.assertIn("Black 1:00.000", dialog.status.cget("text"))
                dialog.show(0)
                self.assertIn("White 1:00.000", dialog.status.cget("text"))
            finally:
                dialog.destroy()
            app.start_game("human-vs-human")
            app._continue_saved_game(archived)
            self.assertFalse(app.controller.view().clock_running)
            self.assertTrue(app.controller.view().can_redo)
            self.assertEqual(app.db.load_session()[0], archived.session_snapshot)
            self.assertEqual(app.db.load_game(archived.id), archived)
            app.close()

    def test_timed_session_starts_paused_with_saved_times_after_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            now = 1_000_000_000
            app.controller._now = lambda: now
            app.start_game("human-vs-human", time_control=TimeControl(60_000, 2000))
            now += 1_250_000_000
            app._play_move(Move.from_uci("e2e4"))
            now += 3_500_000_000
            app.close()

            resumed = self.make_app(data_layout=layout)
            reading = resumed.controller.clock_reading()
            self.assertEqual((reading.remaining_ms(Color.WHITE), reading.remaining_ms(Color.BLACK)), (60_750, 56_500))
            self.assertFalse(resumed.controller.view().clock_running)
            self.assertEqual(resumed.game.moves, [Move.from_uci("e2e4")])
            self.assertIn("Black 0:57", resumed.clock_text.get())
            resumed.controller.toggle_clock()
            self.assertTrue(resumed.controller.view().clock_running)
            resumed.close()


class AnalysisArchiveUiTests(AppTestCase):
    def test_library_analysis_is_reopened_without_starting_an_engine(self):
        from chess_and_chains.engines.analysis import AnalysisMode
        from tests.test_engine_analysis import FIXTURE

        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            app._play_move(Move.from_uci("e2e4"))
            game_id = app._save_game()
            original = app.db.load_game(game_id)
            config = EngineConfig(
                (sys.executable, "-u", "-c", FIXTURE, str(Path(folder) / "uci.log"), "normal"),
                "Protocol fixture", False, "fixture",
            )

            def wait_for_report(_root, window):
                self.pump_until(lambda: bool(app.db.analysis_reports()))
                window.destroy()

            with patch("chess_and_chains.ui.app.resolve_engine_config", return_value=(config, None)), patch(
                "chess_and_chains.ui.app.modal_session.wait_modal", side_effect=wait_for_report,
            ):
                app._analyse_game(original.to_game(), AnalysisMode.GAME, source_game_id=game_id)
            self.assertEqual(app.db.load_game(game_id), original)
            run_id = app.db.analysis_reports()[0].run_id
            _, report = app.db.load_analysis_report(run_id)
            self.assertEqual(app._save_training_position(run_id, report.results[0]), app.t("analysis.position_saved"))
            app.close()

            reopened = self.make_app(data_layout=layout)
            displayed = []

            def capture_output(_root, window):
                text, = [item for frame in window.winfo_children() for item in frame.winfo_children()
                         if isinstance(item, tk.Text)]
                displayed.append(text.get("1.0", "end"))
                window.destroy()

            with patch.object(reopened, "_choose_item", return_value=0), patch(
                "chess_and_chains.ui.app.modal_session.wait_modal", side_effect=capture_output,
            ):
                reopened._open_analysis_reports()
            self.assertIsNone(reopened._analysis)
            self.assertIn("Critical moments", displayed[0])
            self.assertIn("d2d4", displayed[0])
            reopened.db.delete_game(game_id)
            with patch.object(reopened, "_choose_item", return_value=0), patch(
                "chess_and_chains.ui.app.messagebox.askyesno", return_value=True,
            ):
                reopened._open_training_positions()
            self.assertEqual(to_fen(reopened.game.state), original.initial_fen)
            self.assertEqual(len(reopened.db.analysis_training_candidates()), 1)
            reopened.close()


class PuzzleUiTests(AppTestCase):
    def test_completed_puzzle_explanation_uses_verified_line_without_provider_when_disabled(self):
        app = self.make_app(locale="en")
        app._start_puzzle(0)
        app._refresh_puzzle()
        self.assertEqual(app.explain_solution_button.cget("state"), tk.DISABLED)
        app._puzzle_reveal()
        app._refresh_puzzle()
        self.assertEqual(app.explain_solution_button.cget("state"), tk.NORMAL)

        app._explain_puzzle_solution()
        self.pump_until(lambda: bool(app.puzzle_coach_text.get()))

        self.assertIn("Deterministic facts", app.puzzle_coach_text.get())
        self.assertIn("Verified solution line", app.puzzle_coach_text.get())
        self.assertTrue(app.puzzle.revealed)
        self.assertEqual(app.settings.coach_enabled, False)

    def test_mate_chain_resumes_a_hint_and_grades_once_after_reopening(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            app._open_mate_chain()
            self.assertIn("1/3", app.panel_text.get())
            first = app.puzzle.puzzle
            app._puzzle_hint()
            app.close()

            resumed = self.make_app(data_layout=layout)
            resumed._open_mate_chain()
            self.assertEqual(resumed.puzzle.puzzle, first)
            self.assertEqual(resumed.puzzle.hints_used, 1)
            self.assertEqual(resumed._puzzle_hint_stage, 1)
            while resumed.puzzle.expected_move is not None:
                resumed._play_move(resumed.puzzle.expected_move)
            self.assertEqual(resumed.db.puzzle_progress(resumed.pack.manifest.pack_id, first.puzzle_id).attempts, 1)
            resumed.close()

            following = self.make_app(data_layout=layout)
            following._open_mate_chain()
            self.assertEqual(following.puzzle_index, 1)
            self.assertNotEqual(following.puzzle.puzzle, first)
            self.assertEqual(following.db.puzzle_progress(following.pack.manifest.pack_id, first.puzzle_id).attempts, 1)
            following.close()

    def test_connected_learning_opens_personal_revision_and_records_the_alternative(self):
        from chess_and_chains.engines.analysis import AnalysisMode, AnalysisRequest, AnalysisService
        from chess_and_chains.puzzles.personal import ExerciseGoal, PersonalExercise, ProofMethod
        from chess_and_chains.puzzles.training import PuzzleKey
        from tests.test_engine_analysis import FIXTURE

        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            app._play_move(Move.from_uci("e2e4"))
            game_id = app._save_game()
            game = app.db.load_game(game_id)
            fixture = EngineConfig(
                (sys.executable, "-u", "-c", FIXTURE, str(Path(folder) / "uci.log"), "normal"),
                "Protocol fixture", False, "fixture",
            )
            service = AnalysisService(fixture, engine_id="fixture")
            job = service.start(AnalysisRequest("training-test", game.initial_fen, game.moves, AnalysisMode.GAME))
            self.assertTrue(job.wait(5))
            report = job.progress()
            app.db.save_analysis_report(game_id, report)
            candidate = app.db.save_analysis_training_candidate(report.job_id, 0)
            first, alternative = Move.from_uci("d2d4"), Move.from_uci("g1f3")
            exercise = app.db.save_personal_exercise(PersonalExercise(
                candidate.candidate_id, game_id, report.job_id, game.initial_fen, (), Move.from_uci("e2e4"),
                ExerciseGoal.BEST_MOVE, ProofMethod.ENGINE, ((first,), (alternative,)), ("fork",),
                engine_ref="uci1:fixture", movetime_ms=100,
                comparisons=(("d2d4", "cp", 100), ("g1f3", "cp", 95), ("e2e4", "cp", 20)),
            ))
            def exercise_details(_root, dialog):
                frame, = dialog.winfo_children()
                entry, = (widget for widget in frame.winfo_children() if isinstance(widget, ttk.Entry))
                note, = (widget for widget in frame.winfo_children() if isinstance(widget, tk.Text))
                entry.insert(0, "Own exercise")
                note.insert("1.0", "Line one\nLine two")
                save = next(widget for widget in frame.winfo_children()
                            if isinstance(widget, ttk.Button) and widget.cget("text") == app.t("button.save"))
                save.invoke()

            def select_edit(_title, _labels, _confirm, **kwargs):
                next(action for label, action, _ in kwargs["actions"] if label == app.t("learning.edit"))(0)
                return None

            with patch.object(app, "_choose_item", side_effect=select_edit), patch(
                "chess_and_chains.ui.dialogs.modal_session.wait_modal", side_effect=exercise_details,
            ):
                app._open_personal_collection()
            saved, = app.db.personal_exercises(include_history=True)
            self.assertEqual((saved.title, saved.note), ("Own exercise", "Line one\nLine two"))
            self.assertEqual(saved.exercise, exercise)
            with patch.object(app, "_choose_item", return_value=0):
                app._open_personal_collection()
            self.assertEqual(app.puzzle.puzzle, exercise)
            self.assertEqual(app.puzzle.exercise_moves, ())
            app._pause_learning_chain()
            with patch.object(app, "_choose_item", return_value=0):
                app._choose_learning_chain()
            self.assertEqual(app.puzzle.puzzle, exercise)
            app._puzzle_move(alternative)
            key = PuzzleKey.personal(exercise.exercise_id, exercise.revision)
            self.assertTrue(app.db.puzzle_progress(key.pack_id, key.puzzle_id).solved)
            self.assertEqual(app.db.training_attempts()[0].themes, ("fork",))
            self.assertIsNone(app._analysis)
            app.close()

    def test_missing_pack_blocks_chain_without_losing_checkpoint_then_resumes(self):
        from chess_and_chains.application.learning import TrainingCatalog
        from chess_and_chains.puzzles.training import PuzzleKey, TrainingChain

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        layout = DataLayout(root / "data")
        source = root / "source"
        puzzle = load_demo_pack().puzzles[0]
        write_pack(source, [puzzle], pack_id="study-case", version="1", source="Fixture", license_note="MPL-2.0")
        app = self.make_app(data_layout=layout)
        app._pack_library.install_catalog(source)
        chain = TrainingChain("case-missing", "Fixture", "Practice", (PuzzleKey("study-case", puzzle.puzzle_id),))
        tasks = TrainingCatalog(app.db, app._pack_library).resolve(chain.tasks)
        app.db.save_training_chain(chain, tasks)
        app._activate_learning_chain(chain)
        app._puzzle_hint()
        app._pause_learning_chain()
        before = app.db.load_training_checkpoint(chain.chain_id)
        installed = layout.packs / "study-case"
        parked = root / "parked-pack"
        installed.rename(parked)
        with patch.object(app, "_choose_item", side_effect=[2, 0]):
            app._open_connected_learning()
        self.assertEqual(app.db.load_training_checkpoint(chain.chain_id), before)
        self.assertTrue(app.interaction_text.get().startswith("Learning:"))
        self.assertIsNone(app._chain)
        parked.rename(installed)
        app._activate_learning_chain(chain)
        self.assertEqual(app.puzzle.hints_used, 1)

    def test_period_view_displays_missing_rates_without_zero_percent(self):
        from datetime import datetime, timezone

        app = self.make_app()
        with patch.object(app, "_choose_item") as choose:
            app._show_learning_periods((), datetime(2026, 11, 29, tzinfo=timezone.utc), 30)
        period_labels = choose.call_args.args[1]
        self.assertEqual(len(period_labels), 2)
        self.assertIn("2026-10-30", period_labels[0])
        self.assertIn("2026-11-29", period_labels[1])
        self.assertTrue(all("–" in line and "0%" not in line for line in period_labels))

    def test_rating_ranges_separate_2500_band_and_3000_plus(self):
        from chess_and_chains.puzzles import load_demo_pack
        from chess_and_chains.ui.app import PUZZLE_RATING_RANGES

        demo = load_demo_pack()
        samples = tuple(replace(puzzle, rating=rating) for puzzle, rating in zip(
            demo.puzzles, (2499, 2500, 2999, 3000, 3250), strict=True,
        ))
        app = self.make_app(puzzle_pack=replace(demo, puzzles=samples))
        for band, expected in (((2500, 2999), (2500, 2999)), ((3000, None), (3000, 3250))):
            app.puzzle_rating_filter.current(PUZZLE_RATING_RANGES.index(band) + 1)
            self.assertEqual(tuple(puzzle.rating for puzzle in app._matching_puzzles()), expected)

    def test_due_filter_reads_persisted_attempt_dates(self):
        with tempfile.TemporaryDirectory() as folder:
            layout = DataLayout(Path(folder))
            app = self.make_app(data_layout=layout)
            pack_id = app.pack.manifest.pack_id
            due, future = app.pack.puzzles[:2]
            for puzzle in (due, future):
                app.db.record_puzzle_attempt(pack_id, puzzle.puzzle_id, solved=True, mistakes=0,
                                             hints_used=0, duration_ms=1000)
            app.db._conn.execute(
                "UPDATE puzzle_attempts SET attempted_utc = ? WHERE pack_id = ? AND puzzle_id = ?",
                ("2000-01-01", pack_id, due.puzzle_id),
            )
            app.tab_rail.set_active("puzzles")
            app.puzzle_status_filter.current(3)
            app._apply_puzzle_filters()
            self.assertEqual(app._puzzle_selection, (due,))
            self.assertEqual(app.puzzle.puzzle, due)
            app.close()

    def test_staged_hints_and_retry_keep_completed_attempts_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(data_layout=DataLayout(Path(tmp) / "data"), locale="de")
            try:
                app.tab_rail.set_active("puzzles")
                session = app.puzzle
                first_position = session.state
                move = session.expected_move
                app.hint_button.invoke()
                self.assertEqual(app.board._hint_square, move.from_square)
                self.assertEqual(app.hint_button.cget("text"), "Zielfeld zeigen")
                app.hint_button.invoke()
                self.assertEqual(app.board._hint_square, move.to_square)
                self.assertEqual(session.hints_used, 2)
                self.assertEqual(app.hint_button.cget("state"), tk.DISABLED)
                with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=False):
                    app.retry_puzzle_button.invoke()
                self.assertIs(app.puzzle, session)
                app._play_move(move)
                first = app.db.latest_puzzle_attempt("demo", session.puzzle.puzzle_id)
                self.assertEqual(first.hints_used, 2)

                app.retry_puzzle_button.invoke()
                self.assertEqual(app.puzzle.state, first_position)
                self.assertEqual(app.puzzle.hints_used, 0)
                self.assertIsNone(app.board._hint_square)
                self.assertEqual(app.hint_button.cget("state"), tk.NORMAL)
                app._play_move(app.puzzle.expected_move)
                progress = app.db.puzzle_progress("demo", session.puzzle.puzzle_id)
                self.assertEqual((progress.attempts, progress.clean_solves), (2, 1))
            finally:
                app.close()

    def test_training_filter_uses_saved_attempts_and_retires_clean_solves_on_next(self):
        with tempfile.TemporaryDirectory() as tmp:
            layout = DataLayout(Path(tmp) / "data")
            app = self.make_app(data_layout=layout, locale="de")
            first, second, third, *_ = app.pack.puzzles
            pack_id = app.pack.manifest.pack_id
            try:
                for puzzle, solved, mistakes, hints in (
                    (first, False, 2, 1), (second, True, 0, 0), (third, True, 0, 1),
                ):
                    app.db.record_puzzle_attempt(pack_id, puzzle.puzzle_id, solved=solved, mistakes=mistakes,
                                                 hints_used=hints, duration_ms=8000)
                app.db.record_puzzle_attempt("different-pack", first.puzzle_id, solved=True, mistakes=0,
                                             hints_used=0, duration_ms=1000)
                app.tab_rail.set_active("puzzles")
                self.assertTrue(app.puzzle_status_filter.bind("<<ComboboxSelected>>"))

                def select(value):
                    app.puzzle_status_filter.current(value)
                    # A withdrawn Aqua window cannot reliably deliver virtual selection events.
                    app._apply_puzzle_filters()

                select(1)  # Unsolved, including revealed and never attempted.
                self.assertIn(first, app._puzzle_selection)
                self.assertNotIn(third, app._puzzle_selection)
                select(2)  # Review only attempted puzzles without a clean solve.
                self.assertEqual(app._puzzle_selection, (first, third))
                history = app.puzzle_history_text.get()
                self.assertIn("Zuletzt: ungelöst", history)
                self.assertIn("Fehler: 2 · Hinweise: 1 · Zeit: 0:08", history)
                app._play_move(app.puzzle.expected_move)
                self.assertTrue(app.puzzle.finished)
                self.assertIs(app.puzzle.puzzle, first)
                self.assertIn("Versuche: 2", app.puzzle_history_text.get())
                app.next_puzzle_button.invoke()
                self.assertEqual(app._puzzle_selection, (third,))
                self.assertIs(app.puzzle.puzzle, third)
                for move in third.solution[::2]:
                    app._play_move(move)
                self.assertTrue(app.puzzle.solved)
                app.next_puzzle_button.invoke()
                self.assertIsNone(app.puzzle)
                self.assertEqual(app.puzzle_history_text.get(), "")
                self.assertEqual(app.next_puzzle_button.cget("state"), tk.DISABLED)
                select(0)
                self.assertEqual(app._puzzle_selection, app.pack.puzzles)
            finally:
                app.close()

            reopened = self.make_app(data_layout=layout, locale="de")
            try:
                reopened.tab_rail.set_active("puzzles")
                self.assertIn("Versuche: 2", reopened.puzzle_history_text.get())
                self.assertIn("Zuletzt: gelöst", reopened.puzzle_history_text.get())
            finally:
                reopened.close()

    def test_local_pack_import_switch_and_restart_keep_progress_separate(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        layout = DataLayout(root / "data")
        source = root / "source"
        puzzle = load_demo_pack().puzzles[0]
        write_pack(source, [puzzle], pack_id="local-study", version="3", source="Project study", license_note="MPL-2.0")
        app = self.make_app(data_layout=layout)
        app.tab_rail.set_active("puzzles")
        app._play_move(app.puzzle.expected_move)
        self.assertEqual(app.db.solved_puzzle_ids("demo"), {puzzle.puzzle_id})

        def choose_import(_title, _labels, _confirm, **options):
            options["actions"][0][1](None)

        with patch.object(app, "_choose_item", side_effect=choose_import), patch(
            "chess_and_chains.ui.app.filedialog.askdirectory", return_value=str(source),
        ):
            app.puzzle_pack_button.invoke()
        self.assertTrue(app._pack_loading)
        self.pump_until(lambda: not app._pack_loading)
        self.assertEqual(app.pack.manifest.pack_id, "local-study")
        self.assertIn("Project study", app.puzzle_pack_text.get())
        self.assertEqual(app.puzzle_progress_text.get(), "Solved 0 of 1 in this selection.")
        self.assertEqual(app.puzzle.puzzle.puzzle_id, puzzle.puzzle_id)
        app._play_move(app.puzzle.expected_move)
        self.assertEqual(app.db.solved_puzzle_ids("local-study"), {puzzle.puzzle_id})
        app.puzzle_theme_filter.current(app.puzzle_theme_filter.cget("values").index("Mate"))
        app.puzzle_rating_filter.current(1)
        app._apply_puzzle_filters()

        with patch.object(app, "_choose_item", return_value=0) as chooser:
            app.puzzle_pack_button.invoke()
        self.assertEqual(chooser.call_args.args[1], ("Built-in demo", "local-study"))
        self.assertEqual(chooser.call_args.kwargs["initial_index"], 1)
        self.assertEqual(app.pack.manifest.pack_id, "demo")
        self.assertEqual(app.puzzle_theme_filter.current(), 0)
        self.assertEqual(app.puzzle_rating_filter.current(), 0)
        self.assertEqual(app.puzzle_progress_text.get(), "Solved 1 of 5 in this selection.")
        with patch.object(app, "_choose_item", return_value=1):
            app.puzzle_pack_button.invoke()
        self.pump_until(lambda: not app._pack_loading)
        self.assertEqual(load_settings(layout.settings)[0].last_pack_id, "local-study")
        app.close()

        reopened = self.make_app(data_layout=layout, locale="de")
        self.pump_until(lambda: not reopened._pack_loading)
        self.assertEqual(reopened.active_panel, "play")
        reopened.tab_rail.set_active("puzzles")
        self.assertEqual(reopened.pack.manifest.pack_id, "local-study")
        self.assertEqual(reopened.pack.catalog.get(puzzle.puzzle_id), reopened.puzzle.puzzle)
        self.assertEqual(reopened.puzzle_progress_text.get(), "1 von 1 Rätseln dieser Auswahl gelöst.")

    def test_invalid_pack_validation_keeps_the_current_session_responsive(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        app = self.make_app(data_layout=DataLayout(root / "data"), locale="de")
        app.tab_rail.set_active("puzzles")
        session = app.puzzle
        started = threading.Event()
        release = threading.Event()
        self.addCleanup(release.set)
        install = app._pack_library.install

        def slow_install(path):
            started.set()
            release.wait(5)
            return install(path)

        with patch.object(app._pack_library, "install", side_effect=slow_install), patch(
            "chess_and_chains.ui.app.filedialog.askdirectory", return_value=str(root / "invalid-pack"),
        ):
            app._pick_pack_folder()
            try:
                self.pump_until(started.is_set)
                self.assertIn("wird geprüft", app.puzzle_pack_feedback.get())
                self.assertEqual(app.puzzle_pack_button.cget("state"), tk.DISABLED)
                app._puzzle_hint()
                self.assertEqual(session.hints_used, 1)
            finally:
                release.set()
            self.pump_until(lambda: not app._pack_loading)
        self.assertIn("konnte nicht geöffnet", app.puzzle_pack_feedback.get())
        self.assertIs(app.puzzle, session)
        self.assertEqual(app.puzzle_pack_button.cget("state"), tk.NORMAL)
        self.assertIsNone(app.settings.last_pack_id)

    def _close_pack_app(self, app):
        # close() can defer final release until a queue worker has exited.
        app.close()
        deadline = time.monotonic() + 5.0
        while not app._resources_released and time.monotonic() < deadline:
            app.root.update()
        self.assertTrue(app._resources_released, "profile still held at temporary directory cleanup")

    def _assert_missing_pack(self, app, layout):
        self.pump_until(lambda: not app._pack_loading)
        app.tab_rail.set_active("puzzles")
        self.assertEqual(app.pack.manifest.pack_id, "demo")
        self.assertIsNotNone(app.puzzle)
        self.assertIn("Could not open the puzzle pack", app.puzzle_pack_feedback.get())
        self.assertEqual(load_settings(layout.settings)[0].last_pack_id, "missing-pack")

    def test_missing_saved_pack_falls_back_to_demo_without_rewriting_preferences(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        layout = DataLayout(root / "data")
        update_settings(layout.settings, last_pack_id="missing-pack")
        app = self.make_app(data_layout=layout)
        self.addCleanup(self._close_pack_app, app)
        self._assert_missing_pack(app, layout)

    def test_missing_pack_shutdown_releases_lease_before_cleanup(self):
        # Exercise the original failing runtime repeatedly, without delaying other CI jobs.
        rounds = 20 if sys.platform == "win32" and sys.version_info[:2] == (3, 11) else 1
        for index in range(rounds):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as folder:
                layout = DataLayout(Path(folder) / "data")
                update_settings(layout.settings, last_pack_id="missing-pack")
                app = self.make_app(data_layout=layout)
                started = threading.Event()
                release = threading.Event()

                def pending(started=started, release=release):
                    started.set()
                    if not release.wait(5):
                        raise RuntimeError("pack worker was not released")
                    return load_demo_pack()

                try:
                    self._assert_missing_pack(app, layout)
                    app._start_pack_task(pending)
                    self.assertTrue(started.wait(5))
                    # The worker cannot finish until Tk processes the next idle event.
                    app.root.after_idle(release.set)
                    self._close_pack_app(app)
                    self.assertTrue(release.is_set())
                    with self.assertRaises(sqlite3.ProgrammingError):
                        app.db.list_games()
                    with closing(acquire_profile_lock(layout.root, exclusive=True)):
                        pass
                finally:
                    release.set()
                    self._close_pack_app(app)
            if rounds > 1:
                print(f"CC41 cleanup iteration {index + 1}/{rounds}", flush=True)

    def test_puzzle_tab_uses_same_board_and_records_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(data_layout=DataLayout(Path(tmp) / "data"))
            app.tab_rail.set_active("puzzles")
            self.assertEqual(app.active_panel, "puzzles")
            self.assertIn("PUZZLE LAB", app.header_mode_text.get())
            self.assertEqual(app.puzzle_atlas._stations[0], (1, "open", True))
            session = app.puzzle
            self.assertIs(app.board._state, session.state)
            app._play_move(Move.from_uci("a1a2"))  # not legal: board would never offer it
            app._play_move(session.expected_move)
            self.assertEqual(app.puzzle_feedback_text.get(), "Solved!")
            self.assertEqual(app.db.solved_puzzle_ids("demo"), {session.puzzle.puzzle_id})
            self.assertEqual(app.puzzle_atlas._stations[0], (1, "solved", True))
            app._next_puzzle()
            app._puzzle_hint()
            self.assertEqual(app.board._hint_square, app.puzzle.expected_move.from_square)
            app._puzzle_reveal()
            self.assertIn("Solution:", app.puzzle_feedback_text.get())
            self.assertEqual(app.puzzle_atlas._stations[:2], ((1, "solved", False), (2, "revealed", True)))
            self.assertEqual(app.db.statistics().puzzles_attempted, 2)
            app.tab_rail.set_active("play")
            self.assertIs(app.board._state, app.game.state)
            app.close()

    def test_puzzle_filters_show_stored_progress_and_handle_empty_matches(self):
        with ExitStack() as stack:
            tmp = stack.enter_context(tempfile.TemporaryDirectory())
            app = self.make_app(data_layout=DataLayout(Path(tmp) / "data"))
            stack.callback(app.close)
            self.root.deiconify()
            app.db.record_puzzle_attempt("demo", "ccSC01", solved=True, mistakes=0, hints_used=0, duration_ms=500)
            app.tab_rail.set_active("puzzles")
            self.root.update()
            self.assertEqual(app.puzzle_progress_text.get(), "Solved 1 of 5 in this selection.")

            app.puzzle_theme_filter.current(app.puzzle_theme_filter.cget("values").index("Opening"))
            app.puzzle_theme_filter.event_generate("<<ComboboxSelected>>", when="tail")
            self.root.update()
            self.assertEqual(app.puzzle.puzzle.puzzle_id, "ccSC01")
            self.assertIn("Mate, Mate in 1, Opening", app.puzzle_meta_text.get())
            self.assertEqual(app.puzzle_progress_text.get(), "Solved 1 of 2 in this selection.")
            app._next_puzzle()
            app._play_move(app.puzzle.expected_move)
            self.assertEqual(app.puzzle_progress_text.get(), "Solved 2 of 2 in this selection.")
            self.assertEqual(app.board.orientation, "black")

            app.puzzle_rating_filter.current(2)
            app.puzzle_rating_filter.event_generate("<<ComboboxSelected>>", when="tail")
            self.root.update()
            self.assertIsNone(app.puzzle)
            self.assertIsNone(app.board._state)
            self.assertEqual(app.panel_text.get(), "No puzzles match the filters.")
            self.assertEqual(app.next_puzzle_button.cget("state"), tk.DISABLED)
            self.assertEqual(app.puzzle_atlas._stations, ())
            self.assertEqual(app.atlas_section.winfo_manager(), "")

            app.tab_rail.set_active("play")
            self.assertIs(app.board._state, app.game.state)
            self.assertEqual(app.board.orientation, "white")
            app.tab_rail.set_active("puzzles")
            self.root.update()
            app.puzzle_theme_filter.current(0)
            app.puzzle_theme_filter.event_generate("<<ComboboxSelected>>", when="tail")
            self.root.update()
            self.assertEqual(app.puzzle.puzzle.puzzle_id, "ccSM02")
            self.assertEqual(app.puzzle_progress_text.get(), "Solved 0 of 1 in this selection.")

    def test_german_puzzle_themes_show_localized_labels_and_filter_by_id(self):
        app = self.make_app(locale="de")
        self.root.deiconify()
        app.tab_rail.set_active("puzzles")
        self.root.update()
        self.assertIn("Matt, Matt in 1, Grundreihenmatt", app.puzzle_meta_text.get())

        choices = app.puzzle_theme_filter.cget("values")
        app.puzzle_theme_filter.current(choices.index("Ersticktes Matt"))
        app.puzzle_theme_filter.event_generate("<<ComboboxSelected>>", when="tail")
        self.root.update()

        self.assertEqual(app.puzzle.puzzle.puzzle_id, "ccSM02")
        self.assertIn("smotheredMate", app.puzzle.puzzle.themes)
        self.assertIn("Matt, Matt in 2, Ersticktes Matt", app.puzzle_meta_text.get())
        self.assertEqual(app.panel_text.get(), "Rätsel 1 von 1")

    def test_game_undo_is_ignored_in_puzzle_mode(self):
        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        app.tab_rail.set_active("puzzles")
        app._undo()
        self.assertEqual(len(app.game.moves), 1)


class BrandingUiTests(AppTestCase):
    def test_packaged_brand_marks_load_when_tk_cannot_read_svg(self):
        root = create_root(self)
        photo_image = tk.PhotoImage

        def without_svg(*args, **kwargs):
            if kwargs.get("format", ())[0] == "svg":
                raise tk.TclError("image format svg is not supported")
            return photo_image(*args, **kwargs)

        with patch("chess_and_chains.ui.branding.tk.PhotoImage", side_effect=without_svg):
            for name, scale, expected_size in (
                ("signet", 1, _png_size("signet.png")), ("app-icon", 1, (256, 256)),
                ("brand-emblem", 1, (96, 96)), ("wordmark", 1, (254, 40)),
            ):
                image = brand_image(root, name, scale=scale)
                self.assertEqual((image.width(), image.height()), expected_size)
                self.assertTrue(image.transparency_get(0, 0))

    @staticmethod
    def _opaque_colors(photo: tk.PhotoImage) -> set[tuple[int, int, int]]:
        return {
            tuple(int(v) for v in photo.get(x, y))
            for y in range(photo.height())
            for x in range(photo.width())
            if not photo.transparency_get(x, y)
        }

    def test_logo_roles_signet_follows_theme_emblem_and_app_icon_keep_colours(self):
        """Logo 01 is tinted in every theme/accent; Logo 03 keeps its master colours."""
        from chess_and_chains.ui.appearance_dialog import AppearanceDialog
        from chess_and_chains.ui.theme import ACCENT_CHOICES, THEMES

        app = self.make_app()
        self.root.deiconify()
        self.root.update()
        logo = app.header_logo
        for theme_id in (k for k in THEMES if k != "w06-provisional"):
            for accent, _label in ACCENT_CHOICES:
                palette = app.apply_appearance(theme_id=theme_id, accent_choice=accent, persist=False)
                self.root.update()
                if not logo.winfo_manager():
                    continue
                self.assertEqual(self._opaque_colors(logo._logo_image), {_hex_rgb(palette.view_title)})
                self.assertTrue(logo._logo_image.transparency_get(0, 0))
        # About uses Logo 03 with its full frame and transparent corners.
        about = app.show_about_dialog(modal=False)
        self.addCleanup(lambda: about.winfo_exists() and about.destroy())
        emblem_colours = self._opaque_colors(about._about_emblem)
        for colour in ((244, 196, 0), (36, 71, 216), (23, 25, 32)):
            self.assertIn(colour, emblem_colours)
        self.assertIn((255, 220, 11), emblem_colours)
        self.assertTrue(about._about_emblem.transparency_get(0, 0))
        # Tk 9 rounds the scaled SVG viewport up by at most one column.
        self.assertEqual(about._about_emblem.height(), 96)
        self.assertIn(about._about_emblem.width(), (96, 97))
        about.destroy()
        # Logo 03 is the window icon, never tinted.
        icon_colours = self._opaque_colors(app._window_icons[-1])
        self.assertIn((255, 220, 11), icon_colours)
        self.assertTrue(app._window_icons[0].transparency_get(0, 0))
        # Theme colour changes while the settings dialog is open update its signet preview.
        dialog = app.open_appearance_dialog(modal=False)
        self.addCleanup(lambda: dialog.winfo_exists() and dialog.destroy())
        self.assertIsInstance(dialog, AppearanceDialog)
        before = dialog._swatch_canvas._logo_color
        dialog.accent_var.set("flag")
        dialog._on_any_change("flag")
        self.root.update()
        self.assertEqual(dialog._swatch_canvas._logo_color, dialog._palette.view_title)
        self.assertNotEqual(dialog._swatch_canvas._logo_color, before)

    def test_in_app_monochrome_logo_renders_transparent_fallback_without_svg(self):
        from chess_and_chains.ui.branding import in_app_logo_photo

        root = create_root(self)
        with patch("chess_and_chains.ui.branding.has_svg_support", return_value=False):
            photo = in_app_logo_photo(root, 44, "#0767C7")
            self.assertEqual(photo.height(), 44)
            self.assertTrue(photo.transparency_get(0, 0))
            opaque = {
                tuple(int(v) for v in photo.get(x, y))
                for y in range(photo.height())
                for x in range(photo.width())
                if not photo.transparency_get(x, y)
            }
            self.assertEqual(opaque, {(7, 103, 199)})

    def test_test_piece_letter_fits_its_disc_at_double_text_scale(self):
        root = create_root(self)
        scale = root.tk.call("tk", "scaling")
        self.addCleanup(root.tk.call, "tk", "scaling", scale)
        root.tk.call("tk", "scaling", 8 / 3)
        canvas = tk.Canvas(root)
        queen = Piece(Color.WHITE, PieceType.QUEEN)
        GeometricTestPieces().draw(canvas, 40, 40, 46, queen)
        disc, glyph = (canvas.bbox(item) for item in canvas.find_withtag("piece"))
        self.assertLessEqual(disc[0], glyph[0])
        self.assertLessEqual(glyph[2], disc[2])


class OwnerPieceUiTests(AppTestCase):
    def test_owner_pieces_render_and_are_reused_in_play_and_puzzles(self):
        app = self.make_app()
        self.root.geometry("860x700")
        self.root.deiconify()
        self.pump_until(lambda: len(app.board.find_withtag("piece")) == 32)
        self.root.update()
        board = app.board
        self.assertIsInstance(board.renderer, OwnerSvgPieces)

        def images():
            return {board.itemcget(item, "image") for item in board.find_withtag("piece")}

        initial_images = images()
        self.assertEqual(len(initial_images), 12)
        app._play_move(Move.from_uci("e2e4"))
        board.set_orientation("black")
        self.assertEqual(len(board.find_withtag("piece")), 32)
        self.assertEqual(images(), initial_images)

        app.tab_rail.set_active("puzzles")
        self.assertIsNotNone(app.puzzle)
        self.assertEqual(len(board.find_withtag("piece")), sum(piece is not None for piece in app.puzzle.state.board))
        self.assertTrue(images())
        self.assertTrue(images() <= initial_images)

    def test_png_atlas_preserves_piece_color_and_shadows_and_reuses_the_same_size_band(self):
        root = create_root(self)
        canvas = tk.Canvas(root)
        renderer = OwnerSvgPieces()
        photo_image = tk.PhotoImage

        def without_svg(*args, **kwargs):
            if kwargs.get("format", ())[:1] == ("svg",):
                raise tk.TclError("image format svg is not supported")
            return photo_image(*args, **kwargs)

        with patch("chess_and_chains.ui.pieces.tk.PhotoImage", side_effect=without_svg):
            renderer.draw(canvas, 30, 30, 53, Piece(Color.WHITE, PieceType.KING))
            renderer.draw(canvas, 90, 30, 54, Piece(Color.WHITE, PieceType.KING))
            renderer.draw(canvas, 150, 30, 54, Piece(Color.BLACK, PieceType.KING))
        white, another_white, black = (canvas.itemcget(item, "image") for item in canvas.find_withtag("piece"))
        band_cache = root._chess_piece_fallback.atlases
        self.assertEqual(len(band_cache), 1)
        self.assertIn(("original", renderer.asset_version, 48), band_cache)
        self.assertEqual(white, another_white)
        self.assertEqual(root.tk.call("image", "width", white), 48)
        self.assertTrue(root.tk.getboolean(root.tk.call(white, "transparency", "get", 0, 0)))
        self.assertGreater(root.tk.call(white, "get", 24, 35)[0], 220)
        self.assertLess(root.tk.call(black, "get", 24, 35)[0], 80)
        for image, minimum_drop in ((white, 1), (black, 35)):
            lit_side = root.tk.call(image, "get", 20, 35)[0]
            shaded_side = root.tk.call(image, "get", 33, 35)[0]
            self.assertGreaterEqual(abs(lit_side - shaded_side), minimum_drop)

    def test_png_atlas_is_shared_only_with_compatible_renderers_in_one_root(self):
        root = create_root(self)
        canvas = tk.Canvas(root)
        other_root = create_root(self)
        other_canvas = tk.Canvas(other_root)
        band = PIECE_FALLBACK_SIZES.index(28)
        first, second, isolated = OwnerSvgPieces(), OwnerSvgPieces(), OwnerSvgPieces()

        original = first._copy_png_piece(canvas, "wK.svg", band)
        same_band = second._copy_png_piece(canvas, "wQ.svg", band)
        separate = isolated._copy_png_piece(other_canvas, "wK.svg", band)
        shared = root._chess_piece_fallback.atlases
        independent = other_root._chess_piece_fallback.atlases
        original_key = ("original", first.asset_version, 28)
        self.assertEqual(shared.stats()["misses"], 1)
        self.assertEqual(shared.stats()["hits"], 1)
        self.assertIs(same_band.tk, root.tk)
        self.assertIs(separate.tk, other_root.tk)
        self.assertIsNot(shared.get(original_key), independent.get(original_key))
        self.assertIs(independent.get(original_key).tk, other_root.tk)
        self.assertIs(second._copy_png_piece(canvas, "wK.svg", band), original)

        second.set_piece_set("top")
        top = second._copy_png_piece(canvas, "wK.svg", band)
        self.assertIsNot(original, top)
        self.assertIsNot(shared.get(original_key), shared.get(("top", second.asset_version, 28)))
        second.set_piece_set("original")
        self.assertIs(second._copy_png_piece(canvas, "wK.svg", band), original)
        self.assertEqual(shared.stats()["misses"], 2)

    def test_switching_back_to_original_restores_the_board_and_material_renderers(self):
        app = self.make_app()
        for set_id in ("top", "classic", "original"):
            app.apply_appearance(piece_set=set_id, persist=False)
            self.assertEqual(app.board.piece_set, set_id)
            self.assertEqual(app.top_material_bar._piece_renderer.piece_set, set_id)
            self.assertEqual(app.bottom_material_bar._piece_renderer.piece_set, set_id)

    def test_top_view_uses_its_own_artwork_in_play_and_puzzles(self):
        renderer = OwnerSvgPieces(top_view=True)
        app = self.make_app(piece_renderer=renderer)
        self.root.geometry("860x700")
        self.root.deiconify()
        self.pump_until(lambda: len(app.board.find_withtag("piece")) == 32)
        self.assertIs(app.board.renderer, renderer)

        def images():
            return {app.board.itemcget(item, "image") for item in app.board.find_withtag("piece")}

        self.assertEqual(len(images()), 12)
        app.tab_rail.set_active("puzzles")
        self.assertIsNotNone(app.puzzle)
        self.assertTrue(images())
        self.assertEqual(len(app.board.find_withtag("piece")), sum(piece is not None for piece in app.puzzle.state.board))

        # The top-view disc extends farther sideways than the V.06 front-view king.
        front = OwnerSvgPieces()
        band = PIECE_FALLBACK_SIZES.index(64)
        self.assertTrue(front._copy_png_piece(app.board, "wK.svg", band).transparency_get(10, 32))
        self.assertFalse(renderer._copy_png_piece(app.board, "wK.svg", band).transparency_get(10, 32))

    def test_piece_images_share_the_visible_dimensions_within_each_view(self):
        root = create_root(self)
        canvas = tk.Canvas(root)
        # Render at 2× so that the half-unit edges land on whole pixels.
        size = 128
        band = PIECE_FALLBACK_SIZES.index(size)
        v06_bounds = {
            "wK.svg": (30, 14, 97, 107), "bK.svg": (30, 14, 97, 107),
            "wQ.svg": (31, 18, 95, 107), "bQ.svg": (31, 18, 95, 107),
            "wR.svg": (30, 18, 97, 107), "bR.svg": (30, 18, 97, 107),
            "wB.svg": (33, 18, 94, 107), "bB.svg": (33, 18, 94, 107),
            "wN.svg": (31, 18, 96, 107), "bN.svg": (31, 17, 96, 107),
            "wP.svg": (36, 18, 91, 107), "bP.svg": (36, 18, 91, 107),
        }
        for top_view in (False, True):
            renderer = OwnerSvgPieces(top_view=top_view)
            for name in PIECE_FILE_NAMES:
                expected = (11, 11, 116, 116) if top_view else v06_bounds[name]
                with self.subTest(top_view=top_view, piece=name):
                    tile = renderer._copy_png_piece(canvas, name, band)
                    visible = [(x, y) for y in range(size) for x in range(size)
                               if not tile.transparency_get(x, y)]
                    xs, ys = zip(*visible)
                    self.assertEqual((min(xs), min(ys), max(xs), max(ys)), expected)


class TextBoardUiTests(AppTestCase):
    def test_real_keys_select_move_and_escape_restores_focus(self):
        app = self.make_app()
        app.controller.new_game(GameSetup(initial_fen="4k3/8/8/8/8/8/8/RR2K3 w - - 0 1"))
        self.root.deiconify()
        self.root.update()
        app.text_board_button.focus_force()
        self.root.update()
        errors = []

        def drive():
            dialog = app._text_board
            try:
                self.assertIsInstance(dialog, TextBoardDialog)
                dialog.pieces.focus_force()
                self.root.update()
                self.assertIs(self.root.focus_get(), dialog.pieces)
                initial_index = dialog.pieces.curselection()[0]
                dialog.pieces.event_generate("<Down>", when="tail")
                self.root.update()
                self.assertEqual(dialog.pieces.curselection(), (initial_index + 1,))
                dialog.pieces.event_generate("<Return>", when="tail")
                self.root.update()
                self.assertIs(self.root.focus_get(), dialog.targets)
                self.assertTrue(dialog.targets.bind("<KP_Enter>"))
                expected = dialog._targets[0]
                dialog.targets.event_generate("<Return>", when="tail")
                self.root.update()
                self.assertEqual(app.game.moves, [expected])
                self.assertIs(self.root.focus_get(), dialog.pieces)
                dialog.pieces.event_generate("<Escape>", when="tail")
                self.root.update()
                self.assertFalse(dialog.winfo_exists())
            except Exception as error:
                errors.append(error)
            finally:
                if dialog is not None and dialog.winfo_exists():
                    dialog.destroy()

        self.root.after(0, drive)
        app.text_board_button.invoke()
        if errors:
            raise errors[0]
        self.assertIs(self.root.focus_lastfor(), app.text_board_button)

    def test_text_board_plays_a_promotion_and_a_puzzle_via_the_same_controller(self):
        app = self.make_app(locale="de")
        app.controller.new_game(GameSetup(initial_fen="4k3/P7/8/8/8/8/8/4K3 w - - 0 1"))
        dialog = TextBoardDialog(self.root, app.t, app._play_move)
        app._text_board = dialog
        try:
            app._refresh()
            index = dialog._sources.index(parse_square("a7"))
            dialog.pieces.selection_clear(0, tk.END)
            dialog.pieces.selection_set(index)
            dialog._select_piece()
            self.assertIn("a8 · Turm", dialog.targets.get(0, tk.END))
            index = dialog._targets.index(Move.from_uci("a7a8r"))
            dialog.targets.selection_clear(0, tk.END)
            dialog.targets.selection_set(index)
            dialog.play_button.invoke()
            self.assertEqual(app.game.moves, [Move.from_uci("a7a8r")])

            app.tab_rail.set_active("puzzles")
            expected = app.puzzle.expected_move
            index = dialog._sources.index(expected.from_square)
            dialog.pieces.selection_clear(0, tk.END)
            dialog.pieces.selection_set(index)
            dialog._select_piece()
            index = dialog._targets.index(expected)
            dialog.targets.selection_clear(0, tk.END)
            dialog.targets.selection_set(index)
            dialog.play_button.invoke()
            self.assertTrue(app.puzzle.solved)
            self.assertEqual(dialog.targets.size(), 0)
            self.assertTrue(dialog.play_button.instate(("disabled",)))
        finally:
            app._text_board = None
            dialog.destroy()


class PositionExchangeUiTests(AppTestCase):
    def test_position_file_copy_save_and_continue_from_black_to_move(self):
        fen = "r3k2r/8/8/8/3pP3/8/8/R3K2R b KQkq e3 0 17"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source, target = folder / "start.fen", folder / "exchange.fen"
            source.write_text(fen, encoding="utf-8-sig")
            app = self.make_app(data_layout=DataLayout(folder / "data"))
            self.root.deiconify()
            self.root.update()
            original_game = app.game
            app._play_move(Move.from_uci("e2e4"))
            original_position = to_fen(app.game.state)
            callback_errors = []

            def use_dialog():
                dialog = self.root.grab_current()
                assert isinstance(dialog, PositionDialog)
                try:
                    self.assertEqual(dialog.draft.get(), original_position)
                    dialog.draft.set("invalid")
                    dialog._play()
                    self.assertTrue(dialog.entry.instate(("invalid",)))
                    self.assertIs(app.game, original_game)
                    dialog._open()
                    self.assertEqual(dialog.draft.get(), fen)
                    dialog._copy()
                    self.assertEqual(self.root.clipboard_get(), fen)
                    dialog._save()
                    self.assertEqual(target.read_bytes(), (fen + "\n").encode("ascii"))
                    dialog._play()  # Decline replacing the active game.
                    self.assertTrue(dialog.winfo_exists())
                    self.assertIs(app.game, original_game)
                    self.assertEqual(dialog.draft.get(), fen)
                    dialog._play()
                except Exception as error:
                    callback_errors.append(error)
                finally:
                    if dialog.winfo_exists():
                        dialog.destroy()

            try:
                with (
                    patch("chess_and_chains.ui.dialogs.filedialog.askopenfilename", return_value=str(source)),
                    patch("chess_and_chains.ui.dialogs.filedialog.asksaveasfilename", return_value=str(target)),
                    patch("chess_and_chains.ui.app.messagebox.askyesno", side_effect=[False, True]) as confirm,
                ):
                    self.root.after(0, use_dialog)
                    app.position_button.invoke()
                if callback_errors:
                    raise callback_errors[0]
                self.assertEqual(confirm.call_count, 2)
                self.assertEqual(to_fen(app.game.state), fen)
                self.assertEqual(app.game.state.turn, Color.BLACK)
                self.assertIn(f'[FEN "{fen}"]', app._current_pgn())
                app._play_move(Move.from_uci("d4e3"))
                self.assertIsNone(app.game.state.board[parse_square("e4")])
                game_id = app._save_game()
                self.assertIsNotNone(game_id)
                self.assertEqual(to_fen(app.db.load_game(game_id).to_game().initial_state), fen)
                app._undo()
                self.assertEqual(to_fen(app.game.state), fen)
            finally:
                app.close()

    def test_position_escape_restores_focus_and_does_not_replace_game(self):
        app = self.make_app()
        self.root.deiconify()
        self.root.update()
        app.position_button.focus_force()
        self.root.update()
        game = app.game
        dialog = PositionDialog(self.root, app.t, game.state, lambda _parent: True)
        self.root.update()
        dialog.entry.focus_force()
        self.root.update()
        dialog.draft.set("not applied")

        with patch.object(app.position_button, "focus_set", wraps=app.position_button.focus_set) as restore:
            dialog.entry.event_generate("<Escape>", when="tail")
            self.root.update()
        self.assertFalse(dialog.winfo_exists())
        restore.assert_called_once_with()
        self.assertIs(self.root.focus_lastfor(), app.position_button)
        self.assertIs(app.game, game)


class StorageAndLocaleUiTests(AppTestCase):
    def test_archive_label_actions_save_unicode_and_apply_favorite_filter(self):
        with tempfile.TemporaryDirectory() as folder:
            app = self.make_app(data_layout=DataLayout(Path(folder)))
            game_id = app.db.import_pgn("1. e4 *")
            with patch.object(app, "_choose_item", side_effect=(0, 1, 1)), patch(
                "chess_and_chains.ui.app.ask_archive_tag", return_value="Échecs ♞",
            ):
                app._edit_archive_labels(game_id)
                app._edit_archive_labels(game_id)
                app._filter_library()
            self.assertTrue(app._library_favorites)
            labels = app.db.archive_labels(game_id)
            self.assertEqual(labels.tags, ("Échecs ♞",))
            self.assertTrue(labels.favorite)
            with patch.object(app, "_choose_item", side_effect=(2, 0, 0)):
                app._edit_archive_labels(game_id)
                app._edit_archive_labels(game_id)
            self.assertEqual(app.db.archive_labels(game_id).tags, ())
            self.assertFalse(app.db.archive_labels(game_id).favorite)
            app.close()

    def _save_board_appearance(self, app, design, perspective):
        window = app.open_settings("board")
        try:
            window.draft.set("board_design_choice", design)
            window.draft.set("board_perspective", perspective)
            window.flush_preview()
            ok, problems = window.view.save()
            self.assertTrue(ok, problems)
        finally:
            window.close()
        self.root.update()

    def test_marble_switch_preserves_game_and_uses_projected_move_targets(self):
        app = self.make_app(locale="de")
        self.root.deiconify()
        self.root.update()
        live = app.game
        app._play_move(Move.from_uci("e2e4"))
        app._undo()
        before = app.controller.view()
        self.assertTrue(before.can_redo)

        self._save_board_appearance(app, "marble", "3d")
        self.assertTrue(app.board.marble)
        self.assertEqual(app.controller.view(), before)
        self.assertEqual(len(app.board.find_withtag("piece")), 32)
        self.assertTrue(app.board.find_withtag("marble-board"))
        app._redo()
        self.assertEqual(app.game.moves, [Move.from_uci("e2e4")])
        app.flip_button.invoke()
        self.assertEqual(app.board.orientation, "black")

        for square in ("e7", "e5"):
            expected = parse_square(square)
            col, row = screen_cell(expected, app.board.orientation)
            x, y = app.board._point(col + 0.5, row + 0.5)
            event = tk.Event()
            event.x, event.y = round(x), round(y)
            self.assertEqual(app.board._square_at(event.x, event.y), expected)
            app.board._on_button_press(event)
            app.board._on_button_release(event)

        self.assertIs(app.game, live)
        self.assertEqual(app.game.moves, [Move.from_uci("e2e4"), Move.from_uci("e7e5")])
        recording = app._current_pgn()
        self._save_board_appearance(app, "standard", "2d")
        self.assertFalse(app.board.marble)
        self.assertFalse(app.board.find_withtag("marble-board"))
        self.assertEqual(app.board.orientation, "black")
        self.assertEqual(app._current_pgn(), recording)
        app._undo()
        self.assertTrue(app.game.can_redo)

    def test_saved_game_replay_keeps_active_game_and_handles_black_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(data_layout=DataLayout(Path(tmp) / "data"))
            fen = "r3k2r/8/8/8/3pP3/8/8/R3K2R b KQkq e3 0 17"
            game_id = app.db.import_pgn(f'[SetUp "1"]\n[FEN "{fen}"]\n\n17... dxe3 1/2-1/2')
            app._play_move(Move.from_uci("d2d4"))
            live = app.game
            imported = app.db.load_game(game_id)
            self.assertIsNone(imported.session_snapshot)
            original_pgn = imported.pgn
            errors = []

            def inspect():
                dialog = self.root.grab_current()
                try:
                    self.assertIsInstance(dialog, ReplayDialog)
                    self.assertEqual(to_fen(dialog.board._state), fen)
                    self.assertEqual(dialog.move_list.get(1), "17… dxe3")
                    dialog.move_list.focus_force()
                    self.root.update()
                    dialog.move_list.event_generate("<Right>", when="tail")
                    self.root.update()
                    self.assertEqual(dialog.index, 1)
                    self.assertIsNone(dialog.board._state.board[parse_square("e4")])
                    self.assertIn("½–½", dialog.status.cget("text"))
                    self.assertFalse(dialog.board._legal_moves)
                    dialog._previous.invoke()
                    self.assertEqual(to_fen(dialog.board._state), fen)
                    dialog._close()
                except Exception as error:
                    errors.append(error)
                finally:
                    if dialog is not None and dialog.winfo_exists():
                        dialog.destroy()

            def choose():
                dialog = self.root.grab_current()
                button = next(child for child in dialog.winfo_children()[0].winfo_children()
                              if isinstance(child, ttk.Button) and child.cget("text") == app.t("replay.title"))
                self.root.after(0, inspect)
                button.invoke()

            try:
                self.root.deiconify()
                self.root.update()
                self.root.after(0, choose)
                app.library_button.invoke()
                if errors:
                    raise errors[0]
                self.assertIs(app.game, live)
                self.assertEqual(app.game.moves, [Move.from_uci("d2d4")])
                self.assertEqual(app.db.load_game(game_id).pgn, original_pgn)
            finally:
                app.close()

    def test_library_search_keeps_open_and_export_bound_to_filtered_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            app = self.make_app(data_layout=DataLayout(path / "data"))
            wanted = app.db.import_pgn('[White "Éva Szabó"]\n[Event "Club Cup"]\n\n1. e4 *')
            app.db.import_pgn('[White "Other player"]\n\n1. d4 *')
            errors = []

            def choose(action):
                dialog = self.root.grab_current()
                try:
                    content = dialog.winfo_children()[0]
                    children = content.winfo_children()
                    search = next(child for child in children if type(child) is ttk.Entry)
                    selection = next(child for child in children if isinstance(child, ttk.Combobox))
                    button = next(child for child in children if isinstance(child, ttk.Button)
                                  and child.cget("text") == action)
                    search.insert(0, "no matching player")
                    self.assertTrue(button.instate(("disabled",)))
                    search.delete(0, tk.END)
                    search.insert(0, "ÉVA club")
                    self.assertIn(f"#{wanted}", selection.get())
                    self.assertFalse(button.instate(("disabled",)))
                    button.invoke()
                except Exception as error:
                    errors.append(error)
                finally:
                    if dialog.winfo_exists():
                        dialog.destroy()

            try:
                target = path / "filtered.pgn"
                with patch("chess_and_chains.ui.app.filedialog.asksaveasfilename", return_value=str(target)):
                    self.root.after(0, choose, app.t("library.export"))
                    app.library_button.invoke()
                if errors:
                    raise errors[0]
                self.assertIn("1. e4 *", target.read_text(encoding="utf-8"))
                self.root.after(0, choose, app.t("library.open"))
                app.library_button.invoke()
                if errors:
                    raise errors[0]
                self.assertEqual(app.game.moves, [Move.from_uci("e2e4")])
            finally:
                app.close()

    def test_startup_reports_database_recovery_alongside_settings_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            layout = DataLayout(Path(tmp) / "data")
            damaged = b"not a SQLite database" * 20
            layout.database.write_bytes(damaged)
            layout.settings.write_text("{", encoding="utf-8")
            app = self.make_app(data_layout=layout, locale="de")
            try:
                recovered = app.db.recovered_from
                self.assertEqual(recovered.read_bytes(), damaged)
                self.assertIn(
                    f"Beschädigte Bibliothek gesichert als {recovered.name}",
                    app.interaction_text.get(),
                )
                self.assertIn("settings.json.invalid-", app.interaction_text.get())
                self.assertEqual(app.db.list_games(), [])
            finally:
                app.close()

    def test_app_variables_belong_to_its_root_with_another_window_open(self):
        other_root = create_root(self)
        app = self.make_app()
        self.assertIsNot(self.root.tk, other_root.tk)
        self.assertIs(app.interaction_text._tk, self.root.tk)
        self.assertIs(app.mode_var._tk, self.root.tk)

    def test_save_game_and_settings_persist_in_temp_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            layout = DataLayout(Path(tmp) / "data")
            app = self.make_app(data_layout=layout)
            self.assertEqual(app.save_button.cget("state"), tk.DISABLED)
            app._play_move(Move.from_uci("e2e4"))
            game_id = app._save_game()
            self.assertEqual(app.db.load_game(game_id).moves, (Move.from_uci("e2e4"),))
            app.preset_var.set(app._preset_label("level-5"))
            app._on_preset_changed()
            settings, _ = load_settings(layout.settings)
            self.assertEqual(settings.bot_preset_id, "level-5")
            app.close()

    def test_open_saved_game_to_continue_and_keep_recorded_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(data_layout=DataLayout(Path(tmp) / "data"))
            ongoing = app.db.import_pgn('[Event "Club game"]\n\n1. e4 *')
            ended = app.db.import_pgn("1. d4 d5 1/2-1/2")
            with patch.object(app, "_choose_item", return_value=1):
                app.library_button.invoke()
            self.assertIn(f"#{ongoing}", app.interaction_text.get())
            self.assertIn('[Event "Club game"]', app._current_pgn())
            app._play_move(Move.from_uci("e7e5"))
            self.assertEqual(len(app.game.moves), 2)
            with patch.object(app, "_choose_item", return_value=0), patch(
                "chess_and_chains.ui.app.messagebox.askyesno", side_effect=[False, True],
            ):
                app.library_button.invoke()
                self.assertEqual(app.game.moves[0], Move.from_uci("e2e4"))
                app.library_button.invoke()
            self.assertIn(f"#{ended}", app.interaction_text.get())
            self.assertEqual(app.game.outcome().status, GameStatus.RECORDED_RESULT)
            self.assertEqual(app.board._legal_moves, ())
            self.assertEqual(app.panel_text.get(), "Recorded result: draw")
            self.assertTrue(app._current_pgn().endswith("1/2-1/2"))
            app.close()

    def test_library_reopens_claim_with_reason_and_declared_move(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = self.make_app(data_layout=DataLayout(Path(tmp) / "data"))
            app.controller.new_game(GameSetup(initial_fen="4k3/8/8/8/8/8/8/R3K3 w - - 99 51"))
            app.controller.claim_draw(DrawClaim.FIFTY_MOVE_RULE, Move.from_uci("a1a2"))
            self.assertIsNotNone(app._save_game())
            app.start_game("human-vs-human")
            with patch.object(app, "_choose_item", return_value=0):
                app.library_button.invoke()
            self.assertEqual(app.panel_text.get(), "Draw claimed: 50-move rule by declaring Ra2")
            self.assertEqual(app.game.moves, [])
            self.assertTrue(app._current_pgn().endswith("1/2-1/2"))
            app.close()

    def test_library_keyboard_import_and_export_restore_focus(self):
        with ExitStack() as stack:
            directory = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            app = self.make_app(data_layout=DataLayout(directory / "data"))
            stack.callback(app.close)
            source, target = directory / "game.pgn", directory / "saved.pgn"
            source.write_text("1. e4 e5 *", encoding="utf-8")
            self.root.deiconify()
            self.root.update()
            app.library_button.focus_force()
            self.root.update()

            def press_action(label, key):
                deadline = time.monotonic() + 5
                pending = None
                sent = False
                keypad_bound = False
                timed_out = False
                missing_button = None

                def close_after_timeout(dialog):
                    nonlocal timed_out
                    timed_out = True
                    dialog.destroy()

                def press_when_focused():
                    nonlocal pending, sent, keypad_bound, missing_button
                    pending = None
                    dialog = self.root.grab_current()
                    content = dialog.winfo_children()[0]
                    buttons = [child for child in content.winfo_children()
                               if isinstance(child, ttk.Button)]
                    button = next((child for child in buttons if child.cget("text") == label), None)
                    if button is None:
                        # Callback exceptions do not leave wait_window. Close the
                        # chooser and fail on the unittest thread with its actual labels.
                        missing_button = f"Expected {label!r}; found {[b.cget('text') for b in buttons]!r}"
                        dialog.destroy()
                        return
                    if time.monotonic() >= deadline:
                        close_after_timeout(dialog)
                    elif not button.winfo_viewable():
                        pending = self.root.after(10, press_when_focused)
                    elif self.root.focus_get() is not button:
                        button.focus_force()
                        pending = self.root.after(10, press_when_focused)
                    else:
                        sent = True
                        keypad_bound = bool(button.bind("<KP_Enter>"))
                        button.event_generate(f"<{key}>", when="tail")
                        pending = self.root.after(1000, close_after_timeout, dialog)

                pending = self.root.after(0, press_when_focused)
                try:
                    with patch.object(app.library_button, "focus_set", wraps=app.library_button.focus_set) as restore:
                        app.library_button.invoke()
                finally:
                    if pending is not None:
                        self.root.after_cancel(pending)
                self.assertIsNone(missing_button, missing_button)
                self.assertTrue(sent, f"{label} did not receive focus")
                self.assertFalse(timed_out, f"{key} did not close the chooser for {label}")
                self.assertTrue(keypad_bound, f"{label} has no keypad Enter binding")
                restore.assert_called_once_with()
                self.assertIs(self.root.focus_lastfor(), app.library_button)

            with patch("chess_and_chains.ui.app.filedialog.askopenfilename", return_value=str(source)):
                press_action("Import PGN", "Return")
            self.assertEqual(app.game.moves, [])
            self.assertIn("Imported game #1", app.interaction_text.get())

            with patch("chess_and_chains.ui.app.filedialog.asksaveasfilename", return_value=str(target)):
                # Win32 Tk cannot synthesize this keysym (it produces keycode 0).
                press_action("Export PGN", "Return")
            self.assertIn("1. e4 e5 *", target.read_text(encoding="utf-8"))
            press_action("Cancel", "Escape")

    def test_without_data_layout_nothing_is_written(self):
        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        self.assertIsNone(app._save_game())
        self.assertIn("unavailable", app.interaction_text.get())

    def test_copy_pgn_uses_clipboard(self):
        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        app._copy_pgn()
        self.assertIn("1. e4 *", self.root.clipboard_get())

    def test_german_ui(self):
        app = self.make_app(locale="de")
        self.assertEqual(app.panel_text.get(), "Weiß am Zug")
        self.assertIn("ZWEI PERSONEN", app.header_mode_text.get())
        self.assertEqual(app.new_game_button.cget("text"), "Neue Partie")
        self.assertEqual(self.root.title(), f'{app.t("app.window_title")} · {DISPLAY_VERSION}')

    def test_keyboard_shortcut_undo(self):
        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        self.root.deiconify()
        self.root.update()
        app.board.focus_force()
        self.root.update()
        app.board.event_generate("<Control-z>", when="tail")
        self.root.update()
        self.root.withdraw()
        self.assertEqual(app.game.moves, [])

    def test_board_shows_localized_focus_until_tab_moves_on(self):
        app = self.make_app(locale="de")
        self.root.deiconify()
        self.root.update()
        app.board.focus_force()
        self.root.update()
        self.assertEqual(app.interaction_text.get(), "Fokus e2 · Weiß, Bauer")
        self.assertEqual(len(app.board.find_withtag("square-focus")), 2)

        app.board.event_generate("<Return>")
        self.assertEqual(app.interaction_text.get(), "e2 ausgewählt · 2 legale Zielfelder")
        app.board.event_generate("<Up>")
        app.board.event_generate("<Up>")
        self.assertEqual(app.interaction_text.get(), "Fokus e4 · frei")
        app.board.event_generate("<Return>")
        self.assertEqual(app.game.moves, [Move.from_uci("e2e4")])
        self.assertEqual(app.interaction_text.get(), "Fokus e4 · Weiß, Bauer")

        app.board.event_generate("<Tab>")
        self.root.update()
        self.assertEqual(self.root.focus_get(), app.tab_rail.children["play"])
        self.assertEqual(app.board.find_withtag("square-focus"), ())
        self.assertEqual(app.interaction_text.get(), "")

        app.tab_rail.children["play"].event_generate("<Shift-Tab>")
        self.root.update()
        self.assertEqual(self.root.focus_get(), app.board)
        self.assertEqual(app.interaction_text.get(), "Fokus e4 · Weiß, Bauer")
        app.interaction_text.set("Partie #1 in die Bibliothek importiert.")
        app.board.event_generate("<Tab>")
        self.root.update()
        self.assertEqual(app.interaction_text.get(), "Partie #1 in die Bibliothek importiert.")

    def test_play_panel_scrolls_to_focused_engine_settings_in_small_window(self):
        app = self.make_app(locale="de")
        self.root.deiconify()
        self.root.geometry("860x700")
        canvas = app.play_canvas
        # Force a tall status area independently of the platform font.
        app.play_panel.grid_rowconfigure(app.bot_label.grid_info()["row"], minsize=720)
        self.pump_until(lambda: canvas.winfo_height() > 100 and app.play_panel.winfo_height() > canvas.winfo_height())
        self.root.update()
        self.assertEqual(int(canvas.cget("scrollregion").split()[-1]), app.play_panel.winfo_height())
        self.assertEqual(canvas.yview()[0], 0)
        self.assertLess(canvas.yview()[1], 1)
        app.engine_button.event_generate("<FocusIn>")
        self.root.update()
        bottom = app.engine_button.winfo_rooty() + app.engine_button.winfo_height()
        self.assertLessEqual(bottom, canvas.winfo_rooty() + canvas.winfo_height() + 1)
        self.assertGreater(canvas.yview()[0], 0)
        app.new_game_button.event_generate("<FocusIn>")
        self.root.update()
        self.assertGreaterEqual(app.new_game_button.winfo_rooty(), canvas.winfo_rooty() - 1)
        self.assertGreater(app.board._square_size, 20)

    def test_small_window_keeps_board_usable(self):
        app = self.make_app()
        self.root.deiconify()
        self.root.geometry("860x700")
        self.root.update()
        self.assertGreater(app.board._square_size, 20)
        self.root.withdraw()

    def test_large_german_text_keeps_play_actions_visible_when_focused(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        app = self.make_app(locale="de", tk_dpi=192, data_layout=DataLayout(folder / "data"))
        self.root.geometry("860x700")
        self.root.deiconify()
        self.root.update()
        self.assertAlmostEqual(self.root.winfo_fpixels("1i"), 192, delta=3)
        app._play_move(Move.from_uci("e2e4"))
        app._undo()

        for button in (app.redo_button, app.library_button, app.engine_button):
            with self.subTest(action=button.cget("text")):
                self.assertGreaterEqual(button.winfo_width() + 1, button.winfo_reqwidth())
                self.assertEqual(button.cget("state"), "normal")
                button.focus_force()
                self.root.update()
                self.assertIs(self.root.focus_get(), button)
                top = button.winfo_rooty()
                viewport_top = app.play_canvas.winfo_rooty()
                self.assertGreaterEqual(top, viewport_top - 1)
                self.assertLessEqual(top + button.winfo_height(),
                                     viewport_top + app.play_canvas.winfo_height() + 1)

    def test_marble_keyboard_moves_and_tabs_with_scaled_english_text(self):
        app = self.make_app(tk_dpi=144)
        self.root.geometry("860x700")
        self.root.deiconify()
        self.root.update()
        self.assertAlmostEqual(self.root.winfo_fpixels("1i"), 144, delta=3)

        self._save_board_appearance(app, "marble", "3d")
        self.assertTrue(app.board.marble)
        app.board.focus_force()
        self.root.update()
        for key in ("Return", "Up", "Up", "Return"):
            app.board.event_generate(f"<{key}>")
        self.assertEqual(app.game.moves, [Move.from_uci("e2e4")])

        app.board.event_generate("<Tab>")
        self.root.update()
        self.assertIs(self.root.focus_get(), app.tab_rail.children["play"])
        app.tab_rail.children["play"].event_generate("<Right>")
        self.root.update()
        self.assertEqual(app.tab_rail.active, "moves")
        self.assertTrue(app.move_list.winfo_viewable())
        self.assertIn("e4", app.move_list.get(0))


class PieceRendererContractTests(unittest.TestCase):
    def test_bundled_owner_svg_set_meets_the_contract(self):
        directory = ROOT / "src" / "chess_and_chains" / "ui" / "piece_assets"
        for assets in (directory, directory / "top"):
            with self.subTest(assets=assets):
                report = validate_svg_piece_set(assets)
                self.assertTrue(report.ok, report.problems)

    def test_cli_selects_top_view_for_the_session(self):
        from chess_and_chains.__main__ import main

        with patch("chess_and_chains.ui.launch") as launch:
            self.assertEqual(main(["--piece-view", "top"]), 0)
            launch.assert_called_once_with(board_design=None, top_pieces=True)

    def test_svg_contract_accepts_clean_set_and_rejects_unsafe_files(self):
        clean = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 45 45"><circle cx="22" cy="22" r="10"/></svg>'
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertFalse(validate_svg_piece_set(folder).ok)
            for name in PIECE_FILE_NAMES:
                (folder / name).write_text(clean)
            (folder / "PROVENANCE.md").write_text("author: owner")
            self.assertTrue(validate_svg_piece_set(folder).ok)
            (folder / "wK.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script>x</script></svg>')
            (folder / "wQ.svg").write_text('<!DOCTYPE svg [<!ENTITY a "b">]><svg viewBox="0 0 1 1"/>')
            (folder / "wR.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1 1"><image xlink:href="https://x.invalid/a.png"/></svg>')
            (folder / "wB.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect onload="x()"/></svg>')
            problems = "\n".join(validate_svg_piece_set(folder).problems)
            for expected in ("forbidden element <script>", "DTD/entities", "external reference", "event handler", "viewBox"):
                self.assertIn(expected, problems)


class NativePositionEditorTests(AppTestCase):
    def test_editor_board_and_fen_actions_keep_live_game_unchanged(self):
        from chess_and_chains.chess import square_name
        from chess_and_chains.chess.positions import PositionDraft
        from chess_and_chains.ui.position_editor import PositionEditorDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        original = app.game.state
        callback_errors = []
        self.root.report_callback_exception = lambda *error: callback_errors.append(error)
        dialog = PositionEditorDialog(self.root, app.t, app.theme, PositionDraft.empty(), app.db)
        self.pump_until(lambda: dialog.board.winfo_width() > 1)
        self.root.update_idletasks()
        self.addCleanup(lambda: dialog.window.winfo_exists() and dialog.window.destroy())
        dialog.palette.current(2)
        x, y = map(round, dialog.board.square_center(4))
        dialog.board.event_generate("<ButtonPress-1>", x=x, y=y)
        dialog.board.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.assertEqual(dialog.editor.draft.board[4].kind, PieceType.KING)
        dialog._flip()
        from glide_shell.symbol_picker import SymbolPicker

        def select_black_king(picker):
            symbol = picker.registry.get("chess:b-king")
            self.assertEqual(symbol.license, "MPL-2.0")
            self.assertIsNotNone(picker.image_for(symbol))
            return picker.choose(symbol.id)

        with patch.object(SymbolPicker, "run", select_black_king):
            dialog.piece_picker.invoke()
        self.assertEqual(dialog.palette.current(), 8)
        x, y = map(round, dialog.board.square_center(60))
        dialog.board.event_generate("<ButtonPress-1>", x=x, y=y)
        dialog.board.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.assertEqual(square_name(60), "e8")
        self.assertEqual(dialog.editor.draft.board[60].color, Color.BLACK)
        dialog.title.set("Königsentwurf")
        dialog._save()
        self.assertEqual(app.db.saved_positions()[0].draft, dialog.editor.draft)
        self.assertEqual(app.game.state, original)
        dialog.window.destroy()
        self.assertEqual(callback_errors, [])


class NativeStudyTests(AppTestCase):
    def test_study_widget_opens_branch_and_preserves_live_game(self):
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.ui.study_dialog import StudyDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        repo = app.db.studies
        entry = repo.create("Nested study")
        preview = parse_study_pgn("1. e4 (1. d4 {Queen pawn}) e5 *")
        _, added = repo.import_games(entry, preview.games)
        self.assertEqual(len(added), 1)
        dialog = StudyDialog(app)
        self.pump_until(lambda: dialog.game is not None and dialog._load_request is None)
        game = preview.games[0]
        variant = game.children()[game.root.node_id][1]
        dialog.tree.selection_set(variant.node_id)
        dialog.tree.event_generate("<<TreeviewSelect>>")
        self.pump_until(lambda: dialog.node_id == variant.node_id)
        self.assertEqual(dialog.node_id, variant.node_id)
        self.assertIn("Queen pawn", dialog.notes.cget("text"))
        self.assertEqual(repo.get(entry.study_id).selected_node, variant.node_id)
        self.assertEqual(app.game.moves, [])
        dialog.window.destroy()

    def test_study_tree_shows_more_than_previous_display_limit(self):
        from chess_and_chains.chess import ChessGame, to_fen
        from chess_and_chains.chess.position_identity import PositionPath
        from chess_and_chains.chess.studies import StudyGame
        from chess_and_chains.ui.study_dialog import StudyDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        game = StudyGame.from_path(PositionPath(to_fen(ChessGame().state), ()))
        root_id = game.root.node_id
        first_moves = ChessGame().rules.legal_moves(ChessGame().state)
        for index, first in enumerate(first_moves):
            position = ChessGame()
            position.play(first)
            for second in position.rules.legal_moves(position.state):
                game, _ = game.insert_line(root_id, (first, second))
                if index >= 10:
                    continue
                branch = ChessGame(position.state, rules=position.rules)
                branch.play(second)
                for third in branch.rules.legal_moves(branch.state):
                    game, _ = game.insert_line(root_id, (first, second, third))
        self.assertGreater(len(game.nodes), 600)
        study = app.db.studies.create("Large branch tree")
        study, _ = app.db.studies.import_games(study, (game,))

        dialog = StudyDialog(app, study_id=study.study_id)
        self.pump_until(lambda: dialog.game is not None and dialog._load_request is None)
        self.assertEqual(len(dialog.game.nodes), len(game.nodes))
        self.assertTrue(all(dialog.tree.exists(node.node_id) for node in game.nodes))
        target = game.nodes[-1]
        dialog._select(target.node_id)
        self.assertEqual(
            dialog.board._state,
            game.path(target.node_id).replay(historical=True).state,
        )
        dialog.window.destroy()


class NativeOpeningLabTests(AppTestCase):
    def test_opening_study_source_opens_the_exact_saved_study_path(self):
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.ui.opening_dialog import OpeningLabDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        study = app.db.studies.create("Opening source")
        study, game_ids = app.db.studies.import_games(study, parse_study_pgn("1. e4 e5 *").games)
        dialog = OpeningLabDialog(app)
        dialog.move_tree.selection_set("e2e4")
        dialog._show_move_sources()
        self.assertEqual(len(dialog._source_refs), 1)

        dialog.related_source_box.current(0)
        with patch.object(app, "open_study_workspace") as open_study:
            dialog.related_source_box.event_generate("<<ComboboxSelected>>")
            open_study.assert_not_called()
            dialog.open_source_button.invoke()
        open_study.assert_called_once()
        self.assertEqual(open_study.call_args.args[0], study.study_id)
        self.assertEqual(open_study.call_args.kwargs["game_id"], game_ids[0])
        self.assertEqual(open_study.call_args.kwargs["origin"], "opening")
        opened_game = app.db.studies.load_game(game_ids[0])
        self.assertIn(open_study.call_args.kwargs["node_id"], {node.node_id for node in opened_game.nodes})

    def test_opening_lab_explores_played_game_and_creates_repertoire_exercise(self):
        from chess_and_chains.chess import ChessGame
        from chess_and_chains.chess.openings import RepertoireRole
        from chess_and_chains.puzzles.training import PuzzleKey
        from chess_and_chains.ui.opening_dialog import OpeningLabDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        game = ChessGame()
        game.play_uci("e2e4")
        game.play_uci("e7e5")
        app.db.save_game(game, mode="human-vs-human")
        rep = app.db.repertoires.create("King's Pawn", Color.WHITE)
        app.db.repertoires.save(rep)

        dialog = OpeningLabDialog(app, focus_repertoire=True)
        self.root.update_idletasks()
        self.assertIn("e2e4", dialog.move_tree.get_children())
        dialog.move_tree.selection_set("e2e4")
        dialog._add_selected_to_rep(RepertoireRole.OWN_MAIN)
        dialog._train_repertoire()
        self.root.update_idletasks()
        exercises = app.db.personal_exercises()
        self.assertEqual(len(exercises), 1)
        key = PuzzleKey.personal(exercises[0].exercise.exercise_id, exercises[0].exercise.revision)
        self.assertIsNotNone(app.db.personal_exercise(key))
        chain_id = f"personal:{exercises[0].exercise.puzzle_id}"
        self.assertIsNotNone(app.db.load_training_checkpoint(chain_id))
        self.assertEqual(app._desktop.current, "board")
        self.assertEqual(app.active_panel, "puzzles")
        dialog.window.destroy()


class NativeUnifiedLibraryTests(AppTestCase):
    def test_unified_library_lists_all_four_kinds_and_filters(self):
        from chess_and_chains.chess import ChessGame, Color
        from chess_and_chains.chess.positions import PositionDraft
        from chess_and_chains.ui.library_dialog import UnifiedLibraryDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        app.db.save_game(ChessGame(), mode="human-vs-human")
        app.db.save_position(PositionDraft.empty(), title="Lib Pos")
        app.db.studies.create("Lib Study")
        app.db.repertoires.create("Lib Rep", Color.WHITE)

        dialog = UnifiedLibraryDialog(app)
        self.root.update_idletasks()
        self.assertEqual(len(dialog.tree.get_children()), 4)
        dialog.kind_var.set("study")
        dialog._refresh()
        self.assertEqual(len(dialog.tree.get_children()), 1)
        dialog.window.destroy()

        from chess_and_chains.application.commands import CommandContext, CommandId
        from chess_and_chains.application.navigation import WorkspaceArea

        app._show_panel("puzzles")
        self.assertEqual(app.navigation.current.area, WorkspaceArea.PUZZLE)
        res = app.command_bus.dispatch(CommandId.PLAY_NEW, CommandContext(confirmed=True))
        self.assertEqual(res.status.value, "ok", res.error)


    def test_library_pages_and_rejects_changed_selection_from_the_ui(self):
        from chess_and_chains.ui.library_dialog import UnifiedLibraryDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        older = app.db.studies.create("Same name")
        for _ in range(100):
            app.db.studies.create("Same name")
        dialog = UnifiedLibraryDialog(app)
        self.assertEqual(len(dialog.tree.get_children()), 100)
        dialog.next.invoke()
        selected = f"study:{older.study_id}"
        self.assertEqual(dialog.tree.get_children(), (selected,))
        dialog.tree.selection_set(selected)
        app.db.studies.update(older, title="New title")
        with patch.object(app, "_open_studies") as open_study:
            dialog._open_selected()
            open_study.assert_not_called()
        self.assertIn("Library entry changed", dialog.status.cget("text"))
        dialog.previous.invoke()
        self.assertEqual(dialog.tree.get_children(), ())
        self.assertIn("Library results changed", dialog.status.cget("text"))
        dialog._refresh()
        self.assertEqual(dialog.page.total_count, 101)
        dialog.window.destroy()


    def test_study_game_search_keeps_scope_and_blocks_stale_native_selection(self):
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.ui.study_game_search import StudyGameSearchDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        first, first_games = app.db.studies.create_from_import(
            "Study one", parse_study_pgn('[White "Änne"]\n\n1. e4 *').games,
        )
        _, second_games = app.db.studies.create_from_import(
            "Study two", parse_study_pgn('[White "Änne"]\n\n1. d4 *').games,
        )
        dialog = StudyGameSearchDialog(app, self.root, first.study_id)
        dialog.fields["tag_key"].set("white")
        dialog.fields["tag_value"].set("änne")
        dialog.search()
        self.assertEqual(dialog.tree.get_children(), first_games)
        dialog.current.set(False)
        dialog.search()
        self.assertEqual(set(dialog.tree.get_children()), {*first_games, *second_games})
        dialog.tree.selection_set(first_games[0])
        app.db.studies.update(first, description="changed")
        with patch.object(app, "_open_studies") as opened:
            dialog._open()
            opened.assert_not_called()
            self.assertIn("Refresh", dialog.status.cget("text"))
            dialog.search()
            dialog.tree.selection_set(first_games[0])
            dialog._open()
            self.assertEqual(opened.call_args.kwargs["game_id"], first_games[0])
            self.assertEqual(opened.call_args.kwargs["study_id"], first.study_id)
        self.assertEqual(dialog.fields["tag_value"].get(), "änne")
        dialog.window.destroy()


class NativeEndgameLabTests(AppTestCase):
    def test_opening_endgame_and_position_studios_mount_in_workspace_host(self):
        from chess_and_chains.application.navigation import WorkspaceArea

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))

        self.assertTrue(app._open_opening_lab())
        self.root.update_idletasks()
        openings = app._desktop.view("openings")
        self.assertIsNotNone(openings)
        self.assertTrue(openings.lab.embedded)
        self.assertEqual(app.navigation.current.area, WorkspaceArea.OPENING)

        from chess_and_chains.chess import Color

        repertoire = app.db.repertoires.create("Focused repertoire", Color.WHITE)
        app.db.repertoires.save(repertoire)
        repertoire_id = repertoire.metadata.repertoire_id
        self.assertTrue(app._open_opening_lab(
            focus_repertoire=True,
            repertoire_id=repertoire_id,
        ))
        self.root.update_idletasks()
        self.assertIs(app._desktop.view("openings"), openings)
        self.assertEqual(openings.repertoire_id, repertoire_id)
        self.assertEqual(openings.lab.repertoire.metadata.repertoire_id, repertoire_id)

        self.assertTrue(app._open_endgame_lab(initial_fen="8/8/8/8/8/8/5k2/7K w - - 0 1"))
        self.root.update_idletasks()
        endgames = app._desktop.view("endgames")
        self.assertIsNotNone(endgames)
        self.assertTrue(endgames.lab.embedded)
        self.assertEqual(endgames.lab._selected.endgame_id, "editor-snapshot")
        self.assertEqual(app.navigation.current.area, WorkspaceArea.ENDGAME)
        from unittest.mock import patch
        with patch.object(app, "_start_editor_game") as start_game:
            endgames.lab._play_selected()
            start_game.assert_called_once()
            self.assertTrue(endgames.winfo_exists())
        with patch.object(app, "_open_position_editor") as open_editor:
            endgames.lab._open_in_editor()
            open_editor.assert_called_once()
            self.assertTrue(endgames.winfo_exists())
        endgames.lab._add_to_study()
        self.root.update_idletasks()
        self.assertTrue(endgames.winfo_exists())
        self.assertEqual(app.navigation.current.area, WorkspaceArea.STUDY)
        self.assertTrue(app._open_endgame_lab())
        self.root.update_idletasks()
        self.assertIs(app._desktop.view("endgames"), endgames)
        self.assertTrue(endgames.lab.frame.winfo_exists())

        app._desktop.show("positions")
        self.root.update_idletasks()
        positions = app._desktop.view("positions")
        self.assertIsNotNone(positions)
        from chess_and_chains.chess.positions import PositionDraft

        saved = app.db.save_position(
            PositionDraft.from_fen("8/8/8/8/8/8/5k2/7K w - - 0 1"),
            title="Saved endgame",
        )
        positions.refresh()
        positions.tree.selection_set(saved.position_id)
        with patch.object(app, "_open_position_editor") as open_editor:
            positions.open_button.invoke()
            open_editor.assert_called_once_with(saved_position=saved)

        with patch.object(app, "_open_position_editor") as open_editor:
            positions.new_button.invoke()
            open_editor.assert_called_once()

    def test_endgame_lab_filters_material_and_creates_exercise(self):
        from chess_and_chains.puzzles.training import PuzzleKey
        from chess_and_chains.ui.endgame_dialog import EndgameLabDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        dialog = EndgameLabDialog(app)
        self.root.update_idletasks()
        self.assertEqual(dialog.category_box.current(), 0)
        self.assertIn("local-kqk-dual-mate", dialog.tree.get_children())
        dialog.theme_box.current(dialog._theme_ids.index("queenEndgame"))
        dialog._refresh()
        self.assertEqual(
            set(dialog.tree.get_children()),
            {"local-kqk-dual-mate", "local-kqk-stalemate-trap"},
        )
        dialog.theme_box.current(0)
        dialog._refresh()
        dialog.tree.selection_set("local-kqk-dual-mate")
        dialog._on_select()
        self.assertIn("Bounded rule proof", dialog.detail.cget("text"))
        self.assertIn("not theoretical proofs", dialog.detail.cget("text"))
        underpromotion = "local-kpk-promotion-underpromo"
        dialog._select_fixture(underpromotion)
        self.assertIn("Curated goal (not a proof)", dialog.detail.cget("text"))
        self.assertIn("No tablebase result is claimed", dialog.detail.cget("text"))
        dialog._select_fixture("local-dead-bare-kings")
        self.assertIn("Rules:", dialog.detail.cget("text"))
        dialog._select_fixture("local-kqk-dual-mate")
        dialog._create_exercise()
        self.root.update_idletasks()
        exercises = app.db.personal_exercises()
        self.assertEqual(len(exercises), 1)
        key = PuzzleKey.personal(exercises[0].exercise.exercise_id, exercises[0].exercise.revision)
        self.assertIsNotNone(app.db.personal_exercise(key))
        dialog.window.destroy()


class NativeBoardAnnotationsTests(AppTestCase):
    def test_study_dialog_renders_and_updates_board_annotations(self):
        from chess_and_chains.chess.annotations import ArrowMark, MarkColor, SquareMark, parse_board_marks
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.ui.study_dialog import StudyDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        study = app.db.studies.create("Annotated Study")
        games = parse_study_pgn("1. e4 {[%cal Ge2e4] [%csl Rd4]} *").games
        study, added = app.db.studies.import_games(study, games)

        from unittest.mock import patch

        dialog = StudyDialog(app)
        dialog.study_picker.current(0)
        dialog._open_study()
        self.pump_until(lambda: dialog.game is not None and dialog._load_request is None)
        child = dialog.game.mainline()[0]
        with patch.object(dialog.board, "winfo_width", return_value=400), \
             patch.object(dialog.board, "winfo_height", return_value=400):
            dialog._select(child.node_id)
            self.root.update_idletasks()
            self.assertEqual(dialog.board._arrows, (ArrowMark(MarkColor.GREEN, "e2", "e4"),))
            self.assertEqual(dialog.board._squares, (SquareMark(MarkColor.RED, "d4"),))
            self.assertTrue(dialog.board.find_withtag("annotation_overlay"))
        with patch("chess_and_chains.ui.study_dialog.simpledialog.askstring", return_value="Updated note"):
            dialog._comment()
        stored = app.db.studies.load_game(dialog.game.game_id)
        updated_node = next(node for node in stored.nodes if node.node_id == child.node_id)
        self.assertIn("Updated note", updated_node.annotations[0].text)
        self.assertEqual(
            parse_board_marks(updated_node.annotations[0].text).arrows,
            (ArrowMark(MarkColor.GREEN, "e2", "e4"),),
        )
        self.assertEqual(
            parse_board_marks(updated_node.annotations[0].text).squares,
            (SquareMark(MarkColor.RED, "d4"),),
        )
        dialog.window.destroy()


class ProductIntegrityUiTests(AppTestCase):
    def test_pi01_pi04_position_editor_uses_valid_intent_and_restores_route_on_cancel(self):
        from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
        from chess_and_chains.application.navigation import WorkspaceArea

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        self.assertEqual(app.navigation.current.area, WorkspaceArea.PLAY)

        observed_areas: list[WorkspaceArea] = []

        def close_editor():
            dialog = self.root.grab_current()
            if dialog is not None and dialog is not self.root:
                observed_areas.append(app.navigation.current.area)
                dialog.destroy()
            else:
                self.root.after(10, close_editor)

        pending = self.root.after(10, close_editor)
        try:
            res = app.command_bus.dispatch(CommandId.POSITION_OPEN_EDITOR, CommandContext())
        finally:
            self.root.after_cancel(pending)
        self.assertEqual(observed_areas, [WorkspaceArea.POSITION])
        self.assertEqual(app.navigation.current.area, WorkspaceArea.PLAY)
        self.assertEqual(res.status, CommandStatus.BLOCKED)

    def test_pi02_unified_library_opens_exact_selected_entities(self):
        from chess_and_chains.chess import ChessGame, Color, Move
        from chess_and_chains.chess.positions import PositionDraft
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.ui.library_dialog import UnifiedLibraryDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))

        # Two distinct positions
        p1 = app.db.save_position(PositionDraft.from_fen("4k3/8/8/8/8/8/4Q3/4K3 w - - 0 1"), title="Pos Alpha", note="Note A")
        p2 = app.db.save_position(PositionDraft.from_fen("4k3/8/8/8/8/8/3R4/4K3 w - - 0 1"), title="Pos Beta", note="Note B")

        # Two distinct studies
        s1 = app.db.studies.create("Study One")
        s1, _ = app.db.studies.import_games(s1, parse_study_pgn("1. e4 e5 *").games)
        s2 = app.db.studies.create("Study Two")
        s2, _ = app.db.studies.import_games(s2, parse_study_pgn("1. d4 d5 *").games)

        # Two distinct repertoires
        r1 = app.db.repertoires.create("Rep White", Color.WHITE)
        r2 = app.db.repertoires.create("Rep Black", Color.BLACK)

        # Two distinct games
        g1 = ChessGame()
        g1.play(Move.from_uci("e2e4"))
        gid1 = app.db.save_game(g1, mode="human-vs-human")
        g2 = ChessGame()
        g2.play(Move.from_uci("d2d4"))
        gid2 = app.db.save_game(g2, mode="human-vs-human")

        # Test opening Pos Alpha vs Pos Beta
        opened_positions: list[tuple[str, str, int]] = []

        def capture_pos(game=None, *, source=None, saved_position=None):
            opened_positions.append((saved_position.position_id, saved_position.title, saved_position.revision))
            return False

        with patch.object(app, "_open_position_editor", side_effect=capture_pos):
            for pos in (p1, p2):
                lib = UnifiedLibraryDialog(app)
                lib.tree.selection_set(f"position:{pos.position_id}")
                lib._open_selected()
        self.assertEqual(opened_positions, [(p1.position_id, "Pos Alpha", p1.revision), (p2.position_id, "Pos Beta", p2.revision)])

        # Test opening Study One vs Study Two
        opened_studies: list[str] = []
        with patch.object(app, "_open_studies", side_effect=lambda *a, study_id=None, **kw: opened_studies.append(study_id) or True):
            for st in (s1, s2):
                lib = UnifiedLibraryDialog(app)
                lib.tree.selection_set(f"study:{st.study_id}")
                lib._open_selected()
        self.assertEqual(opened_studies, [s1.study_id, s2.study_id])

        # A stale Library selection must stay visible and never open another study.
        lib = UnifiedLibraryDialog(app)
        lib.tree.selection_set(f"study:{s1.study_id}")
        app.db.studies.delete(s1)
        with patch.object(app, "_open_studies") as open_study:
            lib._open_selected()
            open_study.assert_not_called()
        self.assertTrue(lib.window.winfo_exists())
        self.assertIn("Study no longer exists", lib.status.cget("text"))
        lib.window.destroy()


        # Test opening Rep White vs Rep Black
        opened_reps: list[str] = []
        with patch.object(app, "_open_opening_lab", side_effect=lambda *a, repertoire_id=None, **kw: opened_reps.append(repertoire_id) or True):
            for rep in (r1, r2):
                lib = UnifiedLibraryDialog(app)
                lib.tree.selection_set(f"repertoire:{rep.metadata.repertoire_id}")
                lib._open_selected()
        self.assertEqual(opened_reps, [r1.metadata.repertoire_id, r2.metadata.repertoire_id])

        # Test opening Game 1 vs Game 2
        opened_games: list[int] = []
        with patch.object(app, "_open_saved_replay", side_effect=lambda saved: opened_games.append(saved.id)):
            for gid in (gid1, gid2):
                lib = UnifiedLibraryDialog(app)
                lib.tree.selection_set(f"game:{gid}")
                lib._open_selected()
        self.assertEqual(opened_games, [gid1, gid2])

    def test_pi03_command_bus_covers_all_commands_and_enforces_contracts(self):
        from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        self.assertEqual(set(app.command_bus.registered_ids()), set(CommandId))

        # Blocked undo when no moves
        self.assertEqual(app.command_bus.dispatch(CommandId.PLAY_UNDO, CommandContext()).status, CommandStatus.BLOCKED)
        # Legal move via bus -> OK; illegal move -> BLOCKED
        self.assertEqual(app.command_bus.dispatch(CommandId.PLAY_MOVE, CommandContext(), {"move": "e2e4"}).status, CommandStatus.OK)
        self.assertEqual(app.command_bus.dispatch(CommandId.PLAY_MOVE, CommandContext(), {"move": "e2e5"}).status, CommandStatus.BLOCKED)
        # Resign without confirmation -> NEEDS_CONFIRMATION; with confirmation -> OK
        self.assertEqual(app.command_bus.dispatch(CommandId.PLAY_RESIGN, CommandContext()).status, CommandStatus.NEEDS_CONFIRMATION)
        self.assertEqual(app.command_bus.dispatch(CommandId.PLAY_RESIGN, CommandContext(confirmed=True)).status, CommandStatus.OK)
        # Analysis without real engine -> BLOCKED
        self.assertEqual(app.command_bus.dispatch(CommandId.ANALYSIS_START, CommandContext()).status, CommandStatus.BLOCKED)

    def test_new_game_ui_aborts_stale_confirmation_without_replacing_game(self):
        from chess_and_chains.application.commands import CommandId

        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        game = app.game

        def change_game(*args, **kwargs):
            app._play_move(Move.from_uci("e7e5"))
            return True

        with patch("chess_and_chains.ui.app.messagebox.askyesno", side_effect=change_game):
            app._new_game()
        self.assertIs(app.game, game)
        self.assertEqual([move.to_uci() for move in game.moves], ["e2e4", "e7e5"])
        self.assertIn("active game changed", app.interaction_text.get())

        with patch.object(app.command_bus, "dispatch", wraps=app.command_bus.dispatch) as dispatch:
            app._undo()
            app._redo()
        self.assertEqual([call.args[0] for call in dispatch.call_args_list], [CommandId.PLAY_UNDO, CommandId.PLAY_REDO])
        self.assertEqual([move.to_uci() for move in game.moves], ["e2e4", "e7e5"])

    def test_navigation_command_updates_native_panel_and_back(self):
        from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
        from chess_and_chains.application.navigation import AppRoute, WorkspaceArea

        app = self.make_app()
        app._play_move(Move.from_uci("e2e4"))
        game = app.game
        dispatch = app.command_bus.dispatch
        opened = dispatch(CommandId.NAVIGATE_OPEN, CommandContext(), {"route": AppRoute(WorkspaceArea.PUZZLE)})
        self.assertEqual(opened.status, CommandStatus.OK)
        self.assertEqual(app.active_panel, "puzzles")
        self.assertEqual(app.navigation.current.area, WorkspaceArea.PUZZLE)
        returned = dispatch(CommandId.NAVIGATE_BACK, CommandContext())
        self.assertEqual(returned.status, CommandStatus.OK)
        self.assertEqual(app.active_panel, "play")
        self.assertIs(app.game, game)
        self.assertEqual([move.to_uci() for move in game.moves], ["e2e4"])
        training = dispatch(
            CommandId.NAVIGATE_OPEN,
            CommandContext(),
            {"route": AppRoute(WorkspaceArea.TRAINING)},
        )
        self.assertEqual(training.status, CommandStatus.OK, training.error)
        self.assertEqual(app._desktop.current, "training")
        self.assertIsNotNone(app._desktop.view("training"))
        self.assertEqual(app.navigation.current.area, WorkspaceArea.TRAINING)
        training_back = dispatch(CommandId.NAVIGATE_BACK, CommandContext())
        self.assertEqual(training_back.status, CommandStatus.OK)
        self.assertEqual(app.navigation.current.area, WorkspaceArea.PLAY)
        analysis = dispatch(
            CommandId.NAVIGATE_OPEN,
            CommandContext(),
            {"route": AppRoute(WorkspaceArea.ANALYSIS)},
        )
        self.assertEqual(analysis.status, CommandStatus.OK, analysis.error)
        self.assertEqual(app._desktop.current, "analysis")
        self.assertIsNotNone(app._desktop.view("analysis"))
        self.assertEqual(app.navigation.current.area, WorkspaceArea.ANALYSIS)
        analysis_back = dispatch(CommandId.NAVIGATE_BACK, CommandContext())
        self.assertEqual(analysis_back.status, CommandStatus.OK)
        self.assertIs(app.game, game)
        studies = dispatch(CommandId.NAVIGATE_OPEN, CommandContext(), {"route": AppRoute(WorkspaceArea.STUDY)})
        self.assertEqual(studies.status, CommandStatus.OK, studies.error)
        self.assertEqual(app._desktop.current, "studies")
        self.assertIsNotNone(app._desktop.view("studies"))
        self.assertEqual(app.navigation.current.area, WorkspaceArea.STUDY)
        studies_back = dispatch(CommandId.NAVIGATE_BACK, CommandContext())
        self.assertEqual(studies_back.status, CommandStatus.OK)
        self.assertEqual(app.navigation.current.area, WorkspaceArea.PLAY)

    def test_study_workspace_lists_and_opens_selected_study(self):
        from chess_and_chains.chess.study_pgn import parse_study_pgn

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        study = app.db.studies.create("Opening Preparation")
        study, _ = app.db.studies.import_games(study, parse_study_pgn("1. e4 e5 2. Nf3 *").games)
        study = app.db.studies.update(study, favorite=True)
        archived = app.db.studies.create("Archived analysis")
        app.db.studies.update(archived, archived=True)

        app.open_study_workspace()
        workspace = app._desktop.view("studies")
        self.assertEqual(app.navigation.current.area.value, "study")
        self.assertIn(study.study_id, workspace.tree.get_children())
        self.assertEqual(workspace.tree.item(study.study_id, "text"), "★ Opening Preparation")
        self.assertIn("1 games", workspace.detail.cget("text"))

        workspace.tree.selection_set(study.study_id)
        workspace._open_selected()
        self.assertTrue(workspace.editor.embedded)
        self.assertEqual(workspace.editor.study.study_id, study.study_id)
        self.assertEqual(app.navigation.current.entity_id, study.study_id)

        workspace.favorites.set(True)
        workspace.refresh()
        self.assertEqual(workspace.tree.get_children(), (study.study_id,))
        workspace.favorites.set(False)
        workspace.archived.set(True)
        workspace.refresh()
        self.assertEqual(set(workspace.tree.get_children()), {study.study_id, archived.study_id})
        workspace.query.set("Opening")
        workspace.archived.set(False)
        workspace.refresh()
        self.assertEqual(workspace.tree.get_children(), (study.study_id,))

    def test_integrated_study_editor_syncs_board_navigation_and_analysis_context(self):
        from unittest.mock import patch
        from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
        from chess_and_chains.chess import Move
        from chess_and_chains.chess.study_pgn import parse_study_pgn

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        app._play_move(Move.from_uci("e2e4"))
        live_game = app.game
        live_moves = tuple(live_game.moves)
        study = app.db.studies.create("Integrated editor")
        study, added = app.db.studies.import_games(
            study, parse_study_pgn("1. e4 e5 2. Nf3 *").games,
        )

        app.open_study_workspace(study.study_id)
        workspace = app._desktop.view("studies")
        editor = workspace.editor
        self.assertTrue(editor.embedded)
        self.assertIs(editor.window, app.root)
        self.pump_until(lambda: editor.game is not None and editor._load_request is None)
        game = editor.game
        root = game.root
        move_d4 = next(move for move in game.path(root.node_id).replay().rules.legal_moves(
            game.path(root.node_id).replay().state,
        ) if move.to_uci() == "d2d4")
        editor._select(root.node_id)
        editor._play((move_d4,))
        self.assertTrue(editor.tree.exists(editor.node_id))
        self.assertIn(editor.node_id, tuple(node.node_id for node in editor.game.children()[root.node_id]))

        mainline_node = editor.game.mainline()[0]
        editor._select(mainline_node.node_id)
        with patch("chess_and_chains.ui.study_dialog.simpledialog.askstring", return_value="Study comment"):
            editor._comment()
        persisted_game = app.db.studies.load_game(added[0])
        persisted_node = next(node for node in persisted_game.nodes if node.node_id == mainline_node.node_id)
        self.assertIn("Study comment", persisted_node.annotations[0].text)
        expected_position = editor.game.path(mainline_node.node_id).replay(historical=True)
        self.assertEqual(editor.board._state, expected_position.state)
        self.assertEqual(tuple(live_game.moves), live_moves)
        self.assertIs(app.game, live_game)

        editor._analysis_workspace()
        analysis = app._desktop.view("analysis")
        self.assertEqual(tuple(analysis.game.moves), tuple(expected_position.moves))
        self.assertEqual(analysis.study_context["study_id"], study.study_id)
        self.assertEqual(analysis.study_context["game_id"], added[0])
        self.assertEqual(analysis.study_context["node_id"], mainline_node.node_id)
        self.assertEqual(analysis.study_context["revision"], app.db.studies.get(study.study_id).revision)
        returned = app.command_bus.dispatch(CommandId.NAVIGATE_BACK, CommandContext())
        self.assertEqual(returned.status, CommandStatus.OK, returned.error)
        self.assertEqual(app._desktop.current, "studies")
        self.assertEqual(workspace.editor.node_id, mainline_node.node_id)
        self.assertEqual(tuple(live_game.moves), live_moves)

    def test_study_position_accepts_completed_saved_analysis_and_rejects_foreign_provenance(self):
        from chess_and_chains.chess import ChessGame
        from chess_and_chains.engines.analysis import (
            AnalysisConfiguration, AnalysisLine, AnalysisProgress, AnalysisResult,
            Evaluation, EvaluationKind, JobStatus, ScoreBound,
        )

        app = self.make_app()
        game = ChessGame()
        game.play(Move.from_uci("e2e4"))
        reply = Move.from_uci("e7e5")
        configuration = AnalysisConfiguration("sf19", "Stockfish 19", "test", "19", (), 250, 1, 1, False)

        def progress(history):
            result = AnalysisResult(
                initial_fen=to_fen(game.initial_state), history=history, fen=to_fen(game.state),
                turn=Color.BLACK, configuration=configuration,
                lines=(AnalysisLine(1, (reply,), Evaluation(EvaluationKind.CENTIPAWNS, -20, ScoreBound.EXACT), depth=10),),
                best_move=reply, elapsed_ms=20,
            )
            return AnalysisProgress("saved-run", JobStatus.COMPLETED, 1, (result,))

        analysis = app._desktop.show("analysis")
        context = dict(study_id="study", study_title="Study", game_id="game", node_id="node", revision=1)
        analysis.set_study_position(game, progress=progress(tuple(game.moves)), **context)
        self.assertEqual(analysis.study_context["node_id"], "node")
        with self.assertRaises(ValueError):
            analysis.set_study_position(game, progress=progress(()), **context)

    def test_custom_learning_period_prompt_is_localised_and_cancellable(self):
        from datetime import datetime, timezone

        app = self.make_app()
        now = datetime(2026, 11, 29, tzinfo=timezone.utc)
        with patch("chess_and_chains.ui.app.simpledialog.askinteger", return_value=None) as ask, \
                patch.object(app, "_choose_item") as choose:
            app._show_custom_learning_period((), now)
        self.assertEqual(ask.call_args.args, (app.t("learning.custom_period"), app.t("learning.custom_days")))
        choose.assert_not_called()
        with patch("chess_and_chains.ui.app.simpledialog.askinteger", return_value=14), \
                patch.object(app, "_choose_item", side_effect=[0, None]) as choose:
            app._show_custom_learning_period((), now)
        self.assertEqual(choose.call_count, 2)

    def test_study_mate_exercise_opens_connected_learning_after_validated_save(self):
        from unittest.mock import patch
        from chess_and_chains.chess.study_pgn import parse_study_pgn

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        study = app.db.studies.create("Study mate")
        study, _ = app.db.studies.import_games(
            study,
            parse_study_pgn(
                '[SetUp "1"]\n[FEN "k7/3Q4/8/K7/8/8/8/8 w - - 0 1"]\n\n*',
            ).games,
        )
        app.open_study_workspace(study.study_id)
        workspace = app._desktop.view("studies")
        self.pump_until(lambda: workspace.editor.game is not None and workspace.editor._load_request is None)

        with patch("chess_and_chains.ui.app.messagebox.askyesno", return_value=True):
            workspace.editor._learn()
            self.pump_until(lambda: bool(app.db.personal_exercises()))

        exercise = app.db.personal_exercises()[0].exercise
        self.assertEqual(exercise.source.kind, "study")
        self.assertEqual(exercise.source.source_id, workspace.editor.game.game_id)
        self.assertEqual(app._desktop.current, "training")
        learning = app._desktop.view("training")
        self.assertIn("1", learning.personal_label.cget("text"))

    def test_study_commands_import_atomically_and_check_annotation_revision(self):
        from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
        from chess_and_chains.chess.annotations import ArrowMark, MarkColor

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        dispatch = app.command_bus.dispatch
        bad = dispatch(CommandId.STUDY_IMPORT, CommandContext(), {"pgn_text": "1. e9 *"})
        self.assertEqual(bad.status, CommandStatus.BLOCKED)
        self.assertEqual(app.db.studies.summaries(), ())

        imported = dispatch(CommandId.STUDY_IMPORT, CommandContext(), {
            "pgn_text": "1. e4 {text [%clk 0:01:00]} *",
        })
        self.assertEqual(imported.status, CommandStatus.OK)
        study = app.db.studies.get(imported.data["study_id"])
        game = app.db.studies.load_game(imported.data["added"][0])
        node = game.mainline()[0]
        payload = {"study_id": study.study_id, "node_id": node.node_id,
                   "arrows": (ArrowMark(MarkColor.GREEN, "e2", "e4"),)}
        context = CommandContext(entity_id=game.game_id, expected_revision=study.revision)
        result = dispatch(CommandId.STUDY_ANNOTATE, context, payload)
        self.assertEqual(result.status, CommandStatus.OK, result.error)
        self.assertIn("[%clk 0:01:00]", result.data)
        self.assertIn("[%cal Ge2e4]", result.data)
        self.assertEqual(dispatch(CommandId.STUDY_ANNOTATE, context, payload).status, CommandStatus.ERROR)
        self.assertEqual(app.db.studies.get(study.study_id).revision, study.revision + 1)

    def test_pi05_study_dialog_graphical_board_marks_flip_and_roundtrip(self):
        from chess_and_chains.chess import parse_square
        from chess_and_chains.chess.annotations import ArrowMark, MarkColor, SquareMark, parse_board_marks
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.ui.study_dialog import StudyDialog

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        study = app.db.studies.create("Graphical Marks Study")
        games = parse_study_pgn("1. e4 {Keep prose [%clk 0:05:00]} *").games
        study, _ = app.db.studies.import_games(study, games)

        dialog = StudyDialog(app, study_id=study.study_id)
        self.pump_until(lambda: dialog.game is not None and dialog._load_request is None)
        child = dialog.game.mainline()[0]
        dialog._select(child.node_id)

        # Toggle green arrow e2->e4 and red square d4 via graphical handler, including flipped board
        dialog.mark_color_var.set(MarkColor.GREEN.value)
        dialog._on_board_mark(parse_square("e2"), parse_square("e4"))
        dialog.mark_color_var.set(MarkColor.RED.value)
        dialog._on_board_mark(parse_square("d4"), parse_square("d4"))
        dialog._flip_board()
        self.assertEqual(dialog.board._orientation, "black")
        dialog.mark_color_var.set(MarkColor.BLUE.value)
        dialog._on_board_mark(parse_square("g1"), parse_square("f3"))

        reloaded_game = app.db.studies.load_game(dialog.game.game_id)
        reloaded = next(n for n in reloaded_game.nodes if n.node_id == child.node_id)
        text = reloaded.annotations[0].text
        self.assertIn("Keep prose", text)
        self.assertIn("[%clk 0:05:00]", text)
        marks = parse_board_marks(text)
        self.assertEqual(marks.arrows, (ArrowMark(MarkColor.GREEN, "e2", "e4"), ArrowMark(MarkColor.BLUE, "g1", "f3")))
        self.assertEqual(marks.squares, (SquareMark(MarkColor.RED, "d4"),))

        # Toggle off the green arrow
        dialog.mark_color_var.set(MarkColor.GREEN.value)
        dialog._on_board_mark(parse_square("e2"), parse_square("e4"))
        reloaded2_game = app.db.studies.load_game(dialog.game.game_id)
        reloaded2 = next(n for n in reloaded2_game.nodes if n.node_id == child.node_id)
        marks2 = parse_board_marks(reloaded2.annotations[0].text)
        self.assertEqual(marks2.arrows, (ArrowMark(MarkColor.BLUE, "g1", "f3"),))
        dialog.window.destroy()

    def test_pi06_connected_learning_prerequisites_abort_restart_and_analytics_ui(self):
        from chess_and_chains.application.learning import TrainingCatalog
        from chess_and_chains.puzzles import DEMO_PACK_ID, load_demo_pack
        from chess_and_chains.puzzles.training import ChainKind, PuzzleKey, TrainingChain

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = self.make_app(data_layout=DataLayout(Path(directory.name) / "data"))
        demo = load_demo_pack()
        keys = tuple(PuzzleKey(DEMO_PACK_ID, p.puzzle_id) for p in demo.puzzles[:2])
        cat = TrainingCatalog(app.db, app._pack_library).resolve(keys)
        c1 = TrainingChain("pi-c1", "First Chain", "Goal 1", (keys[0],), kind=ChainKind.THEMATIC)
        c2 = TrainingChain("pi-c2", "Dependent Chain", "Goal 2", (keys[1],), prerequisites=("pi-c1",), kind=ChainKind.THEMATIC)
        app.db.save_training_chain(c1, cat)
        app.db.save_training_chain(c2, cat)

        # c2 is blocked until c1 is completed
        self.assertFalse(app._activate_learning_chain(c2))
        self.assertIn("pi-c1", app.interaction_text.get())

        # Activate c1, then abort and restart via UI methods
        self.assertTrue(app._activate_learning_chain(c1))
        self.assertTrue(app._abort_chain_by_id("pi-c1", confirm=False))
        self.assertIsNone(app._chain)
        self.assertTrue(app._restart_chain_by_id(c1, confirm=False))
        self.assertIsNotNone(app._chain)
        outcomes = app.db.training_session_outcomes(chain_id="pi-c1")
        self.assertEqual([o.outcome for o in outcomes], ["aborted"])


if __name__ == "__main__":
    unittest.main()


class OfflineBundleUiTests(AppTestCase):
    """Package 3.4: a fresh profile gets Stockfish and the full catalogue without user action."""

    def test_fresh_profile_provisions_bundled_engine_and_catalogue(self):
        from chess_and_chains.application.home_dashboard import CatalogueState, EngineState
        from chess_and_chains.chess.study_pgn import parse_study_pgn
        from chess_and_chains.resources.bundled import discover_bundle, ENV_OFFLINE_BUNDLE_DIR
        from chess_and_chains.resources.provisioning import provision_puzzle_pack
        from tests.test_offline_bundle import build_bundle

        entered = threading.Event()
        release = threading.Event()

        def held_pack(*args, **kwargs):
            entered.set()
            if not release.wait(10):
                raise AssertionError("Provisioning gate was not released")
            return provision_puzzle_pack(*args, **kwargs)

        with tempfile.TemporaryDirectory() as folder, patch(
            "chess_and_chains.resources.provisioning.provision_puzzle_pack", held_pack,
        ):
            bundle_root = build_bundle(Path(folder) / "install" / "offline")
            lookup = discover_bundle(environ={ENV_OFFLINE_BUNDLE_DIR: str(bundle_root)})
            layout = DataLayout(Path(folder) / "profile")
            app = self.make_app(data_layout=layout, offline_bundle=lookup, home_on_start=True)
            try:
                self.pump_until(entered.is_set)
                home = app._desktop.view("home")
                self.assertIs(home.engine_state, EngineState.CHECKING)
                self.assertIs(home.catalogue_state, CatalogueState.CHECKING)
                self.assertIsNone(app.settings.engine_profile_id)
                app.open_home_local_game()
                self.assertEqual(app._desktop.current, "board")

                games = parse_study_pgn("1. e4 e5 *").games
                study, (game_id,) = app.db.studies.create_from_import("While provisioning", games)
                workspace = app.open_study_workspace()
                workspace.open_study(study.study_id, game_id=game_id)
                editor = workspace.editor
                self.pump_until(lambda: editor.game is not None and editor._load_request is None)
                self.assertEqual(editor.game.game_id, game_id)
                self.assertEqual(app._desktop.current, "studies")
                app.show_home()

                release.set()
                self.pump_until(lambda: home.catalogue_state is CatalogueState.READY, timeout=30)
                self.assertIs(home.engine_state, EngineState.READY)
                with patch.object(home, "_refresh_daily", wraps=home._refresh_daily) as refresh_daily:
                    home.refresh_resources()
                    refresh_daily.assert_not_called()
                self.assertEqual(app.pack.manifest.pack_id, "lichess-core-20k")
                config = app._configured_engine(app.settings)
                self.assertFalse(config.is_mock)
                self.assertEqual(config.source, "bundled-offline")
                self.assertEqual(app.settings.last_pack_id, "lichess-core-20k")
                self.assertEqual(app.offline_problems, ())
            finally:
                release.set()
                app.close()  # release the profile lock before Windows removes the folder

    def test_saved_bot_session_waits_for_identical_relocated_bundle(self):
        from chess_and_chains.resources.bundled import BundleLookup, load_bundle
        from tests.test_offline_bundle import build_bundle

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original = build_bundle(root / "old" / "offline")
            layout = DataLayout(root / "profile")
            app = self.make_app(data_layout=layout, offline_bundle=BundleLookup(load_bundle(original), ()))
            self.pump_until(lambda: app.settings.engine_profile_id is not None, timeout=15)
            app.start_game("human-vs-bot-white")
            old_reference = app.db.load_session()[0].engine_ref
            app.close()
            moved = root / "new"
            original.parent.rename(moved)
            reopened = self.make_app(data_layout=layout, offline_bundle=BundleLookup(load_bundle(moved / "offline"), ()))
            try:
                self.assertIsNone(reopened.controller.provider)
                self.assertTrue(reopened._session_blocked)
                self.pump_until(lambda: reopened.controller.provider is not None, timeout=15)
                snapshot, _ = reopened.db.load_session()
                self.assertEqual(snapshot.engine_ref, old_reference)
                self.assertFalse(snapshot.engine_changes)
                self.assertEqual(reopened.controller.setup.bot_color, Color.BLACK)
                config = reopened.controller.provider.config
                self.assertTrue(Path(config.command[0]).is_relative_to(moved.resolve()))
                config.before_launch()
            finally:
                reopened.close()

    def test_restored_selection_opens_bundled_pack_on_first_launch(self):
        from chess_and_chains.resources.bundled import ENV_OFFLINE_BUNDLE_DIR, discover_bundle
        from chess_and_chains.storage.settings import Settings, save_settings
        from tests.test_offline_bundle import build_bundle

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            lookup = discover_bundle(environ={
                ENV_OFFLINE_BUNDLE_DIR: str(build_bundle(root / "install" / "offline")),
            })
            layout = DataLayout(root / "restored-profile")
            save_settings(layout.settings, Settings(last_pack_id="lichess-core-20k"))
            app = self.make_app(data_layout=layout, offline_bundle=lookup)
            try:
                self.assertEqual(app.pack.manifest.pack_id, "demo")
                self.pump_until(lambda: app.pack.manifest.pack_id == "lichess-core-20k", timeout=12)
                self.assertEqual(app.settings.last_pack_id, "lichess-core-20k")
                self.assertEqual(app.offline_problems, ())
            finally:
                app.close()

    def test_first_start_keeps_choices_made_while_provisioning_runs(self):
        from chess_and_chains.resources.bundled import BundleLookup, load_bundle
        from tests.test_offline_bundle import build_bundle

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            bundle = load_bundle(build_bundle(root / "install" / "offline"))
            app = self.make_app(data_layout=DataLayout(root / "profile"))
            with patch("chess_and_chains.ui.app.background.TaskQueue") as queue, \
                    patch.object(app, "_start_pack_task") as open_pack:
                app._start_offline_provisioning(BundleLookup(bundle, ()), open_pack=True)
                worker, = queue.return_value.submit.call_args.args
                result = worker()
                self.assertTrue(result.ok, result.problems)
                self.assertTrue(result.select_engine)
                self.assertTrue(result.select_pack)
                engine = app.engine_registry.register(sys.executable, display_name="User engine")
                app._store_settings(engine_profile_id=engine.engine_id, engine_path=sys.executable,
                                    last_pack_id="user-pack")
                queue.return_value.submit.call_args.kwargs["on_done"](result)

                self.assertEqual(app.settings.engine_profile_id, engine.engine_id)
                self.assertEqual(app.settings.engine_path, sys.executable)
                self.assertEqual(app.settings.last_pack_id, "user-pack")
                open_pack.assert_not_called()
            app.close()

    def test_missing_bundle_in_product_package_is_reported_without_mock_fallback(self):
        from chess_and_chains.resources.bundled import BundleLookup

        with tempfile.TemporaryDirectory() as folder, \
                patch("chess_and_chains.ui.app.is_product_package", return_value=True):
            app = self.make_app(data_layout=DataLayout(Path(folder)), offline_bundle=BundleLookup(None, ()),
                                home_on_start=True)
            self.assertTrue(app.offline_problems)
            home = app._desktop.view("home")
            self.assertIn(app.t("offline.bundle_missing"), home.offline_feedback.cget("text"))
            self.assertIsNone(app.settings.engine_profile_id)
            self.assertFalse(app.settings.development_mock)
            app.close()
