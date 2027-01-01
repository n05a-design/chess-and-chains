"""Cooperative mates found by the directed search, and material that never mates."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from itertools import product
import unittest

from chess_and_chains.chess.game import ChessGame
from chess_and_chains.chess.helpmate import find_cooperative_mate
from chess_and_chains.chess.mating import MatePossibility, lacks_mating_material
from chess_and_chains.chess.model import Color, GameState, GameStatus, Move, Piece, PieceType
from chess_and_chains.chess.notation import parse_fen
from chess_and_chains.chess.rules import INITIAL_FEN, ChessRules

RULES = ChessRules()
BUDGET = 300

# (what White still needs, FEN). Every position is mirrored for Black.
MATEABLE = (
    ("nothing but the starting position", INITIAL_FEN),
    ("an ordinary middlegame", "r1bq1rk1/pp2bppp/2n1pn2/3p4/3P4/2NBPN2/PP3PPP/R1BQ1RK1 b - - 0 9"),
    ("a promotion", "8/4k3/8/8/8/8/4P3/4K3 b - - 0 1"),
    ("a promotion although Black has a queen", "3q4/8/4k3/8/8/8/4P3/4K3 w - - 0 1"),
    ("a knight and a black pawn as blocker", "8/8/8/4k3/7p/8/3N4/4K3 b - - 0 1"),
    ("a bishop and a black pawn that becomes a knight", "8/3k4/8/5p2/8/8/K7/2B5 w - - 0 1"),
    ("a knight and a black rook", "8/8/2k5/8/5r2/8/3N4/4K3 w - - 0 1"),
    ("bishops on opposite colours", "8/8/2k2b2/8/8/8/4B3/4K3 w - - 0 1"),
    ("two knights", "6k1/8/4K3/8/3NN3/8/8/8 w - - 0 1"),
)
NEVER = (
    ("bare king", "4k3/8/8/8/8/4q3/8/1K6 w - - 0 1"),
    ("knight against a queen", "4k3/8/8/8/3q4/8/8/2KN4 w - - 0 1"),
    ("bishop against a rook", "4k3/8/8/8/3r4/8/8/KB6 w - - 0 1"),
    ("bishop against rook and queen", "4k3/8/8/8/3r4/3q4/8/2K1B3 w - - 0 1"),
)


def mirror(state: GameState) -> GameState:
    board: list[Piece | None] = [None] * 64
    for square, piece in enumerate(state.board):
        if piece is not None:
            board[square ^ 56] = Piece(piece.color.opposite, piece.kind)
    return GameState(tuple(board), state.turn.opposite, halfmove_clock=state.halfmove_clock)


class CooperativeMateTests(unittest.TestCase):
    def assert_line_mates(self, state: GameState, side: Color, line: tuple[Move, ...]) -> None:
        for move in line:
            self.assertIn(move, RULES.legal_moves(state))
            self.assertLess(state.halfmove_clock, 150)
            state = RULES.apply(state, move)
        self.assertIs(state.turn, side.opposite)
        self.assertTrue(RULES.is_in_check(state))
        self.assertFalse(RULES.legal_moves(state))

    def test_found_lines_are_legal_and_end_in_checkmate(self):
        for note, fen in MATEABLE:
            white = parse_fen(fen)
            for state, side in ((white, Color.WHITE), (mirror(white), Color.BLACK)):
                with self.subTest(note=note, side=side):
                    line = find_cooperative_mate(state, side, RULES, {}, max_positions=BUDGET)
                    assert line is not None
                    self.assert_line_mates(state, side, line)

    def test_search_leaves_the_game_untouched(self):
        game = ChessGame()
        game.play_uci("e2e4")
        timeline = game.timeline()
        self.assertIs(game.mate_possibility(Color.BLACK), MatePossibility.POSSIBLE)
        self.assertEqual(game.timeline(), timeline)
        self.assertIs(game.outcome().status, GameStatus.ACTIVE)

    def test_exhausted_budget_and_automatic_draws_yield_no_line(self):
        start = parse_fen(INITIAL_FEN)
        self.assertIsNone(find_cooperative_mate(start, Color.WHITE, RULES, {}, max_positions=2))
        late = parse_fen("7k/8/5K2/6Q1/8/8/8/8 b - - 149 1")
        self.assertIsNone(find_cooperative_mate(late, Color.WHITE, RULES, {}, max_positions=BUDGET))
        # Kh8 has a single move. A fifth repetition after it would end the game.
        forced = parse_fen("7k/8/5K2/6Q1/8/8/8/8 b - - 0 1")
        child = RULES.apply(forced, Move.from_uci("h8h7"))
        seen = {RULES.position_key(child): 4}
        self.assertIsNone(find_cooperative_mate(forced, Color.WHITE, RULES, seen, max_positions=BUDGET))
        self.assertIsNotNone(find_cooperative_mate(forced, Color.WHITE, RULES, {}, max_positions=BUDGET))


class MatingMaterialTests(unittest.TestCase):
    def test_material_that_never_mates(self):
        for note, fen in NEVER:
            white = parse_fen(fen)
            for state, side in ((white, Color.WHITE), (mirror(white), Color.BLACK)):
                with self.subTest(note=note, side=side):
                    self.assertTrue(lacks_mating_material(state, side))
                    self.assertIs(ChessGame(state).mate_possibility(side), MatePossibility.IMPOSSIBLE)
        for note, fen in MATEABLE:
            with self.subTest(note=note):
                self.assertFalse(lacks_mating_material(parse_fen(fen), Color.WHITE))

    def test_resigning_against_such_material_is_a_draw(self):
        game = ChessGame(parse_fen("4k3/8/8/8/3q4/8/8/2KN4 b - - 0 1"))
        self.assertIsNone(game.resign(Color.BLACK).winner)

    def test_no_checkmate_exists_with_a_lone_minor_against_heavy_pieces(self):
        """Every diagram in which the lone minor checks and all flights are taken.

        Flight squares that White does not attack must hold black pieces. More
        black pieces cannot help: a queen that blocks another queen's line to
        the knight captures it herself, and against the bishop a neighbour of
        the king always steps onto the adjacent square of the checking line.
        The board without pawns is symmetric, so ten king squares suffice.
        """
        white_king = Piece(Color.WHITE, PieceType.KING)
        for minor, heavy in (
            (PieceType.KNIGHT, (PieceType.QUEEN,)),
            (PieceType.BISHOP, (PieceType.ROOK, PieceType.QUEEN)),
        ):
            checked = 0
            for cornered, king, origin in product((0, 1, 2, 3, 9, 10, 11, 18, 19, 27), range(64), range(64)):
                neighbours = [square for square in range(64) if square != cornered
                              and abs(square % 8 - cornered % 8) <= 1 and abs(square // 8 - cornered // 8) <= 1]
                if len({cornered, king, origin}) < 3 or king in neighbours:
                    continue
                board: list[Piece | None] = [None] * 64
                board[king] = white_king
                board[origin] = Piece(Color.WHITE, minor)
                if not RULES.is_square_attacked(board, cornered, Color.WHITE):
                    continue
                flights = [square for square in neighbours
                           if not RULES.is_square_attacked(board, square, Color.WHITE)]
                board[cornered] = Piece(Color.BLACK, PieceType.KING)
                if origin in flights:
                    continue  # the king captures the minor piece
                for kind in heavy:
                    for square in flights:
                        board[square] = Piece(Color.BLACK, kind)
                    checked += 1
                    self.assertTrue(RULES.has_legal_move(GameState(tuple(board), Color.BLACK)))
            self.assertGreater(checked, 1000)


if __name__ == "__main__":
    unittest.main()
