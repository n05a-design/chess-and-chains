"""Resolve pinned training tasks across profile and installed pack sources.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from ..puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
from ..puzzles.training import PuzzleKey, PuzzleSource, TrainingTask, demo_chain_catalog
from ..storage.database import Database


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
