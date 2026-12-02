"""UI tests for optional non-blocking AI explanation in AnalysisDialog."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from collections.abc import Callable
import time
import tkinter as tk
import unittest

from chess_and_chains.ai.models import AIStatus, ValidatedExplanation
from chess_and_chains.chess import Color, Move
from chess_and_chains.engines.analysis import (
    AnalysisConfiguration,
    AnalysisLine,
    AnalysisProgress,
    AnalysisResult,
    Evaluation,
    EvaluationKind,
    JobStatus,
    ScoreBound,
)
from chess_and_chains.i18n import Translator
from chess_and_chains.ui.analysis_dialog import AnalysisDialog


def _sample_progress() -> AnalysisProgress:
    mv = Move.from_uci("e2e4")
    cfg = AnalysisConfiguration("sf19", "Stockfish 19", "test", "19", (), 250, 1, 1, False)
    res = AnalysisResult(
        initial_fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        history=(),
        fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
        turn=Color.WHITE,
        configuration=cfg,
        lines=(AnalysisLine(1, (mv,), Evaluation(EvaluationKind.CENTIPAWNS, 30, ScoreBound.EXACT), depth=10),),
        best_move=mv,
        elapsed_ms=20,
    )
    return AnalysisProgress("job-1", JobStatus.COMPLETED, 1, (res,))


def _wait_for_tk(
    root: tk.Tk, predicate: Callable[[], bool], timeout: float = 10.0
) -> bool:
    completed = tk.BooleanVar(root, False)
    deadline = time.monotonic() + timeout

    def check() -> None:
        if predicate() or time.monotonic() >= deadline:
            completed.set(True)
        else:
            root.after(10, check)

    # Run a real Tcl wait loop so native Tk timers get serviced consistently.
    root.after_idle(check)
    root.wait_variable(completed)
    return predicate()


class AnalysisExplainUITests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

    def tearDown(self) -> None:
        if hasattr(self, "root"):
            self.root.destroy()

    def test_dialog_without_explain_callback_remains_offline_clean(self) -> None:
        dlg = AnalysisDialog(self.root, Translator("de"), _sample_progress(), "#111111")
        self.assertIsNone(dlg.explain_button)
        dlg.window.destroy()

    def test_dialog_with_explain_callback_renders_button_and_appends_explanation(self) -> None:
        called = []

        def fake_explain(res: AnalysisResult) -> ValidatedExplanation:
            called.append(res.fen)
            return ValidatedExplanation(
                ok=True,
                status=AIStatus.AVAILABLE,
                summary="e4 kontrolliert das Zentrum.",
                key_idea="Zentrum und Entwicklung.",
                referenced_moves_san=("e4",),
                illegal_moves_blocked=("Qh9",),
            )

        dlg = AnalysisDialog(
            self.root, Translator("de"), _sample_progress(), "#111111", explain_position=fake_explain
        )
        self.assertIsNotNone(dlg.explain_button)
        dlg._start_explain()
        self.assertTrue(
            _wait_for_tk(self.root, lambda: "e4 kontrolliert das Zentrum." in dlg.output.get("1.0", "end"))
        )
        text = dlg.output.get("1.0", "end")
        self.assertEqual(len(called), 1)
        self.assertIn("e4 kontrolliert das Zentrum.", text)
        self.assertIn("Qh9", text)
        dlg.window.destroy()

    def test_second_explanation_request_is_not_started_concurrently(self) -> None:
        called = []

        def fake_explain(res: AnalysisResult) -> ValidatedExplanation:
            called.append(res.fen)
            return ValidatedExplanation(
                ok=True,
                status=AIStatus.AVAILABLE,
                summary="e4 kontrolliert das Zentrum.",
            )

        dlg = AnalysisDialog(
            self.root, Translator("de"), _sample_progress(), "#111111", explain_position=fake_explain
        )
        dlg._start_explain()
        dlg._start_explain()
        self.assertTrue(_wait_for_tk(self.root, lambda: dlg._explain_done))
        self.assertEqual(len(called), 1)
        dlg.window.destroy()


if __name__ == "__main__":
    unittest.main()
