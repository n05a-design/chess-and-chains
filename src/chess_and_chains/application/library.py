"""Unified Library query and capability contracts (F25.5).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from ..storage.database import Database


class LibraryKind(StrEnum):
    GAME = "game"
    STUDY = "study"
    POSITION = "position"
    REPERTOIRE = "repertoire"


@dataclass(frozen=True, slots=True, order=True)
class LibraryRef:
    kind: LibraryKind
    entity_id: str

    def __post_init__(self) -> None:
        if not self.entity_id or len(self.entity_id) > 256 or "\x00" in self.entity_id:
            raise ValueError("Invalid library reference ID.")


@dataclass(frozen=True, slots=True)
class LibraryCapabilities:
    can_open: bool
    can_edit_metadata: bool
    can_duplicate: bool
    can_favorite: bool
    can_archive: bool
    can_delete: bool
    can_export: bool


@dataclass(frozen=True, slots=True)
class LibraryEntry:
    ref: LibraryRef
    title: str
    subtitle: str
    sort_timestamp: str
    timestamp_kind: str
    favorite: bool
    archived: bool
    revision: int | None
    capabilities: LibraryCapabilities
    status_tag: str = "ready"


@dataclass(frozen=True, slots=True)
class LibraryQuery:
    kinds: tuple[LibraryKind, ...] = tuple(LibraryKind)
    text: str = ""
    favorites_only: bool = False
    include_archived: bool = False
    sort_by: str = "date_desc"
    limit: int = 50
    offset: int = 0

    def __post_init__(self) -> None:
        if not self.kinds:
            raise ValueError("LibraryQuery requires at least one kind.")
        if self.sort_by not in ("date_desc", "title_asc"):
            raise ValueError("Unsupported library sort order.")
        if type(self.limit) is not int or not 1 <= self.limit <= 200:
            raise ValueError("LibraryQuery limit must be 1..200.")
        if type(self.offset) is not int or self.offset < 0:
            raise ValueError("LibraryQuery offset must be >= 0.")
        if len(self.text) > 120:
            raise ValueError("LibraryQuery text exceeds 120 characters.")


@dataclass(frozen=True, slots=True)
class LibraryPage:
    entries: tuple[LibraryEntry, ...]
    total_count: int
    limit: int
    offset: int
    has_more: bool
    query: LibraryQuery


def _matches_literal(needle: str, *haystacks: str) -> bool:
    if not needle:
        return True
    folded = needle.casefold()
    return any(folded in (text or "").casefold() for text in haystacks)


def query_unified_library(db: Database, query: LibraryQuery | None = None) -> LibraryPage:
    """Query games, studies, positions, and repertoires through one paginated projection."""
    q = query or LibraryQuery()
    entries: list[LibraryEntry] = []

    if LibraryKind.GAME in q.kinds and not q.include_archived:
        for game in db.game_summaries():
            if q.favorites_only and not game.favorite:
                continue
            title = f"{game.white} - {game.black}".strip(" -") or f"Game #{game.id}"
            if not _matches_literal(q.text, title, game.event, game.result):
                continue
            entries.append(
                LibraryEntry(
                    ref=LibraryRef(LibraryKind.GAME, str(game.id)),
                    title=title,
                    subtitle=f"{game.event} · {game.result}".strip(" ·"),
                    sort_timestamp=game.created_utc,
                    timestamp_kind="played",
                    favorite=game.favorite,
                    archived=False,
                    revision=None,
                    capabilities=LibraryCapabilities(True, True, False, True, False, True, True),
                )
            )

    if LibraryKind.STUDY in q.kinds:
        for study in db.studies.summaries(archived=q.include_archived, favorites=q.favorites_only, limit=200):
            if not _matches_literal(q.text, study.title, study.description, *study.tags):
                continue
            entries.append(
                LibraryEntry(
                    ref=LibraryRef(LibraryKind.STUDY, study.study_id),
                    title=study.title,
                    subtitle=f"{study.game_count} games · {study.node_count} nodes",
                    sort_timestamp=study.modified_at,
                    timestamp_kind="modified",
                    favorite=study.favorite,
                    archived=study.archived,
                    revision=study.revision,
                    capabilities=LibraryCapabilities(True, True, True, True, True, True, True),
                )
            )

    if LibraryKind.POSITION in q.kinds and not q.favorites_only:
        for pos in db.saved_positions(include_archived=q.include_archived):
            valid = pos.draft.validate().valid
            if not _matches_literal(q.text, pos.title, pos.note, pos.source):
                continue
            entries.append(
                LibraryEntry(
                    ref=LibraryRef(LibraryKind.POSITION, pos.position_id),
                    title=pos.title or pos.position_id[:8],
                    subtitle=f"{'valid' if valid else 'draft'} · {pos.source or 'local'}",
                    sort_timestamp=pos.modified_utc,
                    timestamp_kind="modified",
                    favorite=False,
                    archived=pos.archived,
                    revision=pos.revision,
                    capabilities=LibraryCapabilities(True, True, True, False, True, True, valid),
                    status_tag="ready" if valid else "draft",
                )
            )

    if LibraryKind.REPERTOIRE in q.kinds and not q.favorites_only:
        for rep in db.repertoires.summaries(archived=q.include_archived, limit=200):
            if not _matches_literal(q.text, rep.title, rep.color.value):
                continue
            entries.append(
                LibraryEntry(
                    ref=LibraryRef(LibraryKind.REPERTOIRE, rep.repertoire_id),
                    title=rep.title,
                    subtitle=f"{rep.color.value} · {rep.edge_count} edges",
                    sort_timestamp=rep.modified_at,
                    timestamp_kind="modified",
                    favorite=False,
                    archived=rep.archived,
                    revision=rep.revision,
                    capabilities=LibraryCapabilities(True, True, True, False, True, True, True),
                )
            )

    if q.sort_by == "title_asc":
        entries.sort(key=lambda item: (item.title.casefold(), item.ref.kind.value, item.ref.entity_id))
    else:
        entries.sort(key=lambda item: (item.sort_timestamp, item.ref.kind.value, item.ref.entity_id), reverse=True)

    total = len(entries)
    sliced = tuple(entries[q.offset : q.offset + q.limit])
    return LibraryPage(
        entries=sliced,
        total_count=total,
        limit=q.limit,
        offset=q.offset,
        has_more=(q.offset + len(sliced)) < total,
        query=q,
    )
