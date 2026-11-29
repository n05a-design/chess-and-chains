"""Typed learning projections from the shared attempt history.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from statistics import mean, median

from ..puzzles.training import AttemptStatus, PuzzleKey, PuzzleSource, TrainingAttempt, summarize_attempts


@dataclass(frozen=True, slots=True)
class Performance:
    graded: int
    tasks: int
    solved: int
    clean: int
    assisted: int
    revealed: int
    interrupted: int
    skipped: int
    errors: int
    hints: int
    duration_ms: int | None
    timed_solves: int
    mean_solve_ms: float | None
    median_solve_ms: float | None
    solve_rate: float | None
    clean_rate: float | None
    hint_rate: float | None
    first_solve_rate: float | None
    first_clean_rate: float | None
    repeat_solve_rate: float | None
    repeat_clean_rate: float | None
    repeat_rate: float | None
    first_tasks: int


@dataclass(frozen=True, slots=True)
class ThemeStatistics:
    theme: str
    performance: Performance


@dataclass(frozen=True, slots=True)
class Weakness:
    theme: str
    tasks: int
    priority: str
    first_clean_rate: float | None
    reason: str


@dataclass(frozen=True, slots=True)
class LearningPoint:
    day: date
    performance: Performance
    personal: int
    curated: int


@dataclass(frozen=True, slots=True)
class LearningStatistics:
    overall: Performance
    themes: tuple[ThemeStatistics, ...]
    unknown_theme_history: int


@dataclass(frozen=True, slots=True)
class ReviewSummary:
    now: tuple[PuzzleKey, ...]
    overdue: tuple[PuzzleKey, ...]
    today: tuple[PuzzleKey, ...]
    next_seven_days: tuple[PuzzleKey, ...]
    unavailable: tuple[PuzzleKey, ...]


def review_summary(
    attempts: Iterable[TrainingAttempt], *, now: datetime, available: set[PuzzleKey] | None = None,
) -> ReviewSummary:
    if now.utcoffset() is None:
        raise ValueError("Review dates require a timezone.")
    instant = now.astimezone(timezone.utc)
    progress = summarize_attempts(attempt for attempt in attempts if attempt.recorded_at <= instant)
    entries = sorted(progress.items(), key=lambda item: (item[1].due_at, item[0]))
    visible = [(key, value.due_at) for key, value in entries if available is None or key in available]
    local_day = now.date()
    return ReviewSummary(
        tuple(key for key, due in visible if due <= instant),
        tuple(key for key, due in visible if due < instant),
        tuple(key for key, due in visible if due.astimezone(now.tzinfo).date() == local_day),
        tuple(key for key, due in visible if instant < due and due.astimezone(now.tzinfo).date() < local_day + timedelta(days=8)),
        tuple(key for key, _ in entries if available is not None and key not in available),
    )


@dataclass(frozen=True, slots=True)
class DifficultyAdvice:
    first_tasks: int
    clean_rate: float | None
    direction: str


def difficulty_advice(
    history: Iterable[TrainingAttempt], *, minimum_rating: int = 0, maximum_rating: int | None = None,
) -> DifficultyAdvice:
    """Suggest a rating window change only from curated first attempts."""
    observations = [
        attempt for attempt, first in _observations(history) if first and attempt.counted
        and attempt.key.source is PuzzleSource.CATALOG and attempt.rating is not None
        and minimum_rating <= attempt.rating and (maximum_rating is None or attempt.rating <= maximum_rating)
    ]
    count = len(observations)
    if count < 10:
        return DifficultyAdvice(count, None, "insufficient-data")
    rate = sum(attempt.clean for attempt in observations) / count
    return DifficultyAdvice(count, rate, "higher" if rate >= 0.8 else "lower" if rate < 0.4 else "keep")


def _rate(value: int, count: int) -> float | None:
    return value / count if count else None


def _performance(attempts: list[tuple[TrainingAttempt, bool]]) -> Performance:
    all_attempts = [attempt for attempt, _ in attempts]
    graded = [attempt for attempt in all_attempts if attempt.counted]
    solved = [attempt for attempt in graded if attempt.status is AttemptStatus.SOLVED]
    clean = sum(attempt.clean for attempt in solved)
    times = [attempt.duration_ms for attempt in solved if attempt.duration_ms is not None]
    active = [attempt.duration_ms for attempt in all_attempts if attempt.duration_ms is not None]
    first = [attempt for attempt, first in attempts if attempt.counted and first]
    repeat = [attempt for attempt, first in attempts if attempt.counted and not first]
    return Performance(
        len(graded), len({attempt.key for attempt in graded}), len(solved), clean, len(solved) - clean,
        sum(a.status is AttemptStatus.REVEALED for a in all_attempts),
        sum(a.status is AttemptStatus.INTERRUPTED for a in all_attempts),
        sum(a.status is AttemptStatus.SKIPPED for a in all_attempts),
        sum(a.mistakes for a in all_attempts), sum(a.hints_used for a in all_attempts),
        sum(active) if active else None, len(times),
        mean(times) if len(times) >= 2 else None, median(times) if len(times) >= 2 else None,
        _rate(len(solved), len(graded)), _rate(clean, len(graded)),
        _rate(sum(a.hints_used > 0 for a in graded), len(graded)),
        _rate(sum(a.status is AttemptStatus.SOLVED for a in first), len(first)),
        _rate(sum(a.clean for a in first), len(first)),
        _rate(sum(a.status is AttemptStatus.SOLVED for a in repeat), len(repeat)),
        _rate(sum(a.clean for a in repeat), len(repeat)), _rate(len(repeat), len(graded)), len(first),
    )


def _observations(history: Iterable[TrainingAttempt]) -> list[tuple[TrainingAttempt, bool]]:
    unique: dict[str, TrainingAttempt] = {}
    for attempt in history:
        if unique.setdefault(attempt.attempt_id, attempt) != attempt:
            raise ValueError("Conflicting historical attempt identity.")
    seen = set()
    observations = []
    for attempt in sorted(unique.values(), key=lambda item: item.recorded_at):
        observations.append((attempt, attempt.key not in seen))
        if attempt.counted:
            seen.add(attempt.key)
    return observations


def learning_statistics(history: Iterable[TrainingAttempt]) -> LearningStatistics:
    observations = _observations(history)
    themes = defaultdict(list)
    for row in observations:
        for theme in set(row[0].themes or ()):
            themes[theme].append(row)
    return LearningStatistics(
        _performance(observations),
        tuple(ThemeStatistics(theme, _performance(rows)) for theme, rows in sorted(themes.items())),
        sum(attempt.themes is None for attempt, _ in observations),
    )


def weakness_profile(stats: LearningStatistics) -> tuple[Weakness, ...]:
    result = []
    for theme in stats.themes:
        item = theme.performance
        rate = item.first_clean_rate
        if item.first_tasks < 5 or rate is None:
            priority, reason = "insufficient-data", "too-few-independent-first-attempts"
        elif item.first_tasks >= 10 and rate < 0.5:
            priority, reason = "high", "low-clean-first-solve-rate"
        elif rate < 0.8:
            priority, reason = "observe", "mixed-first-attempt-results"
        else:
            priority, reason = "stable", "mostly-clean-first-attempts"
        result.append(Weakness(theme.theme, item.first_tasks, priority, rate, reason))
    return tuple(result)


def learning_history(
    attempts: Iterable[TrainingAttempt], *, start: datetime, end: datetime,
) -> tuple[LearningPoint, ...]:
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("Use a timezone-aware history interval.")
    first_instant, last_instant = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if not timedelta(0) < last_instant - first_instant <= timedelta(days=3660):
        raise ValueError("History interval must be increasing and span at most 3660 days.")
    rows = defaultdict(list)
    for row in _observations(attempts):
        if first_instant <= row[0].recorded_at < last_instant:
            rows[row[0].recorded_at.astimezone(start.tzinfo).date()].append(row)
    first = start.date()
    dates = tuple(first + timedelta(days=i) for i in range((end.astimezone(start.tzinfo).date() - first).days + 1))
    return tuple(
        LearningPoint(day, _performance(rows[day]), sum(row[0].key.source is PuzzleSource.PERSONAL for row in rows[day]),
                      sum(row[0].key.source is PuzzleSource.CATALOG for row in rows[day]))
        for day in dates
        if datetime.combine(day, datetime.min.time(), start.tzinfo).astimezone(timezone.utc) < last_instant
    )

@dataclass(frozen=True, slots=True)
class LearningPeriod:
    start: date
    end_exclusive: date
    activity: int
    performance: Performance


@dataclass(frozen=True, slots=True)
class LearningComparison:
    previous: LearningPeriod
    current: LearningPeriod
    daily: tuple[LearningPoint, ...]


def compare_learning_periods(
    attempts: Iterable[TrainingAttempt], *, as_of: datetime, days: int,
) -> LearningComparison:
    """Compare adjacent, complete UTC calendar periods using all earlier attempts for classification."""
    if as_of.utcoffset() is None or type(days) is not int or not 1 <= days <= 365:
        raise ValueError("A period comparison requires a timezone and 1 to 365 days.")
    end = as_of.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days)
    previous_start = start - timedelta(days=days)
    observations = _observations(attempts)
    previous, current = [], []
    for row in observations:
        recorded = row[0].recorded_at
        if previous_start <= recorded < start:
            previous.append(row)
        elif start <= recorded < end:
            current.append(row)
    return LearningComparison(
        LearningPeriod(previous_start.date(), start.date(), len(previous), _performance(previous)),
        LearningPeriod(start.date(), end.date(), len(current), _performance(current)),
        learning_history((attempt for attempt, _ in observations), start=start, end=end),
    )
