# SPDX-License-Identifier: MPL-2.0
"""Navigation architecture (owner decision 11.12.2026), Linux/Tk 8.6 or native.

The global main navigation is the Glide Shell WorkspaceHost sidebar (Shell 0.23.2,
D113 with the 0.15.1 side-panel contract). The board brings its own context side
panel (``Workspace.sidebar=False``): the navigation hides there, the stored
navigation choice stays unchanged, leaving the board restores it, and the board
panel keeps its own state. Temporary profiles and synthetic data only.
"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from chess_and_chains.chess import Move  # noqa: E402
from chess_and_chains.chess.notation import to_fen  # noqa: E402
from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.storage.settings import Settings, load_settings, save_settings  # noqa: E402
from chess_and_chains.ui.app import NAV_ICONS, OWN_SIDE_PANEL_WORKSPACES, ChessApp  # noqa: E402
from glide_shell import workspaces  # noqa: E402
from tk_support import create_root  # noqa: E402


class NavigationArchitectureTests(unittest.TestCase):
    def _start(self, settings: Settings | None = None, geometry: str = "1280x800") -> ChessApp:
        self.root = create_root(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.layout = DataLayout(Path(self.tmp.name) / "data")
        if settings is not None:
            self.layout.settings.parent.mkdir(parents=True, exist_ok=True)
            save_settings(self.layout.settings, settings)
        app = ChessApp(self.root, data_layout=self.layout, home_on_start=True)
        self.addCleanup(app.close)
        self.root.deiconify()
        self.root.geometry(geometry)
        self.root.update()
        return app

    def _stored(self) -> Settings:
        return load_settings(self.layout.settings)[0]

    def test_only_the_board_brings_its_own_side_panel(self):
        app = self._start()
        registry = app._desktop.registry
        self.assertEqual(OWN_SIDE_PANEL_WORKSPACES, frozenset({"board"}))
        for workspace_id in registry.ids():
            self.assertEqual(registry.get(workspace_id).sidebar, workspace_id != "board", workspace_id)
            self.assertEqual(registry.get(workspace_id).icon, NAV_ICONS[workspace_id], workspace_id)

    def test_board_hides_navigation_without_touching_the_stored_choice(self):
        app = self._start()
        app.set_nav_state("compact")
        self.root.update()
        self.assertEqual(self._stored().nav_sidebar_state, "compact")
        self.assertTrue(app._desktop.sidebar.winfo_ismapped())

        app.show_board()
        self.root.update()
        self.assertFalse(app._desktop.sidebar.winfo_ismapped())
        self.assertFalse(app._desktop.sidebar_applies())
        self.root.update()
        self.assertEqual(app.nav_state(), "compact")
        self.assertEqual(self._stored().nav_sidebar_state, "compact")

        app.show_home()
        self.root.update()
        self.assertTrue(app._desktop.sidebar.winfo_ismapped())
        self.assertEqual(app._desktop.sidebar_state, "compact")

    def test_three_states_cycle_and_persist(self):
        app = self._start()
        seen = []
        for _ in range(3):
            seen.append(app.toggle_nav_sidebar())
            self.root.update()
            self.assertEqual(self._stored().nav_sidebar_state, seen[-1])
        self.assertEqual(seen, ["compact", "hidden", "expanded"])

    def test_settings_footer_and_header_controls_follow_the_context(self):
        app = self._start()
        footer = app._desktop.settings_button
        self.assertIsNotNone(footer, "settings button at the bottom of the navigation")
        self.assertTrue(footer.winfo_ismapped())
        self.assertEqual(app.header_card.winfo_rooty() - self.root.winfo_rooty(), 9)
        self.assertEqual(app.header_card.winfo_rootx() - self.root.winfo_rootx(), 12)
        self.assertEqual(app.nav_toggle_button.winfo_rooty() - self.root.winfo_rooty(), 33)
        self.assertTrue(app.nav_toggle_button.winfo_ismapped())
        self.assertFalse(app.nav_home_button.winfo_ismapped())
        app.sync_header_density(1280)  # small CI displays clamp the window and add the overflow button
        self.assertEqual(app.header_controls.grid_slaves(), [])

        app.show_board()
        self.root.update()
        self.assertTrue(app.nav_toggle_button.winfo_ismapped())
        self.assertTrue(app.nav_home_button.winfo_ismapped(), "way back while the navigation is hidden")
        app.sync_header_density(1280)
        self.root.update()
        self.assertEqual(app.header_controls.grid_slaves(), [app.nav_home_button])
        self.assertTrue(app.sidebar_collapse_button.winfo_ismapped())
        for density in ("compact", "minimal"):
            app._header_density = density
            app.pack_header_controls()
            self.root.update()
            shown = [app.nav_home_button, app.header_overflow_button]
            self.assertCountEqual(app.header_controls.grid_slaves(), shown)
            for button in shown:
                self.assertEqual(button.winfo_rooty(), app.nav_toggle_button.winfo_rooty())
                self.assertEqual(button.winfo_height(), app.nav_toggle_button.winfo_height())
        app.nav_toggle_button.invoke()
        self.root.update()
        self.assertEqual(app._desktop.sidebar_state, "expanded")
        self.root.update()
        self.assertEqual(app._desktop.current, "home")

    def test_navigation_button_on_the_board_keeps_a_visible_choice(self):
        """Leaving the board shows the stored navigation; only a hidden one has to be opened."""
        app = self._start()
        for stored, expected in (("compact", "compact"), ("hidden", "expanded")):
            with self.subTest(stored=stored):
                app.set_nav_state(stored)
                app.show_board()
                self.root.update()
                app.nav_toggle_button.invoke()
                self.root.update()
                self.assertEqual(app._desktop.current, "home")
                self.assertTrue(app._desktop.sidebar.winfo_ismapped())
                self.assertEqual(app.nav_state(), expected)
                self.assertEqual(self._stored().nav_sidebar_state, expected)

    def test_board_panel_state_is_separate_from_the_navigation(self):
        app = self._start()
        app.show_board()
        self.root.update()
        app.toggle_sidebar()  # board side panel only
        self.root.update()
        self.assertFalse(app.sidebar_visible)
        self.assertEqual(app.nav_state(), "expanded")
        self.assertFalse(self._stored().sidebar_visible)
        self.assertEqual(self._stored().nav_sidebar_state, "expanded")
        app.show_home()
        self.root.update()
        self.assertTrue(app._desktop.sidebar.winfo_ismapped(), "navigation unaffected by the board panel")

    def test_hidden_board_panel_returns_through_the_view_menu(self):
        """The header offers no panel control, so the real menu entry must always bring the panel back."""
        app = self._start()

        def choose_side_panel():
            label = app.t("view.sidebar")
            top, item = next(entry.key for entry in app.available_menu_actions() if entry.label == label)
            app.menubar.nametowidget(app.menubar.entrycget(top, "menu")).invoke(item)
            self.root.update()

        app.show_board()
        self.root.update()
        for size in ("1180x820", "860x600"):
            with self.subTest(size=size):
                self.root.geometry(size)
                self.root.update()
                choose_side_panel()
                self.assertFalse(app._side_slot.winfo_ismapped() or app._rail_slot.winfo_ismapped())
                choose_side_panel()
                self.assertTrue(app._side_slot.winfo_ismapped() or app._rail_slot.winfo_ismapped())
        app.enter_compact_mode()
        self.root.update()
        self.assertFalse(app._side_slot.winfo_ismapped() or app._rail_slot.winfo_ismapped())
        choose_side_panel()
        self.assertFalse(app.compact_mode_active())
        self.assertTrue(app._side_slot.winfo_ismapped() or app._rail_slot.winfo_ismapped())

    def test_game_state_survives_navigation(self):
        app = self._start()
        app.open_home_game()
        app._play_move(Move.from_uci("e2e4"))
        app._play_move(Move.from_uci("e7e5"))
        app._flip_board()
        self.root.update()
        fen, orientation, plies = to_fen(app.controller.game.state), app.orientation, len(app.controller.game.moves)
        for workspace_id in ("home", "training", "analysis", "board", "openings", "board"):
            app._desktop.show(workspace_id)
            self.root.update()
        self.assertEqual(to_fen(app.controller.game.state), fen)
        self.assertEqual(len(app.controller.game.moves), plies)
        self.assertEqual(app.orientation, orientation)
        self.assertEqual(orientation, "black")

    def test_former_shared_sidebar_settings_migrate_once(self):
        for visible, narrow, expected in ((True, False, "expanded"), (True, True, "compact"), (False, False, "hidden")):
            with self.subTest(visible=visible, narrow=narrow):
                app = self._start(Settings(sidebar_visible=visible, sidebar_narrow=narrow))
                self.assertEqual(app.nav_state(), expected)
                stored = self._stored()
                self.assertEqual(stored.nav_sidebar_state, expected)
                self.assertEqual((stored.sidebar_visible, stored.sidebar_narrow), (visible, narrow),
                                 "board panel keeps its own former values")
                app.close()

    def test_language_survives_a_navigation_rebuild(self):
        app = self._start()
        app.apply_appearance(locale="de", persist=False)
        self.root.update()
        app.set_nav_state("compact")
        app.set_nav_state("expanded")
        self.root.update()
        self.assertEqual(app._desktop.nav_buttons["home"].text, app.t("home.title"))
        self.assertEqual(app._desktop.labels["settings"], app.t("header.settings"))

    def test_exactly_one_scroll_router_per_window(self):
        app = self._start()
        from chess_and_chains.ui.scroll_routing import ScrollRouter

        self.assertIs(ScrollRouter, workspaces.ScrollRouter)
        self.assertIsNone(getattr(self.root, "_glide_scroll_router", None), "former host router attribute unused")
        self.assertIs(ScrollRouter.for_widget(app._desktop), getattr(self.root, "_shell_scroll_router"))


if __name__ == "__main__":
    unittest.main()
