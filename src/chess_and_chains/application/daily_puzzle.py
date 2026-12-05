"""Deterministic puzzle of the day from the local catalogue.

SPDX-License-Identifier: MPL-2.0

The selection needs no network and no new storage: the local calendar day and
the pack id are hashed to an index into the installed catalogue, so every
device with the same catalogue shows the same puzzle on the same day. Solved
and review state come from the existing training ids.
"""
from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date, datetime, tzinfo
from enum import Enum
import hashlib
import re

from ..chess import Color
from ..puzzles.model import Puzzle

_MATE_IN = re.compile(r"mateIn(\d)")
# Length, phase and evaluation tags say nothing about the motif.
_GENERIC_THEMES = frozenset({
    "mate", "short", "long", "veryLong", "oneMove", "opening", "middlegame", "endgame",
    "advantage", "crushing", "equality", "master", "masterVsMaster", "superGM",
})
_MAX_DISPLAY_THEMES = 2


class DailyPuzzleState(Enum):
    OPEN = "open"
    SOLVED = "solved"
    REVIEW = "review"


@dataclass(frozen=True, slots=True)
class DailyPuzzle:
    puzzle: Puzzle
    day: date
    index: int
    state: DailyPuzzleState

    @property
    def player_color(self) -> Color:
        return self.puzzle.player_color

    @property
    def player_moves(self) -> int:
        return (len(self.puzzle.solution) + 1) // 2

    @property
    def mate_in(self) -> int | None:
        for theme in self.puzzle.themes:
            match = _MATE_IN.fullmatch(theme)
            if match:
                return int(match.group(1))
        return None

    @property
    def display_themes(self) -> tuple[str, ...]:
        motifs = [
            theme for theme in self.puzzle.themes
            if theme not in _GENERIC_THEMES and not _MATE_IN.fullmatch(theme)
        ]
        return tuple(motifs[:_MAX_DISPLAY_THEMES])


def local_day(instant: datetime, zone: tzinfo | None = None) -> date:
    """Calendar day of an aware instant in ``zone`` (system zone when omitted)."""
    if instant.utcoffset() is None:
        raise ValueError("The daily puzzle needs a timezone-aware instant.")
    return instant.astimezone(zone).date()


def daily_index(pack_id: str, count: int, day: date) -> int:
    if not isinstance(pack_id, str) or not pack_id:
        raise ValueError("A pack id is required.")
    if type(count) is not int or count < 1:
        raise ValueError("The catalogue must contain at least one puzzle.")
    if type(day) is not date:
        raise TypeError("The daily puzzle is chosen by calendar date.")
    digest = hashlib.sha256(f"{day.isoformat()}:{pack_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % count


def daily_puzzle(
    puzzles: Sequence[Puzzle],
    pack_id: str,
    day: date,
    *,
    solved_ids: Collection[str] = (),
    review_ids: Collection[str] = (),
) -> DailyPuzzle | None:
    """Return the puzzle of ``day`` or ``None`` for an empty catalogue."""
    count = len(puzzles)
    if count == 0:
        return None
    index = daily_index(pack_id, count, day)
    puzzle = puzzles[index]
    if puzzle.puzzle_id in solved_ids:
        state = DailyPuzzleState.SOLVED
    elif puzzle.puzzle_id in review_ids:
        state = DailyPuzzleState.REVIEW
    else:
        state = DailyPuzzleState.OPEN
    return DailyPuzzle(puzzle=puzzle, day=day, index=index, state=state)
