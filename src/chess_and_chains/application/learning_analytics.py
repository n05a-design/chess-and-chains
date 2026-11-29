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
    return _learning_history(_observations(attempts), start=start, end=end)


def _learning_history(
    observations: Iterable[tuple[TrainingAttempt, bool]], *, start: datetime, end: datetime,
) -> tuple[LearningPoint, ...]:
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("Use a timezone-aware history interval.")
    first_instant, last_instant = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if not timedelta(0) < last_instant - first_instant <= timedelta(days=3660):
        raise ValueError("History interval must be increasing and span at most 3660 days.")
    rows = defaultdict(list)
    for row in observations:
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
        _learning_history(observations, start=start, end=end),
    )


RATING_BANDS: tuple[tuple[int | None, int | None, str], ...] = (
    (None, 1000, "<1000"),
    (1000, 1400, "1000-1399"),
    (1400, 1800, "1400-1799"),
    (1800, 2200, "1800-2199"),
    (2200, 2600, "2200-2599"),
    (2600, 3000, "2600-2999"),
    (3000, None, ">=3000"),
)


def cohort_rating_band(attempt: TrainingAttempt) -> str:
    """Classify an attempt into a comparable rating band without faking personal ratings."""
    if attempt.key.source is PuzzleSource.PERSONAL:
        return "unrated"
    if attempt.rating is None:
        return "unknown_rating"
    for low, high, label in RATING_BANDS:
        if (low is None or attempt.rating >= low) and (high is None or attempt.rating < high):
            return label
    return "unknown_rating"


@dataclass(frozen=True, slots=True, order=True)
class CohortKey:
    source: PuzzleSource
    pack_id: str | None
    rating_band: str


@dataclass(frozen=True, slots=True)
class LearningFilter:
    source: PuzzleSource | None = None
    pack_id: str | None = None
    rating_band: str | None = None
    minimum_rating: int | None = None
    maximum_rating: int | None = None
    theme: str | None = None
    start: datetime | None = None
    end: datetime | None = None
    as_of: datetime | None = None


@dataclass(frozen=True, slots=True)
class CohortWeakness:
    cohort: CohortKey
    weakness: Weakness


def _matches_filter(attempt: TrainingAttempt, lf: LearningFilter) -> bool:
    if lf.as_of is not None and attempt.recorded_at > lf.as_of.astimezone(timezone.utc):
        return False
    if lf.start is not None and attempt.recorded_at < lf.start.astimezone(timezone.utc):
        return False
    if lf.end is not None and attempt.recorded_at >= lf.end.astimezone(timezone.utc):
        return False
    if lf.source is not None and attempt.key.source is not lf.source:
        return False
    if lf.pack_id is not None and attempt.key.pack_id != lf.pack_id:
        return False
    if lf.rating_band is not None and cohort_rating_band(attempt) != lf.rating_band:
        return False
    if lf.minimum_rating is not None and (attempt.rating is None or attempt.rating < lf.minimum_rating):
        return False
    if lf.maximum_rating is not None and (attempt.rating is None or attempt.rating > lf.maximum_rating):
        return False
    if lf.theme is not None and lf.theme not in (attempt.themes or ()):
        return False
    return True


def cohort_weakness_profile(
    history: Iterable[TrainingAttempt],
    *,
    learning_filter: LearningFilter | None = None,
) -> tuple[CohortWeakness, ...]:
    """Compute comparable weakness profiles using full-history first-attempt classification."""
    lf = learning_filter or LearningFilter()
    observations = _observations(history)
    if lf.as_of is not None:
        cutoff = lf.as_of.astimezone(timezone.utc)
        observations = [row for row in observations if row[0].recorded_at <= cutoff]
    grouped: dict[CohortKey, list[tuple[TrainingAttempt, bool]]] = defaultdict(list)
    for row in observations:
        attempt = row[0]
        if not _matches_filter(attempt, lf):
            continue
        ck = CohortKey(
            attempt.key.source,
            attempt.key.pack_id if attempt.key.source is PuzzleSource.CATALOG else None,
            cohort_rating_band(attempt),
        )
        grouped[ck].append(row)

    results: list[CohortWeakness] = []
    for ck in sorted(grouped):
        rows = grouped[ck]
        themes: dict[str, list[tuple[TrainingAttempt, bool]]] = defaultdict(list)
        for row in rows:
            for theme in set(row[0].themes or ()):
                if lf.theme is None or theme == lf.theme:
                    themes[theme].append(row)
        stats = LearningStatistics(
            _performance(rows),
            tuple(ThemeStatistics(t, _performance(t_rows)) for t, t_rows in sorted(themes.items())),
            sum(a.themes is None for a, _ in rows),
        )
        for w in weakness_profile(stats):
            results.append(CohortWeakness(ck, w))
    return tuple(results)


@dataclass(frozen=True, slots=True)
class ChainCompletionSummary:
    completed_passed: int
    completed_not_passed: int
    aborted: int
    unique_chains_passed: int


@dataclass(frozen=True, slots=True)
class ExtendedLearningComparison:
    previous: LearningPeriod
    current: LearningPeriod
    previous_chains: ChainCompletionSummary
    current_chains: ChainCompletionSummary
    daily: tuple[LearningPoint, ...]


def summarize_chain_outcomes(
    outcomes: Iterable[object],
    *,
    start: datetime | None = None,
    end: datetime | None = None,
    chain_id: str | None = None,
) -> ChainCompletionSummary:
    passed = 0
    not_passed = 0
    aborted = 0
    passed_chains: set[str] = set()
    start_utc = start.astimezone(timezone.utc) if start is not None else None
    end_utc = end.astimezone(timezone.utc) if end is not None else None
    seen = {}
    for item in outcomes:
        previous = seen.setdefault(item.session_id, item)
        if previous != item:
            raise ValueError("Conflicting historical session IDs.")
    for item in seen.values():
        if chain_id is not None and item.chain_id != chain_id:
            continue
        ended = datetime.fromisoformat(item.ended_utc)
        if ended.utcoffset() is None:
            ended = ended.replace(tzinfo=timezone.utc)
        ended = ended.astimezone(timezone.utc)
        if start_utc is not None and ended < start_utc:
            continue
        if end_utc is not None and ended >= end_utc:
            continue
        if item.outcome == "completed_passed":
            passed += 1
            passed_chains.add(item.chain_id)
        elif item.outcome == "completed_not_passed":
            not_passed += 1
        elif item.outcome == "aborted":
            aborted += 1
    return ChainCompletionSummary(passed, not_passed, aborted, len(passed_chains))


def compare_custom_periods(
    attempts: Iterable[TrainingAttempt],
    *,
    previous_start: datetime,
    current_start: datetime,
    current_end: datetime,
    learning_filter: LearningFilter | None = None,
    outcomes: Iterable[object] = (),
) -> ExtendedLearningComparison:
    """Compare custom timezone-aware intervals with historical chain outcome counts."""
    if any(dt.utcoffset() is None for dt in (previous_start, current_start, current_end)):
        raise ValueError("Custom period comparison requires timezone-aware datetimes.")
    p_start = previous_start.astimezone(timezone.utc)
    c_start = current_start.astimezone(timezone.utc)
    c_end = current_end.astimezone(timezone.utc)
    if not (p_start < c_start < c_end):
        raise ValueError("Periods must be strictly increasing.")
    lf = learning_filter or LearningFilter()
    observations = _observations(attempts)
    prev_rows, curr_rows = [], []
    for row in observations:
        attempt = row[0]
        if not _matches_filter(attempt, lf):
            continue
        if p_start <= attempt.recorded_at < c_start:
            prev_rows.append(row)
        elif c_start <= attempt.recorded_at < c_end:
            curr_rows.append(row)
    outcome_list = tuple(outcomes)
    return ExtendedLearningComparison(
        LearningPeriod(previous_start.date(), current_start.date(), len(prev_rows), _performance(prev_rows)),
        LearningPeriod(current_start.date(), current_end.date(), len(curr_rows), _performance(curr_rows)),
        summarize_chain_outcomes(outcome_list, start=p_start, end=c_start),
        summarize_chain_outcomes(outcome_list, start=c_start, end=c_end),
        _learning_history(
            (row for row in observations if _matches_filter(row[0], lf)),
            start=current_start,
            end=current_end,
        ),
    )
