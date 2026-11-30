"""Puzzle solving flow, independent of any GUI toolkit.

1. ``PuzzleSession(puzzle)`` applies the opponent's setup move.
2. ``submit(move)`` checks legality via the rules domain, then the solution.
3. Correct non-final moves trigger the scripted opponent reply.
4. On the final player move, catalog puzzles and rule-proven mating
   exercises accept any legal checkmating move.
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum

from ..chess import ChessGame, Color, GameState, GameStatus, IllegalMoveError, Move
from .model import Puzzle
from .personal import PersonalExercise, ProofMethod


class Verdict(str, Enum):
    CORRECT = "correct"      # continue; opponent replied
    SOLVED = "solved"
    WRONG = "wrong"          # legal but not the solution; position unchanged
    ILLEGAL = "illegal"
    UNCHECKED = "unchecked"


@dataclass(frozen=True, slots=True)
class Feedback:
    verdict: Verdict
    reply: Move | None = None
    alternative: bool = False


class PuzzleSession:
    def __init__(self, puzzle: Puzzle | PersonalExercise, *, clock=time.monotonic) -> None:
        self.puzzle = puzzle
        self._clock = clock
        # Training replays a supplied line of legal moves.
        if isinstance(puzzle, PersonalExercise):
            self.game = puzzle.new_game()
            self._history_length = len(puzzle.history)
            self._lines = puzzle.lines
        else:
            self.game = ChessGame(puzzle.initial_state(), adjudicate_forced_capture_draws=False)
            self.game.play(puzzle.setup_move)
            self._history_length = 0
            self._lines = (puzzle.solution,)
        self._player_color = self.game.state.turn
        self._index = 0  # index into puzzle.solution of the next player move
        self.mistakes = 0
        self.hints_used = 0
        self.revealed = False
        self.solved = False
        self._started = clock()
        self.duration_ms: int | None = None

    @property
    def player_color(self) -> Color:
        return self._player_color

    @property
    def state(self) -> GameState:
        return self.game.state

    @property
    def finished(self) -> bool:
        return self.solved or self.revealed

    @property
    def last_move(self) -> Move | None:
        return self.exercise_moves[-1] if self.exercise_moves else None

    @property
    def exercise_moves(self) -> tuple[Move, ...]:
        return tuple(self.game.moves[self._history_length:])

    @property
    def remaining_solution(self) -> tuple[Move, ...]:
        return () if self.finished else self._lines[0][self._index:]

    @property
    def expected_move(self) -> Move | None:
        return next(iter(self.remaining_solution), None)

    def legal_moves(self) -> tuple[Move, ...]:
        if self.finished:
            return ()
        return self.game.rules.legal_moves(self.game.state)

    def submit(self, move: Move) -> Feedback:
        if self.finished:
            raise IllegalMoveError("The puzzle is already finished.")
        if move not in self.legal_moves():
            return Feedback(Verdict.ILLEGAL)
        expected = self.expected_move
        matches = tuple(line for line in self._lines if line[self._index] == move)
        accepts_final_mate = isinstance(self.puzzle, Puzzle) or self.puzzle.method is ProofMethod.RULES
        alternative_mate = not matches and accepts_final_mate and len(self.remaining_solution) == 1 and self._mates(move)
        if not matches and not alternative_mate:
            if (isinstance(self.puzzle, PersonalExercise) and self.puzzle.method is ProofMethod.ENGINE
                    and all(entry[0] != move.to_uci() for entry in self.puzzle.comparisons)):
                return Feedback(Verdict.UNCHECKED)
            self.mistakes += 1
            return Feedback(Verdict.WRONG)
        if matches:
            self._lines = matches
        self.game.play(move)
        self._index += 1
        if self._index >= len(self._lines[0]):
            self.solved = True
            self.duration_ms = int((self._clock() - self._started) * 1000)
            return Feedback(Verdict.SOLVED, alternative=move != expected)
        reply = self._lines[0][self._index]
        self.game.play(reply)
        self._lines = tuple(line for line in self._lines if line[self._index] == reply)
        self._index += 1
        return Feedback(Verdict.CORRECT, reply=reply, alternative=move != expected)

    def hint(self, *, destination: bool = False) -> int | None:
        """Return one endpoint of the expected move and count the hint."""
        expected = self.expected_move
        if expected is None:
            return None
        self.hints_used += 1
        return expected.to_square if destination else expected.from_square

    def reveal(self) -> tuple[Move, ...]:
        """Play out the remaining solution; the puzzle counts as not solved."""
        remaining = self.remaining_solution
        for move in remaining:
            self.game.play(move)
        self._index = len(self._lines[0])
        self.revealed = True
        self.duration_ms = int((self._clock() - self._started) * 1000)
        return remaining

    @property
    def clean_solve(self) -> bool:
        return self.solved and self.mistakes == 0 and self.hints_used == 0

    def _mates(self, move: Move) -> bool:
        rules = self.game.rules
        child = rules.apply(self.game.state, move)
        return rules.is_in_check(child) and not rules.legal_moves(child)


def is_game_over(session: PuzzleSession) -> bool:
    return session.game.outcome().status is not GameStatus.ACTIVE
