"""Tk-free projections for the home dashboard (V0.5.0, package C3).

SPDX-License-Identifier: MPL-2.0

Every value shown on the start page comes from data that already exists on
this device: saved games, studies, positions, analysis reports, training
attempts and chain checkpoints. Nothing here invents ratings, streaks or
simulated progress. The UI layer only formats these results.

Reading order of the start page: continue -> new today -> keep going ->
find again -> discover.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone, tzinfo
from enum import StrEnum

from ..chess import Color
from ..puzzles.training import AttemptStatus, TrainingAttempt, TrainingChain, TrainingCheckpoint

CALENDAR_WEEKS = 12
RECENT_LIMIT = 4


# ----- engine and catalogue status -------------------------------------------------

class EngineState(StrEnum):
    """What the start page may honestly say about the bundled or chosen engine."""

    READY = "ready"            # a registry profile answered the UCI handshake
    UNVERIFIED = "unverified"  # an executable is configured but was never probed
    CHECKING = "checking"      # offline provisioning or a probe is still running
    MISSING = "missing"        # nothing usable is configured
    FAILED = "failed"          # a probe failed, or the engine changed since its probe


def classify_engine(
    *,
    configured: bool,
    is_mock: bool = False,
    verified: bool = False,
    provisioning: bool = False,
    availability: str | None = None,
) -> EngineState:
    """Map the app's engine facts to one dashboard state.

    ``verified`` means the launch configuration came from a registry profile
    whose last probe was READY. ``availability`` is the registry status of the
    selected profile when no launch configuration could be built.
    """
    if configured and not is_mock:
        return EngineState.READY if verified else EngineState.UNVERIFIED
    if provisioning or availability == "busy":
        return EngineState.CHECKING
    if availability in {"unresponsive", "changed", "error", "unavailable"}:
        return EngineState.FAILED
    if availability == "untested":
        return EngineState.UNVERIFIED
    return EngineState.MISSING


class CatalogueState(StrEnum):
    READY = "ready"
    CHECKING = "checking"
    DEMO = "demo"          # only the bundled five-puzzle demo pack is active
    MISSING = "missing"


def classify_catalogue(*, loading: bool, provisioning: bool, count: int, demo: bool) -> CatalogueState:
    """A demo pack is not the 20,000-puzzle catalogue and must not read as such."""
    if loading or (provisioning and (demo or count == 0)):
        return CatalogueState.CHECKING
    if count <= 0:
        return CatalogueState.MISSING
    return CatalogueState.DEMO if demo else CatalogueState.READY


# ----- continue: the live game -----------------------------------------------------

@dataclass(frozen=True, slots=True)
class ResumeSummary:
    against_bot: bool
    human_color: Color | None
    side_to_move: Color
    move_number: int
    bot_name: str | None


def resume_summary(*, bot_color: Color | None, side_to_move: Color, fullmove_number: int,
                   bot_name: str | None) -> ResumeSummary:
    """Describe the game that 'Continue' returns to, from the controller's own view."""
    if type(fullmove_number) is not int or fullmove_number < 1:
        raise ValueError("Invalid move number.")
    human = bot_color.opposite if bot_color is not None else None
    return ResumeSummary(bot_color is not None, human, side_to_move, fullmove_number,
                         bot_name if bot_color is not None else None)


# ----- keep going: chain route and activity calendar -----------------------------

class StationState(StrEnum):
    SOLVED = "solved"
    REVEALED = "revealed"
    SKIPPED = "skipped"
    OPEN = "open"


@dataclass(frozen=True, slots=True)
class RouteStation:
    number: int
    state: StationState
    current: bool


@dataclass(frozen=True, slots=True)
class ChainRoute:
    chain_id: str
    name_key: str
    total: int
    finished: int
    next_number: int | None
    stations: tuple[RouteStation, ...]


_DONE = {AttemptStatus.SOLVED: StationState.SOLVED, AttemptStatus.REVEALED: StationState.REVEALED}


def chain_route(chain: TrainingChain, checkpoint: TrainingCheckpoint | None, *, window: int = 5) -> ChainRoute:
    """Project a saved chain run onto at most ``window`` stations around the next task."""
    if window < 1:
        raise ValueError("A route needs at least one station.")
    states: dict[int, StationState] = {}
    if checkpoint is not None:
        if checkpoint.chain_id != chain.chain_id:
            raise ValueError("Checkpoint belongs to another chain.")
        index = {key: number for number, key in enumerate(chain.tasks)}
        for attempt in checkpoint.attempts:
            position = index.get(attempt.key)
            if position is not None:
                states[position] = _DONE.get(attempt.status, StationState.SKIPPED)
    total = len(chain.tasks)
    finished = len(states)
    next_index = next((number for number in range(total) if number not in states), None)
    anchor = next_index if next_index is not None else total - 1
    count = min(total, window)
    start = max(0, min(anchor - count // 2, total - count))
    stations = tuple(
        RouteStation(position + 1, states.get(position, StationState.OPEN), position == next_index)
        for position in range(start, start + count)
    )
    return ChainRoute(chain.chain_id, chain.name_key, total, finished,
                      next_index + 1 if next_index is not None else None, stations)


@dataclass(frozen=True, slots=True)
class ActivityDay:
    day: date
    attempts: int
    games: int

    @property
    def total(self) -> int:
        return self.attempts + self.games


@dataclass(frozen=True, slots=True)
class ActivityCalendar:
    """Monday-first weeks; ``None`` marks days after ``today``."""

    weeks: tuple[tuple[ActivityDay | None, ...], ...]
    today: date
    active_days: int
    attempts: int
    games: int

    @property
    def empty(self) -> bool:
        return self.active_days == 0


def _local_day(moment: datetime, zone: tzinfo | None) -> date:
    if moment.utcoffset() is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(zone).date() if zone is not None else moment.astimezone().date()


def parse_timestamp(text: str | None) -> datetime | None:
    """Read the ISO timestamps the storage layer writes; naive values are UTC."""
    if not text:
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.utcoffset() is not None else moment.replace(tzinfo=timezone.utc)


def activity_calendar(
    attempts: Iterable[TrainingAttempt],
    game_times: Iterable[datetime | None],
    *,
    today: date,
    zone: tzinfo | None = None,
    weeks: int = CALENDAR_WEEKS,
) -> ActivityCalendar:
    """Count real puzzle attempts and saved games per local day.

    Started attempts are running checkpoints, not activity yet; they are
    skipped so a crash cannot paint a day.
    """
    if type(weeks) is not int or not 1 <= weeks <= 53:
        raise ValueError("Invalid calendar length.")
    first = today - timedelta(days=today.weekday() + 7 * (weeks - 1))
    attempt_days = Counter(
        _local_day(attempt.recorded_at, zone) for attempt in attempts
        if attempt.status is not AttemptStatus.STARTED
    )
    game_days = Counter(_local_day(moment, zone) for moment in game_times if moment is not None)
    columns = []
    seen_attempts = seen_games = active = 0
    for week in range(weeks):
        column = []
        for weekday in range(7):
            day = first + timedelta(days=7 * week + weekday)
            if day > today:
                column.append(None)
                continue
            entry = ActivityDay(day, attempt_days.get(day, 0), game_days.get(day, 0))
            seen_attempts += entry.attempts
            seen_games += entry.games
            active += entry.total > 0
            column.append(entry)
        columns.append(tuple(column))
    return ActivityCalendar(tuple(columns), today, active, seen_attempts, seen_games)


def intensity(count: int) -> int:
    """Four fixed steps, so a single puzzle is visible and nothing is scaled to look busy."""
    if count <= 0:
        return 0
    if count == 1:
        return 1
    return 2 if count <= 4 else 3


# ----- find again: recent entries ------------------------------------------------

class RecentKind(StrEnum):
    GAME = "game"
    ANALYSIS = "analysis"
    STUDY = "study"
    POSITION = "position"
    REPERTOIRE = "repertoire"


@dataclass(frozen=True, slots=True)
class RecentEntry:
    kind: RecentKind
    item_id: str
    title: str
    detail: str
    when: datetime | None
    revision: int | None = None  # library revision for the shared LIBRARY_OPEN check


def recent_entries(
    games: Sequence[object] = (),
    analyses: Sequence[object] = (),
    studies: Sequence[object] = (),
    positions: Sequence[object] = (),
    repertoires: Sequence[object] = (),
    *,
    limit: int = RECENT_LIMIT,
) -> tuple[RecentEntry, ...]:
    """Merge the newest stored items of each kind, newest first.

    Inputs are the storage summaries (``GameSummary``, ``AnalysisReportSummary``,
    ``StudyLibrarySummary``, ``SavedPosition``, ``RepertoireSummary``). Titles
    stay raw data; the UI adds localized labels. Repertoires joined the list in
    V0.5.0 (ADR-008, E4) so the start page covers every kind the retired
    overview dialog listed.
    """
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Invalid recent limit.")
    entries: list[RecentEntry] = []
    for game in games:
        players = " – ".join(name for name in (game.white, game.black) if name)
        entries.append(RecentEntry(RecentKind.GAME, str(game.id), players, game.result,
                                   parse_timestamp(game.created_utc)))
    for report in analyses:
        entries.append(RecentEntry(RecentKind.ANALYSIS, report.run_id, str(report.source_game_id),
                                   report.engine_name, parse_timestamp(report.created_utc)))
    for study in studies:
        entries.append(RecentEntry(RecentKind.STUDY, study.study_id, study.title, str(study.game_count),
                                   parse_timestamp(study.modified_at), getattr(study, "revision", None)))
    for position in positions:
        entries.append(RecentEntry(RecentKind.POSITION, position.position_id, position.title, "",
                                   parse_timestamp(position.modified_utc), getattr(position, "revision", None)))
    for repertoire in repertoires:
        entries.append(RecentEntry(RecentKind.REPERTOIRE, repertoire.repertoire_id, repertoire.title,
                                   repertoire.color.value, parse_timestamp(repertoire.modified_at),
                                   repertoire.revision))
    floor = datetime.min.replace(tzinfo=timezone.utc)
    entries.sort(key=lambda entry: entry.when or floor, reverse=True)
    return tuple(entries[:limit])
