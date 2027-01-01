"""Conservative answers to whether a specific side could still deliver checkmate.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Mapping
from enum import Enum, auto

from .dead_positions import blocked_position_is_dead
from .helpmate import find_cooperative_mate
from .model import Color, GameState, PieceType
from .rules import RulesPort


class MatePossibility(Enum):
    POSSIBLE = auto()
    IMPOSSIBLE = auto()
    UNKNOWN = auto()


# Positions each search profile of the cooperative search may expand.
_HELPMATE_MAX_POSITIONS = 300
_HEAVY_PIECES = frozenset({PieceType.ROOK, PieceType.QUEEN})


def lacks_mating_material(state: GameState, side: Color) -> bool:
    """Prove from the material alone that ``side`` can never give checkmate.

    A bare king cannot. Neither can a single knight against queens only, nor a
    single bishop against rooks and queens only. The mate would need an enemy
    piece on a flight square, and from there one of these pieces can always
    capture the checking piece or block the check. No pawn is left that could promote
    to another kind, so this stays true for the rest of the game.
    """
    own = [piece.kind for piece in state.board
           if piece is not None and piece.color is side and piece.kind is not PieceType.KING]
    if not own:
        return True
    if len(own) > 1 or own[0] not in (PieceType.KNIGHT, PieceType.BISHOP):
        return False
    enemies = {piece.kind for piece in state.board
               if piece is not None and piece.color is not side and piece.kind is not PieceType.KING}
    return enemies <= ({PieceType.QUEEN} if own[0] is PieceType.KNIGHT else _HEAVY_PIECES)


def decide_mate_possibility(
    state: GameState, side: Color, rules: RulesPort, repetitions: Mapping[tuple[object, ...], int],
) -> MatePossibility:
    """Combine the material proof, the directed search for a line and the exhaustive search."""
    if lacks_mating_material(state, side):
        return MatePossibility.IMPOSSIBLE
    if not blocked_position_is_dead(state) and find_cooperative_mate(
        state, side, rules, repetitions, max_positions=_HELPMATE_MAX_POSITIONS,
    ) is not None:
        return MatePossibility.POSSIBLE
    return prove_mate_possibility(state, side, rules, repetitions)


def prove_mate_possibility(
    state: GameState, side: Color, rules: RulesPort, repetitions: Mapping[tuple[object, ...], int],
    *, max_plies: int = 3, max_positions: int = 192,
) -> MatePossibility:
    """Look for a cooperative legal mate, or prove that every branch fails.

    Automatic move-count and repetition draws stop the witness search. When
    such a draw is the only obstruction, leave the physical mating question
    open. Exhausting the depth or position budget also leaves it open.
    """
    seen = dict(repetitions)
    remaining = max_positions
    # The built-in rules already validated each move in legal_moves().
    advance = getattr(rules, "_apply_unchecked", rules.apply)

    def visit(position: GameState, repeat_count: int, depth: int) -> MatePossibility:
        nonlocal remaining
        if remaining <= 0:
            return MatePossibility.UNKNOWN
        remaining -= 1

        if lacks_mating_material(position, side):
            return MatePossibility.IMPOSSIBLE
        legal = rules.legal_moves(position)
        if not legal:
            if position.turn is side.opposite and rules.is_in_check(position):
                return MatePossibility.POSSIBLE
            return MatePossibility.IMPOSSIBLE
        if rules.insufficient_material(position) or blocked_position_is_dead(position):
            return MatePossibility.IMPOSSIBLE
        if depth <= 0 or repeat_count >= 5 or position.halfmove_clock >= 150:
            return MatePossibility.UNKNOWN

        # Check immediate witnesses at the root before other branches can consume
        # the expansion budget. Only checking children need a reply search.
        if depth == max_plies and position.turn is side:
            for move in legal:
                child = advance(position, move)
                if rules.is_in_check(child):
                    if remaining <= 0:
                        return MatePossibility.UNKNOWN
                    remaining -= 1
                    if not rules.legal_moves(child):
                        return MatePossibility.POSSIBLE

        result = MatePossibility.IMPOSSIBLE
        for move in legal:
            if remaining <= 0:
                return MatePossibility.UNKNOWN
            child = advance(position, move)
            key = rules.position_key(child)
            previous = seen.get(key, 0)
            seen[key] = previous + 1
            branch = visit(child, previous + 1, depth - 1)
            if previous:
                seen[key] = previous
            else:
                del seen[key]
            if branch is MatePossibility.POSSIBLE:
                return branch
            if branch is MatePossibility.UNKNOWN:
                result = branch
        return result

    return visit(state, seen.get(rules.position_key(state), 1), max_plies)
