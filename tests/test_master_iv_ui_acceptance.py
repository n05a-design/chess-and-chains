"""Graphical UI acceptance tests for KnowledgeDialog and ResourcesDialog."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import json
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from chess_and_chains.ai.models import AIStatus, ValidatedExplanation
from chess_and_chains.chess import parse_fen
from chess_and_chains.i18n import Translator
from chess_and_chains.resources import ResourceManager
from chess_and_chains.ui.app import ChessApp
from chess_and_chains.ui.knowledge_dialog import KnowledgeDialog
from chess_and_chains.ui.resources_dialog import ResourcesDialog
from chess_and_chains.ui.theme import DARK_THEME


def _fake_app(root: tk.Tk) -> SimpleNamespace:
    return SimpleNamespace(
        root=root,
        t=Translator("de"),
        theme=DARK_THEME,
        orientation="white",
        board=SimpleNamespace(piece_set="original", _artwork=None),
    )


class MasterIVUIAcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

    def tearDown(self) -> None:
        if hasattr(self, "root"):
            self.root.destroy()

    def test_knowledge_dialog_filters_loads_fen_and_explains(self) -> None:
        loaded_fens: list[str] = []

        def fake_explain(topic) -> ValidatedExplanation:
            return ValidatedExplanation(
                ok=True,
                status=AIStatus.AVAILABLE,
                summary=f"Erklärung zu {topic.title_de}.",
                key_idea="Zentrum und Taktik.",
            )

        dlg = KnowledgeDialog(
            _fake_app(self.root),
            on_load_fen=loaded_fens.append,
            on_explain_topic=fake_explain,
        )
        self.assertGreaterEqual(dlg.listbox.size(), 32)

        # Filter by search
        dlg.search_var.set("Isolani")
        self.root.update()
        self.assertEqual(dlg.listbox.size(), 1)

        # Load onto board
        dlg._load_onto_board()
        self.assertEqual(len(loaded_fens), 1)
        self.assertIsNotNone(parse_fen(loaded_fens[0]))

        # Trigger non-blocking AI explanation
        dlg._start_explain()
        for _ in range(40):
            self.root.update()
            if dlg._explain_done and "Lokaler KI-Trainer" in dlg.detail.get("1.0", "end"):
                break
            time.sleep(0.02)
        self.assertIn("Lokaler KI-Trainer", dlg.detail.get("1.0", "end"))
        dlg.window.destroy()

    def test_resources_dialog_renders_and_verifies_hashes_async(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res_dir = Path(tmp)
            sf = res_dir / "sf.exe"
            sf.write_bytes(b"sf-bin")
            (res_dir / "MANIFEST.json").write_text(
                json.dumps({"resources": {"stockfish_19": {"windows_x86_64": {"binary_path": "sf.exe"}}}}),
                encoding="utf-8",
            )
            mgr = ResourceManager(environ={}, resources_dir=res_dir, platform_name="win32")
            dlg = ResourcesDialog(_fake_app(self.root), manager=mgr)
            text_initial = dlg.output.get("1.0", "end")
            self.assertIn("AVAILABLE", text_initial)

            dlg._verify_hashes()
            for _ in range(40):
                self.root.update()
                if dlg._worker_done and "SHA-256:" in dlg.output.get("1.0", "end"):
                    break
                time.sleep(0.02)
            self.assertIn("SHA-256:", dlg.output.get("1.0", "end"))
            dlg.window.destroy()

    def test_chess_app_exposes_master_iv_entry_points(self) -> None:
        self.assertTrue(hasattr(ChessApp, "_open_knowledge_library"))
        self.assertTrue(hasattr(ChessApp, "_open_resources_dialog"))


if __name__ == "__main__":
    unittest.main()
