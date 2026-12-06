"""Tk 8.6 / Tk 9 combobox selection contract without a display.

Tk 9 answers ``ttk::combobox current`` with ``""`` when no value matches,
Tk 8.6 with ``-1``. CPython 3.11/3.12 ``ttk.Combobox.current()`` then raises
``TclError``. These tests pin the shared helper and forbid direct reads.

SPDX-License-Identifier: MPL-2.0
"""
import ast
from pathlib import Path
import sys
import tkinter as tk
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.ui.tk_compat import (  # noqa: E402
    NO_SELECTION,
    combobox_index,
    combobox_selection,
)


class _FakeTk:
    """Answer ``current`` like a Tcl interpreter of the given Tk generation."""

    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def call(self, *args):
        self.calls.append(args)
        return self.answer

    @staticmethod
    def getint(value):
        if isinstance(value, int):
            return value
        try:
            return int(value)
        except ValueError:
            raise tk.TclError(f'expected integer but got "{value}"') from None


class _FakeBox:
    def __init__(self, answer):
        self._w = ".combo"
        self.tk = _FakeTk(answer)


class ComboboxIndexTests(unittest.TestCase):
    def test_tk9_empty_answer_means_no_selection(self):
        box = _FakeBox("")
        self.assertEqual(combobox_index(box), NO_SELECTION)
        self.assertEqual(box.tk.calls, [(".combo", "current")])

    def test_tk86_minus_one_means_no_selection(self):
        self.assertEqual(combobox_index(_FakeBox(-1)), NO_SELECTION)
        self.assertEqual(combobox_index(_FakeBox("-1")), NO_SELECTION)

    def test_selected_index_passes_through_for_both_answer_types(self):
        self.assertEqual(combobox_index(_FakeBox(2)), 2)
        self.assertEqual(combobox_index(_FakeBox("2")), 2)

    def test_other_non_integer_answers_still_raise(self):
        # Only the documented Tk 9 answer is translated; anything else is a bug.
        for answer in ("abc", " ", "1.5"):
            with self.subTest(answer=answer), self.assertRaises(tk.TclError):
                combobox_index(_FakeBox(answer))

    def test_selection_is_bounded_by_item_count(self):
        self.assertIsNone(combobox_selection(_FakeBox(""), 3))
        self.assertIsNone(combobox_selection(_FakeBox(-1), 3))
        self.assertIsNone(combobox_selection(_FakeBox(3), 3))  # stale index after a values change
        self.assertIsNone(combobox_selection(_FakeBox(0), 0))
        self.assertEqual(combobox_selection(_FakeBox(0), 3), 0)
        self.assertEqual(combobox_selection(_FakeBox("2"), 3), 2)


class DirectComboboxReadGuardTests(unittest.TestCase):
    """``.current()`` without arguments breaks on Python 3.11/3.12 with Tk 9."""

    def test_product_code_reads_combobox_selection_only_through_helper(self):
        offenders = []
        for folder in (ROOT / "src" / "chess_and_chains", ROOT / "app"):
            for path in sorted(folder.rglob("*.py")):
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
                for node in ast.walk(tree):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "current"
                        and not node.args
                        and not node.keywords
                    ):
                        offenders.append(f"{path.relative_to(ROOT).as_posix()}:{node.lineno}")
        self.assertEqual(offenders, [], "use ui.tk_compat.combobox_index/combobox_selection")


if __name__ == "__main__":
    unittest.main()
