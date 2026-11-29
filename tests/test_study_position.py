"""Tests for the headless Study & Position Tools contracts.

SPDX-License-Identifier: MPL-2.0
"""
import unittest

from chess_and_chains.chess import ChessError, INITIAL_FEN, Move, parse_fen
from chess_and_chains.chess.position_identity import (
    MAX_POSITION_PATH_PLIES, PositionPath, opening_position_key, stable_source_key,
)


class PositionIdentityTests(unittest.TestCase):
    def test_transpositions_share_opening_key_and_keep_distinct_paths(self):
        first = PositionPath(INITIAL_FEN, tuple(map(Move.from_uci, "g1f3 d7d5 g2g3 g8f6".split())))
        second = PositionPath(INITIAL_FEN, tuple(map(Move.from_uci, "g2g3 g8f6 g1f3 d7d5".split())))
        self.assertEqual(opening_position_key(first.replay().state), opening_position_key(second.replay().state))
        self.assertNotEqual(first.fingerprint, second.fingerprint)
        self.assertEqual(first.fingerprint, PositionPath("  " + INITIAL_FEN, first.moves).fingerprint)

    def test_opening_key_uses_core_legal_en_passant_and_rook_rights(self):
        key = lambda fen: opening_position_key(parse_fen(fen))
        board = "4k3/8/8/3pP3/8/8/8/4K3 w - "
        self.assertNotEqual(key(board + "d6 0 1"), key(board + "- 0 1"))
        board = "4k3/8/8/3p4/8/8/8/4K3 w - "
        self.assertEqual(key(board + "d6 0 1"), key(board + "- 4 2"))
        board = "4r1k1/8/8/3pP3/8/8/8/4K3 w - "
        self.assertEqual(key(board + "d6 0 1"), key(board + "- 0 1"))
        self.assertNotEqual(key("4k3/8/8/8/8/8/8/4K2R w K - 0 1"), key("4k3/8/8/8/8/8/8/4K2R w - - 0 1"))

    def test_path_replay_enforces_turn_and_bound(self):
        with self.assertRaisesRegex(ChessError, "Illegal move"):
            PositionPath(INITIAL_FEN, (Move.from_uci("e7e5"),)).replay()
        with self.assertRaisesRegex(ChessError, "oversized"):
            PositionPath(INITIAL_FEN, (Move.from_uci("e2e4"),) * (MAX_POSITION_PATH_PLIES + 1))

    def test_source_keys_are_framed_and_separated_from_path_keys(self):
        self.assertNotEqual(stable_source_key("a", "bc", "d"), stable_source_key("ab", "c", "d"))
        self.assertNotEqual(stable_source_key("study", "fixture", "node"), stable_source_key("position", "fixture", "node"))
        self.assertNotEqual(stable_source_key("position", "fixture", "node"), PositionPath(INITIAL_FEN).fingerprint)


class EditablePositionTests(unittest.TestCase):
    def test_draft_keeps_pieces_metadata_and_undo_separate_from_play(self):
        from dataclasses import replace
        from chess_and_chains.chess import Color, Piece, PieceType
        from chess_and_chains.chess.positions import PositionDraft, PositionEditor, PositionIntent, PositionStatus

        blank = PositionDraft.empty()
        self.assertEqual(blank.validate().issues[0].code, "kings")
        with self.assertRaises(ChessError):
            blank.launch(PositionIntent.PLAY)
        editor = PositionEditor(blank)
        draft = blank.place(4, Piece(Color.WHITE, PieceType.KING)).place(60, Piece(Color.BLACK, PieceType.KING))
        editor.apply(replace(draft, turn=Color.BLACK, fullmove_number=23))
        self.assertEqual(editor.view().validation.status, PositionStatus.TERMINAL)
        editor.undo()
        self.assertEqual(editor.draft, blank)
        editor.redo()
        self.assertEqual(editor.draft.fullmove_number, 23)
        self.assertEqual(editor.draft.turn, Color.BLACK)

    def test_strict_editor_fields_without_breaking_fen_exchange(self):
        from chess_and_chains.chess.positions import PositionDraft

        fen = "4k3/8/8/3p4/8/8/8/4K3 w - d6 0 42"
        self.assertEqual(PositionDraft.from_fen("\ufeff" + fen + "\r\n").export_fen(), fen)
        for text in (fen.replace("42", "2_2"), fen.replace("42", "1000001"), fen + "\nsecond line", "é" + fen):
            with self.subTest(text=text), self.assertRaises(ChessError):
                PositionDraft.from_fen(text)
        wrong = PositionDraft.from_fen(fen.replace("d6 0", "d6 2"))
        self.assertIn("en-passant-counter", [issue.code for issue in wrong.validate().issues])

    def test_position_roundtrip_cas_and_local_mate_survives_source_removal(self):
        from contextlib import closing
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from chess_and_chains.chess.positions import PositionDraft
        from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
        from chess_and_chains.puzzles.training import PuzzleKey
        from chess_and_chains.storage import Database, SessionConflict

        with TemporaryDirectory() as folder, closing(Database.open(Path(folder) / "profile.sqlite3")) as db:
            entry = db.save_position(PositionDraft.empty(), title="Entwurf", note="Anfang")
            self.assertFalse(db.load_position(entry.position_id).draft.validate().valid)
            mate = PositionDraft.from_fen("7k/5Q2/6K1/8/8/8/8/8 w - - 0 1")
            stored = db.save_position(mate, title="Matt", existing=entry)
            with self.assertRaises(SessionConflict):
                db.save_position(mate, title="Konflikt", existing=entry)
            source = ExerciseSource("position", stored.position_id, "draft", stored.revision)
            exercise = position_mate_exercise(PositionPath(mate.export_fen()), source)
            self.assertIsNotNone(exercise)
            assert exercise is not None
            first = db.save_personal_exercise(exercise)
            self.assertEqual(first, db.save_personal_exercise(exercise))
            db.delete_position(stored)
            key = PuzzleKey.personal(first.exercise_id, first.revision)
            db.backup(Path(folder) / "copy.sqlite3")
            copy = Database.open(Path(folder) / "new.sqlite3")
            try:
                copy.restore(Path(folder) / "copy.sqlite3")
                entry = copy.personal_exercise(key)
                self.assertEqual(entry.exercise.source, source)
                self.assertEqual(set(entry.exercise.lines), set(first.lines))
            finally:
                copy.close()
