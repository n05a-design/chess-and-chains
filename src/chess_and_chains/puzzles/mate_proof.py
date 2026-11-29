"""Bounded rule proofs for personal mating exercises.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass

from ..chess import ChessGame, Color, GameState, GameStatus, Move


@dataclass(frozen=True, slots=True)
class MateProof:
    """Shortest forced mate and one longest defense per equivalent first move."""

    attacker: Color
    mate_in: int
    lines: tuple[tuple[Move, ...], ...]
    positions_checked: int


class _BudgetExceeded(Exception):
    pass


def prove_forced_mate(
    initial_state: GameState,
    history: tuple[Move, ...] = (),
    *,
    max_moves: int = 2,
    node_budget: int = 10_000,
) -> MateProof | None:
    """Return a complete proof, or None when no proof fits the limits.

    Explore all root alternatives at the shortest proven mate distance.
    A defender may claim a draw in the current position or by declaring a
    move. The original timeline supplies repetition information.
    """
    if type(max_moves) is not int or not 1 <= max_moves <= 3:
        raise ValueError("Mate proof supports one to three attacker moves.")
    if type(node_budget) is not int or node_budget < 1:
        raise ValueError("Mate proof requires a positive node budget.")

    game = ChessGame(initial_state, adjudicate_forced_capture_draws=False)
    for move in history:
        game.play(move)
    attacker = game.state.turn
    if game.outcome().status is not GameStatus.ACTIVE:
        return None

    positions_checked = 0

    def visit(move: Move, remaining: int) -> tuple[Move, ...] | None:
        nonlocal positions_checked
        if positions_checked >= node_budget:
            raise _BudgetExceeded
        positions_checked += 1
        game.play(move)
        try:
            continuation = solve(remaining)
            return None if continuation is None else (move, *continuation)
        finally:
            game.undo()

    def solve(remaining: int) -> tuple[Move, ...] | None:
        outcome = game.outcome()
        if outcome.status is GameStatus.CHECKMATE and outcome.winner is attacker:
            return ()
        if remaining == 0 or outcome.status is not GameStatus.ACTIVE:
            return None

        legal = game.rules.legal_moves(game.state)
        if game.state.turn is attacker:
            # Iterative deepening at the root already fixes the shortest mate
            # distance. A surviving continuation is enough here.
            for move in legal:
                if (line := visit(move, remaining - 1)) is not None:
                    return line
            return None

        if game.draw_claim_options():
            return None
        longest: tuple[Move, ...] = ()
        for move in legal:
            line = visit(move, remaining - 1)
            if line is None:
                return None
            if len(line) > len(longest):
                longest = line
        return longest

    roots = game.rules.legal_moves(game.state)
    try:
        for mate_in in range(1, max_moves + 1):
            lines = tuple(line for move in roots if (line := visit(move, 2 * mate_in - 2)) is not None)
            if lines:
                return MateProof(attacker, mate_in, lines, positions_checked)
    except _BudgetExceeded:
        return None
    return None
