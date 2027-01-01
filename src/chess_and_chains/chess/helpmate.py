"""Directed search for a legal line that ends with one side giving checkmate.

Both sides cooperate. A line that is found proves that the mate is possible.
An unsuccessful search proves nothing.
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import lru_cache
from heapq import heappop, heappush
from itertools import product
from typing import NamedTuple

from .model import Color, GameState, Move, Piece, PieceType, Square
from .rules import ChessRules, RulesPort


Board = tuple[Piece | None, ...]

_MINORS = (PieceType.BISHOP, PieceType.KNIGHT)
_CORNERS = (0, 7, 56, 63)
_FAR = 99  # no route on an empty board
_DISTANCE = tuple(
    tuple(max(abs(a % 8 - b % 8), abs(a // 8 - b // 8)) for b in range(64)) for a in range(64)
)
_CORNER_DISTANCE = tuple(min(_DISTANCE[square][corner] for corner in _CORNERS) for square in range(64))
_EDGE_DISTANCE = tuple(
    min(square % 8, 7 - square % 8, square // 8, 7 - square // 8) for square in range(64)
)
_NEIGHBOURS = tuple(
    tuple(target for target in range(64) if _DISTANCE[square][target] == 1) for square in range(64)
)


class _Profile(NamedTuple):
    """Weights that steer the search. They affect speed, never correctness."""

    edge: int
    corner: int
    flight: int
    king: int
    approach: int
    pawn: int
    material: int
    enemy: int
    check: int
    lead: int  # lone minor piece only: weight of the mating side's own moves


# Each profile finds lines that the others miss. The first one attacks the king
# where it stands, the next two drive it to a corner, the fourth wins material
# first and the last brings all pieces closer together.
_PROFILES = (
    _Profile(edge=0, corner=0, flight=6, king=1, approach=8, pawn=8, material=40, enemy=2, check=6, lead=1),
    _Profile(edge=4, corner=8, flight=6, king=4, approach=1, pawn=8, material=40, enemy=4, check=6, lead=2),
    _Profile(edge=4, corner=4, flight=2, king=4, approach=0, pawn=2, material=40, enemy=4, check=0, lead=3),
    _Profile(edge=2, corner=0, flight=6, king=4, approach=6, pawn=12, material=20, enemy=20, check=6, lead=2),
    _Profile(edge=2, corner=4, flight=2, king=8, approach=4, pawn=8, material=40, enemy=4, check=6, lead=2),
)


@lru_cache(maxsize=None)
def _move_counts(kind: PieceType) -> tuple[tuple[int, ...], ...]:
    """Moves a lone piece needs between any two squares of an empty board."""
    def connected(a: Square, b: Square) -> bool:
        files, ranks = abs(a % 8 - b % 8), abs(a // 8 - b // 8)
        if kind is PieceType.KNIGHT:
            return files * ranks == 2
        if kind is PieceType.BISHOP:
            return files == ranks != 0
        return (files == 0) != (ranks == 0)

    steps = tuple(tuple(b for b in range(64) if connected(a, b)) for a in range(64))
    table = []
    for origin in range(64):
        counts = [_FAR] * 64
        counts[origin] = 0
        reached = [origin]
        for square in reached:
            for target in steps[square]:
                if counts[target] == _FAR:
                    counts[target] = counts[square] + 1
                    reached.append(target)
        table.append(tuple(counts))
    return tuple(table)


class _CornerMate(NamedTuple):
    """Checkmate by a lone minor piece: an enemy piece takes the last flight square."""

    cornered: Square
    king: Square
    minor: Square
    blocker: Square
    blocker_kind: PieceType


@lru_cache(maxsize=None)
def _corner_mates(side: Color, minor_kind: PieceType) -> tuple[_CornerMate, ...]:
    rules = ChessRules()
    reach = _move_counts(minor_kind)
    enemy = side.opposite
    found = []
    for corner in _CORNERS:
        kings = [square for square in range(64) if _DISTANCE[corner][square] == 2]
        minors = [square for square in range(64) if reach[square][corner] == 1]
        kinds = (*_MINORS, PieceType.ROOK, PieceType.PAWN)
        for king, minor, blocker, kind in product(kings, minors, _NEIGHBOURS[corner], kinds):
            if len({king, minor, blocker}) < 3 or (kind is PieceType.PAWN and blocker // 8 in (0, 7)):
                continue
            board: list[Piece | None] = [None] * 64
            board[corner] = Piece(enemy, PieceType.KING)
            board[king] = Piece(side, PieceType.KING)
            board[minor] = Piece(side, minor_kind)
            board[blocker] = Piece(enemy, kind)
            state = GameState(tuple(board), enemy)
            if rules.is_in_check(state) and not rules.has_legal_move(state):
                found.append(_CornerMate(corner, king, minor, blocker, kind))
    return tuple(found)


def _pawn_moves(color: Color, origin: Square, target: Square) -> int:
    """Rough move count of a pawn; each capture to another file costs extra."""
    ranks = (target // 8 - origin // 8) * (1 if color is Color.WHITE else -1)
    files = abs(target % 8 - origin % 8)
    return _FAR if files > ranks else ranks + 4 * files


def _lone_minor_cost(board: Board, side: Color, minor_kind: PieceType, turn: Color, lead: int) -> int:
    """Estimated number of moves to the closest checkmate with a single minor piece."""
    enemy = side.opposite
    king = enemy_king = minor = 0
    helpers: list[tuple[Square, PieceType]] = []
    for square, piece in enumerate(board):
        if piece is None:
            continue
        if piece.color is side:
            if piece.kind is PieceType.KING:
                king = square
            else:
                minor = square
        elif piece.kind is PieceType.KING:
            enemy_king = square
        else:
            helpers.append((square, piece.kind))
    last_rank = 56 if enemy is Color.WHITE else 0
    reach = _move_counts(minor_kind)[minor]

    @lru_cache(maxsize=None)
    def blocker_moves(target: Square, kind: PieceType) -> int:
        best = _FAR
        for square, helper in helpers:
            if helper is kind:
                moves = (_pawn_moves(enemy, square, target) if kind is PieceType.PAWN
                         else _move_counts(kind)[square][target])
            elif helper is PieceType.PAWN:
                promotion = last_rank + square % 8
                moves = abs(square - promotion) // 8 + _move_counts(kind)[promotion][target]
            else:
                continue
            best = min(best, moves)
        return best

    best = 9 * _FAR
    for mate in _corner_mates(side, minor_kind):
        own = _DISTANCE[king][mate.king] + reach[mate.minor]
        other = _DISTANCE[enemy_king][mate.cornered] + blocker_moves(mate.blocker, mate.blocker_kind)
        # The sides alternate, so the slower one sets the length of the line.
        plies = max(2 * own - 1, 2 * other) if turn is side else max(2 * own, 2 * other - 1)
        best = min(best, plies + lead * own + other)
    return 20 + best + 5 * len(helpers)


def _cost(board: Board, side: Color, turn: Color, profile: _Profile) -> int:
    """Estimate how far the position is from a checkmate given by ``side``."""
    king = enemy_king = 0
    pieces: list[Square] = []
    kinds: list[PieceType] = []
    enemies = 0
    pawn_way = _FAR
    for square, piece in enumerate(board):
        if piece is None:
            continue
        if piece.color is not side:
            if piece.kind is PieceType.KING:
                enemy_king = square
            else:
                enemies += 1
        elif piece.kind is PieceType.KING:
            king = square
        elif piece.kind is PieceType.PAWN:
            pawn_way = min(pawn_way, 7 - square // 8 if side is Color.WHITE else square // 8)
        else:
            pieces.append(square)
            kinds.append(piece.kind)
    if pawn_way == _FAR and len(kinds) == 1 and kinds[0] in _MINORS:
        return _lone_minor_cost(board, side, kinds[0], turn, profile.lead)

    distance = _DISTANCE[enemy_king]
    cost = (
        profile.edge * _EDGE_DISTANCE[enemy_king]
        + profile.corner * _CORNER_DISTANCE[enemy_king]
        + profile.king * distance[king]
        + profile.enemy * enemies
    )
    if pieces:
        cost += profile.approach * sum(distance[square] for square in pieces) // len(pieces)
    if len(kinds) < 2 and all(kind in _MINORS for kind in kinds):
        cost += profile.material // 2 + profile.pawn * pawn_way
    open_board = list(board)
    open_board[enemy_king] = None
    for square in _NEIGHBOURS[enemy_king]:
        occupant = board[square]
        if (occupant is None or occupant.color is side) and not ChessRules.is_square_attacked(
            open_board, square, side
        ):
            cost += profile.flight
    if ChessRules.is_square_attacked(board, enemy_king, side):
        cost -= profile.check
    return cost


def _can_still_mate(board: Iterable[Piece | None], side: Color) -> bool:
    return any(piece is not None and piece.color is side and piece.kind is not PieceType.KING for piece in board)


def find_cooperative_mate(
    state: GameState, side: Color, rules: RulesPort, repetitions: Mapping[tuple[object, ...], int],
    *, max_positions: int,
) -> tuple[Move, ...] | None:
    """Return legal moves that end with ``side`` giving checkmate, or None.

    Every profile may expand ``max_positions`` positions. A line never runs
    through a position in which the game would already be drawn automatically.
    """
    # Only positions that occurred four times could become a fivefold repetition.
    exhausted = {key for key, count in repetitions.items() if count >= 4}
    # The built-in rules already validated each move in legal_moves().
    advance = getattr(rules, "_apply_unchecked", rules.apply)
    for profile in _PROFILES:
        # Queue entries: cost, age as tie-break, position, node. A node links to its parent.
        nodes: list[tuple[int, Move | None]] = [(-1, None)]
        queue: list[tuple[int, int, GameState]] = [(0, 0, state)]
        seen = {(state.board, state.turn)}
        for _ in range(max_positions):
            if not queue:
                break
            _, node, position = heappop(queue)
            legal = rules.legal_moves(position)
            if not legal:
                if position.turn is side or not rules.is_in_check(position):
                    continue
                line: list[Move] = []
                parent, move = nodes[node]
                while move is not None:
                    line.append(move)
                    parent, move = nodes[parent]
                return tuple(reversed(line))
            if position.halfmove_clock >= 150:
                continue
            for move in legal:
                child = advance(position, move)
                key = (child.board, child.turn)
                if key in seen:
                    continue
                seen.add(key)
                if not _can_still_mate(child.board, side):
                    continue
                if exhausted and rules.position_key(child) in exhausted:
                    continue
                nodes.append((node, move))
                heappush(queue, (_cost(child.board, side, child.turn, profile), len(nodes) - 1, child))
    return None
