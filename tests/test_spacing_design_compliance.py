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

from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui.app import ChessApp  # noqa: E402
from chess_and_chains.ui.glide_views import WORKSPACE_MARGIN, software_view  # noqa: E402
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

    def test_d112_header_card_uses_single_padding_without_nested_double_padding(self):
        app = self.app
        self.assertEqual(app.header_card.padding_x, 18)
        self.assertEqual(int(app.header_frame.cget("padx")), 0)
        self.assertEqual(int(app.header_frame.cget("pady")), 0)
        for geometry, expected_pad_y in (("1440x900", 15), ("1280x800", 12), ("860x700", 8)):
            self.root.geometry(geometry)
            self._settle()
            self.assertEqual(app.header_card.padding_y, expected_pad_y, geometry)
            self.assertEqual(int(app.header_frame.cget("pady")), 0, geometry)

    def test_d112_radius_tokens_stay_synchronized_across_header_bento_and_catalog(self):
        app = self.app
        home = app._desktop.view("home")
        for choice, expected in (("large", 18), ("standard", 12), ("subtle", 6), ("flat", 0)):
            app.apply_appearance(radius_choice=choice, persist=False)
            self._settle()
            self.assertEqual(app.header_card.radius, expected, choice)
            self.assertEqual(home.dashboard.context.tokens.card_radius, expected, choice)
            for key, card in home._cards.items():
                self.assertEqual(card.context.tokens.card_radius, expected, f"{choice}:{key}")
        dlg = software_view(app, modal=False)
        self.addCleanup(lambda: dlg.winfo_exists() and dlg.destroy())
        self._settle()
        self.assertEqual(dlg.portfolio.context.tokens.card_radius, 0)

    def test_home_headline_and_bento_cards_align_flush_and_share_workspace_margin(self):
        app = self.app
        home = app._desktop.view("home")
        for geometry in ("1280x800", "1024x768", "860x700"):
            self.root.geometry(geometry)
            self._settle()
            home.dashboard.reflow()
            self._settle()
            cards_left = min(card.winfo_rootx() for card in home._cards.values())
            self.assertEqual(home.headline.winfo_rootx(), cards_left, geometry)
            self.assertEqual(cards_left - app._desktop.area.winfo_rootx(), WORKSPACE_MARGIN, geometry)
            for key, card in home._cards.items():
                tokens = card.context.tokens
                expected_px = tokens.card_compact_padding_x if card.spec.variant == "compact" else tokens.card_padding_x
                expected_py = tokens.card_compact_padding_y if card.spec.variant == "compact" else tokens.card_padding_y
                self.assertEqual(card.inner.winfo_rootx() - card.winfo_rootx(), expected_px, f"{geometry}:{key}")
                self.assertEqual(card.inner.winfo_rooty() - card.winfo_rooty(), expected_py, f"{geometry}:{key}")
                self.assertEqual(card.body.winfo_rootx() - card.winfo_rootx(), expected_px, f"{geometry}:{key}")

    def test_all_bento_workspaces_and_board_use_consistent_outer_alignment(self):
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

        app.show_board()
        self._settle()
        board_right = app._board_slot.winfo_rootx() + app._board_slot.winfo_width()
        self.assertEqual(board_right, hc_right)

    def test_d32_top_chrome_stays_within_fifteen_percent_at_1280x800(self):
        app = self.app
        self.root.geometry("1280x800")
        self._settle()
        chrome_px = (app.header_card.winfo_rooty() + app.header_card.winfo_height()) - self.root.winfo_rooty()
        self.assertLessEqual(chrome_px / max(1, self.root.winfo_height()), 0.15)


if __name__ == "__main__":
    unittest.main()
