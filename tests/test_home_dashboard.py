# SPDX-License-Identifier: MPL-2.0
"""Tk-free tests for the home dashboard projections (V0.5.0, package C3)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import unittest
from uuid import uuid4

from chess_and_chains.application.home_dashboard import (
    CatalogueState,
    EngineState,
    RecentKind,
    StationState,
    activity_calendar,
    chain_route,
    classify_catalogue,
    classify_engine,
    intensity,
    parse_timestamp,
    recent_entries,
    resume_summary,
)
from chess_and_chains.chess import Color
from chess_and_chains.puzzles.training import (
    AttemptStatus,
    PuzzleKey,
    TrainingAttempt,
    TrainingChain,
    TrainingCheckpoint,
)

UTC = timezone.utc


def _attempt(puzzle: str, status: AttemptStatus, when: datetime, *, uid: str | None = None) -> TrainingAttempt:
    return TrainingAttempt(uid or str(uuid4()), PuzzleKey("pack", puzzle), when, status)


class EngineStateTests(unittest.TestCase):
    def test_only_a_probed_registry_engine_is_ready(self):
        self.assertIs(classify_engine(configured=True, verified=True), EngineState.READY)
        # An executable from a path or environment variable was never probed.
        self.assertIs(classify_engine(configured=True, verified=False), EngineState.UNVERIFIED)

    def test_mock_never_counts_as_an_engine(self):
        self.assertIs(classify_engine(configured=True, is_mock=True, verified=True), EngineState.MISSING)

    def test_provisioning_and_busy_probe_read_as_checking(self):
        self.assertIs(classify_engine(configured=False, provisioning=True), EngineState.CHECKING)
        self.assertIs(classify_engine(configured=False, availability="busy"), EngineState.CHECKING)

    def test_failed_and_changed_probes_are_errors_not_missing(self):
        for status in ("unresponsive", "changed", "error", "unavailable"):
            self.assertIs(classify_engine(configured=False, availability=status), EngineState.FAILED, status)
        self.assertIs(classify_engine(configured=False, availability="untested"), EngineState.UNVERIFIED)
        self.assertIs(classify_engine(configured=False), EngineState.MISSING)


class CatalogueStateTests(unittest.TestCase):
    def test_demo_pack_during_provisioning_is_not_reported_ready(self):
        self.assertIs(classify_catalogue(loading=False, provisioning=True, count=5, demo=True),
                      CatalogueState.CHECKING)
        self.assertIs(classify_catalogue(loading=False, provisioning=False, count=5, demo=True),
                      CatalogueState.DEMO)
        self.assertIs(classify_catalogue(loading=False, provisioning=True, count=20_000, demo=False),
                      CatalogueState.READY)

    def test_loading_and_missing(self):
        self.assertIs(classify_catalogue(loading=True, provisioning=False, count=20_000, demo=False),
                      CatalogueState.CHECKING)
        self.assertIs(classify_catalogue(loading=False, provisioning=False, count=0, demo=False),
                      CatalogueState.MISSING)


class ResumeTests(unittest.TestCase):
    def test_bot_game_names_the_human_side(self):
        summary = resume_summary(bot_color=Color.BLACK, side_to_move=Color.WHITE, fullmove_number=12,
                                 bot_name="Stockfish 19")
        self.assertTrue(summary.against_bot)
        self.assertIs(summary.human_color, Color.WHITE)
        self.assertEqual((summary.move_number, summary.bot_name), (12, "Stockfish 19"))

    def test_local_game_has_no_bot(self):
        summary = resume_summary(bot_color=None, side_to_move=Color.BLACK, fullmove_number=3, bot_name="ignored")
        self.assertFalse(summary.against_bot)
        self.assertIsNone(summary.human_color)
        self.assertIsNone(summary.bot_name)
        with self.assertRaises(ValueError):
            resume_summary(bot_color=None, side_to_move=Color.WHITE, fullmove_number=0, bot_name=None)


class ChainRouteTests(unittest.TestCase):
    def setUp(self):
        self.chain = TrainingChain("c1", "chain.name", "chain.goal",
                                   tuple(PuzzleKey("pack", f"p{index}") for index in range(8)))

    def _checkpoint(self, *statuses):
        start = datetime(2026, 12, 6, 10, tzinfo=UTC)
        attempts = tuple(_attempt(f"p{index}", status, start + timedelta(minutes=index))
                         for index, status in enumerate(statuses))
        return TrainingCheckpoint("c1", str(uuid4()), "a" * 64, attempts)

    def test_fresh_chain_starts_at_station_one(self):
        route = chain_route(self.chain, None)
        self.assertEqual((route.total, route.finished, route.next_number), (8, 0, 1))
        self.assertEqual([station.number for station in route.stations], [1, 2, 3, 4, 5])
        self.assertTrue(route.stations[0].current)

    def test_route_follows_saved_progress_and_keeps_states(self):
        route = chain_route(self.chain, self._checkpoint(
            AttemptStatus.SOLVED, AttemptStatus.REVEALED, AttemptStatus.SKIPPED, AttemptStatus.SOLVED,
        ))
        self.assertEqual((route.finished, route.next_number), (4, 5))
        self.assertEqual([station.number for station in route.stations], [3, 4, 5, 6, 7])
        states = {station.number: station.state for station in route.stations}
        self.assertIs(states[3], StationState.SKIPPED)
        self.assertIs(states[4], StationState.SOLVED)
        self.assertIs(states[5], StationState.OPEN)
        self.assertEqual([station.number for station in route.stations if station.current], [5])

    def test_completed_chain_has_no_next_station(self):
        route = chain_route(self.chain, self._checkpoint(*([AttemptStatus.SOLVED] * 8)))
        self.assertIsNone(route.next_number)
        self.assertEqual(route.stations[-1].number, 8)
        self.assertFalse(any(station.current for station in route.stations))

    def test_foreign_checkpoint_is_rejected(self):
        other = TrainingCheckpoint("c2", str(uuid4()), "b" * 64, ())
        with self.assertRaises(ValueError):
            chain_route(self.chain, other)


class ActivityCalendarTests(unittest.TestCase):
    def test_counts_real_days_and_ignores_running_attempts(self):
        today = date(2026, 12, 6)  # Sunday
        noon = datetime(2026, 12, 6, 11, tzinfo=UTC)
        attempts = [
            _attempt("a", AttemptStatus.SOLVED, noon),
            _attempt("b", AttemptStatus.REVEALED, noon - timedelta(days=1)),
            _attempt("c", AttemptStatus.STARTED, noon - timedelta(days=2)),
            _attempt("d", AttemptStatus.SOLVED, noon - timedelta(days=200)),  # outside the window
        ]
        calendar = activity_calendar(attempts, [noon, None], today=today, zone=UTC)
        self.assertEqual(len(calendar.weeks), 12)
        self.assertTrue(all(len(week) == 7 for week in calendar.weeks))
        self.assertEqual(calendar.weeks[0][0].day.weekday(), 0)
        last = calendar.weeks[-1]
        self.assertEqual(last[6].day, today)
        self.assertEqual((last[6].attempts, last[6].games), (1, 1))
        self.assertEqual(last[5].attempts, 1)
        self.assertEqual(last[4].total, 0)
        self.assertEqual((calendar.active_days, calendar.attempts, calendar.games), (2, 2, 1))

    def test_future_days_are_blank_and_local_zone_decides_the_day(self):
        today = date(2026, 12, 2)  # Wednesday
        late = datetime(2026, 12, 2, 23, 30, tzinfo=UTC)
        zone = timezone(timedelta(hours=1))
        calendar = activity_calendar([_attempt("a", AttemptStatus.SOLVED, late)], [], today=today, zone=zone)
        last = calendar.weeks[-1]
        self.assertIsNone(last[3])
        # 23:30 UTC is already Thursday in UTC+1, which is after "today": nothing is painted.
        self.assertTrue(calendar.empty)

    def test_invalid_length_and_intensity_steps(self):
        with self.assertRaises(ValueError):
            activity_calendar([], [], today=date(2026, 12, 6), weeks=0)
        self.assertEqual([intensity(count) for count in (0, 1, 2, 4, 5, 40)], [0, 1, 2, 2, 3, 3])


@dataclass
class _Game:
    id: int
    created_utc: str
    result: str
    white: str
    black: str


@dataclass
class _Report:
    run_id: str
    source_game_id: int
    created_utc: str
    engine_name: str


@dataclass
class _Study:
    study_id: str
    title: str
    modified_at: str
    game_count: int


@dataclass
class _Position:
    position_id: str
    title: str
    modified_utc: str


class RecentEntryTests(unittest.TestCase):
    def test_merges_kinds_newest_first_with_limit(self):
        entries = recent_entries(
            [_Game(1, "2026-12-01T10:00:00+00:00", "1-0", "Tim", "Bot"),
             _Game(2, "2026-12-05T10:00:00", "*", "Anna", "")],
            [_Report("r1", 1, "2026-12-04T09:00:00+00:00", "Stockfish 19")],
            [_Study("s1", "Sizilianisch", "2026-12-06T08:00:00+00:00", 3)],
            [_Position("p1", "Endspiel", "garbage")],
        )
        self.assertEqual([entry.kind for entry in entries],
                         [RecentKind.STUDY, RecentKind.GAME, RecentKind.ANALYSIS, RecentKind.GAME])
        self.assertEqual(entries[1].title, "Anna")
        self.assertEqual(entries[3].title, "Tim – Bot")
        self.assertEqual(len(recent_entries([], [], [], [_Position("p1", "x", "")])), 1)
        with self.assertRaises(ValueError):
            recent_entries(limit=0)

    def test_repertoires_join_the_list_with_their_library_revision(self):
        from chess_and_chains.chess.openings import RepertoireSummary

        repertoire = RepertoireSummary("rep-1", "Italienisch", Color.WHITE, 12, 9, 4, False,
                                       "2026-12-07T08:00:00+00:00")
        entries = recent_entries([], [], [_Study("s1", "Alt", "2026-12-01T08:00:00+00:00", 1)], [],
                                 [repertoire])
        self.assertEqual(entries[0].kind, RecentKind.REPERTOIRE)
        self.assertEqual((entries[0].item_id, entries[0].detail, entries[0].revision), ("rep-1", Color.WHITE.value, 4))
        self.assertIsNone(entries[1].revision)  # the fixture study carries no revision

    def test_timestamps(self):
        self.assertEqual(parse_timestamp("2026-12-01T10:00:00").tzinfo, UTC)
        self.assertIsNone(parse_timestamp("not a date"))
        self.assertIsNone(parse_timestamp(None))


if __name__ == "__main__":
    unittest.main()
