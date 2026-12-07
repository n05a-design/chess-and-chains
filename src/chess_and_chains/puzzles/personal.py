"""Versioned personal exercises with a bounded, position-aware solution tree.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
import json

from ..chess import ChessGame, Color, GameStatus, Move, parse_fen, to_fen
from ..chess.position_identity import PositionPath, stable_source_key
from .mate_proof import prove_forced_mate

EXERCISE_SCHEMA = 1
MAX_EXERCISE_BYTES = 32 * 1024


class ExerciseGoal(StrEnum):
    MATE = "mate"
    BEST_MOVE = "best-move"
    CORRECT_MISTAKE = "correct-mistake"
    DEFEND = "defend"
    REPERTOIRE_RECALL = "repertoire-recall"
    ENDGAME_GOAL = "endgame-goal"


class ProofMethod(StrEnum):
    RULES = "rules"
    ENGINE = "engine"
    REPERTOIRE = "repertoire"
    CURATED = "curated"


@dataclass(frozen=True, slots=True)
class ExerciseSource:
    kind: str
    source_id: str
    anchor: str
    revision: int | None = None

    def __post_init__(self) -> None:
        if self.kind not in ("position", "study", "opening", "repertoire", "endgame"):
            raise ValueError("Unsupported exercise source.")
        stable_source_key(self.kind, self.source_id, self.anchor)
        if self.revision is not None and (type(self.revision) is not int or self.revision < 1):
            raise ValueError("Invalid exercise source revision.")

    @property
    def key(self) -> str:
        return stable_source_key(self.kind, self.source_id, self.anchor)

    def encode(self) -> list[str | int | None]:
        return [self.kind, self.source_id, self.anchor, self.revision]

    @classmethod
    def decode(cls, data: object) -> ExerciseSource:
        if not isinstance(data, list) or len(data) != 4:
            raise ValueError("Invalid exercise source.")
        return cls(*data)


@dataclass(frozen=True, slots=True)
class PersonalExercise:
    candidate_id: str
    source_game_id: int | None
    report_id: str | None
    initial_fen: str
    history: tuple[Move, ...]
    played_move: Move | None
    goal: ExerciseGoal
    method: ProofMethod
    lines: tuple[tuple[Move, ...], ...]
    themes: tuple[str, ...] = ()
    revision: int = 1
    mate_in: int | None = None
    engine_ref: str | None = None
    movetime_ms: int | None = None
    comparisons: tuple[tuple[str, str, int], ...] = ()
    nodes: int | None = None
    engine_binary: str | None = None
    engine_version: str | None = None
    engine_options: tuple[tuple[str, str | int | bool], ...] = ()
    source: ExerciseSource | None = None

    @property
    def exercise_id(self) -> str:
        return sha256(f"{self.candidate_id}:{self.goal}".encode()).hexdigest()

    @property
    def puzzle_id(self) -> str:
        return f"{self.exercise_id}@{self.revision}"

    @property
    def rating(self) -> None:
        return None

    @property
    def solution(self) -> tuple[Move, ...]:
        return self.lines[0]

    @property
    def player_color(self) -> Color:
        return self.new_game().state.turn

    def new_game(self) -> ChessGame:
        game = ChessGame(parse_fen(self.initial_fen), adjudicate_forced_capture_draws=False)
        for move in self.history:
            game.play(move)
        return game

    @property
    def content_sha256(self) -> str:
        return sha256(json.dumps((
            self.initial_fen, [move.to_uci() for move in self.history], self.goal, self.method,
            self.mate_in, [[move.to_uci() for move in line] for line in self.lines],
            sorted(move for move, _, _ in self.comparisons),
        ), separators=(",", ":")).encode()).hexdigest()

    def validate(self) -> None:
        if (len(self.candidate_id) != 64 or any(c not in "0123456789abcdef" for c in self.candidate_id)
                or type(self.revision) is not int or not 1 <= self.revision <= 999_999_999
                or not 1 <= len(self.lines) <= 218 or len(self.history) > 512
                or len(self.themes) > 16 or any(not isinstance(theme, str) or not 1 <= len(theme) <= 64
                                              for theme in self.themes)
                or len(set(self.lines)) != len(self.lines)):
            raise ValueError("Invalid personal exercise metadata.")
        if self.source is None:
            if (type(self.source_game_id) is not int or self.source_game_id < 1
                    or not isinstance(self.report_id, str) or not 1 <= len(self.report_id) <= 128
                    or not isinstance(self.played_move, Move)):
                raise ValueError("Invalid archived exercise source.")
        elif (self.source_game_id is not None or self.report_id is not None
              or self.candidate_id != self.source.key):
            raise ValueError("Invalid local exercise source.")
        game = self.new_game()
        if (self.initial_fen != to_fen(game.initial_state) or game.outcome().status is not GameStatus.ACTIVE
                or (self.played_move is not None and self.played_move not in game.rules.legal_moves(game.state))):
            raise ValueError("Invalid start of personal exercise.")
        if self.method is ProofMethod.RULES:
            if (self.goal is not ExerciseGoal.MATE or self.mate_in not in (1, 2, 3)
                    or type(self.nodes) is not int or not 1 <= self.nodes <= 50_000):
                raise ValueError("Missing rule proof information.")
        elif self.method is ProofMethod.REPERTOIRE:
            if self.goal is not ExerciseGoal.REPERTOIRE_RECALL or self.source is None or self.source.kind != "repertoire":
                raise ValueError("Invalid repertoire exercise metadata.")
        elif self.method is ProofMethod.CURATED:
            if self.goal not in (ExerciseGoal.ENDGAME_GOAL, ExerciseGoal.DEFEND, ExerciseGoal.BEST_MOVE, ExerciseGoal.MATE):
                raise ValueError("Invalid curated exercise goal.")
        elif (self.goal in (ExerciseGoal.MATE, ExerciseGoal.REPERTOIRE_RECALL) or not self.engine_ref or not self.engine_ref.startswith("uci1:")
              or type(self.movetime_ms) is not int or not 1 <= self.movetime_ms <= 30_000
              or not self.comparisons or len(self.comparisons) > 218):
            raise ValueError("Missing approved engine comparison.")
        if self.engine_binary is not None and (len(self.engine_binary) != 64 or
                                             any(c not in "0123456789abcdef" for c in self.engine_binary)):
            raise ValueError("Invalid approved engine hash.")
        if len(self.engine_options) > 128 or any(
            not isinstance(name, str) or not name or type(value) not in (str, int, bool)
            for name, value in self.engine_options
        ):
            raise ValueError("Invalid engine options.")
        if self.method is ProofMethod.ENGINE:
            scores = {move: (kind, value) for move, kind, value in self.comparisons}
            if (len(scores) != len(self.comparisons)
                    or any(kind not in ("cp", "mate") or type(value) is not int
                           or Move.from_uci(move) not in game.rules.legal_moves(game.state)
                           for move, kind, value in self.comparisons)):
                raise ValueError("Invalid engine comparison.")
        attacker = game.state.turn
        terminals = set(self.lines)
        for line in self.lines:
            if not 1 <= len(line) <= 5 or len(line) % 2 == 0:
                raise ValueError("Personal solution must end on a player move.")
            if self.method is ProofMethod.ENGINE and (len(line) != 1 or line[0].to_uci() not in scores):
                raise ValueError("The solution is absent from the engine comparison.")
            for index, move in enumerate(line, start=1):
                game.play(move)
                if index < len(line) and line[:index] in terminals:
                    raise ValueError("A solved exercise cannot have further moves.")
            if self.method is ProofMethod.RULES:
                assert self.mate_in is not None
                outcome = game.outcome()
                if (outcome.status is not GameStatus.CHECKMATE or outcome.winner is not attacker
                        or len(line) > 2 * self.mate_in - 1):
                    raise ValueError("The solution does not end in the claimed mate.")
            for _ in line:
                game.undo()

    def verify_rule_proof(self) -> None:
        if self.method is not ProofMethod.RULES:
            return
        assert self.mate_in is not None and self.nodes is not None
        proof = prove_forced_mate(parse_fen(self.initial_fen), self.history,
                                  max_moves=self.mate_in, node_budget=self.nodes)
        if proof is None or proof.mate_in != self.mate_in or proof.lines != self.lines:
            raise ValueError("Saved rule proof is incomplete or does not reproduce.")

    def encode(self) -> str:
        payload = json.dumps({
            "schema": EXERCISE_SCHEMA if self.source is None else 2, "candidate": self.candidate_id, "game": self.source_game_id,
            "report": self.report_id, "fen": self.initial_fen, "history": [m.to_uci() for m in self.history],
            "played": self.played_move.to_uci() if self.played_move else None, "goal": self.goal, "method": self.method,
            "lines": [[m.to_uci() for m in line] for line in self.lines], "themes": self.themes,
            "revision": self.revision, "mate_in": self.mate_in, "engine_ref": self.engine_ref,
            "movetime_ms": self.movetime_ms, "comparisons": self.comparisons, "nodes": self.nodes,
            "engine_binary": self.engine_binary, "engine_version": self.engine_version,
            "engine_options": self.engine_options,
            **({"source": self.source.encode()} if self.source else {}),
        }, separators=(",", ":"))
        if len(payload.encode()) > MAX_EXERCISE_BYTES:
            raise ValueError("Personal exercise exceeds its size limit.")
        return payload

    @classmethod
    def decode(cls, payload: str) -> PersonalExercise:
        try:
            if not isinstance(payload, str) or len(payload.encode()) > MAX_EXERCISE_BYTES:
                raise ValueError("Invalid personal exercise size.")
            raw = json.loads(payload)
            if type(raw["schema"]) is not int or raw["schema"] not in (EXERCISE_SCHEMA, 2):
                raise ValueError("Unsupported personal exercise format.")
            exercise = cls(
                raw["candidate"], raw["game"], raw["report"], raw["fen"],
                tuple(Move.from_uci(m) for m in raw["history"]), Move.from_uci(raw["played"]) if raw["played"] is not None else None,
                ExerciseGoal(raw["goal"]), ProofMethod(raw["method"]),
                tuple(tuple(Move.from_uci(m) for m in line) for line in raw["lines"]),
                tuple(raw["themes"]), raw["revision"], raw["mate_in"], raw["engine_ref"],
                raw["movetime_ms"], tuple(tuple(score) for score in raw["comparisons"]), raw["nodes"],
                raw.get("engine_binary"), raw.get("engine_version"),
                tuple(tuple(option) for option in raw.get("engine_options", ())),
                ExerciseSource.decode(raw["source"]) if raw["schema"] == 2 else None,
            )
            exercise.validate()
            return exercise
        except (TypeError, KeyError, AttributeError, RecursionError) as error:
            raise ValueError("Invalid personal exercise data.") from error

def position_mate_exercise(path: PositionPath, source: ExerciseSource) -> PersonalExercise | None:
    """Prove a mate from a local snapshot using the existing V validator."""
    game = path.replay(historical=True)
    proof = prove_forced_mate(game.initial_state, path.moves, max_moves=2, node_budget=10_000)
    if proof is None:
        return None
    return PersonalExercise(
        source.key, None, None, path.initial_fen, path.moves, None, ExerciseGoal.MATE,
        ProofMethod.RULES, proof.lines, (f"mateIn{proof.mate_in}", "mate"),
        mate_in=proof.mate_in, nodes=proof.positions_checked, source=source,
    )
