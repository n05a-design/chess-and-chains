"""Combobox selections on the real Tk runtime (Tk 8.6 in Linux CI, Tk 9 natively).

The same assertions must hold on every supported Python/Tk pair. Runs in the
serial GUI suite; ``GUI runtime`` in the CI log names the Tk version.

SPDX-License-Identifier: MPL-2.0
"""
from pathlib import Path
import sys
from tkinter import ttk
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from chess_and_chains.puzzles import load_demo_pack  # noqa: E402
from chess_and_chains.ui.app import ChessApp  # noqa: E402
from chess_and_chains.ui.tk_compat import NO_SELECTION, combobox_index, combobox_selection  # noqa: E402
from tests.tk_support import create_root  # noqa: E402


class RealComboboxTests(unittest.TestCase):
    def setUp(self):
        self.root = create_root(self)
        self.box = ttk.Combobox(self.root, values=("a", "b", "c"), state="readonly")

    def test_fresh_combobox_has_no_selection(self):
        self.assertEqual(combobox_index(self.box), NO_SELECTION)
        self.assertIsNone(combobox_selection(self.box, 3))

    def test_explicit_selection_round_trips(self):
        self.box.current(1)
        self.assertEqual(combobox_index(self.box), 1)
        self.assertEqual(combobox_selection(self.box, 3), 1)

    def test_unknown_or_cleared_value_is_no_selection(self):
        for value in ("zz", ""):
            with self.subTest(value=value):
                self.box.set(value)
                self.assertEqual(combobox_index(self.box), NO_SELECTION)

    def test_values_change_drops_stale_selection(self):
        self.box.current(2)
        self.box.configure(values=("x", "y"))
        self.assertEqual(combobox_index(self.box), NO_SELECTION)
        self.box.configure(values=())
        self.assertEqual(combobox_index(self.box), NO_SELECTION)
        self.assertIsNone(combobox_selection(self.box, 0))

    def test_index_is_checked_against_the_caller_sequence(self):
        self.box.current(2)
        self.assertEqual(combobox_selection(self.box, 3), 2)
        self.assertIsNone(combobox_selection(self.box, 2))


class PuzzleFilterWithoutSelectionTests(unittest.TestCase):
    """``_matching_puzzles`` raised TclError on Python 3.11/3.12 with Tk 9."""

    def test_cleared_filters_mean_all_puzzles(self):
        root = create_root(self)
        demo = load_demo_pack()
        app = ChessApp(root, locale="en", puzzle_pack=demo)
        self.addCleanup(app.close)
        for box in (app.puzzle_theme_filter, app.puzzle_rating_filter, app.puzzle_status_filter):
            box.set("")
            self.assertEqual(combobox_index(box), NO_SELECTION)
        matching = app._matching_puzzles()
        self.assertEqual(
            tuple(puzzle.puzzle_id for puzzle in matching),
            tuple(puzzle.puzzle_id for puzzle in demo.puzzles),
        )


if __name__ == "__main__":
    unittest.main()
