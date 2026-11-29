"""Personal opening repertoire storage and local explorer queries.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
import json
import sqlite3
from uuid import UUID, uuid4

from ..chess import ChessGame, Color, Move, parse_fen, to_fen
from ..chess.openings import (
    MAX_REPERTOIRE_EDGES,
    OpeningObservation,
    OpeningSourceKind,
    RepertoireEdge,
    RepertoireGraph,
    RepertoireMetadata,
    RepertoireRole,
    RepertoireSummary,
)
from ..chess.studies import StudyGame


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class RepertoireConflict(ValueError):
    """A repertoire changed since the caller loaded its revision."""


class RepertoireRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    @contextmanager
    def _transaction(self):
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._conn.execute("COMMIT")
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise

    def summaries(
        self,
        *,
        archived: bool = False,
        color: Color | None = None,
        limit: int | None = 100,
        selected_id: str | None = None,
    ) -> tuple[RepertoireSummary, ...]:
        if limit is not None and (type(limit) is not int or not 1 <= limit <= 200):
            raise ValueError("Invalid repertoire list limit.")
        color_filter = color.value if color is not None else ""
        rows = self._conn.execute(
            "SELECT r.repertoire_id, r.title, r.color, r.revision, r.archived, r.modified_at, "
            "(SELECT COUNT(*) FROM repertoire_edges e WHERE e.repertoire_id = r.repertoire_id), "
            "(SELECT COUNT(DISTINCT e.from_key) FROM repertoire_edges e WHERE e.repertoire_id = r.repertoire_id) "
            "FROM repertoires r "
            "WHERE (? OR NOT r.archived OR r.repertoire_id = ?) AND (? = '' OR r.color = ?) "
            "ORDER BY (r.repertoire_id = ?) DESC, r.modified_at DESC, r.repertoire_id LIMIT ?",
            (archived, selected_id, color_filter, color_filter, selected_id, -1 if limit is None else limit),
        )
        return tuple(
            RepertoireSummary(
                repertoire_id=row[0],
                title=row[1],
                color=Color(row[2]),
                edge_count=row[6],
                position_count=row[7],
                revision=row[3],
                archived=bool(row[4]),
                modified_at=row[5],
            )
            for row in rows
        )

    def create(
        self,
        title: str,
        color: Color,
        *,
        description: str = "",
        root_fen: str | None = None,
    ) -> RepertoireGraph:
        fen = to_fen(parse_fen(root_fen)) if root_fen is not None else to_fen(ChessGame().initial_state)
        metadata = RepertoireMetadata(
            repertoire_id=str(uuid4()),
            title=title.strip(),
            color=color,
            description=description,
            root_fen=fen,
            revision=1,
            archived=False,
            modified_at=_now(),
        )
        with self._transaction():
            self._conn.execute(
                "INSERT INTO repertoires(repertoire_id, title, color, description, root_fen, revision, archived, modified_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    metadata.repertoire_id,
                    metadata.title,
                    metadata.color.value,
                    metadata.description,
                    metadata.root_fen,
                    metadata.revision,
                    int(metadata.archived),
                    metadata.modified_at,
                ),
            )
        return RepertoireGraph(metadata)

    def load(self, repertoire_id: str) -> RepertoireGraph:
        str(UUID(repertoire_id))
        row = self._conn.execute(
            "SELECT repertoire_id, title, color, description, root_fen, revision, archived, modified_at "
            "FROM repertoires WHERE repertoire_id = ?",
            (repertoire_id,),
        ).fetchone()
        if row is None:
            raise KeyError("Repertoire not found.")
        metadata = RepertoireMetadata(
            repertoire_id=row[0],
            title=row[1],
            color=Color(row[2]),
            description=row[3],
            root_fen=row[4],
            revision=row[5],
            archived=bool(row[6]),
            modified_at=row[7],
        )
        edge_rows = self._conn.execute(
            "SELECT edge_id, from_key, move_uci, to_key, role, priority, note, source_ref "
            "FROM repertoire_edges WHERE repertoire_id = ? ORDER BY priority, edge_id LIMIT ?",
            (repertoire_id, MAX_REPERTOIRE_EDGES + 1),
        ).fetchall()
        if len(edge_rows) > MAX_REPERTOIRE_EDGES:
            raise ValueError("Repertoire edge limit exceeded.")
        edges = tuple(
            RepertoireEdge(
                edge_id=item[0],
                from_key=item[1],
                move_uci=item[2],
                to_key=item[3],
                role=RepertoireRole(item[4]),
                priority=item[5],
                note=item[6],
                source_ref=item[7],
            )
            for item in edge_rows
        )
        return RepertoireGraph(metadata, edges)

    def save(self, graph: RepertoireGraph) -> RepertoireGraph:
        metadata = replace(
            graph.metadata,
            revision=graph.metadata.revision + 1,
            modified_at=_now(),
        )
        with self._transaction():
            cursor = self._conn.execute(
                "UPDATE repertoires SET title = ?, description = ?, archived = ?, revision = ?, modified_at = ? "
                "WHERE repertoire_id = ? AND revision = ?",
                (
                    metadata.title,
                    metadata.description,
                    int(metadata.archived),
                    metadata.revision,
                    metadata.modified_at,
                    metadata.repertoire_id,
                    graph.metadata.revision,
                ),
            )
            if cursor.rowcount != 1:
                raise RepertoireConflict("Repertoire changed or was deleted.")
            self._conn.execute("DELETE FROM repertoire_edges WHERE repertoire_id = ?", (metadata.repertoire_id,))
            self._conn.executemany(
                "INSERT INTO repertoire_edges(edge_id, repertoire_id, from_key, move_uci, to_key, role, priority, note, source_ref) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        edge.edge_id,
                        metadata.repertoire_id,
                        edge.from_key,
                        edge.move_uci,
                        edge.to_key,
                        edge.role.value,
                        edge.priority,
                        edge.note,
                        edge.source_ref,
                    )
                    for edge in graph.edges
                ],
            )
        return RepertoireGraph(metadata, graph.edges)

    def duplicate(self, repertoire_id: str, title: str | None = None, *,
                  expected_revision: int | None = None) -> RepertoireGraph:
        original = self.load(repertoire_id)
        new_id = str(uuid4())
        metadata = replace(
            original.metadata,
            repertoire_id=new_id,
            title=(title or f"{original.metadata.title} (Copy)")[:120],
            revision=1,
            archived=False,
            modified_at=_now(),
        )
        edges = tuple(replace(edge, edge_id=str(uuid4())) for edge in original.edges)
        with self._transaction():
            revision = original.metadata.revision if expected_revision is None else expected_revision
            if self._conn.execute(
                "SELECT 1 FROM repertoires WHERE repertoire_id=? AND revision=?", (repertoire_id, revision)
            ).fetchone() is None or revision != original.metadata.revision:
                raise RepertoireConflict("Repertoire changed before duplication.")
            self._conn.execute(
                "INSERT INTO repertoires(repertoire_id, title, color, description, root_fen, revision, archived, modified_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    metadata.repertoire_id,
                    metadata.title,
                    metadata.color.value,
                    metadata.description,
                    metadata.root_fen,
                    metadata.revision,
                    int(metadata.archived),
                    metadata.modified_at,
                ),
            )
            self._conn.executemany(
                "INSERT INTO repertoire_edges(edge_id, repertoire_id, from_key, move_uci, to_key, role, priority, note, source_ref) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        edge.edge_id,
                        metadata.repertoire_id,
                        edge.from_key,
                        edge.move_uci,
                        edge.to_key,
                        edge.role.value,
                        edge.priority,
                        edge.note,
                        edge.source_ref,
                    )
                    for edge in edges
                ],
            )
        return RepertoireGraph(metadata, edges)

    def archive(self, graph: RepertoireGraph, archived: bool = True) -> RepertoireGraph:
        updated = RepertoireGraph(replace(graph.metadata, archived=archived), graph.edges)
        return self.save(updated)

    def delete(self, graph: RepertoireGraph) -> None:
        with self._transaction():
            cursor = self._conn.execute(
                "DELETE FROM repertoires WHERE repertoire_id = ? AND revision = ?",
                (graph.metadata.repertoire_id, graph.metadata.revision),
            )
            if cursor.rowcount != 1:
                raise RepertoireConflict("Repertoire changed before deletion.")

    def validate_all(self) -> None:
        rows = self._conn.execute("SELECT repertoire_id FROM repertoires ORDER BY repertoire_id").fetchall()
        for (repertoire_id,) in rows:
            self.load(repertoire_id)

    def explorer_observations(
        self,
        *,
        studies_repo=None,
        max_games: int = 500,
        max_studies: int = 100,
    ) -> tuple[OpeningObservation, ...]:
        """Collect bounded observations from archived played games and study trees."""
        observations: list[OpeningObservation] = []
        game_rows = self._conn.execute(
            "SELECT id, initial_fen, moves_uci, result, pgn, created_utc FROM games "
            "ORDER BY id DESC LIMIT ?",
            (max_games,),
        ).fetchall()
        for game_id, initial_fen, moves_uci, result, pgn_text, created_utc in game_rows:
            moves = tuple(Move.from_uci(tok) for tok in moves_uci.split() if tok)
            tags = _parse_pgn_header_tags(pgn_text)
            white = dict(tags).get("White", "White")
            black = dict(tags).get("Black", "Black")
            observations.append(
                OpeningObservation(
                    source_kind=OpeningSourceKind.PLAYED,
                    source_id=f"game:{game_id}",
                    label=f"#{game_id} {white} - {black} ({result})",
                    initial_fen=initial_fen,
                    moves=moves,
                    result=result,
                    tags=tags,
                )
            )
        if studies_repo is not None:
            for study in studies_repo.summaries(archived=False, limit=max_studies):
                for game_summary in studies_repo.games(study.study_id):
                    study_game = studies_repo.load_game(game_summary.game_id)
                    observations.extend(_study_observations(study.title, study_game))
        return tuple(observations)


def _parse_pgn_header_tags(pgn_text: str) -> tuple[tuple[str, str], ...]:
    tags: list[tuple[str, str]] = []
    for line in pgn_text.splitlines():
        stripped = line.strip()
        if not stripped:
            break
        if stripped.startswith("[") and stripped.endswith("]") and ' "' in stripped:
            name, rest = stripped[1:-1].split(" ", 1)
            if rest.startswith('"') and rest.endswith('"'):
                tags.append((name, rest[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
    return tuple(tags)


def _study_observations(study_title: str, study_game: StudyGame) -> list[OpeningObservation]:
    """Extract mainline and distinct branch lines from a StudyGame without recursion."""
    observations: list[OpeningObservation] = []
    children = study_game.children()
    stack: list[tuple[str, tuple[Move, ...], bool]] = [(study_game.root.node_id, (), True)]
    while stack and len(observations) < 200:
        node_id, moves, is_mainline = stack.pop()
        kids = children.get(node_id, ())
        if not kids:
            if moves:
                observations.append(
                    OpeningObservation(
                        source_kind=OpeningSourceKind.STUDY_GAME if is_mainline else OpeningSourceKind.STUDY_VARIANT,
                        source_id=f"study:{study_game.game_id}:{node_id}",
                        label=f"{study_title} ({study_game.result})",
                        initial_fen=study_game.initial_fen,
                        moves=moves,
                        result="*",
                        tags=study_game.tags,
                    )
                )
            continue
        for idx, child in enumerate(reversed(kids)):
            assert child.move is not None
            child_is_main = is_mainline and (idx == len(kids) - 1)
            stack.append((child.node_id, (*moves, child.move), child_is_main))
    return observations
