# SPDX-License-Identifier: MPL-2.0
"""Tk acceptance for the V0.5.0 start page (package C2/C3), Linux/Tk 8.6 or native.

Uses temporary profiles and synthetic data only.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import tkinter as tk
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
from chess_and_chains.ui import branding, glide_views  # noqa: E402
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
            children = card.inner.pack_slaves()
            if key == "play":
                self.assertIs(children[0], self.home.headline)
                self.assertIs(children[1], card.header)
                self.assertIs(children[2], card.body)
            else:
                self.assertIs(children[0], card.header, key)

    def test_daily_preview_keeps_displayed_images_after_renderer_eviction(self):
        canvas = self.home.daily_preview
        items = canvas.find_withtag("piece")
        self.assertTrue(items)
        names = {canvas.itemcget(item, "image") for item in items}
        renderer = self.app.board.renderer
        for size in range(32, 180, 2):
            for piece in {piece for piece in canvas.position.board if piece is not None}:
                renderer.photo_image(canvas, piece, size)
        self.root.update_idletasks()
        self.assertTrue(names <= set(self.root.tk.call("image", "names")))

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

    def test_hero_title_and_copy_follow_real_session(self):
        home, app = self.home, self.app
        card = home._cards["play"]
        self.assertFalse(hasattr(home, "hero_description"))
        self.assertEqual(card.header.title, app.t("home.hero.title"))
        app.open_home_game()
        app._play_move(Move.from_uci("e2e4"))
        timeline = app.game.timeline()
        app.show_home()
        self.root.update()
        for locale in ("de", "en"):
            app.apply_appearance(locale=locale, persist=False)
            self.root.update()
            self.assertEqual(card.header.title, app.t("home.hero.continue"))
            self.assertEqual(card.inner.pack_slaves()[:3], [home.headline, card.header, card.body])
            self.assertTrue(home.hero_meta.winfo_ismapped())
            self.assertEqual(app.game.timeline(), timeline)
            header = card.header
            home.refresh()
            self.root.update()
            self.assertIs(card.header, header)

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
        compact = app._desktop.sidebar_state == "compact"  # 560 px: the Shell shows symbols
        for workspace_id, key in NAV_LABEL_KEYS.items():
            # The navigation is drawn from the registry, so a later rebuild keeps the language.
            self.assertEqual(app._desktop.registry.get(workspace_id).title, Translator("de")(key), workspace_id)
            expected = app._desktop.registry.get(workspace_id).icon if compact else Translator("de")(key)
            self.assertEqual(app._desktop.nav_buttons[workspace_id].text, expected, workspace_id)
        for key, card in home._cards.items():
            children = card.inner.pack_slaves()
            if key == "play":
                self.assertIs(children[0], home.headline)
                self.assertIs(children[1], card.header)
            else:
                self.assertIs(children[0], card.header, key)

    def test_e1_rubik_headline_renders_light_dark_locales_and_scaling(self):
        home, app = self.home, self.app
        self.assertIsNotNone(home._headline_photo)
        self.assertTrue(home.headline.cget("image"))
        self.assertEqual(home.headline.cget("text"), app.t("home.headline"))
        self.assertIn("Rubik 700", branding.read_headline_svg(app.t.locale))
        self.assertEqual(home._headline_render_key[2], app.theme.view_title)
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

    def test_hero_mascot_is_bottom_anchored_and_yields_to_actions(self):
        home = self.home
        card = home._cards["play"]
        self.assertFalse(hasattr(home, "preview"))
        self.assertTrue(home.daily_preview.winfo_ismapped())
        self.assertIs(home.hero_mascot.master, card)
        self.assertEqual({size: (photo.width(), photo.height())
                          for size, photo in home._mascot_photos.items()},
                         {208: (208, 208), 312: (312, 312)})
        # Exercise the wide composition on the native widget; layout is not tied
        # to a particular monitor's window-manager maximum.
        home._layout_hero(1400)
        self.assertTrue(home._hero_mascot_visible)
        self.assertEqual(home._mascot_photo.width(), 312)
        self.assertEqual(home.hero_mascot.winfo_manager(), "place")
        self.assertEqual(str(home.hero_mascot.place_info()["anchor"]), "se")
        self.assertEqual(home.hero_mascot.winfo_pixels(str(home.hero_mascot.place_info()["y"])), -1)
        self.root.update_idletasks()
        if home._hero_mascot_visible:
            self.assertEqual(home.hero_mascot.winfo_manager(), "place")
            self.assertLessEqual(abs(
                card.winfo_rooty() + card.winfo_height()
                - home.hero_mascot.winfo_rooty() - home.hero_mascot.winfo_height()
            ), 2)
            self.assertLessEqual(home.header.winfo_rootx() + home.header.winfo_width(),
                                 home.hero_mascot.winfo_rootx())
        gap = home._theme_context.tokens.gap_default
        inset = max(card.pad_x, card.radius + 2)
        actions = max(a.winfo_reqwidth() + b.winfo_reqwidth() + 8 for a, b in (
            (home.primary_action, home.local_action), (home.open_board, home.level_action)))
        medium = 208 + gap + max(0, inset - card.pad_x) + max(340, actions)
        home._layout_hero(medium)
        self.assertTrue(home._hero_mascot_visible)
        self.assertEqual(home._mascot_photo.width(), 208)
        home._layout_hero(480)
        self.assertFalse(home._hero_mascot_visible)
        self.assertEqual(home.hero_mascot.winfo_manager(), "")
        home._layout_hero(home._hero_body.winfo_width())

    def test_three_column_dashboard_bands_match_target_and_align(self):
        home = self.home
        grid = home.dashboard
        specs = [card.spec for card in home._cards.values()]
        # The real framework contract, not the outer window width.
        for width, columns in ((615, 1), (616, 2), (931, 2), (932, 3)):
            self.assertEqual(grid.planner.plan(width, specs, grid.grid_spec).column_count, columns)
        plan = grid.planner.plan(1200, specs, grid.grid_spec)
        self.assertEqual(plan.placements(), (
            ("play", 0, 0, 2, 0), ("daily_puzzle", 0, 2, 1, 0),
            ("training", 1, 0, 1, 0), ("progress", 1, 1, 1, 0), ("device", 1, 2, 1, 0),
            ("library", 2, 0, 2, 0), ("analysis", 2, 2, 1, 0),
            ("openings", 3, 0, 1, 0), ("endgames", 3, 1, 1, 0), ("ecosystem", 3, 2, 1, 0),
        ))
        # Use the existing sidebar API without persisting user preferences.
        self.app._desktop.set_sidebar_state("hidden", persist=False)
        self.root.geometry("1400x860")
        self.root.update()
        grid.reflow()
        self.root.update()
        if grid.current_columns != 3:
            self.skipTest("Native screen cannot expose the three-column content width")
        for band in plan.bands:
            cards = [home._cards[lane.cards[0].key] for lane in band.lanes]
            self.assertLessEqual(max(c.winfo_rooty() for c in cards) - min(c.winfo_rooty() for c in cards), 2)
            self.assertLessEqual(max(c.winfo_height() for c in cards) - min(c.winfo_height() for c in cards), 2)
        hero = home._cards["play"]
        self.assertGreaterEqual(home.headline.winfo_width(), hero.inner.winfo_width() - 2)
        if home._hero_mascot_visible:
            self.assertLessEqual(home.headline.winfo_rooty() + home.headline.winfo_height(),
                                 home.hero_mascot.winfo_rooty())
        self.root.geometry("860x700")
        self.root.update()
        self.assertLess(grid.current_columns, 3)
        self.assertTrue(all(not spacer.winfo_manager() for spacer in home._band_spacers.values()))

    def test_daily_task_uses_real_translated_font_width_for_reflow(self):
        from tkinter import font as tkfont

        home = self.home
        for locale, theme, scale in (("de", "light", "standard"), ("en", "dark", "large")):
            self.app.apply_appearance(locale=locale, theme_id=theme,
                                      font_scale_choice=scale, persist=False)
            self.root.geometry("1280x860")
            self.root.update()
            task = home.daily_task
            task.configure(text=self.app.t("home.daily.task",
                                           side=self.app.t("home.daily.white"),
                                           goal=self.app.t("home.daily.mate_in", count=2)))
            font = tkfont.Font(root=self.root, font=task.cget("font"))
            inset = 2 * sum(task.winfo_pixels(str(task.cget(option)))
                            for option in ("padx", "borderwidth", "highlightthickness"))
            needed = font.measure(str(task.cget("text"))) + inset
            gap = home._theme_context.tokens.gap_default
            threshold = home.daily_preview.winfo_reqwidth() + gap + max(
                needed, 112, 8 * font.measure("M"))
            with self.subTest(locale=locale, scale=scale):
                home._layout_daily(threshold - 1, force=True)
                self.assertEqual(str(home.daily_preview.pack_info()["side"]), "top")
                home._layout_daily(threshold, force=True)
                self.assertEqual(str(home.daily_preview.pack_info()["side"]), "left")
                for geometry in ("1280x860", "860x700", "1280x860"):
                    self.root.geometry(geometry)
                    self.root.update()
                    home._layout_daily(home._daily_row.winfo_width(), force=True)
                    self.root.update()
                    self.assertTrue(task.winfo_ismapped(), geometry)
                    self.assertGreaterEqual(task.winfo_width(),
                                            min(needed, home._daily_row.winfo_width()), geometry)
                    self.assertGreaterEqual(task.winfo_height(), task.winfo_reqheight(), geometry)
                    body = home._cards["daily_puzzle"].body
                    self.assertLessEqual(task.winfo_rootx() + task.winfo_width(),
                                         body.winfo_rootx() + body.winfo_width() + 1, geometry)

    def test_daily_action_spans_card_and_facts_reflow(self):
        home = self.home
        for geometry in ("1280x860", "860x700", "560x600"):
            self.root.geometry(geometry)
            self.root.update()
            body = home._cards["daily_puzzle"].body
            self.assertTrue(home.daily_action.winfo_ismapped(), geometry)
            self.assertEqual(home.daily_action.winfo_width(), body.winfo_width(), geometry)
            self.assertTrue(home.daily_preview.winfo_ismapped(), geometry)
            self.assertLessEqual(home.daily_task.winfo_rootx() + home.daily_task.winfo_width(),
                                 body.winfo_rootx() + body.winfo_width() + 1, geometry)
        home._layout_daily(200, force=True)
        self.assertEqual(str(home.daily_preview.pack_info()["side"]), "top")
        home._layout_daily(home._daily_row.winfo_width(), force=True)
        self.root.update()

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
                self.assertTrue(home._hero_stacked or home._hero_row.winfo_width() >= home.local_action.winfo_reqwidth() + home.primary_action.winfo_reqwidth() + 8)
            for button in actions:
                self.assertTrue(button.winfo_ismapped())
                self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth())
        self.root.geometry("1280x860")
        self.app.apply_appearance(font_scale_choice="standard", persist=False)
        self.root.update()
        self.assertFalse(hasattr(home, "preview"))
        for button in actions:
            self.assertTrue(button.winfo_ismapped())
            self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth())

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


    # ----- ADR-008 follow-up: E3 regressions, E4 recent parity, E5 data, #65 C1-7/C1-8 --------
    def test_e3_daily_selection_follows_the_local_date(self):
        from datetime import date, timedelta

        from chess_and_chains.application.daily_puzzle import daily_puzzle

        home, app = self.home, self.app
        pack = app.pack
        first = date(2026, 12, 7)
        seen = []
        for offset in range(3):
            day = first + timedelta(days=offset)
            with patch("chess_and_chains.ui.home.local_day", return_value=day):
                home.refresh()
            expected = daily_puzzle(pack.puzzles, pack.manifest.pack_id, day)
            self.assertEqual(home.daily.day, day)
            self.assertEqual(home.daily.puzzle.puzzle_id, expected.puzzle.puzzle_id)
            seen.append(home.daily.index)
        with patch("chess_and_chains.ui.home.local_day", return_value=first):
            home.refresh()
        self.assertEqual(home.daily.index, seen[0])

    def test_e3_daily_selection_survives_a_restart(self):
        from datetime import date

        from chess_and_chains.application.daily_puzzle import daily_puzzle

        # A restart reloads the pack from disk and asks for the same local day.
        # A second ChessApp in the same process hangs native macOS Tk 8.6 on
        # py3.11, so the restart is modelled by a freshly loaded pack instead.
        day = date(2026, 12, 7)
        with patch("chess_and_chains.ui.home.local_day", return_value=day):
            self.home.refresh()
        shown = self.home.daily
        fresh = load_demo_pack()
        self.assertEqual(self.app.pack.manifest.pack_id, fresh.manifest.pack_id)
        again = daily_puzzle(fresh.puzzles, fresh.manifest.pack_id, day)
        self.assertEqual(again.puzzle.puzzle_id, shown.puzzle.puzzle_id)
        self.assertEqual(again.index, shown.index)

    def test_e3_opening_the_daily_puzzle_keeps_an_active_chain(self):
        home, app = self.home, self.app
        app._open_mate_chain()
        chain, session = app._chain, app.puzzle
        self.assertIsNotNone(chain)
        app.show_home()
        home.refresh()
        self.root.update()
        home.daily_action.invoke()
        self.root.update()
        self.assertIs(app._chain, chain)
        self.assertIs(app.puzzle, session)
        self.assertEqual(app.interaction_text.get(), app.t("home.daily.chain_active"), app.interaction_text.get())

    def test_e3_missing_catalogue_shows_a_clear_empty_state(self):
        home, app = self.home, self.app
        with patch.object(app, "pack", None):
            home.refresh()
            self.root.update()
            self.assertIsNone(home.daily)
            self.assertEqual(home.daily_task.cget("text"), app.t("home.daily.unavailable"))
            self.assertEqual(home.daily_state.cget("text"), app.t("home.daily.unavailable_hint"))
            self.assertFalse(home.daily_preview.winfo_manager())
            with patch.object(app, "_open_resources_dialog") as resources:
                home.daily_action.invoke()
            resources.assert_called_once_with()

    def test_e4_recent_list_covers_repertoires_through_the_library_command(self):
        from chess_and_chains.chess import Color

        home, app = self.home, self.app
        labels = {entry.label for entry in app.available_menu_actions()}
        self.assertIn(app.t("home.title"), labels)
        self.assertTrue(labels.isdisjoint({"Dashboard", "Übersicht"}))
        repertoire = app.db.repertoires.create("Home repertoire", Color.WHITE)
        app.db.repertoires.save(repertoire)
        self._seed_games()
        home.refresh()
        self.root.update()
        entry = next(item for item in home.recent if item.kind is RecentKind.REPERTOIRE)
        self.assertEqual(entry.item_id, repertoire.metadata.repertoire_id)
        self.assertIsNotNone(entry.revision)
        row_texts = [child.cget("text") for row in home._recent_rows for child in row.winfo_children()
                     if isinstance(child, tk.Label)]
        self.assertTrue(any("Home repertoire" in text for text in row_texts))
        dispatched = []
        original = app.command_bus.dispatch

        def spy(command, context=None, payload=None):
            dispatched.append(command)
            return original(command, context, payload)

        with patch.object(app.command_bus, "dispatch", side_effect=spy):
            home.open_recent(entry)
        self.root.update()
        self.assertEqual(dispatched[0].value, "library.open")
        self.assertEqual(app._desktop.current, "openings")
        self.assertEqual(app._desktop.view("openings").repertoire_id, entry.item_id)
        # A stale revision is refused by the shared handler and reported, not opened.
        app.show_home()
        stale = type(entry)(entry.kind, entry.item_id, entry.title, entry.detail, entry.when, entry.revision + 7)
        home.open_recent(stale)
        self.assertIn(app.t("library.error", error="")[:4], app.interaction_text.get())

    def test_e5_software_card_lists_catalogue_products_without_network(self):
        from glide_shell import software_catalog

        home, app = self.home, self.app
        catalog = software_catalog.load_ecosystem()
        self.assertEqual(HOME_CARDS[-1][0], "ecosystem")
        self.assertEqual(home._cards["ecosystem"].spec.variant, "compact")
        self.assertEqual(home.ecosystem_products, tuple(product.name for product in catalog.products()))
        self.assertEqual([logo.product_id for logo in home.ecosystem_logos],
                         [product.id for product in catalog.products()])
        for name in ("Glide", "STEPS", "Chess & Chains"):
            self.assertIn(name, home.ecosystem_description.cget("text"))
        with patch("webbrowser.open") as browser, patch("webbrowser.open_new_tab") as new_tab, \
                patch("socket.create_connection", side_effect=AssertionError("network")):
            home.refresh()
            home._update_text()
            app.apply_theme("dark", persist=False)
            self.root.update()
        browser.assert_not_called()
        new_tab.assert_not_called()
        # The only way out is the catalogue dialog, opened by a click on this button.
        catalogue_button = next(button for button, key in home._themed_buttons if key == "home.open_catalog")
        self.assertEqual(catalogue_button.command, app.show_software)

    def test_header_subtitle_and_rail_follow_the_start_page(self):
        app = self.app
        self.assertEqual(app.header_mode_text.get(), app.t("home.title").upper())
        app.show_board()
        self.root.update()
        self.assertIn(app.header_mode_text.get(), {app.t("header.mode.human"),
                                                   app.t("header.mode.puzzle", pack=app.pack.manifest.pack_id.upper())})
        app.show_home()
        self.root.geometry("560x700")
        self.root.update()
        self.root.update()
        # Responsive Shell navigation: compact symbols below 760 px, the stored choice stays.
        self.assertEqual(app._desktop.sidebar_state, "compact")
        self.assertEqual(app.nav_state(), "expanded")
        self.assertEqual(int(app._desktop.sidebar.cget("width")), app._desktop.compact_width)
        self.root.geometry("1280x860")
        self.root.update()
        self.root.update()
        self.assertEqual(app._desktop.sidebar_state, "expanded")
        self.assertEqual(int(app._desktop.sidebar.cget("width")), 200)


if __name__ == "__main__":
    unittest.main()
