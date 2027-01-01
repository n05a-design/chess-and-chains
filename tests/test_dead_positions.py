"""Golden positions for the two dead-position proofs.

Each position carries its source. "Own" positions were constructed for this
project and confirmed by an independent exhaustive search over all reachable
positions, see docs/reports/2026-12-31_W05-tote-stellungen-allgemein.md.
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

import unittest

from chess_and_chains.chess.dead_positions import blocked_position_is_dead, every_line_ends_without_mate
from chess_and_chains.chess.game import ChessGame
from chess_and_chains.chess.mating import MatePossibility
from chess_and_chains.chess.model import Color, GameStatus, Move
from chess_and_chains.chess.notation import parse_fen, to_fen
from chess_and_chains.chess.rules import ChessRules

RULES = ChessRules()

# (what the position shows, source, FEN)
BLOCKED = (
    ("fully locked pawns, a flagged bullet game",
     "GYDchess, https://lichess.org/forum/lichess-feedback/dead-position-3",
     "8/3k4/p1p2p1p/PpPp1PpP/1P1P2P1/4K3/8/8 w - - 6 49"),
    ("knight shut in by its own pawns",
     "Own, docs/reports/2026-12-13_V05-m2-readiness-host-compliance.md",
     "7k/8/8/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/N6K w - - 0 1"),
    ("bishop can give check, but never covers the other square colour",
     "Own, docs/reports/2026-11-22_W05-bauernsperren-mit-laeufern.md",
     "7k/8/1p1p1pBp/pPpPpPpP/P1P1P1P1/8/8/K7 b - - 0 1"),
    ("kings can meet without either getting through", "Own",
     "8/8/p2pk1p1/P1pP1pPp/2P2P1P/7K/8/8 b - - 0 1"),
    ("spare pawn moves run out before a promotion", "Own",
     "8/2kp4/1p1Pp3/pP2Pp2/P4Pp1/6Pp/7P/7K b - - 0 1"),
)
FORCED = (
    ("free moves, each answered only by Kxb1 or stalemate", "Own",
     "8/8/8/8/8/1k1n4/8/Kb6 b - - 0 1"),
    ("choice between captures and king moves around a queen", "Own",
     "7K/4p3/1Q6/2p1P1p1/1pP2pPk/1P3P1p/7P/8 b - - 0 1"),
    ("every rook move leaves stalemate", "Own",
     "3r4/8/3k4/p7/P1p1p1p1/KpPpPpPp/1P1P1P1P/8 b - - 0 1"),
)
# Near misses. The exhaustive search found a legal mate from each of them.
ALIVE = (
    ("black bishop leaves the wall", "6bk/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/8/8/K7 w - - 0 1"),
    ("spare pawns on both sides open the wall", "7k/3p4/1p1p1p1p/pPpPpPpP/P1P1P1P1/8/3P4/K7 w - - 0 1"),
    ("knight jumps over the wall", "7k/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/8/8/KN6 w - - 0 1"),
    ("one spare pawn can be sacrificed", "7k/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/8/3P4/K7 w - - 0 1"),
)


def mirror(fen: str) -> str:
    """Swap colours and flip the ranks; the verdict must not change."""
    board, turn, *rest = fen.split()
    return " ".join(("/".join(reversed(board.swapcase().split("/"))), "b" if turn == "w" else "w", *rest))


class DeadPositionTests(unittest.TestCase):
    def test_golden_dead_positions_end_the_game_for_both_colours(self):
        for note, source, fen in BLOCKED + FORCED:
            for position in (fen, mirror(fen)):
                with self.subTest(note=note, source=source, position=position):
                    game = ChessGame(parse_fen(position))
                    self.assertTrue(RULES.legal_moves(game.state))
                    self.assertFalse(RULES.insufficient_material(game.state))
                    self.assertIs(game.outcome().status, GameStatus.DRAW_DEAD_POSITION)

    def test_each_proof_covers_its_own_group(self):
        for note, _source, fen in BLOCKED:
            with self.subTest(note=note):
                state = parse_fen(fen)
                self.assertTrue(blocked_position_is_dead(state))
                for side in Color:
                    self.assertIs(ChessGame(state).mate_possibility(side), MatePossibility.IMPOSSIBLE)
        for note, _source, fen in FORCED:
            with self.subTest(note=note):
                state = parse_fen(fen)
                self.assertFalse(blocked_position_is_dead(state))
                self.assertTrue(every_line_ends_without_mate(state, RULES, max_positions=128))
                self.assertFalse(every_line_ends_without_mate(state, RULES, max_positions=2))

    def test_near_misses_with_a_real_mate_stay_active(self):
        for note, fen in ALIVE:
            for position in (fen, mirror(fen)):
                with self.subTest(note=note, position=position):
                    self.assertIs(ChessGame(parse_fen(position)).outcome().status, GameStatus.ACTIVE)

    def test_blocked_verdict_agrees_with_every_reachable_position(self):
        """Brute force without the proofs: no reachable position may be mate."""
        for note, _source, fen in (BLOCKED[0], BLOCKED[1], BLOCKED[4]):
            with self.subTest(note=note):
                start = parse_fen(fen)
                seen = {(start.board, start.turn, start.en_passant)}
                pending = [start]
                while pending:
                    state = pending.pop()
                    legal = RULES.legal_moves(state)
                    self.assertTrue(legal or not RULES.is_in_check(state), to_fen(state))
                    for move in legal:
                        child = RULES.apply(state, move)
                        key = (child.board, child.turn, child.en_passant)
                        if key not in seen:
                            seen.add(key)
                            pending.append(child)
                self.assertLess(len(seen), 1000)

    def test_en_passant_and_castling_rights_prevent_a_blocked_verdict(self):
        wall = "7k/8/1p1p1p2/pPpPpPpP/P1P1P1P1/8/8/K7 w - {} 0 1"
        self.assertIs(ChessGame(parse_fen(wall.format("g6"))).outcome().status, GameStatus.ACTIVE)
        castling = "4k3/8/1p1p1p1p/pPpPpPpP/P1P1P1P1/8/8/R3K3 w {} - 0 1"
        self.assertFalse(blocked_position_is_dead(parse_fen(castling.format("Q"))))

    def test_a_wall_closed_by_a_double_step_is_dead_once_en_passant_lapses(self):
        game = ChessGame(parse_fen("7k/6p1/1p1p1p1p/pPpPpP1P/P1P1P1P1/8/8/K7 b - - 0 1"))
        self.assertIs(game.outcome().status, GameStatus.ACTIVE)
        # The pawn on f5 or h5 could take on g6 after g7-g5, so the game goes on.
        game.play(Move.from_uci("g7g5"))
        self.assertIs(game.outcome().status, GameStatus.ACTIVE)
        # Once that right has lapsed, nothing can open the wall any more.
        game.play(Move.from_uci("a1a2"))
        self.assertIs(game.outcome().status, GameStatus.DRAW_DEAD_POSITION)
        game.undo()
        self.assertIs(game.outcome().status, GameStatus.ACTIVE)


if __name__ == "__main__":
    unittest.main()
