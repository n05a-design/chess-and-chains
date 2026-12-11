# SPDX-License-Identifier: MPL-2.0
"""Tk acceptance for the V0.5.0 start page (package C2/C3), Linux/Tk 8.6 or native.

Uses temporary profiles and synthetic data only.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from chess_and_chains.application.home_dashboard import CatalogueState, EngineState, RecentKind  # noqa: E402
from chess_and_chains.chess import ChessGame, Move  # noqa: E402
from chess_and_chains.chess.positions import PositionDraft  # noqa: E402
from chess_and_chains.engines.bot import EngineConfig  # noqa: E402
from chess_and_chains.i18n import Translator  # noqa: E402
from chess_and_chains.puzzles.pack import load_demo_pack  # noqa: E402
from chess_and_chains.puzzles.training import (  # noqa: E402
    DEMO_MATE_CHAIN,
    AttemptStatus,
    PuzzleKey,
    TrainingAttempt,
    TrainingChain,
    TrainingCheckpoint,
    demo_chain_catalog,
)
from chess_and_chains.storage import DataLayout, StorageError  # noqa: E402
from chess_and_chains.ui import glide_views  # noqa: E402
from chess_and_chains.ui.app import NAV_LABEL_KEYS, ChessApp  # noqa: E402
from chess_and_chains.ui.home import HOME_CARDS, ChessHome  # noqa: E402
from chess_and_chains.ui.theme import FONT_SCALE_MAP  # noqa: E402
from tk_support import create_root, unscalable_font_reason  # noqa: E402


class HomeExperienceTests(unittest.TestCase):
    def setUp(self):
        self.root = create_root(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = ChessApp(self.root, data_layout=DataLayout(Path(self.tmp.name) / "data"), home_on_start=True)
        self.addCleanup(self.app.close)
        self.root.deiconify()
        self.root.geometry("1280x860")
        self.root.update()
        self.home = self.app._desktop.view("home")

    def _seed_games(self):
        for moves, white, black in ((["e2e4", "e7e5"], "Ada", "Bot"), (["d2d4"], "Ben", "Cleo")):
            game = ChessGame()
            for move in moves:
                game.play_uci(move)
            self.app.db.save_game(game, mode="local", headers={"White": white, "Black": black})

    def test_card_order_follows_the_reading_order_and_module_is_reexported(self):
        self.assertIs(glide_views.ChessHome, ChessHome)
        self.assertEqual(list(self.home._cards), [key for key, *_rest in HOME_CARDS])
        self.assertEqual(list(self.home._cards)[:2], ["play", "daily_puzzle"])
        self.assertEqual(self.home._cards["library"].spec.span, 2)
        for key, card in self.home._cards.items():
            self.assertIs(card.inner.pack_slaves()[0], card.header, key)

    def test_unverified_engine_is_never_shown_ready(self):
        home, app = self.home, self.app
        untested = EngineConfig(("stockfish",), "Stockfish 19", False, "environment")
        with patch.object(app, "_configured_engine", return_value=untested):
            home.refresh()
        self.assertIs(home.engine_state, EngineState.UNVERIFIED)
        self.assertEqual(home.device_rows["engine"][2].cget("text"), app.t("home.device.unverified"))
        self.assertNotIn("Stockfish 19", home.trust.cget("text"))
        probed = EngineConfig(("stockfish",), "Stockfish 19", False, "settings",
                              registry_reference="registry:abc", verified_version="Stockfish 19")
        with patch.object(app, "_configured_engine", return_value=probed):
            home.refresh()
        self.assertIs(home.engine_state, EngineState.READY)
        self.assertIn(app.t("home.trust.engine", engine="Stockfish 19"), home.trust.cget("text"))

    def test_running_provisioning_reads_as_checking_and_demo_pack_is_not_the_catalogue(self):
        home, app = self.home, self.app

        class _Queue:
            counts = {"submitted": 1, "done": 0, "errors": 0, "cancelled": 0, "stale": 0}

        with patch.object(app, "_configured_engine", side_effect=ValueError("not yet")), \
                patch.object(app, "_provisioning_queue", _Queue(), create=True):
            home.refresh()
            self.assertIs(home.engine_state, EngineState.CHECKING)
            self.assertIs(home.catalogue_state, CatalogueState.CHECKING)
            self.assertEqual(home.intro.cget("text"), app.t("home.hero.checking_intro"))
        home.refresh()
        self.assertIs(home.catalogue_state, CatalogueState.DEMO)
        self.assertEqual(home.device_rows["catalogue"][2].cget("text"), app.t("home.device.demo"))
        self.assertIn(str(len(app.pack.puzzles)), home.daily_footer.cget("text"))

    def test_progress_calendar_and_recent_list_use_stored_data_only(self):
        home, app = self.home, self.app
        self.assertTrue(home.calendar.empty)
        self.assertFalse(home.metrics_container.winfo_manager())
        self.assertEqual(home.recent, ())
        self.assertTrue(home.library_description.winfo_manager())

        self._seed_games()
        app.db.save_position(PositionDraft.from_fen("8/8/4k3/8/8/4K3/4P3/8 w - - 0 1"), title="K+B")
        pack = app.pack
        puzzle = pack.puzzles[0]
        app.db.record_training_attempt(TrainingAttempt(
            str(uuid4()), PuzzleKey(pack.manifest.pack_id, puzzle.puzzle_id), datetime.now(timezone.utc),
            AttemptStatus.SOLVED,
        ))
        home.refresh()
        self.root.update()
        self.assertEqual(home.calendar.active_days, 1)
        self.assertEqual((home.calendar.attempts, home.calendar.games), (1, 2))
        self.assertTrue(home.metrics_container.winfo_manager())
        self.assertEqual(home.metrics[0].value_str, "2")
        self.assertEqual(home.metrics[1].value_str, "1")
        kinds = [entry.kind for entry in home.recent]
        self.assertEqual(sorted(kinds), sorted([RecentKind.GAME, RecentKind.GAME, RecentKind.POSITION]))
        self.assertEqual(len(home._recent_rows), 3)
        self.assertFalse(home.library_description.winfo_manager())
        game = next(entry for entry in home.recent if entry.kind is RecentKind.GAME)
        live = app.game.timeline()
        with patch.object(app, "_open_saved_replay") as replay:
            home.open_recent(game)
        replay.assert_called_once()
        self.assertEqual(replay.call_args.args[0].id, int(game.item_id))
        self.assertEqual(app.game.timeline(), live)

    def test_chain_route_and_due_reviews_offer_the_real_next_step(self):
        home, app = self.home, self.app
        chain = TrainingChain("c-home", "learning.chain.mixed", "learning.chain.mixed",
                              tuple(PuzzleKey("demo", f"p{index}") for index in range(5)))
        checkpoint = TrainingCheckpoint("c-home", str(uuid4()), "c" * 64, (TrainingAttempt(
            str(uuid4()), chain.tasks[0], datetime.now(timezone.utc), AttemptStatus.SOLVED),))
        with patch.object(app.db, "training_chains", return_value=(chain,)), \
                patch.object(app.db, "load_training_checkpoint", return_value=(checkpoint, 1, 0)):
            home.refresh()
            self.root.update()
            self.assertEqual(home.route.next_number, 2)
            self.assertTrue(home.route_canvas.winfo_manager())
            self.assertIn("2", home.route_title.cget("text"))
            self.assertEqual(home.training_action.text, app.t("home.chain.continue"))
            self.assertTrue(home.route_canvas.find_withtag("route-current"))
            with patch.object(app, "_activate_learning_chain", return_value=True) as activate:
                home.training_action.invoke()
            activate.assert_called_once_with(chain)
        home.refresh()
        self.assertIsNone(home.route)
        self.assertFalse(home.route_canvas.winfo_manager())

    def test_unreadable_data_shows_no_zeros(self):
        home, app = self.home, self.app
        self._seed_games()
        home.refresh()
        with patch.object(app.db, "training_attempts", side_effect=StorageError("synthetic")):
            home.refresh()
        self.assertIsNone(home.dashboard_view)
        self.assertFalse(home.metrics_container.winfo_manager())
        self.assertEqual(home.progress_empty.cget("text"), app.t("home.data_unavailable"))
        self.assertEqual(home._recent_rows, [])

    def test_resume_meta_names_the_live_game(self):
        home, app = self.home, self.app
        self.assertFalse(home.hero_meta.winfo_manager())
        app.open_home_game()
        app._play_move(Move.from_uci("e2e4"))
        app.show_home()
        self.root.update()
        self.assertTrue(home.hero_meta.winfo_manager())
        self.assertIn("1", home.hero_meta.cget("text"))

    def test_small_window_theme_and_language_switches(self):
        home, app = self.home, self.app
        self._seed_games()
        for geometry in ("1280x860", "860x700", "560x600"):
            self.root.geometry(geometry)
            self.root.update()
            home.refresh()
            self.root.update()
            right = home.winfo_rootx() + home.winfo_width()
            for label in (home.headline, home.intro):
                self.assertLessEqual(label.winfo_reqwidth(), max(label.winfo_width(), int(label.cget("wraplength"))) + 4)
                self.assertLessEqual(label.winfo_rootx() + label.winfo_width(), right + 1)
        self.assertEqual(home._headline_size, 22)
        app.apply_theme("dark", persist=False)
        self.root.update()
        self.assertEqual(home.heatmap.cget("background"), app.theme.paper)
        app.apply_appearance(locale="de", persist=False)
        self.root.update()
        self.assertEqual(home._cards["library"].spec.title, "Zuletzt")
        for workspace_id, key in NAV_LABEL_KEYS.items():
            self.assertEqual(app._desktop.nav_buttons[workspace_id].text, Translator("de")(key), workspace_id)
        for key, card in home._cards.items():
            self.assertIs(card.inner.pack_slaves()[0], card.header, key)

    def test_e1_manufacturing_consent_headline_renders_light_dark_locales_and_scaling(self):
        home, app = self.home, self.app
        self.assertIsNotNone(home._headline_photo)
        self.assertTrue(home.headline.cget("image"))
        self.assertEqual(home.headline.cget("text"), app.t("home.headline"))
        light_key = home._headline_render_key
        app.apply_theme("dark", persist=False)
        self.root.update()
        self.assertNotEqual(home._headline_render_key, light_key)
        self.assertEqual(home.headline.cget("text"), app.t("home.headline"))
        app.apply_appearance(locale="de", font_scale_choice="large", persist=False)
        self.root.update()
        self.assertEqual(home.headline.cget("text"), "Dein nächster Zug.")
        self.assertEqual(home._headline_render_key[0], "de")
        self.assertGreater(home._headline_render_key[1], light_key[1])
        app.apply_appearance(locale="en", font_scale_choice="extra_large", persist=False)
        self.root.geometry("560x600")
        self.root.update()
        self.assertEqual(home.headline.cget("text"), "Your next move.")
        self.assertLessEqual(home._headline_photo.width(), home.header.winfo_width() + 2)

    def test_hero_actions_reflow_and_scale_after_appearance_change(self):
        home = self.home
        self.app.apply_appearance(locale="de", persist=False)
        self.root.geometry("860x700")
        self.root.update()
        actions = (home.primary_action, home.local_action, home.open_board, home.level_action)
        original = home.local_action.winfo_reqwidth()
        with patch.dict(FONT_SCALE_MAP, {"large": 2.0}):
            self.app.apply_appearance(font_scale_choice="large", persist=False)
            self.root.update()
            if unscalable_font_reason(self.root) is None:
                self.assertGreater(home.local_action.winfo_reqwidth(), original)
                self.assertEqual(home.preview.grid_info()["row"], 1)
            for button in actions:
                self.assertTrue(button.winfo_ismapped())
                self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth())
        self.root.geometry("1280x860")
        self.app.apply_appearance(font_scale_choice="standard", persist=False)
        self.root.update()
        self.assertEqual(home.preview.grid_info()["row"], 0)

    def _assert_action_fits(self, viewport, action):
        self.assertTrue(action.winfo_ismapped())
        self.assertGreaterEqual(action.winfo_width(), action.winfo_reqwidth())
        self.assertLessEqual(action.winfo_rootx() + action.winfo_width(),
                             viewport.winfo_rootx() + viewport.winfo_width())

    def test_analysis_position_action_fits_and_keeps_keyboard_activation(self):
        app = self.app
        app.open_analysis()
        view = app._desktop.view("analysis")
        for width, locale, scale in ((860, "de", "standard"), (860, "de", "large"), (1280, "en", "large")):
            with self.subTest(width=width, locale=locale, scale=scale):
                self.root.geometry(f"{width}x700")
                with patch.dict(FONT_SCALE_MAP, {"large": 2.0}):
                    app.apply_appearance(locale=locale, font_scale_choice=scale, persist=False)
                    self.root.update()
                self.assertEqual(view.position_button.text, app.t("analysis.position"))
                for action, _ in view._header_actions:
                    self._assert_action_fits(view.canvas, action)
        action = view.position_button
        with patch.object(action, "command") as command:
            action.focus_force()
            self.root.update()
            action.event_generate("<Return>")
            action.event_generate("<KeyPress-space>")
            self.root.update()
            self.assertEqual(command.call_count, 2)

    def test_learning_wraps_copy_and_keeps_actions_in_the_viewport(self):
        app = self.app
        self.root.geometry("860x700")
        app.apply_appearance(locale="de", persist=False)
        app.open_training()
        view = app._desktop.view("training")
        self.root.update()
        copy = view.personal_label
        copy.configure(padx="2m")
        copy.event_generate("<Configure>", width=copy.winfo_width(), height=copy.winfo_height())
        self.root.update()
        self.assertEqual(copy.cget("text"), app.t("learning.workspace.personal_empty"))
        self.assertLessEqual(copy.winfo_reqwidth(), copy.winfo_width())
        self.assertGreater(copy.winfo_height(), 1)
        pack = app.pack
        puzzle = pack.puzzles[0]
        app.db.record_training_attempt(TrainingAttempt(
            str(uuid4()), PuzzleKey(pack.manifest.pack_id, puzzle.puzzle_id), datetime.now(timezone.utc),
            AttemptStatus.SOLVED,
        ))
        with patch.dict(FONT_SCALE_MAP, {"large": 2.0}):
            app.apply_appearance(theme_id="dark", font_scale_choice="large", persist=False)
            view.refresh()
            self.root.update()
        self.assertEqual(view.progress_solved.value_str, "1")
        self.assertIn(app.t("learning.workspace.attempt.solved"), view.activity_label.cget("text"))
        self.assertLessEqual(copy.winfo_reqwidth(), copy.winfo_width())
        self.assertLessEqual(copy.winfo_pixels(str(copy.cget("wraplength"))),
                             copy.winfo_width() - 2 * copy.winfo_pixels("2m"))
        for action in view.explore_buttons:
            self._assert_action_fits(view.canvas, action)
        gap = view.context.tokens.gap_compact
        footprint = sum(action.winfo_reqwidth() + gap for action in view.explore_buttons)
        rows = {action.winfo_rooty() for action in view.explore_buttons}
        self.assertEqual(len(rows) > 1, footprint > view.explore_toolbar.winfo_width())
        view.canvas.yview_moveto(0)
        view.explore_buttons[-1].focus_force()
        self.root.update()
        self.assertGreater(view.canvas.yview()[0], 0)

    def test_home_board_action_keeps_focus_during_reflow_and_is_in_native_menu(self):
        app, home = self.app, self.home
        app.apply_appearance(locale="de", persist=False)
        self.root.geometry("1280x800")
        self.root.update()
        home.open_board.focus_force()
        self.root.update()
        self.assertIs(self.root.focus_get(), home.open_board)
        self.root.geometry("860x700")
        with patch.dict(FONT_SCALE_MAP, {"large": 2.0}):
            app.apply_appearance(font_scale_choice="large", persist=False)
            self.root.update()
        self.assertIs(self.root.focus_get(), home.open_board)
        actions = app.available_menu_actions(app.t("home.open_board"))
        self.assertTrue(any(action.label == app.t("home.open_board") and action.enabled for action in actions))

    def test_e2_daily_puzzle_card_never_shows_catalogue_rating(self):
        home, app = self.home, self.app
        self.assertIsNotNone(home.daily)
        rating_str = str(home.daily.puzzle.rating)
        for label in (home.daily_task, home.daily_themes, home.daily_state, home.daily_footer):
            self.assertNotIn(rating_str, label.cget("text"))
        app.apply_appearance(locale="de", persist=False)
        self.root.update()
        for label in (home.daily_task, home.daily_themes, home.daily_state, home.daily_footer):
            self.assertNotIn(rating_str, label.cget("text"))

    def test_e3_daily_selection_does_not_mutate_active_training_chain(self):
        home, app = self.home, self.app
        chain = DEMO_MATE_CHAIN
        checkpoint = chain.open(demo_chain_catalog(load_demo_pack())).checkpoint()
        app.db.save_training_checkpoint(checkpoint, expected_revision=0, hint_stage=0)
        before = app.db.load_training_checkpoint(chain.chain_id)
        home.refresh()
        after = app.db.load_training_checkpoint(chain.chain_id)
        self.assertEqual(before, after)

    def test_e4_dashboard_dialog_retired_and_e5_ecosystem_card_compact_at_end(self):
        home, app = self.home, self.app
        self.assertFalse(hasattr(app, "_open_dashboard"))
        self.assertEqual(list(home._cards)[-1], "ecosystem")
        self.assertEqual(home._cards["ecosystem"].spec.variant, "compact")
        opened = []
        dialog = glide_views.software_view(app, modal=False, opener=opened.append)
        self.addCleanup(lambda: dialog.winfo_exists() and dialog.destroy())
        self.root.update()
        self.assertEqual(dialog.about_view.product.id, "chess-and-chains")
        self.assertEqual(list(dialog.portfolio.cards), ["glide", "steps"])
        self.assertEqual(opened, [])


if __name__ == "__main__":
    unittest.main()
