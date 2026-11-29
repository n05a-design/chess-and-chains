"""Unified Library query and capability contracts (F25.5).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from hashlib import sha256
import json
import unicodedata

from pathlib import Path

from ..chess.openings import RepertoireGraph
from ..chess.study_pgn import export_study_pgn
from ..storage.database import Database, SessionConflict
from ..storage.exchange import write_atomic_export, write_fen_file


class LibraryAction(StrEnum):
    EDIT_METADATA = "edit_metadata"
    DUPLICATE = "duplicate"
    FAVORITE = "favorite"
    ARCHIVE = "archive"
    DELETE = "delete"
    EXPORT = "export"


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

    def allows(self, action: LibraryAction) -> bool:
        return getattr(self, f"can_{action.value}")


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
    snapshot: str | None = None

    def __post_init__(self) -> None:
        if not self.kinds:
            raise ValueError("LibraryQuery requires at least one kind.")
        if self.sort_by not in ("date_desc", "title_asc"):
            raise ValueError("Unsupported library sort order.")
        if type(self.limit) is not int or not 1 <= self.limit <= 200:
            raise ValueError("LibraryQuery limit must be 1..200.")
        if type(self.offset) is not int or self.offset < 0:
            raise ValueError("LibraryQuery offset must be >= 0.")
        if self.snapshot is not None and (
            not isinstance(self.snapshot, str) or len(self.snapshot) != 64
            or any(char not in "0123456789abcdef" for char in self.snapshot)
        ):
            raise ValueError("Invalid library snapshot.")
        if not isinstance(self.text, str) or len(self.text) > 120:
            raise ValueError("LibraryQuery text exceeds 120 characters.")


@dataclass(frozen=True, slots=True)
class LibraryPage:
    entries: tuple[LibraryEntry, ...]
    total_count: int
    limit: int
    offset: int
    has_more: bool
    query: LibraryQuery
    snapshot: str


def _matches_literal(needle: str, *haystacks: str) -> bool:
    if not needle:
        return True
    folded = unicodedata.normalize("NFC", needle).casefold()
    return any(folded in unicodedata.normalize("NFC", text or "").casefold() for text in haystacks)


def query_unified_library(db: Database, query: LibraryQuery | None = None) -> LibraryPage:
    """Query games, studies, positions, and repertoires through one paginated projection."""
    q = query or LibraryQuery()
    entries: list[LibraryEntry] = []

    if LibraryKind.GAME in q.kinds:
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
        for study in db.studies.summaries(archived=q.include_archived, favorites=q.favorites_only, limit=None):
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
                    capabilities=LibraryCapabilities(True, True, True, True, True, True, bool(study.game_count)),
                )
            )

    if LibraryKind.POSITION in q.kinds and not q.favorites_only:
        for pos in db.saved_positions(include_archived=q.include_archived, limit=None):
            if not _matches_literal(q.text, pos.title, pos.note, pos.source):
                continue
            valid = pos.draft.validate().valid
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
        for rep in db.repertoires.summaries(archived=q.include_archived, limit=None):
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

    signature = (
        tuple(kind.value for kind in q.kinds), q.text, q.favorites_only, q.include_archived, q.sort_by,
        [(entry.ref.kind.value, entry.ref.entity_id, entry.revision, entry.title, entry.subtitle,
          entry.sort_timestamp, entry.favorite, entry.archived) for entry in entries],
    )
    snapshot = sha256(json.dumps(signature, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    if q.snapshot is not None and q.snapshot != snapshot:
        raise SessionConflict("Library results changed. Refresh the search before opening another page.")
    total = len(entries)
    sliced = tuple(entries[q.offset : q.offset + q.limit])
    return LibraryPage(
        entries=sliced,
        total_count=total,
        limit=q.limit,
        offset=q.offset,
        has_more=(q.offset + len(sliced)) < total,
        query=q,
        snapshot=snapshot,
    )


def require_library_revision(expected: int | None, actual: int) -> None:
    if expected is not None and expected != actual:
        raise SessionConflict("Library entry changed. Refresh the selection before continuing.")


def library_metadata(db: Database, entry: LibraryEntry) -> tuple[str, str]:
    target = _library_target(db, entry)
    if entry.ref.kind is LibraryKind.POSITION:
        return target.title, target.note
    if entry.ref.kind is LibraryKind.REPERTOIRE:
        return target.metadata.title, target.metadata.description
    if entry.ref.kind is LibraryKind.STUDY:
        return target.title, target.description
    raise ValueError("Games use archive labels.")


def _library_target(db: Database, entry: LibraryEntry):
    ref = entry.ref
    if ref.kind is LibraryKind.STUDY:
        study = db.studies.get(ref.entity_id)
        require_library_revision(entry.revision, study.revision)
        return study
    if ref.kind is LibraryKind.POSITION:
        position = db.load_position(ref.entity_id)
        if position is None:
            raise KeyError("Saved position no longer exists.")
        require_library_revision(entry.revision, position.revision)
        return position
    if ref.kind is LibraryKind.REPERTOIRE:
        repertoire = db.repertoires.load(ref.entity_id)
        require_library_revision(entry.revision, repertoire.metadata.revision)
        return repertoire
    labels = db.archive_labels(int(ref.entity_id))
    if entry.favorite != labels.favorite:
        raise SessionConflict("Archive labels changed. Refresh before editing.")
    return labels


def apply_library_action(
    db: Database, entry: LibraryEntry, action: LibraryAction, *,
    title: str = "", note: str = "", destination: Path | None = None,
) -> None:
    if not entry.capabilities.allows(action):
        raise ValueError("This library action is unavailable for the selected entry.")
    if action is LibraryAction.EXPORT and destination is None:
        raise ValueError("Choose an export file.")
    target = _library_target(db, entry)
    kind, entity_id = entry.ref.kind, entry.ref.entity_id
    if kind is LibraryKind.STUDY:
        if action is LibraryAction.EDIT_METADATA:
            db.studies.update(target, title=title.strip(), description=note)
        elif action is LibraryAction.DUPLICATE:
            db.studies.duplicate(target, title)
        elif action is LibraryAction.FAVORITE:
            db.studies.update(target, favorite=not target.favorite)
        elif action is LibraryAction.ARCHIVE:
            db.studies.update(target, archived=not target.archived)
        elif action is LibraryAction.DELETE:
            db.studies.delete(target)
        elif action is LibraryAction.EXPORT:
            games = tuple(db.studies.load_game(game.game_id) for game in db.studies.games(entity_id))
            require_library_revision(entry.revision, db.studies.get(entity_id).revision)
            write_atomic_export(destination, export_study_pgn(games).encode())
    elif kind is LibraryKind.POSITION:
        if action is LibraryAction.DELETE:
            db.delete_position(target)
        elif action is LibraryAction.EXPORT:
            write_fen_file(target.draft.board_state(), destination)
        else:
            edit = action is LibraryAction.EDIT_METADATA
            copy = action is LibraryAction.DUPLICATE
            db.save_position(
                target.draft, title=title.strip() if edit or copy else target.title,
                note=note if edit else target.note, source=target.source,
                archived=False if copy else not target.archived if action is LibraryAction.ARCHIVE else target.archived,
                existing=None if copy else target,
            )
    elif kind is LibraryKind.REPERTOIRE:
        if action is LibraryAction.EDIT_METADATA:
            db.repertoires.save(RepertoireGraph(replace(target.metadata, title=title.strip(), description=note),
                                               target.edges))
        elif action is LibraryAction.DUPLICATE:
            db.repertoires.duplicate(entity_id, title, expected_revision=target.metadata.revision)
        elif action is LibraryAction.ARCHIVE:
            db.repertoires.archive(target, not target.metadata.archived)
        elif action is LibraryAction.DELETE:
            db.repertoires.delete(target)
        elif action is LibraryAction.EXPORT:
            write_atomic_export(destination, target.export_pgn().encode())
    else:
        game_id = int(entity_id)
        if action is LibraryAction.FAVORITE:
            db.set_archive_labels(game_id, favorite=not target.favorite, tags=target.tags, expected=target)
        elif action is LibraryAction.DELETE:
            db.delete_game(game_id)
        elif action is LibraryAction.EXPORT:
            db.export_pgn_file(game_id, destination)
        else:
            raise ValueError("Games use archive labels.")
