"""Chess position and path identities shared by studies and local exploration.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from hashlib import sha256

from .game import ChessGame
from .model import ChessError, GameState, Move
from .notation import parse_fen, to_fen
from .rules import ChessRules

MAX_POSITION_PATH_PLIES = 4_096
MAX_POSITION_FEN_CHARS = 4_096


@dataclass(frozen=True, slots=True)
class PositionPath:
    """Canonical starting FEN and the actual moves producing a position."""

    initial_fen: str
    moves: tuple[Move, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.initial_fen, str) or len(self.initial_fen) > MAX_POSITION_FEN_CHARS:
            raise ChessError("Invalid or oversized path FEN.")
        if not isinstance(self.moves, tuple) or len(self.moves) > MAX_POSITION_PATH_PLIES:
            raise ChessError("Invalid or oversized position path.")
        if any(not isinstance(move, Move) for move in self.moves):
            raise ChessError("A position path accepts only typed chess moves.")
        object.__setattr__(self, "initial_fen", to_fen(parse_fen(self.initial_fen)))

    @property
    def fingerprint(self) -> str:
        fields = ("chess-and-chains:position-path:v1", self.initial_fen, *(move.to_uci() for move in self.moves))
        return sha256("\n".join(fields).encode("ascii")).hexdigest()

    def replay(self, *, historical: bool = False, checkpoint: Callable[[], None] | None = None) -> ChessGame:
        game = ChessGame(parse_fen(self.initial_fen), adjudicate_forced_capture_draws=not historical)
        for move in self.moves:
            if checkpoint is not None:
                checkpoint()
            game.play(move)
        return game


def opening_position_key(state: GameState, rules: ChessRules | None = None) -> str:
    """Serialize the core repetition key for an already validated state."""
    core = rules if rules is not None else ChessRules()
    _, _, _, legal_ep = core.position_key(state)
    assert legal_ep is None or type(legal_ep) is int
    normalized = replace(state, en_passant=legal_ep)
    return to_fen(normalized).rsplit(" ", 2)[0]


def stable_source_key(kind: str, source_id: str, anchor: str) -> str:
    """Use a framed namespace, source and anchor as a stable provenance key."""
    fields = (kind, source_id, anchor)
    if any(not isinstance(value, str) or not 1 <= len(value) <= 256 or not value.isprintable() for value in fields):
        raise ValueError("A source requires bounded, printable identity components.")
    digest = sha256(b"chess-and-chains:study-source:v1")
    for value in fields:
        part = value.encode("utf-8")
        digest.update(len(part).to_bytes(4, "big"))
        digest.update(part)
    return digest.hexdigest()
