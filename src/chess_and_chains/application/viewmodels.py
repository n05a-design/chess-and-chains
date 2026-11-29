"""Consolidated Tk-free ViewModels and Dashboard projections (F25.2).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum

from ..application.learning_analytics import LearningStatistics, ReviewSummary, learning_statistics, review_summary
from ..puzzles.training import PuzzleKey
from ..storage.database import Database


class ViewStatus(StrEnum):
    READY = "ready"
    LOADING = "loading"
    EMPTY = "empty"
    UNAVAILABLE = "unavailable"
    BLOCKED = "blocked"
    STALE = "stale"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class StatusNotice:
    status: ViewStatus
    reason_code: str
    message_key: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class ActionState:
    command_id: str
    enabled: bool
    label_key: str
    reason_code: str = ""
    message_key: str = ""


@dataclass(frozen=True, slots=True)
class JobView:
    job_id: str
    kind: str
    entity_id: str | None
    generation: int
    status: ViewStatus
    progress_ratio: float | None = None
    message_key: str = ""


@dataclass(frozen=True, slots=True)
class DashboardItem:
    item_id: str
    title: str
    subtitle: str
    kind: str
    revision: int | None = None


@dataclass(frozen=True, slots=True)
class DashboardSection:
    kind: str
    title_key: str
    items: tuple[DashboardItem, ...]
    total_count: int
    status: ViewStatus


@dataclass(frozen=True, slots=True)
class DashboardView:
    profile_id: str
    active_game_label: str | None
    due_review_count: int
    recent_games: DashboardSection
    recent_studies: DashboardSection
    recent_positions: DashboardSection
    recent_repertoires: DashboardSection
    learning: LearningStatistics
    reviews: ReviewSummary
    notices: tuple[StatusNotice, ...]
    generated_at: datetime


def build_dashboard_view(
    db: Database,
    *,
    profile_id: str = "local",
    as_of: datetime | None = None,
    active_game_label: str | None = None,
    available_keys: set[PuzzleKey] | None = None,
    limit_per_section: int = 5,
    resource_notices: tuple[StatusNotice, ...] = (),
) -> DashboardView:
    """Build a read-only DashboardView without mutating DB or starting UCI."""
    if type(limit_per_section) is not int or not 1 <= limit_per_section <= 20:
        raise ValueError("Invalid dashboard section limit.")
    now = as_of if as_of is not None else datetime.now(timezone.utc)
    if now.utcoffset() is None:
        now = now.replace(tzinfo=timezone.utc)

    game_count, study_count, position_count, repertoire_count = db.dashboard_counts()
    games = db.game_summaries(limit=limit_per_section)
    game_items = tuple(
        DashboardItem(
            item_id=str(g.id),
            title=f"#{g.id} · {g.white} - {g.black}",
            subtitle=g.result,
            kind="game",
        )
        for g in games
    )
    studies = db.studies.summaries(limit=limit_per_section)
    study_items = tuple(
        DashboardItem(
            item_id=s.study_id,
            title=s.title,
            subtitle=f"{s.game_count} games · {s.node_count} nodes",
            kind="study",
            revision=s.revision,
        )
        for s in studies
    )
    positions = db.saved_positions(limit=limit_per_section)
    position_items = tuple(
        DashboardItem(
            item_id=p.position_id,
            title=p.title or p.position_id[:8],
            subtitle="valid" if p.draft.validate().valid else "draft",
            kind="position",
            revision=p.revision,
        )
        for p in positions
    )
    repertoires = db.repertoires.summaries(limit=limit_per_section)
    rep_items = tuple(
        DashboardItem(
            item_id=r.repertoire_id,
            title=r.title,
            subtitle=f"{r.color.value} · {r.edge_count} edges",
            kind="repertoire",
            revision=r.revision,
        )
        for r in repertoires
    )

    attempts = db.training_attempts()
    stats = learning_statistics(attempts)
    rev = review_summary(attempts, now=now, available=available_keys)

    notices = list(resource_notices)
    if not (game_items or study_items or position_items or rep_items):
        notices.append(StatusNotice(ViewStatus.EMPTY, "empty-profile", "dashboard.empty"))
    if rev.unavailable:
        notices.append(
            StatusNotice(
                ViewStatus.UNAVAILABLE,
                "missing-pack-tasks",
                "dashboard.unavailable_tasks",
                f"{len(rev.unavailable)} tasks unavailable",
            )
        )

    return DashboardView(
        profile_id=profile_id,
        active_game_label=active_game_label,
        due_review_count=len(rev.now),
        recent_games=DashboardSection(
            "game", "library.games", game_items, game_count,
            ViewStatus.READY if game_items else ViewStatus.EMPTY,
        ),
        recent_studies=DashboardSection(
            "study", "study.title", study_items, study_count,
            ViewStatus.READY if study_items else ViewStatus.EMPTY,
        ),
        recent_positions=DashboardSection(
            "position", "editor.title", position_items, position_count,
            ViewStatus.READY if position_items else ViewStatus.EMPTY,
        ),
        recent_repertoires=DashboardSection(
            "repertoire", "opening.repertoire_menu", rep_items, repertoire_count,
            ViewStatus.READY if rep_items else ViewStatus.EMPTY,
        ),
        learning=stats,
        reviews=rev,
        notices=tuple(notices),
        generated_at=now,
    )
