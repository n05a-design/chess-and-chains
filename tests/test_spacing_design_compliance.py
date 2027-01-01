# SPDX-License-Identifier: MPL-2.0
"""Automated global spacing, alignment, D112 HeaderCard, D32 and Bento compliance tests."""
from __future__ import annotations

from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from glide_bento.card import BentoCard  # noqa: E402
from glide_bento.tokens import BentoTokens  # noqa: E402

from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui.app import PANEL_GAP, ChessApp, EngineDialog  # noqa: E402
from chess_and_chains.ui.glide_views import WORKSPACE_MARGIN, ScrollPane, software_view  # noqa: E402
from chess_and_chains.ui.studio_actions import StudioActionRows  # noqa: E402
from tk_support import create_root, load_layout_qa  # noqa: E402

QA = load_layout_qa()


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
        desktop = app._desktop
        for geometry, nav in (("1280x800", "expanded"), ("860x700", "compact"), ("860x700", "hidden")):
            self.root.geometry(geometry)
            for key in ("home", "training", "analysis", "studies", "openings", "endgames", "positions"):
                with self.subTest(view=key, geometry=geometry, nav=nav):
                    view = desktop.show(key)
                    desktop.set_sidebar_state(nav, persist=False)
                    self._settle()
                    self._check_surfaces(view)
                    self.assertFalse(desktop.actionbar.winfo_ismapped())

    def _check_surfaces(self, view):
        desktop = self.app._desktop
        header = self.app.header_card
        cards = []
        functional = (tk.Label, tk.Entry, tk.Text, tk.Button, tk.Listbox, ttk.Label, ttk.Entry,
                      ttk.Button, ttk.Checkbutton, ttk.Treeview, ttk.Combobox)

        def visit(w, owner=None):
            if not w.winfo_ismapped():
                return
            if isinstance(w, BentoCard):
                self.assertIsNone(owner, str(w))
                cards.append(w)
                owner = w
            # Frames, viewport canvases, scrollbars and navigation are structural.
            if isinstance(w, functional) or hasattr(w, "invoke"):
                self.assertIsNotNone(owner, str(w))
                self.assertGreaterEqual(w.winfo_rootx(), owner.winfo_rootx(), str(w))
                self.assertLessEqual(w.winfo_rootx() + w.winfo_width(),
                                     owner.winfo_rootx() + owner.winfo_width(), str(w))
            for child in w.winfo_children():
                visit(child, owner)

        visit(view)
        self.assertTrue(cards)
        left = min(w.winfo_rootx() for w in cards)
        right = max(w.winfo_rootx() + w.winfo_width() for w in cards)
        self.assertEqual(right, header.winfo_rootx() + header.winfo_width())
        top = min(card.winfo_rooty() for card in cards)
        self.assertEqual(top, desktop.area.winfo_rooty())
        panes = [w for w in self._descendants(view) if isinstance(w, ScrollPane) and w.winfo_ismapped()]
        for pane in panes:
            # The QA contract measures painted outlines, which end short of the
            # widget edge; the exact navigation gap is asserted on widgets below.
            QA.assert_outer_alignment(
                header, header, [card for card in cards if str(card).startswith(str(pane) + ".")],
                nav_widget=desktop.sidebar, scrollbar=pane.scrollbar,
                host_window=self.root, viewport_canvas=pane.canvas, actionbar=desktop.actionbar,
                bento_grid=getattr(view, "dashboard", None) or getattr(view, "_grid", None),
                check_card_padding=True, label=str(pane),
            )
            QA.assert_no_layout_jump(pane.winfo_width(), pane.canvas.winfo_width(), label=str(pane))
        if desktop.sidebar.winfo_ismapped():
            self.assertEqual(desktop.sidebar.winfo_rootx(), header.winfo_rootx())
            self.assertEqual(left, desktop.sidebar.winfo_rootx() + desktop.sidebar.winfo_width() + WORKSPACE_MARGIN)
        else:
            self.assertEqual(left, header.winfo_rootx())
        self.assertEqual(desktop.area.winfo_rooty(), header.winfo_rooty() + header.winfo_height() + PANEL_GAP)
        for card in cards:
            self.assertEqual(card.inner.winfo_rootx() - card.winfo_rootx(), card.pad_x)
            self.assertEqual(card.inner.winfo_rooty() - card.winfo_rooty(), card.pad_y)

    def _descendants(self, widget):
        yield widget
        for child in widget.winfo_children():
            yield from self._descendants(child)

    def test_scroll_pane_lane_keeps_the_viewport_width_and_focus_border(self):
        for margin in (WORKSPACE_MARGIN, BentoTokens().grid_margin):
            for border in (0, 2):
                with self.subTest(margin=margin, border=border):
                    window = tk.Toplevel(self.root)
                    self.addCleanup(window.destroy)
                    window.geometry("420x300")
                    pane = ScrollPane(window, "white", margin=margin)
                    pane.canvas.configure(highlightthickness=border)
                    pane.pack(fill="both", expand=True)
                    card = tk.Frame(pane.content, height=80, bg="black")
                    card.pack(fill="x", padx=margin)
                    self._settle()
                    self.assertFalse(pane.scrollbar.winfo_ismapped())
                    QA.assert_scrollability_stability(card, lambda c=card: c.configure(height=900),
                                                      pump_widget=window)
                    self.assertTrue(pane.scrollbar.winfo_ismapped())
                    self.assertEqual(pane.canvas.winfo_width(), pane.winfo_width())
                    x1, y1, x2, y2 = QA.widget_bounds(pane.scrollbar)
                    right = pane.winfo_rootx() + pane.winfo_width()
                    # The margin lane must suffice; otherwise the content would need extra_inset.
                    self.assertEqual(pane.scrollbar.place_in_margin(margin, inset=border)[2], 0)
                    self.assertGreaterEqual(x2 - x1, 8)
                    self.assertLessEqual(x2, right - border)
                    self.assertGreaterEqual(x1, right - margin)
                    self.assertGreaterEqual(y1, pane.winfo_rooty() + border)
                    self.assertLessEqual(y2, pane.winfo_rooty() + pane.winfo_height() - border)

    def test_settings_cards_actions_and_radio_options_fit_the_minimum_width(self):
        for locale, scale in (("de", "large"), ("en", "large"), ("de", "standard")):
            self.app.apply_appearance(locale=locale, font_scale_choice=scale, persist=False)
            window = self.app.open_settings("general")
            view = window.view
            window.dialog.geometry("{}x{}".format(*window.dialog.minsize()))
            for category in ("general", "interaction", "accessibility"):
                with self.subTest(locale=locale, scale=scale, category=category):
                    view.select(category)
                    self._settle()
                    self.assertTrue(view.close_button.winfo_ismapped())
                    header = view.header_card
                    QA.assert_outer_alignment(
                        view.nav, header, [view.category_card], nav_widget=view.nav,
                        scrollbar=view.scrollbar, viewport_canvas=view.canvas, host_window=window.dialog,
                        bento_grid=view.grid, label=category,
                    )
                    options = [w for w in self._descendants(view.content)
                               if type(w).__name__ == "GlideRadiobutton" and w.winfo_ismapped()]
                    if category != "accessibility":
                        self.assertTrue(options)
                    for option in options:
                        QA.assert_no_content_clipping(option.master, [option], label=category)
            window.close()
            self._settle()

    def test_settings_categories_share_the_right_edge_and_a_shift_is_detected(self):
        # CC48: Bento 0.12.0 reserved 14 px beside every category, even without scrolling.
        window = self.app.open_settings("general")
        view = window.view
        for size in (window.dialog.minsize(), (640, 510), (980, 680), (1280, 800)):
            window.dialog.geometry("{}x{}".format(*size))
            for category in tuple(view.nav_items) + ("search",):
                with self.subTest(size=size, category=category):
                    if category == "search":
                        view.search("sprache" if self.app.t.locale == "de" else "language")
                        card = view.results_card
                    else:
                        view.select(category)
                        card = view.category_card
                    self._settle()
                    right = QA.widget_bounds(view.header_card)[2]
                    painted = QA.measure_surface(view.header_card, require_painted_surface=True)["polygon_box"][2]
                    self.assertEqual(QA.widget_bounds(card)[2], right)
                    self.assertEqual(QA.widget_bounds(view.actions_card)[2], right)
                    self.assertEqual(
                        QA.measure_surface(card, require_painted_surface=True)["polygon_box"][2], painted)
                    content = [w for w in self._descendants(view.content)
                               if isinstance(w, BentoCard) and w.winfo_ismapped()]
                    self.assertEqual(max(QA.widget_bounds(w)[2] for w in content), right)
            view.search_var.set("")
        view.select("general")
        self._settle()
        check = lambda: QA.assert_outer_alignment(  # noqa: E731
            view.category_card, view.header_card, [view.category_card], viewport_canvas=view.canvas,
            scrollbar=view.scrollbar, host_window=window.dialog)
        check()
        surface = view.category_card.find_withtag("surface")[0]
        view.category_card.move(surface, 5, 0)
        with self.assertRaises(AssertionError):
            check()
        view.category_card.move(surface, -5, 0)
        view.canvas.pack_configure(padx=(0, 14))
        self._settle()
        with self.assertRaises(AssertionError):
            check()

    def test_board_edges_at_minimum_both_directions(self):
        self.app.show_board()
        for width in (864, 863, 862, 861, 860, 861, 862, 863, 864, 1280):
            self.root.geometry(f"{width}x700")
            self._settle()
            header = self.app.header_card
            board = self.app._board_slot
            self.assertEqual(board.winfo_rootx() + board.winfo_width(),
                             header.winfo_rootx() + header.winfo_width(), width)

    def test_bundled_engine_confirms_only_after_successful_save(self):
        app = self.app
        app._bundled_engine_id = "fixture"
        dialog = EngineDialog(app)
        with patch.object(app, "_store_settings") as save, \
                patch("tkinter.messagebox.showinfo") as info, \
                patch("tkinter.messagebox.showerror") as error:
            app._offline_pending = True
            dialog._use_bundled()
            save.assert_not_called()
            app._offline_pending = False
            save.side_effect = OSError("test")
            dialog._use_bundled()
            error.assert_called_once()
            info.assert_not_called()
            self.assertTrue(dialog.window.winfo_exists())
            save.side_effect = None
            app._provider_stale = False
            dialog._use_bundled()
            save.assert_called_with(engine_profile_id="fixture", engine_path=None, development_mock=False)
            info.assert_called_once_with(app.t("engine.title"), app.t("offline.engine_selected"),
                                         parent=dialog.window)
            self.assertTrue(app._provider_stale)
            self.assertFalse(dialog.window.winfo_exists())

    def test_wrap_excludes_native_insets(self):
        home = self.app._desktop.view("home")
        for locale, geom in (("de", "480x560"), ("en", "860x700"), ("en", "480x560")):
            self.app.apply_appearance(locale=locale, persist=False)
            self.root.geometry(geom)
            self._settle()
            for label in (home.intro, home.trust):
                inset = sum(label.winfo_pixels(str(label.cget(k)))
                            for k in ("padx", "borderwidth", "highlightthickness"))
                self.assertLessEqual(int(label.cget("wraplength")), label.winfo_width() - 2 * inset)
                self.assertLessEqual(label.winfo_reqheight(), label.winfo_height())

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

    def test_endgame_catalog_stacks_for_a_wide_native_action(self):
        view = self.app._desktop.show("endgames")
        self.root.geometry("860x700")
        self._settle()
        lab = view.lab
        button = lab.actions.buttons[0]
        original = button.cget("text")
        button.configure(text="W" * 36)
        self._settle()
        self.assertGreaterEqual(lab.catalog.winfo_rooty(),
                                lab.board_card.winfo_rooty() + lab.board_card.winfo_height())
        self.assertLessEqual(button.winfo_rootx() + button.winfo_width(),
                             lab.catalog.winfo_rootx() + lab.catalog.winfo_width())
        button.configure(text=original)
        self.root.geometry("1280x800")
        self._settle()
        self.assertEqual(lab.catalog.winfo_rooty(), lab.board_card.winfo_rooty())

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
            WORKSPACE_MARGIN + view.library.pad_x,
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
            WORKSPACE_MARGIN + view.library.pad_x,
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
