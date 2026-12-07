# SPDX-License-Identifier: MPL-2.0
"""Tk-free tests for the deterministic puzzle of the day."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import unittest

from chess_and_chains.application.daily_puzzle import (
    DailyPuzzleState,
    daily_index,
    daily_puzzle,
    local_day,
)
from chess_and_chains.chess import Color, Move
from chess_and_chains.puzzles.model import Puzzle


def _puzzle(puzzle_id: str, *, themes=("short",), solution=("d1d8",)) -> Puzzle:
    return Puzzle(
        puzzle_id=puzzle_id,
        fen="6k1/5ppp/8/8/8/8/5PPP/3R2K1 b - - 0 1",
        setup_move=Move.from_uci("g8h8"),
        solution=tuple(Move.from_uci(move) for move in solution),
        rating=1200,
        rating_deviation=80,
        popularity=90,
        plays=100,
        themes=tuple(themes),
        source="fixture",
    )


class DailyIndexTests(unittest.TestCase):
    def test_index_is_stable_and_in_range(self):
        day = date(2026, 12, 5)
        first = daily_index("lichess-core", 20_000, day)
        self.assertEqual(first, daily_index("lichess-core", 20_000, day))
        self.assertTrue(0 <= first < 20_000)

    def test_index_changes_with_day_and_pack(self):
        day = date(2026, 12, 5)
        days = {daily_index("lichess-core", 20_000, day + timedelta(days=offset)) for offset in range(30)}
        self.assertGreater(len(days), 25)
        self.assertNotEqual(
            daily_index("lichess-core", 20_000, day), daily_index("other-pack", 20_000, day),
        )

    def test_invalid_input_is_rejected(self):
        with self.assertRaises(ValueError):
            daily_index("lichess-core", 0, date(2026, 12, 5))
        with self.assertRaises(ValueError):
            daily_index("", 10, date(2026, 12, 5))
        with self.assertRaises(TypeError):
            daily_index("lichess-core", 10, datetime(2026, 12, 5))


class LocalDayTests(unittest.TestCase):
    def test_local_day_follows_the_given_zone(self):
        instant = datetime(2026, 12, 5, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(local_day(instant, timezone.utc), date(2026, 12, 5))
        self.assertEqual(local_day(instant, timezone(timedelta(hours=1))), date(2026, 12, 6))

    def test_naive_instants_are_rejected(self):
        with self.assertRaises(ValueError):
            local_day(datetime(2026, 12, 5, 12, 0))


class DailyPuzzleTests(unittest.TestCase):
    def setUp(self):
        self.puzzles = tuple(_puzzle(f"p{index:03d}") for index in range(40))

    def test_selection_uses_the_daily_index(self):
        day = date(2026, 12, 5)
        result = daily_puzzle(self.puzzles, "fixture", day)
        self.assertIs(result.puzzle, self.puzzles[daily_index("fixture", 40, day)])
        self.assertEqual(result.day, day)
        self.assertEqual(result.state, DailyPuzzleState.OPEN)

    def test_empty_catalogue_returns_none(self):
        self.assertIsNone(daily_puzzle((), "fixture", date(2026, 12, 5)))

    def test_state_comes_from_existing_training_ids(self):
        day = date(2026, 12, 5)
        chosen = daily_puzzle(self.puzzles, "fixture", day).puzzle.puzzle_id
        solved = daily_puzzle(self.puzzles, "fixture", day, solved_ids={chosen})
        self.assertEqual(solved.state, DailyPuzzleState.SOLVED)
        review = daily_puzzle(self.puzzles, "fixture", day, review_ids={chosen})
        self.assertEqual(review.state, DailyPuzzleState.REVIEW)
        both = daily_puzzle(self.puzzles, "fixture", day, solved_ids={chosen}, review_ids={chosen})
        self.assertEqual(both.state, DailyPuzzleState.SOLVED)

    def test_task_facts_are_derived_from_the_record(self):
        mate = _puzzle("m", themes=("mate", "mateIn2", "backRankMate"), solution=("d1d8", "h8g8", "d8e8"))
        result = daily_puzzle((mate,), "fixture", date(2026, 12, 5))
        self.assertEqual(result.player_color, Color.WHITE)
        self.assertEqual(result.player_moves, 2)
        self.assertEqual(result.mate_in, 2)
        self.assertEqual(result.display_themes, ("backRankMate",))

    def test_display_themes_drop_length_and_generic_tags(self):
        puzzle = _puzzle("t", themes=("short", "oneMove", "fork", "middlegame", "advantage", "pin", "skewer"))
        result = daily_puzzle((puzzle,), "fixture", date(2026, 12, 5))
        self.assertIsNone(result.mate_in)
        self.assertEqual(result.display_themes, ("fork", "pin"))

    def test_restart_and_catalogue_update_behave_deterministically(self):
        day = date(2026, 12, 7)
        first = daily_puzzle(self.puzzles, "lichess-core", day)
        reloaded = daily_puzzle(tuple(_puzzle(f"p{index:03d}") for index in range(40)), "lichess-core", day)
        self.assertEqual(first.puzzle.puzzle_id, reloaded.puzzle.puzzle_id)
        expanded = tuple(_puzzle(f"p{index:03d}") for index in range(55))
        updated = daily_puzzle(expanded, "lichess-core", day)
        self.assertIn(updated.puzzle, expanded)
        self.assertEqual(updated.puzzle.puzzle_id, daily_puzzle(expanded, "lichess-core", day).puzzle.puzzle_id)
        next_day = daily_puzzle(self.puzzles, "lichess-core", day + timedelta(days=1))
        self.assertEqual(next_day.day, day + timedelta(days=1))


if __name__ == "__main__":
    unittest.main()
