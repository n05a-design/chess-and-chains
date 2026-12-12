"""Study library inside the existing local profile database.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Callable
from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from uuid import UUID, uuid4

from ..chess import Move
from ..chess.position_identity import PositionPath
from ..chess.studies import MAX_STUDY_NODES, AnnotationAnchor, StudyAnnotation, StudyGame, StudyNode
from ..chess.study_pgn import MAX_ANNOTATION_BYTES, MAX_PGN_GAMES, MAX_PGN_NODES, study_content_key
from ..engines.analysis import AnalysisProgress, AnalysisResult, JobStatus, MAX_PLIES
from ..engines.analysis_report import decode_position, encode_position

MAX_STORED_NODE_BYTES = 512 * 1024
MAX_STUDY_ANALYSIS_BYTES = 256 * 1024


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class StudyConflict(ValueError):
    """A study changed since the caller loaded its revision."""


@dataclass(frozen=True, slots=True)
class StudyLibrarySummary:
    study_id: str
    title: str
    description: str
    tags: tuple[str, ...]
    favorite: bool
    archived: bool
    revision: int
    modified_at: str
    game_count: int = 0
    node_count: int = 0
    selected_game: str | None = None
    selected_node: str | None = None

    def __post_init__(self) -> None:
        if (str(UUID(self.study_id)) != self.study_id or not self.title.strip()
                or len(self.title) > 120 or len(self.description) > 4096
                or not isinstance(self.tags, tuple) or len(self.tags) > 32
                or any(not isinstance(tag, str) or not tag.strip() or len(tag) > 64 for tag in self.tags)
                or len(set(self.tags)) != len(self.tags)
                or any("\x00" in text for text in (self.title, self.description, *self.tags))
                or type(self.revision) is not int or self.revision < 1
                or datetime.fromisoformat(self.modified_at).utcoffset() is None
                or (self.selected_node is not None and self.selected_game is None)):
            raise ValueError("Invalid study metadata.")


@dataclass(frozen=True, slots=True)
class StudyGameSummary:
    game_id: str
    tags: tuple[tuple[str, str], ...]
    result: str
    node_count: int
    origin: str


@dataclass(frozen=True, slots=True)
class StudyGameSearchResult:
    study_id: str
    study_title: str
    game_id: str
    tags: tuple[tuple[str, str], ...]
    result: str
    node_count: int
    origin: str
    study_revision: int


@dataclass(frozen=True, slots=True)
class StoredStudyAnalysis:
    run_id: str
    node_id: str
    path_fingerprint: str
    saved_at: str
    result: AnalysisResult


class StudyRepository:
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

    @staticmethod
    def _metadata(row) -> StudyLibrarySummary:
        identity, title, description, tags, favorite, archived, revision, modified, selected_game, selected_node, games, nodes = row
        tags = json.loads(tags)
        if not isinstance(tags, list) or favorite not in (0, 1) or archived not in (0, 1):
            raise ValueError("Invalid study metadata.")
        return StudyLibrarySummary(identity, title, description, tuple(tags), bool(favorite), bool(archived),
                                   revision, modified, games, nodes, selected_game, selected_node)

    def _query(self, condition: str, parameters: tuple, limit: int | None) -> tuple[StudyLibrarySummary, ...]:
        rows = self._conn.execute(
            "SELECT s.*, (SELECT COUNT(*) FROM study_games g WHERE g.study_id = s.study_id), "
            "(SELECT COALESCE(SUM(g.node_count), 0) FROM study_games g WHERE g.study_id = s.study_id) "
            f"FROM studies s WHERE {condition} ORDER BY s.modified_at DESC, s.study_id LIMIT ?",
            (*parameters, -1 if limit is None else limit),
        )
        return tuple(self._metadata(row) for row in rows)

    def summaries(self, *, text: str = "", archived: bool = False, favorites: bool = False,
                  limit: int | None = 100) -> tuple[StudyLibrarySummary, ...]:
        if (limit is not None and (type(limit) is not int or not 1 <= limit <= 200)) or len(text) > 120:
            raise ValueError("Invalid study-library page.")
        return self._query(
            "(? OR NOT s.archived) AND (NOT ? OR s.favorite) "
            "AND (? = '' OR instr(lower(s.title), lower(?)) OR instr(lower(s.tags), lower(?)))",
            (archived, favorites, text, text, text), limit,
        )

    def search_games(
        self,
        *,
        study_id: str | None = None,
        text: str = "",
        tag_key: str | None = None,
        tag_value: str | None = None,
        result: str | None = None,
        include_archived: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[StudyGameSearchResult, ...]:
        """Search study games by metadata and PGN tags without loading study nodes."""
        if type(limit) is not int or not 1 <= limit <= 200 or type(offset) is not int or offset < 0:
            raise ValueError("Invalid study game search page.")
        if len(text) > 120:
            raise ValueError("Search text exceeds 120 characters.")
        if study_id is not None:
            str(UUID(study_id))
        rows = self._conn.execute(
            "SELECT g.study_id, s.title, s.description, s.tags, g.game_id, g.tags, g.result, g.node_count, g.origin, s.revision "
            "FROM study_games g JOIN studies s ON s.study_id = g.study_id "
            "WHERE (? OR NOT s.archived) AND (? IS NULL OR g.study_id = ?) AND (? IS NULL OR g.result = ?) "
            "ORDER BY s.modified_at DESC, g.study_id, g.ordinal, g.game_id",
            (include_archived, study_id, study_id, result, result),
        )
        needle = text.casefold()
        key_fold = tag_key.casefold() if tag_key else None
        val_fold = tag_value.casefold() if tag_value else None
        matches: list[StudyGameSearchResult] = []
        for s_id, s_title, description, study_tags, g_id, tags_raw, g_res, n_count, origin, revision in rows:
            tags = self._read_tags(tags_raw)
            if needle:
                haystack = (s_title, description, g_res, *json.loads(study_tags), *(v for _, v in tags))
                if not any(needle in item.casefold() for item in haystack):
                    continue
            if key_fold is not None or val_fold is not None:
                if not any(
                    (key_fold is None or k.casefold() == key_fold)
                    and (val_fold is None or val_fold in v.casefold())
                    for k, v in tags
                ):
                    continue
            if offset:
                offset -= 1
                continue
            matches.append(StudyGameSearchResult(s_id, s_title, g_id, tags, g_res, n_count, origin, revision))
            if len(matches) == limit:
                break
        return tuple(matches)

    def get(self, study_id: str) -> StudyLibrarySummary:
        rows = self._query("s.study_id = ?", (study_id,), 1)
        if not rows:
            raise StudyConflict("Study no longer exists.")
        return rows[0]

    def create(self, title: str, description: str = "", *, tags: tuple[str, ...] = ()) -> StudyLibrarySummary:
        entry = StudyLibrarySummary(str(uuid4()), title.strip(), description, tags, False, False, 1, _now())
        self._conn.execute("INSERT INTO studies VALUES (?, ?, ?, ?, 0, 0, ?, ?, NULL, NULL)",
                           (entry.study_id, entry.title, description, json.dumps(tags, ensure_ascii=False), entry.revision, entry.modified_at))
        return entry

    def update(self, old: StudyLibrarySummary, **changes) -> StudyLibrarySummary:
        updated = replace(old, revision=old.revision + 1, modified_at=_now(), **changes)
        count = self._conn.execute(
            "UPDATE studies SET title=?,description=?,tags=?,favorite=?,archived=?,revision=?,modified_at=? "
            "WHERE study_id=? AND revision=?",
            (updated.title, updated.description, json.dumps(updated.tags, ensure_ascii=False), int(updated.favorite), int(updated.archived),
             updated.revision, updated.modified_at, old.study_id, old.revision),
        ).rowcount
        if count != 1:
            raise StudyConflict("Study changed. Reopen it before editing.")
        return self.get(old.study_id)

    def _claim(self, study: StudyLibrarySummary) -> None:
        if self._conn.execute(
            "UPDATE studies SET revision = revision+1, modified_at=? WHERE study_id=? AND revision=?",
            (_now(), study.study_id, study.revision),
        ).rowcount != 1:
            raise StudyConflict("Study changed. Reopen it and retry the command.")

    def delete(self, old: StudyLibrarySummary) -> None:
        if self._conn.execute("DELETE FROM studies WHERE study_id=? AND revision=?",
                              (old.study_id, old.revision)).rowcount != 1:
            raise StudyConflict("Study changed. Reopen it before deleting.")

    def games(self, study_id: str) -> tuple[StudyGameSummary, ...]:
        rows = self._conn.execute(
            "SELECT game_id,tags,result,node_count,origin FROM study_games WHERE study_id=? ORDER BY ordinal",
            (study_id,),
        )
        return tuple(StudyGameSummary(identity, self._read_tags(tags), result, count, origin)
                     for identity, tags, result, count, origin in rows)

    def find_game(self, game_id: str) -> StudyGameSearchResult | None:
        """Resolve a study game to its containing library entry without loading its tree."""
        if not isinstance(game_id, str) or not game_id or len(game_id) > 128:
            raise ValueError("Invalid study game identity.")
        row = self._conn.execute(
            "SELECT g.study_id,s.title,g.game_id,g.tags,g.result,g.node_count,g.origin,s.revision "
            "FROM study_games g JOIN studies s ON s.study_id=g.study_id WHERE g.game_id=?",
            (game_id,),
        ).fetchone()
        if row is None:
            return None
        return StudyGameSearchResult(
            row[0], row[1], row[2], self._read_tags(row[3]), row[4], row[5], row[6], row[7],
        )

    @staticmethod
    def _read_tags(payload: str) -> tuple[tuple[str, str], ...]:
        if not isinstance(payload, str) or len(payload.encode()) > 2 * 1024 * 1024:
            raise ValueError("Invalid study tag size.")
        raw = json.loads(payload)
        if (not isinstance(raw, list) or len(raw) > 256 or any(
            not isinstance(pair, list) or len(pair) != 2 or not isinstance(pair[0], str) or not isinstance(pair[1], str)
            or not 1 <= len(pair[0]) <= 128 or len(pair[1].encode()) > 4096 for pair in raw
        )):
            raise ValueError("Invalid study tags.")
        return tuple(map(tuple, raw))

    @staticmethod
    def _notes(payload: str) -> tuple[StudyAnnotation, ...]:
        if not isinstance(payload, str) or len(payload.encode()) > MAX_STORED_NODE_BYTES:
            raise ValueError("Oversized study annotations.")
        raw = json.loads(payload)
        if not isinstance(raw, list) or len(raw) > 4096 or any(
            not isinstance(row, list) or len(row) != 3 for row in raw
        ):
            raise ValueError("Invalid saved annotations.")
        return tuple(StudyAnnotation(AnnotationAnchor(anchor), text, nag) for anchor, text, nag in raw)

    @staticmethod
    def _encode_nodes(game: StudyGame):
        total = 0
        rows = []
        for order, node in enumerate(game.nodes):
            payload = json.dumps([(note.anchor, note.text, note.nag) for note in node.annotations], ensure_ascii=False)
            size = len(payload.encode())
            total += size
            if size > MAX_STORED_NODE_BYTES or total > MAX_ANNOTATION_BYTES:
                raise ValueError("Oversized study annotations.")
            rows.append((game.game_id, node.node_id, node.parent_id, node.move.to_uci() if node.move else None,
                         order, payload))
        return rows

    @classmethod
    def read_game(cls, path: Path, study_id: str, game_id: str, revision: int,
                  checkpoint: Callable[[], None]) -> tuple[StudyGame, dict[str, tuple[str, str]]]:
        """Read one consistent revision using a worker-owned read-only connection."""
        checkpoint()
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=0.1)) as conn:
            conn.execute("BEGIN")
            row = conn.execute(
                "SELECT s.revision FROM studies s JOIN study_games g USING(study_id) "
                "WHERE s.study_id=? AND g.game_id=?", (study_id, game_id),
            ).fetchone()
            if row != (revision,):
                raise StudyConflict("Study revision changed before reading.")
            game = cls(conn)._decode_game(game_id, checkpoint)
        # Release the read snapshot before replaying potentially thousands of moves.
        return game, game.notation(checkpoint=checkpoint)

    def load_game(self, game_id: str) -> StudyGame:
        game = self._decode_game(game_id)
        game.notation()
        return game

    def _decode_game(self, game_id: str, checkpoint: Callable[[], None] | None = None) -> StudyGame:
        row = self._conn.execute(
            "SELECT initial_fen,tags,result,original_result,node_count FROM study_games WHERE game_id=?", (game_id,),
        ).fetchone()
        if row is None:
            raise StudyConflict("Study game no longer exists.")
        fen, tags, result, original, count = row
        if not 1 <= count <= MAX_STUDY_NODES:
            raise ValueError("Invalid study-node count.")
        nodes = []
        total = 0
        for identity, parent, move, ordinal, payload in self._conn.execute(
            "SELECT node_id,parent_id,move,ordinal,notes FROM study_nodes WHERE game_id=? ORDER BY ordinal LIMIT ?",
            (game_id, MAX_STUDY_NODES + 1),
        ):
            if checkpoint is not None:
                checkpoint()
            total += len(payload.encode())
            if total > MAX_ANNOTATION_BYTES or ordinal != len(nodes):
                raise ValueError("Invalid study-node order or size.")
            nodes.append(StudyNode(identity, parent, Move.from_uci(move) if move else None, self._notes(payload)))
        if len(nodes) != count:
            raise ValueError("Study-node count differs from its index.")
        return StudyGame(game_id, fen, self._read_tags(tags), result, tuple(nodes), original)

    def import_games(self, old: StudyLibrarySummary, games: tuple[StudyGame, ...], *,
                     origin: str = "pgn") -> tuple[StudyLibrarySummary, tuple[str, ...]]:
        if len(games) > MAX_PGN_GAMES or sum(len(game.nodes) for game in games) > MAX_PGN_NODES:
            raise ValueError("Study import exceeds its library limit.")
        if origin not in ("pgn", "archive", "position", "authored"):
            raise ValueError("Invalid study game origin.")
        prepared = [(game, study_content_key(game), self._encode_nodes(game)) for game in games]
        with self._transaction():
            self._claim(old)
            inserted = self._insert_games(old.study_id, prepared, origin)
        return self.get(old.study_id), inserted

    def create_from_import(self, title: str, games: tuple[StudyGame, ...]) -> tuple[StudyLibrarySummary, tuple[str, ...]]:
        if not games or len(games) > MAX_PGN_GAMES or sum(len(game.nodes) for game in games) > MAX_PGN_NODES:
            raise ValueError("Invalid new study import size.")
        prepared = [(game, study_content_key(game), self._encode_nodes(game)) for game in games]
        with self._transaction():
            study = self.create(title)
            inserted = self._insert_games(study.study_id, prepared, "pgn")
        return self.get(study.study_id), inserted

    def _insert_games(self, study_id: str, prepared: list, origin: str) -> tuple[str, ...]:
        inserted: list[str] = []
        ordinal = self._conn.execute("SELECT COALESCE(MAX(ordinal)+1,0) FROM study_games WHERE study_id=?",
                                     (study_id,)).fetchone()[0]
        for game, key, nodes in prepared:
            changed = self._conn.execute(
                "INSERT INTO study_games VALUES (?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(study_id,content_key) DO NOTHING",
                (game.game_id, study_id, ordinal, game.initial_fen, json.dumps(game.tags, ensure_ascii=False),
                 game.result, game.original_result, len(nodes), origin, key),
            )
            if changed.rowcount:
                self._conn.executemany("INSERT INTO study_nodes VALUES (?,?,?,?,?,?)", nodes)
                inserted.append(game.game_id)
                ordinal += 1
        return tuple(inserted)

    def duplicate(self, old: StudyLibrarySummary, title: str) -> StudyLibrarySummary:
        with self._transaction():
            if self.get(old.study_id).revision != old.revision:
                raise StudyConflict("Study changed. Reopen it before duplicating.")
            clone = self.create(title, old.description, tags=old.tags)
            for summary in self.games(old.study_id):
                source = self.load_game(summary.game_id)
                ids = {node.node_id: str(uuid4()) for node in source.nodes}
                nodes = tuple(replace(node, node_id=ids[node.node_id], parent_id=ids.get(node.parent_id))
                              for node in source.nodes)
                game = replace(source, game_id=str(uuid4()), nodes=nodes)
                self._insert_games(clone.study_id, [(game, study_content_key(game), self._encode_nodes(game))],
                                   summary.origin)
        return self.get(clone.study_id)

    def save_game(self, old: StudyLibrarySummary, game: StudyGame, selected_node: str | None = None) -> StudyLibrarySummary:
        key = study_content_key(game)
        new_rows = self._encode_nodes(game)
        with self._transaction():
            self._claim(old)
            previous = self._conn.execute("SELECT initial_fen FROM study_games WHERE game_id=? AND study_id=?",
                                          (game.game_id, old.study_id)).fetchone()
            if previous is None or previous[0] != game.initial_fen:
                raise StudyConflict("Changing a study root requires a new game.")
            existing = {row[1]: row for row in self._conn.execute(
                "SELECT game_id,node_id,parent_id,move,ordinal,notes FROM study_nodes WHERE game_id=?", (game.game_id,),
            )}
            for _, node_id, parent, move, _, _ in new_rows:
                prior = existing.get(node_id)
                if prior is not None and (prior[2], prior[3]) != (parent, move):
                    raise StudyConflict("An existing study node cannot change its move or parent.")
            kept = {row[1] for row in new_rows}
            self._conn.executemany("DELETE FROM study_nodes WHERE game_id=? AND node_id=?",
                                   ((game.game_id, node_id) for node_id in existing.keys() - kept))
            self._conn.executemany(
                "INSERT INTO study_nodes VALUES (?,?,?,?,?,?) ON CONFLICT(game_id,node_id) "
                "DO UPDATE SET ordinal=excluded.ordinal, notes=excluded.notes",
                (row for row in new_rows if existing.get(row[1]) != row),
            )
            self._conn.execute(
                "UPDATE study_games SET tags=?,result=?,original_result=?,node_count=?,content_key=? WHERE game_id=?",
                (json.dumps(game.tags, ensure_ascii=False), game.result, game.original_result, len(new_rows), key, game.game_id),
            )
            self._set_selection(old.study_id, game.game_id, selected_node if selected_node in kept else game.root.node_id)
        return self.get(old.study_id)

    def _set_selection(self, study_id: str, game_id: str | None, node_id: str | None) -> None:
        self._conn.execute("UPDATE studies SET selected_game=?,selected_node=? WHERE study_id=?",
                           (game_id, node_id, study_id))

    def select(self, study_id: str, game_id: str, node_id: str, *, revision: int | None = None) -> None:
        if revision is not None:
            updated = self._conn.execute(
                "UPDATE studies SET selected_game=?,selected_node=? WHERE study_id=? AND revision=? "
                "AND EXISTS (SELECT 1 FROM study_nodes n JOIN study_games g USING(game_id) "
                "WHERE g.study_id=studies.study_id AND n.game_id=? AND n.node_id=?)",
                (game_id, node_id, study_id, revision, game_id, node_id),
            )
            if updated.rowcount != 1:
                raise StudyConflict("Study selection or revision changed.")
            return
        if not self._conn.execute(
            "SELECT 1 FROM study_nodes n JOIN study_games g USING(game_id) WHERE g.study_id=? AND n.game_id=? AND n.node_id=?",
            (study_id, game_id, node_id),
        ).fetchone():
            raise StudyConflict("Study selection no longer exists.")
        self._set_selection(study_id, game_id, node_id)

    def remove_game(self, old: StudyLibrarySummary, game_id: str) -> StudyLibrarySummary:
        with self._transaction():
            self._claim(old)
            if self._conn.execute("DELETE FROM study_games WHERE study_id=? AND game_id=?",
                                  (old.study_id, game_id)).rowcount != 1:
                raise StudyConflict("Study game no longer exists.")
            if old.selected_game == game_id:
                self._set_selection(old.study_id, None, None)
        return self.get(old.study_id)

    def order_game(self, old: StudyLibrarySummary, game_id: str, delta: int) -> StudyLibrarySummary:
        ordered = [game.game_id for game in self.games(old.study_id)]
        at = ordered.index(game_id)
        target = max(0, min(len(ordered) - 1, at + delta))
        if target == at:
            return old
        ordered[at], ordered[target] = ordered[target], ordered[at]
        with self._transaction():
            self._claim(old)
            self._conn.executemany("UPDATE study_games SET ordinal=? WHERE game_id=?",
                                   enumerate(ordered))
        return self.get(old.study_id)

    def save_analysis(self, game: StudyGame, node_id: str, progress: AnalysisProgress) -> StoredStudyAnalysis:
        path = game.path(node_id)
        if progress.status is not JobStatus.COMPLETED or len(progress.results) != 1:
            raise ValueError("Only a complete node analysis can be saved.")
        result, = progress.results
        if (result.initial_fen, result.history) != (path.initial_fen, path.moves):
            raise StudyConflict("Analysis belongs to another study path.")
        payload = json.dumps(encode_position(result), ensure_ascii=True, allow_nan=False)
        if len(payload) > MAX_STUDY_ANALYSIS_BYTES:
            raise ValueError("Study analysis exceeds its size limit.")
        decode_position(json.loads(payload), path.replay(historical=True))
        saved_at = _now()
        self._conn.execute(
            "INSERT INTO study_analyses VALUES (?,?,?,?,?,?) ON CONFLICT(run_id) DO NOTHING",
            (progress.job_id, game.game_id, node_id, path.fingerprint, saved_at, payload),
        )
        return StoredStudyAnalysis(progress.job_id, node_id, path.fingerprint, saved_at, result)

    def analyses(self, game: StudyGame, node_id: str) -> tuple[StoredStudyAnalysis, ...]:
        path = game.path(node_id)
        return tuple(
            self._read_analysis(row, path) for row in self._conn.execute(
                "SELECT run_id,node_id,path_key,saved_at,payload FROM study_analyses "
                "WHERE game_id=? AND node_id=? ORDER BY saved_at DESC LIMIT 100", (game.game_id, node_id),
            )
        )

    @staticmethod
    def _read_analysis(row, path: PositionPath) -> StoredStudyAnalysis:
        run_id, node_id, key, saved, payload = row
        if (key != path.fingerprint or not 1 <= len(run_id) <= 128 or len(path.moves) > MAX_PLIES
                or len(payload) > MAX_STUDY_ANALYSIS_BYTES or datetime.fromisoformat(saved).utcoffset() is None):
            raise ValueError("Study analysis provenance differs from its path.")
        return StoredStudyAnalysis(run_id, node_id, key, saved,
                                   decode_position(json.loads(payload), path.replay(historical=True)))

    def validate_all(self) -> None:
        for (study_id,) in self._conn.execute("SELECT study_id FROM studies"):
            study = self.get(study_id)
            games = self.games(study_id)
            if study.selected_game and all(game.game_id != study.selected_game for game in games):
                raise ValueError("Saved study selection points outside its study.")
            for summary in games:
                game = self.load_game(summary.game_id)
                if study.selected_game == game.game_id and all(
                    node.node_id != study.selected_node for node in game.nodes
                ):
                    raise ValueError("Saved study selection points to a missing node.")
                for row in self._conn.execute(
                    "SELECT run_id,node_id,path_key,saved_at,payload FROM study_analyses WHERE game_id=?", (game.game_id,),
                ):
                    self._read_analysis(row, game.path(row[1]))
