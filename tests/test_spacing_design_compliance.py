# SPDX-License-Identifier: MPL-2.0
"""Automated global spacing, alignment, D112 HeaderCard, D32 and Bento compliance tests."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from glide_bento.tokens import BentoTokens  # noqa: E402

from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui.app import PANEL_GAP, ChessApp  # noqa: E402
from chess_and_chains.ui.glide_views import WORKSPACE_MARGIN, software_view  # noqa: E402
from chess_and_chains.ui.studio_actions import StudioActionRows  # noqa: E402
from tk_support import create_root  # noqa: E402


class SpacingDesignComplianceTests(unittest.TestCase):
    def setUp(self):
        self.root = create_root(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = ChessApp(self.root, data_layout=DataLayout(Path(self.tmp.name) / "data"), home_on_start=True)
        self.addCleanup(self.app.close)
        self.root.deiconify()
        self.root.geometry("1280x800")
        self._settle()

    def _settle(self):
        for _ in range(3):
            self.root.update_idletasks()
            self.root.update()

    def test_endgame_heading_fits_large_german_font(self):
        from tkinter import font as tkfont, ttk

        self.app.apply_appearance(locale="de", font_scale_choice="large", persist=False)
        self.app._desktop.show("endgames")
        tree = self.app._desktop.view("endgames").lab.tree
        heading_font = ttk.Style(tree).lookup("Treeview.Heading", "font") or "TkHeadingFont"
        width = tkfont.Font(root=tree, font=heading_font).measure(tree.heading("cat", "text"))
        self.assertGreaterEqual(tree.column("cat", "width"), width + 2 * WORKSPACE_MARGIN)

    def test_opening_headings_fit_after_live_locale_and_font_scale_switches(self):
        from tkinter import font as tkfont, ttk

        self.app._desktop.show("openings")
        self._settle()
        tree = self.app._desktop.view("openings").lab.move_tree
        for locale, scale in (("de", "standard"), ("de", "large"), ("en", "large"), ("de", "compact")):
            with self.subTest(locale=locale, scale=scale):
                self.app.apply_appearance(locale=locale, font_scale_choice=scale, persist=False)
                self._settle()
                heading_font = ttk.Style(tree).lookup("Treeview.Heading", "font") or "TkHeadingFont"
                font = tkfont.Font(root=tree, font=heading_font)
                for col_id in tree["columns"]:
                    text_width = font.measure(tree.heading(col_id, "text"))
                    self.assertGreaterEqual(
                        int(tree.column(col_id, "width")),
                        text_width + 2 * WORKSPACE_MARGIN + 12,
                        f"{locale}/{scale}/{col_id}",
                    )

    def test_d112_header_card_uses_canonical_single_padding_across_modes(self):
        app = self.app
        tokens = BentoTokens()
        self.assertEqual(WORKSPACE_MARGIN, PANEL_GAP)
        self.assertEqual(WORKSPACE_MARGIN, tokens.gap_default)
        # Normal mode across sizes and compact mode must keep identical canonical D112 card padding
        for geometry in ("1280x800", "860x700"):
            self.root.geometry(geometry)
            self._settle()
            self.assertEqual(app.header_card.padding_x, tokens.card_padding_x, geometry)
            self.assertEqual(app.header_card.padding_y, tokens.card_padding_y, geometry)
            self.assertEqual(int(app.header_frame.cget("padx")), 0, geometry)
            self.assertEqual(int(app.header_frame.cget("pady")), 0, geometry)
        app.toggle_compact_mode()
        self._settle()
        self.assertEqual(app.header_card.padding_x, tokens.card_padding_x)
        self.assertEqual(app.header_card.padding_y, tokens.card_padding_y)
        self.assertEqual(int(app.header_frame.cget("padx")), 0)
        self.assertEqual(int(app.header_frame.cget("pady")), 0)
        app.toggle_compact_mode()

    def test_d112_radius_tokens_stay_synchronized_across_header_bento_board_and_catalog(self):
        app = self.app
        home = app._desktop.view("home")
        for choice, expected in (("large", 18), ("standard", 12), ("subtle", 6), ("flat", 0)):
            app.apply_appearance(radius_choice=choice, persist=False)
            self._settle()
            self.assertEqual(app.header_card.radius, expected, choice)
            self.assertEqual(app._board_slot.radius, expected, choice)
            self.assertEqual(home.dashboard.context.tokens.card_radius, expected, choice)
            for key, card in home._cards.items():
                self.assertEqual(card.context.tokens.card_radius, expected, f"{choice}:{key}")
        dlg = software_view(app, modal=False)
        self.addCleanup(lambda: dlg.winfo_exists() and dlg.destroy())
        self._settle()
        self.assertEqual(dlg.portfolio.context.tokens.card_radius, 0)

    def test_home_headline_is_inside_play_card_and_keeps_workspace_margin(self):
        app = self.app
        home = app._desktop.view("home")
        for geometry in ("1280x800", "1024x768", "860x700"):
            self.root.geometry(geometry)
            self._settle()
            home.dashboard.reflow()
            self._settle()
            cards_left = min(card.winfo_rootx() for card in home._cards.values())
            play = home._cards["play"]
            self.assertIs(home.header.master, play.body)
            self.assertNotIn(home.header, home.content.winfo_children())
            self.assertEqual(home.headline.winfo_rootx(), play.body.winfo_rootx(), geometry)
            self.assertIs(home.headline.master, play.inner)
            self.assertLess(home.headline.winfo_rooty(), play.header.winfo_rooty(), geometry)
            self.assertLess(play.header.winfo_rooty(), home.eyebrow.winfo_rooty(), geometry)
            for label in (home.eyebrow, home.headline, home.intro, home.trust):
                self.assertIs(label.master, play.inner if label is home.headline else home.header)
                self.assertTrue(label.winfo_ismapped(), geometry)
                self.assertGreaterEqual(label.winfo_rootx(), play.body.winfo_rootx(), geometry)
                self.assertLessEqual(
                    label.winfo_rootx() + label.winfo_width(),
                    play.body.winfo_rootx() + play.body.winfo_width(), geometry,
                )
                self.assertLessEqual(
                    label.winfo_rooty() + label.winfo_height(),
                    play.winfo_rooty() + play.winfo_height(), geometry,
                )
            self.assertEqual(cards_left - app._desktop.area.winfo_rootx(), WORKSPACE_MARGIN, geometry)
            for key, card in home._cards.items():
                tokens = card.context.tokens
                expected_px = tokens.card_compact_padding_x if card.spec.variant == "compact" else tokens.card_padding_x
                expected_py = tokens.card_compact_padding_y if card.spec.variant == "compact" else tokens.card_padding_y
                self.assertEqual(card.inner.winfo_rootx() - card.winfo_rootx(), expected_px, f"{geometry}:{key}")
                self.assertEqual(card.inner.winfo_rooty() - card.winfo_rooty(), expected_py, f"{geometry}:{key}")
                self.assertEqual(card.body.winfo_rootx() - card.winfo_rootx(), expected_px, f"{geometry}:{key}")

    def test_all_productive_workspaces_keep_consistent_outer_alignment_and_no_double_padding(self):
        app = self.app
        area_left = app._desktop.area.winfo_rootx()
        hc_right = app.header_card.winfo_rootx() + app.header_card.winfo_width()

        for ws_id in ("training", "analysis"):
            app._desktop.show(ws_id)
            self._settle()
            view = app._desktop.view(ws_id)
            grid = next(c for c in view.content.winfo_children() if c.__class__.__name__ == "BentoGrid")
            grid.reflow()
            self._settle()
            self.assertEqual(grid.winfo_rootx() - area_left, WORKSPACE_MARGIN, ws_id)

        for ws_id in ("studies", "openings", "endgames", "positions"):
            app._desktop.show(ws_id)
            self._settle()
            view = app._desktop.view(ws_id)
            self.assertIsNotNone(view, ws_id)
            self.assertGreater(view.winfo_width(), 200, ws_id)

        app.show_board()
        self._settle()
        board_right = app._board_slot.winfo_rootx() + app._board_slot.winfo_width()
        self.assertEqual(board_right, hc_right)

    def test_global_navigation_has_workspace_inset_at_top_and_footer(self):
        desktop = self.app._desktop
        for geometry, expected in (("1280x800", "expanded"), ("600x700", "compact")):
            self.root.geometry(geometry)
            self._settle()
            self.assertEqual(desktop.sidebar_state, expected)
            top = desktop.sidebar_body.winfo_rooty() - desktop.sidebar.winfo_rooty()
            bottom = (desktop.sidebar.winfo_rooty() + desktop.sidebar.winfo_height()
                      - desktop.sidebar_footer.winfo_rooty() - desktop.sidebar_footer.winfo_height())
            self.assertEqual(top, WORKSPACE_MARGIN, geometry)
            self.assertIn(bottom, (WORKSPACE_MARGIN, WORKSPACE_MARGIN + 1), geometry)
        self.app.show_board()
        self._settle()
        self.assertFalse(desktop.sidebar.winfo_ismapped())

    def test_training_and_analysis_bands_align_and_release_spacers(self):
        app = self.app
        for locale, theme, scale in (("de", "light", "standard"), ("en", "dark", "large")):
            app.apply_appearance(locale=locale, theme_id=theme, font_scale_choice=scale, persist=False)
            for workspace, attribute in (("training", "_cards"), ("analysis", "cards")):
                with self.subTest(workspace=workspace, locale=locale):
                    self.root.geometry("1400x860")
                    view = app._desktop.show(workspace)
                    app._desktop.set_sidebar_state("hidden", persist=False)
                    self._settle()
                    grid = view._grid
                    grid.reflow()
                    self._settle()
                    if grid.current_columns != 3:
                        self.skipTest("Native screen cannot expose the three-column content width")
                    cards = getattr(view, attribute)
                    aligner = view._band_alignment
                    checked = 0
                    for band in grid._last_plan.bands:
                        if len(band.lanes) < 2 or any(len(lane.cards) != 1 for lane in band.lanes):
                            continue
                        group = [cards[lane.cards[0].key] for lane in band.lanes]
                        tops = [card.winfo_rooty() for card in group]
                        bottoms = [card.winfo_rooty() + card.winfo_height() for card in group]
                        self.assertLessEqual(max(tops) - min(tops), 2)
                        self.assertLessEqual(max(bottoms) - min(bottoms), 2)
                        checked += 1
                    self.assertGreater(checked, 0)
                    for key, spacer in aligner.spacers.items():
                        self.assertEqual(str(spacer.cget("bg")), cards[key].fill_color)
                    self.root.geometry("860x700")
                    self._settle()
                    grid.reflow()
                    self._settle()
                    self.assertLess(grid.current_columns, 3)
                    self.assertTrue(all(not spacer.winfo_manager() for spacer in aligner.spacers.values()))

    def test_training_cards_fill_each_available_band(self):
        self.app._desktop.show("training")
        view = self.app._desktop.view("training")
        for geometry in ("1280x800", "980x700", "700x700"):
            self.root.geometry(geometry)
            self._settle()
            view._grid.reflow()
            self._settle()
            plan = view._grid._last_plan
            for band in plan.bands:
                self.assertEqual(sum(lane.span for lane in band.lanes if lane.cards),
                                 plan.column_count, (geometry, plan.placements()))

    def test_german_studio_actions_remain_reachable(self):
        self._check_studio_actions("de", ("standard", "large"))

    def test_english_studio_actions_remain_reachable(self):
        self._check_studio_actions("en", ("large",))

    def _check_studio_actions(self, locale, font_sizes):
        def actions(widget):
            if isinstance(widget, StudioActionRows):
                yield from widget.buttons
            for child in widget.winfo_children():
                yield from actions(child)

        self.app.apply_appearance(locale=locale, persist=False)
        for font_size in font_sizes:
            self.app.apply_appearance(font_scale_choice=font_size, persist=False)
            for geometry in ("860x700", "1280x800", "860x700"):
                self.root.geometry(geometry)
                for workspace, count in (("openings", 12), ("endgames", 5)):
                    with self.subTest(workspace=workspace, geometry=geometry, locale=locale, font_size=font_size):
                        view = self.app._desktop.show(workspace)
                        self._settle()
                        buttons = tuple(actions(view))
                        self.assertEqual(len(buttons), count)
                        table = view.lab.move_tree if workspace == "openings" else view.lab.tree
                        self.assertTrue(table.winfo_ismapped())
                        self.assertGreater(table.winfo_height(), table.winfo_reqheight() / 2)
                        for button in buttons:
                            label = button.cget("text")
                            self.assertTrue(button.winfo_ismapped(), label)
                            self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth(), label)
                            self.assertGreaterEqual(button.winfo_height(), button.winfo_reqheight(), label)
                            button.event_generate("<FocusIn>")
                            self.root.update_idletasks()
                            viewport = view.host.canvas
                            self.assertGreaterEqual(button.winfo_rooty(), viewport.winfo_rooty(), label)
                            right = button.winfo_rootx() + button.winfo_width()
                            bottom = button.winfo_rooty() + button.winfo_height()
                            self.assertLessEqual(right, view.winfo_rootx() + view.winfo_width(), label)
                            self.assertLessEqual(bottom, viewport.winfo_rooty() + viewport.winfo_height() + 1, label)

    def test_home_training_progress_label_clears_the_bar(self):
        home = self.app._desktop.view("home")
        for font_size in ("standard", "large"):
            self.app.apply_appearance(font_scale_choice=font_size, persist=False)
            chart = home.training_progress
            chart.pack(fill="x", before=home.training_empty)
            chart.label = "Solved puzzles 2/2"
            chart.maximum = 2
            chart.set_value(2)
            self._settle()
            items = chart.find_all()
            label, = (chart.bbox(item) for item in items if chart.type(item) == "text")
            bar_top = min(chart.bbox(item)[1] for item in items if chart.type(item) == "rectangle")
            self.assertLessEqual(label[3], bar_top, font_size)

    def test_position_list_starts_on_workspace_content_edge(self):
        from chess_and_chains.chess.positions import PositionDraft

        view = self.app._desktop.show("positions")
        self._settle()

        # Verify the intentional empty state.
        self.assertFalse(view.tree.winfo_ismapped())
        self.assertTrue(view.subtitle.winfo_ismapped())
        self.assertTrue(view.new_button.winfo_ismapped())
        self.assertEqual(
            view.subtitle.winfo_rootx() - view.winfo_rootx(),
            WORKSPACE_MARGIN,
        )

        # Verify actual table geometry with saved content.
        saved = self.app.db.save_position(
            PositionDraft.from_fen(
                "4k3/8/8/8/8/8/4Q3/4K3 w - - 0 1"
            ),
            title="Spacing fixture",
        )
        view.refresh()
        self._settle()

        self.assertTrue(view.tree.winfo_ismapped())
        self.assertFalse(view.subtitle.winfo_ismapped())
        self.assertIn(saved.position_id, view.tree.get_children())
        self.assertEqual(
            view.tree.winfo_rootx() - view.winfo_rootx(),
            WORKSPACE_MARGIN,
        )

    def test_d32_total_top_chrome_above_content_stays_within_fifteen_percent(self):
        app = self.app
        self.root.geometry("1280x800")
        self._settle()
        # Full D32 measurement: top of root window down to the actual content area top
        # (includes masthead top margin, HeaderCard, and masthead-to-desktop gap).
        total_chrome_px = app._desktop.area.winfo_rooty() - self.root.winfo_rooty()
        self.assertLessEqual(total_chrome_px, 120)  # <= 15% of canonical 800 px height


if __name__ == "__main__":
    unittest.main()
