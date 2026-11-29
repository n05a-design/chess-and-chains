"""Resolve pinned training tasks across profile and installed pack sources.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from random import Random

from ..puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
from ..puzzles.training import PuzzleKey, PuzzleSource, TrainingTask, demo_chain_catalog, summarize_attempts
from ..storage.database import Database
from .learning_analytics import LearningFilter, cohort_weakness_profile, learning_statistics, weakness_profile


class TrainingCatalog:
    def __init__(self, database: Database, packs: PackLibrary) -> None:
        self.database = database
        self.packs = packs

    def resolve(self, keys: Iterable[PuzzleKey]) -> dict[PuzzleKey, TrainingTask]:
        tasks: dict[PuzzleKey, TrainingTask] = {}
        packs: dict[str, list[PuzzleKey]] = defaultdict(list)
        for key in dict.fromkeys(keys):
            if key.source is PuzzleSource.PERSONAL:
                saved = self.database.personal_exercise(key)
                if saved is None or saved.archived:
                    raise ValueError(f"Personal exercise {key.puzzle_id} is unavailable.")
                tasks[key] = TrainingTask(key, saved.exercise)
            else:
                packs[key.pack_id].append(key)
        for pack_id, pack_keys in packs.items():
            if pack_id == DEMO_PACK_ID:
                demo = demo_chain_catalog(load_demo_pack())
                try:
                    tasks.update((key, demo[key]) for key in pack_keys)
                except KeyError as error:
                    raise ValueError(f"Training task is missing from the demo: {error}") from error
                continue
            catalog = self.packs.open_catalog(pack_id).catalog
            records = catalog.get_many(tuple(key.puzzle_id for key in pack_keys))
            for key in pack_keys:
                if key.puzzle_id not in records:
                    raise ValueError(f"Training task {key.puzzle_id} is missing from {pack_id}.")
                tasks[key] = TrainingTask(key, records[key.puzzle_id])
        return tasks


@dataclass(frozen=True, slots=True)
class QueueItem:
    key: PuzzleKey
    reason: str


@dataclass(frozen=True, slots=True)
class AdaptiveQueue:
    items: tuple[QueueItem, ...]
    as_of: datetime
    seed: int
    version: int = 1


def adaptive_queue(
    resolver: TrainingCatalog, *, as_of: datetime, seed: int = 0, limit: int = 10,
    pack_ids: tuple[str, ...] = (DEMO_PACK_ID,), include_personal: bool = True,
    theme: str | None = None, minimum_rating: int = 0, maximum_rating: int | None = None,
    review_only: bool = False, weakness_only: bool = False, quotas: tuple[int, int, int, int] = (4, 3, 2, 1),
) -> AdaptiveQueue:
    """Choose by ID first, with stable seed-based tie-breaking and source filters."""
    if (as_of.utcoffset() is None or not 1 <= limit <= 100 or len(quotas) != 4
            or any(type(quota) is not int or quota < 0 for quota in quotas)
            or (maximum_rating is not None and minimum_rating > maximum_rating)
            or type(seed) is not int or not 0 <= seed <= 2**63 - 1):
        raise ValueError("Invalid adaptive training filters or time.")
    history = tuple(item for item in resolver.database.training_attempts() if item.recorded_at <= as_of)
    progress = summarize_attempts(history)
    cohort_filter = LearningFilter(
        source=PuzzleSource.CATALOG,
        minimum_rating=minimum_rating if minimum_rating > 0 else None,
        maximum_rating=maximum_rating,
    )
    weaknesses_by_pack: dict[str, set[str]] = {}
    for cohort in cohort_weakness_profile(history, learning_filter=cohort_filter):
        if cohort.weakness.priority == "high":
            weaknesses_by_pack.setdefault(cohort.cohort.pack_id, set()).add(cohort.weakness.theme)
    personal_weaknesses = {
        item.weakness.theme for item in cohort_weakness_profile(
            history, learning_filter=LearningFilter(source=PuzzleSource.PERSONAL),
        ) if item.weakness.priority == "high"
    } if include_personal else set()
    selected: dict[PuzzleKey, QueueItem] = {}
    personal = {}
    if include_personal:
        for entry in resolver.database.personal_exercises(theme=theme):
            exercise = entry.exercise
            personal[PuzzleKey.personal(exercise.exercise_id, exercise.revision)] = exercise.themes

    def sample(candidates: Iterable[PuzzleKey]) -> list[PuzzleKey]:
        keys = sorted(set(candidates))
        Random(seed).shuffle(keys)
        return keys

    available = set(personal)
    new_catalog: list[PuzzleKey] = []
    weak_catalog: list[PuzzleKey] = []
    for pack_id in sorted(set(pack_ids)):
        weaknesses = weaknesses_by_pack.get(pack_id, set())
        relevant = {key.puzzle_id for key in progress if key.pack_id == pack_id}
        if pack_id == DEMO_PACK_ID:
            puzzles = load_demo_pack().puzzles
            ids = tuple(p.puzzle_id for p in puzzles if (theme is None or theme in p.themes)
                        and minimum_rating <= p.rating and (maximum_rating is None or p.rating <= maximum_rating))
            weak_ids = {p.puzzle_id for p in puzzles if set(p.themes).intersection(weaknesses)}
        else:
            catalog = resolver.packs.open_catalog(pack_id).catalog
            ids = catalog.select(minimum=minimum_rating, maximum=maximum_rating, theme=theme).ids
            weak_ids = set()
            for weakness in weaknesses if theme is None else [item for item in weaknesses if item == theme]:
                weak_ids.update(catalog.select(
                    minimum=minimum_rating, maximum=maximum_rating, theme=weakness,
                ).ids)
        available.update(PuzzleKey(pack_id, puzzle_id) for puzzle_id in relevant.intersection(ids))
        new_catalog.extend(PuzzleKey(pack_id, puzzle_id) for puzzle_id in ids if puzzle_id not in relevant)
        weak_catalog.extend(PuzzleKey(pack_id, puzzle_id) for puzzle_id in weak_ids.intersection(ids))

    due = sorted(
        (key for key in available if key in progress and progress[key].due_at <= as_of),
        key=lambda key: (key.source is not PuzzleSource.PERSONAL, progress[key].due_at,
                         -progress[key].last_attempt.mistakes, -progress[key].last_attempt.hints_used, key),
    )
    personal_new = sample(key for key in personal if key not in progress)
    high_priority = sample(
        key for key in (*weak_catalog, *(key for key, themes in personal.items() if set(themes).intersection(personal_weaknesses)))
        if key not in progress or progress[key].due_at <= as_of
    )
    new = sample(new_catalog)
    groups = ((due, "due"), (personal_new, "personal"), (high_priority, "weak-theme"), (new, "new"))

    def take(keys: list[PuzzleKey], reason: str, count: int) -> None:
        for key in keys:
            if count <= 0 or len(selected) >= limit:
                break
            if key not in selected:
                selected[key] = QueueItem(key, reason)
                count -= 1

    if review_only:
        take(due, "due", limit)
    elif weakness_only:
        take(high_priority, "weak-theme", limit)
    else:
        for (keys, reason), quota in zip(groups, quotas, strict=True):
            take(keys, reason, quota)
        for keys, reason in groups:
            take(keys, reason, limit)
    return AdaptiveQueue(tuple(selected.values()), as_of.astimezone(timezone.utc), seed)
