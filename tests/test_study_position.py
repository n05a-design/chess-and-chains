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
