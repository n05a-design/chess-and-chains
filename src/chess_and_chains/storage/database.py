"""SQLite user database: saved games, puzzle progress, statistics.

Safety rules
------------
* Schema version lives in ``PRAGMA user_version``; migrations are ordered,
  each runs in one transaction, and an existing database is backed up
  (``*.pre-vN.bak``) before it is migrated.
* A database written by a *newer* app version is never modified.
* A corrupt file is moved to ``*.corrupt-<timestamp>[-n]`` (never deleted) and
  a fresh database is created; the caller is told via ``recovered_from``. Its
  journal, WAL and SHM files keep the same base name (``…-wal`` etc.). Every
  name is reserved atomically first, so no earlier quarantine or backup is
  replaced, even with identical timestamps or concurrent recoveries. Sidecars
  orphaned by an interrupted recovery are re-attached before SQLite could
  discard them.
* Every stored game is re-validated through the rules domain on load.
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
import unicodedata
from collections.abc import Mapping
from contextlib import closing
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from ..chess import ChessError, ChessGame, Color, DrawClaim, Move, export_pgn, parse_fen, parse_pgn, to_fen
from ..chess.notation import read_pgn_headers
from ..chess.positions import PositionDraft
from ..engines.analysis import AnalysisProgress
from ..engines.analysis_report import MAX_REPORT_BYTES, decode_report, encode_report
from ..game.clock import TimeControl
from ..game.session import GameSessionSnapshot, MAX_SNAPSHOT_BYTES, SessionLifecycle
from ..puzzles import PuzzleSession, load_demo_pack
from ..puzzles.personal import ExerciseGoal, MAX_EXERCISE_BYTES, PersonalExercise
from ..puzzles.training import (
    DEMO_MATE_CHAIN, MAX_TRAINING_CHECKPOINT_BYTES, AttemptStatus, TrainingAttempt, TrainingCandidate,
    PuzzleKey, TrainingChain, TrainingCheckpoint, TrainingTask, demo_chain_catalog, summarize_attempts,
)
from .analysis_candidate import AnalysisTrainingCandidate, CandidateStatus, MAX_CANDIDATE_BYTES
from .exchange import write_atomic_export
from .openings import RepertoireRepository
from .positions import SavedPosition
from .studies import StudyRepository
from .unique_names import release, reserve_group

MAX_PGN_FILE_BYTES = 256 * 1024
MAX_PGN_FILE_PLIES = 512

MIGRATIONS: tuple[tuple[int, str], ...] = (
    (1, """
        CREATE TABLE games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_utc TEXT NOT NULL,
            initial_fen TEXT NOT NULL,
            moves_uci TEXT NOT NULL,
            pgn TEXT NOT NULL,
            result TEXT NOT NULL CHECK (result IN ('1-0', '0-1', '1/2-1/2', '*')),
            mode TEXT NOT NULL,
            bot_color TEXT,
            bot_name TEXT,
            bot_preset TEXT
        );
        CREATE TABLE puzzle_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pack_id TEXT NOT NULL,
            puzzle_id TEXT NOT NULL,
            attempted_utc TEXT NOT NULL,
            solved INTEGER NOT NULL CHECK (solved IN (0, 1)),
            mistakes INTEGER NOT NULL CHECK (mistakes >= 0),
            hints_used INTEGER NOT NULL CHECK (hints_used >= 0),
            duration_ms INTEGER
        );
    """),
    (2, """
        CREATE INDEX idx_attempts_puzzle ON puzzle_attempts (pack_id, puzzle_id);
        CREATE VIEW puzzle_progress AS
            SELECT pack_id, puzzle_id,
                   COUNT(*) AS attempts,
                   MAX(solved) AS solved,
                   SUM(CASE WHEN solved = 1 AND mistakes = 0 AND hints_used = 0 THEN 1 ELSE 0 END) AS clean_solves,
                   MIN(CASE WHEN solved = 1 THEN duration_ms END) AS best_duration_ms,
                   MAX(attempted_utc) AS last_attempt_utc
            FROM puzzle_attempts GROUP BY pack_id, puzzle_id;
    """),
    (3, """
        ALTER TABLE games ADD COLUMN resigned_by TEXT CHECK (resigned_by IN ('w', 'b'));
        ALTER TABLE games ADD COLUMN draw_claim TEXT CHECK (
            draw_claim IS NULL OR (resigned_by IS NULL AND draw_claim IN ('THREEFOLD_REPETITION', 'FIFTY_MOVE_RULE'))
        );
        ALTER TABLE games ADD COLUMN declared_move TEXT CHECK (declared_move IS NULL OR draw_claim IS NOT NULL);
    """),
    (4, """
        ALTER TABLE games ADD COLUMN engine_ref TEXT;
        ALTER TABLE games ADD COLUMN profile_id TEXT NOT NULL DEFAULT 'local' CHECK (profile_id = 'local');
        ALTER TABLE puzzle_attempts ADD COLUMN profile_id TEXT NOT NULL DEFAULT 'local' CHECK (profile_id = 'local');
        CREATE TABLE training_candidates (
            source_game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
            ply INTEGER NOT NULL CHECK (ply >= 0),
            fen TEXT NOT NULL,
            PRIMARY KEY (source_game_id, ply)
        );
        CREATE TABLE active_session (
            slot INTEGER PRIMARY KEY CHECK (slot = 1),
            snapshot TEXT NOT NULL CHECK (length(CAST(snapshot AS BLOB)) <= 262144)
        );
    """),
    (5, """
        CREATE TABLE analysis_reports (
            run_id TEXT PRIMARY KEY NOT NULL,
            source_game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
            created_utc TEXT NOT NULL,
            engine_name TEXT NOT NULL,
            position_count INTEGER NOT NULL CHECK (position_count BETWEEN 1 AND 513),
            report TEXT NOT NULL CHECK (length(CAST(report AS BLOB)) <= 4194304)
        );
        CREATE INDEX analysis_reports_game ON analysis_reports(source_game_id);
        ALTER TABLE puzzle_attempts ADD COLUMN attempt_uid TEXT;
        CREATE UNIQUE INDEX puzzle_attempt_uid ON puzzle_attempts(attempt_uid);
        CREATE TABLE training_checkpoints (
            chain_id TEXT PRIMARY KEY NOT NULL,
            revision INTEGER NOT NULL CHECK (revision > 0),
            hint_stage INTEGER NOT NULL CHECK (hint_stage BETWEEN 0 AND 2),
            payload TEXT NOT NULL CHECK (length(CAST(payload AS BLOB)) <= 65536)
        );
    """),
    (6, """
        ALTER TABLE games ADD COLUMN session_snapshot TEXT
            CHECK (session_snapshot IS NULL OR length(CAST(session_snapshot AS BLOB)) <= 262144);
    """),
    (7, """
        ALTER TABLE games ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0 CHECK (favorite IN (0, 1));
        CREATE TABLE game_tags (
            game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
            tag TEXT NOT NULL CHECK (length(tag) BETWEEN 1 AND 64),
            PRIMARY KEY (game_id, tag)
        ) WITHOUT ROWID;
        CREATE INDEX game_tags_tag ON game_tags(tag, game_id);
    """),
    (8, """
        CREATE TABLE analysis_training_candidates (
            candidate_id TEXT PRIMARY KEY,
            source_game_id INTEGER REFERENCES games(id) ON DELETE SET NULL,
            source_report_id TEXT REFERENCES analysis_reports(run_id) ON DELETE SET NULL,
            payload TEXT NOT NULL CHECK (length(CAST(payload AS BLOB)) <= 262144)
        );
        CREATE INDEX training_from_game ON analysis_training_candidates(source_game_id);
        CREATE INDEX training_from_report ON analysis_training_candidates(source_report_id);
    """),
    (9, """
        CREATE TABLE personal_exercise_revisions (
            exercise_id TEXT NOT NULL,
            revision INTEGER NOT NULL CHECK (revision > 0),
            candidate_id TEXT NOT NULL REFERENCES analysis_training_candidates(candidate_id),
            checksum TEXT NOT NULL,
            payload TEXT NOT NULL CHECK (length(CAST(payload AS BLOB)) <= 32768),
            created_utc TEXT NOT NULL,
            PRIMARY KEY (exercise_id, revision)
        );
        CREATE TABLE personal_exercises (
            exercise_id TEXT PRIMARY KEY NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            favorite INTEGER NOT NULL DEFAULT 0 CHECK (favorite IN (0, 1)),
            archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
            removed INTEGER NOT NULL DEFAULT 0 CHECK (removed IN (0, 1))
        );
    """),
    (10, """
        CREATE TABLE training_chain_definitions (
            chain_id TEXT PRIMARY KEY NOT NULL,
            signature TEXT NOT NULL,
            payload TEXT NOT NULL CHECK (length(CAST(payload AS BLOB)) <= 65536)
        );
        CREATE TABLE training_chain_completions (
            session_id TEXT PRIMARY KEY NOT NULL,
            chain_id TEXT NOT NULL,
            completed_utc TEXT NOT NULL,
            passed INTEGER NOT NULL CHECK (passed IN (0, 1))
        );
    """),
    (11, """
        ALTER TABLE puzzle_attempts ADD COLUMN status TEXT CHECK (
            status IN ('solved', 'revealed', 'skipped', 'abandoned', 'interrupted', 'unsolved')
        );
        ALTER TABLE puzzle_attempts ADD COLUMN themes TEXT CHECK (length(themes) <= 16384);
        ALTER TABLE puzzle_attempts ADD COLUMN rating INTEGER CHECK (rating >= 0);
        DROP VIEW puzzle_progress;
        CREATE VIEW puzzle_progress AS
            SELECT pack_id, puzzle_id, COUNT(*) AS attempts, MAX(solved) AS solved,
                   SUM(CASE WHEN solved = 1 AND mistakes = 0 AND hints_used = 0 THEN 1 ELSE 0 END) AS clean_solves,
                   MIN(CASE WHEN solved = 1 THEN duration_ms END) AS best_duration_ms,
                   MAX(attempted_utc) AS last_attempt_utc
            FROM puzzle_attempts
            WHERE status IS NULL OR status IN ('solved', 'revealed', 'unsolved')
            GROUP BY pack_id, puzzle_id;
    """),
    (12, """
        ALTER TABLE analysis_training_candidates ADD COLUMN source_kind TEXT NOT NULL DEFAULT 'archive'
            CHECK (source_kind IN ('archive', 'position', 'study', 'opening', 'repertoire', 'endgame'));
        CREATE TABLE saved_positions (
            position_id TEXT PRIMARY KEY NOT NULL CHECK (length(position_id) = 36),
            revision INTEGER NOT NULL CHECK (revision BETWEEN 1 AND 999999999),
            draft_fen TEXT NOT NULL CHECK (length(draft_fen) BETWEEN 1 AND 4096),
            title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
            note TEXT NOT NULL CHECK (length(note) <= 2048),
            modified_utc TEXT NOT NULL,
            source TEXT CHECK (length(source) BETWEEN 1 AND 256),
            archived INTEGER NOT NULL CHECK (archived IN (0, 1))
        );
        CREATE INDEX saved_positions_activity ON saved_positions(archived, modified_utc DESC, position_id);
    """),
    (13, """
        CREATE TABLE studies (
            study_id TEXT PRIMARY KEY NOT NULL,
            title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
            description TEXT NOT NULL CHECK (length(description) <= 4096),
            tags TEXT NOT NULL CHECK (length(CAST(tags AS BLOB)) <= 16384),
            favorite INTEGER NOT NULL CHECK (favorite IN (0, 1)),
            archived INTEGER NOT NULL CHECK (archived IN (0, 1)),
            revision INTEGER NOT NULL CHECK (revision > 0),
            modified_at TEXT NOT NULL,
            selected_game TEXT,
            selected_node TEXT
        );
        CREATE TABLE study_games (
            game_id TEXT PRIMARY KEY NOT NULL,
            study_id TEXT NOT NULL REFERENCES studies(study_id) ON DELETE CASCADE,
            ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
            initial_fen TEXT NOT NULL CHECK (length(initial_fen) BETWEEN 1 AND 4096),
            tags TEXT NOT NULL CHECK (length(CAST(tags AS BLOB)) <= 2097152),
            result TEXT NOT NULL CHECK (result IN ('*', '1-0', '0-1', '1/2-1/2')),
            original_result TEXT,
            node_count INTEGER NOT NULL CHECK (node_count BETWEEN 1 AND 20000),
            origin TEXT NOT NULL CHECK (origin IN ('pgn','archive','position','authored')),
            content_key TEXT NOT NULL,
            UNIQUE (study_id, content_key)
        );
        CREATE INDEX study_game_order ON study_games(study_id, ordinal);
        CREATE TABLE study_nodes (
            game_id TEXT NOT NULL REFERENCES study_games(game_id) ON DELETE CASCADE,
            node_id TEXT NOT NULL,
            parent_id TEXT,
            move TEXT,
            ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
            notes TEXT NOT NULL CHECK (length(CAST(notes AS BLOB)) <= 524288),
            PRIMARY KEY (game_id,node_id),
            FOREIGN KEY (game_id,parent_id) REFERENCES study_nodes(game_id,node_id) DEFERRABLE INITIALLY DEFERRED,
            CHECK ((parent_id IS NULL) = (move IS NULL))
        );
        CREATE INDEX study_node_order ON study_nodes(game_id,ordinal);
        CREATE INDEX study_children ON study_nodes(game_id,parent_id,ordinal);
        CREATE TABLE study_analyses (
            run_id TEXT PRIMARY KEY NOT NULL,
            game_id TEXT NOT NULL,
            node_id TEXT NOT NULL,
            path_key TEXT NOT NULL,
            saved_at TEXT NOT NULL,
            payload TEXT NOT NULL CHECK (length(CAST(payload AS BLOB)) <= 262144),
            FOREIGN KEY (game_id,node_id) REFERENCES study_nodes(game_id,node_id) ON DELETE CASCADE
        );
        CREATE INDEX study_analysis_by_node ON study_analyses(game_id,node_id,saved_at);
    """),
    (14, """
        CREATE TABLE repertoires (
            repertoire_id TEXT PRIMARY KEY NOT NULL,
            title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
            color TEXT NOT NULL CHECK (color IN ('w', 'b')),
            description TEXT NOT NULL CHECK (length(description) <= 4096),
            root_fen TEXT NOT NULL CHECK (length(root_fen) BETWEEN 1 AND 4096),
            revision INTEGER NOT NULL CHECK (revision > 0),
            archived INTEGER NOT NULL CHECK (archived IN (0, 1)),
            modified_at TEXT NOT NULL
        );
        CREATE TABLE repertoire_edges (
            edge_id TEXT PRIMARY KEY NOT NULL,
            repertoire_id TEXT NOT NULL REFERENCES repertoires(repertoire_id) ON DELETE CASCADE,
            from_key TEXT NOT NULL CHECK (length(from_key) BETWEEN 1 AND 256),
            move_uci TEXT NOT NULL CHECK (length(move_uci) BETWEEN 4 AND 5),
            to_key TEXT NOT NULL CHECK (length(to_key) BETWEEN 1 AND 256),
            role TEXT NOT NULL CHECK (role IN ('own-main', 'own-alt', 'opponent-expected', 'sideline')),
            priority INTEGER NOT NULL CHECK (priority BETWEEN -1000 AND 1000),
            note TEXT NOT NULL CHECK (length(note) <= 2048),
            source_ref TEXT,
            UNIQUE (repertoire_id, from_key, move_uci)
        );
        CREATE INDEX repertoire_edges_from ON repertoire_edges(repertoire_id, from_key, priority);
    """),
    (15, """
        CREATE TABLE training_session_outcomes (
            session_id TEXT PRIMARY KEY NOT NULL,
            chain_id TEXT NOT NULL,
            outcome TEXT NOT NULL CHECK (outcome IN ('completed_passed', 'completed_not_passed', 'aborted')),
            started_utc TEXT,
            ended_utc TEXT NOT NULL,
            attempts_count INTEGER NOT NULL CHECK (attempts_count >= 0),
            definition_signature TEXT,
            source_snapshot TEXT
        );
        CREATE INDEX training_session_outcomes_chain ON training_session_outcomes(chain_id, ended_utc DESC);
        INSERT INTO training_session_outcomes(session_id, chain_id, outcome, started_utc, ended_utc, attempts_count, definition_signature, source_snapshot)
        SELECT session_id, chain_id,
               CASE WHEN passed = 1 THEN 'completed_passed' ELSE 'completed_not_passed' END,
               NULL, completed_utc, 0, NULL, NULL
        FROM training_chain_completions;
    """),
)
SCHEMA_VERSION = MIGRATIONS[-1][0]


class StorageError(RuntimeError):
    """The database cannot be used safely."""


class SessionConflict(StorageError):
    """The active checkpoint changed since this instance last read it."""


class _CorruptDatabase(sqlite3.DatabaseError):
    """An integrity check found damaged database data."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


# SQLite companions of a database file. Journal and WAL can hold committed
# data; SHM is a rebuildable index but stays with its group for diagnosis.
_SIDECARS = ("-journal", "-wal", "-shm")
_AFTER_CHECK = ".after-check"


def _sidecar(path: Path, suffix: str) -> Path:
    return path.with_name(path.name + suffix)


def _identity(path: Path) -> tuple[int, int] | None:
    try:
        stat = path.stat()
    except FileNotFoundError:
        return None
    return stat.st_dev, stat.st_ino


def _quarantine_groups(path: Path) -> list[Path]:
    """Main files of earlier quarantine groups, oldest first."""
    pattern = re.compile(re.escape(path.name) + r"\.corrupt-(\d{8}T\d{12}Z)(?:-(\d+))?")
    groups = []
    for candidate in path.parent.iterdir():
        match = pattern.fullmatch(candidate.name)
        if match and candidate.is_file():
            groups.append(((match.group(1), int(match.group(2) or 0)), candidate))
    return [group for _, group in sorted(groups)]


def _empty_file(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size == 0
    except OSError:
        return False


def _release_snapshots(snapshots: dict[str, Path]) -> None:
    for copy in snapshots.values():
        copy.unlink(missing_ok=True)
    snapshots.clear()


@dataclass(frozen=True, slots=True)
class AnalysisReportSummary:
    run_id: str
    source_game_id: int
    created_utc: str
    engine_name: str
    position_count: int


@dataclass(frozen=True, slots=True)
class SavedGame:
    id: int
    created_utc: str
    initial_fen: str
    moves: tuple[Move, ...]
    pgn: str
    result: str
    mode: str
    bot_color: str | None
    bot_name: str | None
    bot_preset: str | None
    pgn_tags: tuple[tuple[str, str], ...] = ()
    resigned_by: Color | None = None
    draw_claim: DrawClaim | None = None
    declared_move: Move | None = None
    engine_ref: str | None = None
    session_snapshot: GameSessionSnapshot | None = None
    clock_annotations: tuple[int | None, ...] = ()

    @property
    def started_utc(self) -> datetime | None:
        return datetime.fromisoformat(self.session_snapshot.created_utc) if self.session_snapshot else None

    @property
    def ended_utc(self) -> datetime | None:
        snapshot = self.session_snapshot
        if snapshot is None or snapshot.lifecycle is not SessionLifecycle.FINISHED:
            return None
        return datetime.fromisoformat(snapshot.updated_utc)

    @property
    def wall_duration(self) -> timedelta | None:
        start, end = self.started_utc, self.ended_utc
        return end - start if start is not None and end is not None else None

    @property
    def timed_play_duration(self) -> timedelta | None:
        clock = self.session_snapshot.clock if self.session_snapshot else None
        return timedelta(microseconds=clock.active_ns // 1000) if clock and clock.active_ns is not None else None

    @property
    def explicit_pause_duration(self) -> timedelta | None:
        clock = self.session_snapshot.clock if self.session_snapshot else None
        return timedelta(microseconds=clock.paused_ns // 1000) if clock and clock.paused_ns is not None else None

    def to_game(self) -> ChessGame:
        game = ChessGame(parse_fen(self.initial_fen))
        with game.replay_record():
            for move in self.moves:
                game.play(move)
            if self.resigned_by is not None:
                game.resign(self.resigned_by, recorded_result=self.result)
            elif self.draw_claim is not None:
                game.claim_draw(self.draw_claim, self.declared_move)
        if self.session_snapshot is not None and self.result == "1/2-1/2":
            timeline = self.session_snapshot.timeline
            if timeline.agreed_draw and timeline.cursor > len(timeline.moves):
                game.agree_draw(historical=True)
        game.record_result(self.result, historical=True)
        return game


@dataclass(frozen=True, slots=True)
class ChainEligibility:
    chain_id: str
    status: str  # "eligible" | "blocked" | "unavailable"
    missing_prerequisites: tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True, slots=True)
class ChainSessionOutcome:
    session_id: str
    chain_id: str
    outcome: str
    ended_utc: str
    attempts_count: int
    started_utc: str | None = None
    definition_signature: str | None = None
    source_snapshot: str | None = None


@dataclass(frozen=True, slots=True)
class GameSummary:
    id: int
    created_utc: str
    result: str
    white: str
    black: str
    event: str
    favorite: bool = False


@dataclass(frozen=True, slots=True)
class ArchiveLabels:
    favorite: bool
    tags: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PuzzleProgress:
    pack_id: str
    puzzle_id: str
    attempts: int
    solved: bool
    clean_solves: int
    best_duration_ms: int | None
    last_attempt_utc: str


@dataclass(frozen=True, slots=True)
class PuzzleAttempt:
    solved: bool
    mistakes: int
    hints_used: int
    duration_ms: int | None


@dataclass(frozen=True, slots=True)
class Statistics:
    games_saved: int
    puzzles_attempted: int
    puzzles_solved: int
    puzzles_clean: int


@dataclass(frozen=True, slots=True)
class PersonalExerciseEntry:
    exercise: PersonalExercise
    title: str
    note: str
    favorite: bool
    archived: bool
    removed: bool
    created_utc: str


class Database:
    def __init__(self, connection: sqlite3.Connection, path: Path, recovered_from: Path | None,
                 migration_backup: Path | None) -> None:
        self._conn = connection
        self.studies = StudyRepository(connection)
        self.repertoires = RepertoireRepository(connection)
        self.path = path
        self.recovered_from = recovered_from
        self.migration_backup = migration_backup

    # ----- lifecycle ---------------------------------------------------
    @classmethod
    def open(cls, path: Path) -> Database:
        try:
            return cls._open(Path(path))
        except (OSError, sqlite3.Error) as error:
            raise StorageError(f"Cannot open database {path}: {error}") from error

    @classmethod
    def _open(cls, path: Path) -> Database:
        path.parent.mkdir(parents=True, exist_ok=True)
        recovered_from = cls._adopt_orphan_sidecars(path)
        for attempt in range(2):
            existed = path.exists() and path.stat().st_size > 0
            identity = _identity(path) if existed else None
            snapshots = cls._snapshot_sidecars(path) if existed else {}
            try:
                conn = cls._connect_checked(path)
            except sqlite3.DatabaseError as error:
                code = getattr(error, "sqlite_errorcode", 0)
                if not isinstance(error, _CorruptDatabase) and (code & 0xFF) not in (
                    sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB,
                ):
                    _release_snapshots(snapshots)
                    raise
                if identity is None or _identity(path) != identity:
                    # Another process replaced the file after our check: never
                    # quarantine a file that was not the one found damaged.
                    _release_snapshots(snapshots)
                    if attempt == 0:
                        continue
                    raise StorageError("The database changed during recovery; nothing was moved.") from error
                recovered_from = cls._quarantine(path, snapshots)
                existed = False
                conn = cls._connect_checked(path)
            else:
                _release_snapshots(snapshots)
            break
        try:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise StorageError(
                    f"Database schema v{version} is newer than this app supports (v{SCHEMA_VERSION})."
                )
            backup_path = None
            if existed and version < SCHEMA_VERSION:
                backup_path = cls._stamped_copy(conn, path, f"pre-v{SCHEMA_VERSION}")
            cls._migrate(conn, version)
        except BaseException:
            conn.close()
            raise
        return cls(conn, path, recovered_from, backup_path)

    @staticmethod
    def _snapshot_sidecars(path: Path) -> dict[str, Path]:
        """Copy the companions as found: SQLite may roll back, checkpoint or delete them while checking.

        A rollback-mode database normally has none, so this costs nothing on a
        regular start; copies of a healthy database are removed right after.
        """
        snapshots: dict[str, Path] = {}
        try:
            for suffix in _SIDECARS:
                side = _sidecar(path, suffix)
                if side.is_file():
                    copy = path.with_name(f".{side.name}.precheck-{uuid4().hex}")
                    snapshots[suffix] = copy
                    shutil.copyfile(side, copy)
        except BaseException:
            _release_snapshots(snapshots)
            raise
        return snapshots

    @staticmethod
    def _quarantine(path: Path, snapshots: dict[str, Path]) -> Path:
        """Move a damaged database and its companions into one collision-free group.

        All names are reserved before anything moves. The main file moves first;
        should a later step fail or be interrupted, the remaining companions are
        re-attached to this group by ``_adopt_orphan_sidecars`` on the next open.
        Companions are kept as found before the check; what SQLite left of them
        afterwards is kept as ``…-wal.after-check`` etc.
        """
        plan: list[tuple[Path, str]] = []
        for suffix in _SIDECARS:
            live = _sidecar(path, suffix)
            if suffix in snapshots:
                plan.append((snapshots[suffix], suffix))
                if live.exists():
                    plan.append((live, suffix + _AFTER_CHECK))
            elif live.exists():
                plan.append((live, suffix))
        reserved = reserve_group(
            path.with_name(f"{path.name}.corrupt-{_stamp()}"), ("", *(suffix for _, suffix in plan)),
        )
        if reserved is None:
            raise StorageError("No free quarantine name; the damaged database was left in place.")
        try:
            os.replace(path, reserved[""])
        except BaseException:
            release(reserved.values())
            raise
        for source, suffix in plan:
            os.replace(source, reserved[suffix])
        return reserved[""]

    @staticmethod
    def _adopt_orphan_sidecars(path: Path) -> Path | None:
        """Secure journal/WAL/SHM files left without their database.

        SQLite deletes such files when it creates a database at the same name,
        which would lose the data of an interrupted recovery. They go back to
        the newest quarantine group that still holds empty reservations for
        all of them, otherwise into a new ``*.orphan-<timestamp>`` group.
        """
        if path.exists() and path.stat().st_size > 0:
            return None
        orphans = [suffix for suffix in _SIDECARS if _sidecar(path, suffix).exists()]
        if not orphans:
            return None
        for group in reversed(_quarantine_groups(path)):
            targets = {}
            for suffix in orphans:
                for target in (_sidecar(group, suffix), _sidecar(group, suffix + _AFTER_CHECK)):
                    if _empty_file(target):
                        targets[suffix] = target
                        break
            if len(targets) == len(orphans):
                for suffix, target in targets.items():
                    os.replace(_sidecar(path, suffix), target)
                return group
        reserved = reserve_group(path.with_name(f"{path.name}.orphan-{_stamp()}"), tuple(orphans))
        if reserved is None:
            raise StorageError("No free name to secure orphaned database files; nothing was moved.")
        for suffix in orphans:
            os.replace(_sidecar(path, suffix), reserved[suffix])
        return reserved[orphans[0]]

    @classmethod
    def _stamped_copy(cls, conn: sqlite3.Connection, path: Path, label: str) -> Path:
        """Write a safety copy ``<name>.<label>-<stamp>[-n].bak`` that never replaces an earlier one."""
        reserved = reserve_group(path.with_name(f"{path.name}.{label}-{_stamp()}"), (".bak",))
        if reserved is None:
            raise StorageError(f"No free name for the {label} safety copy.")
        destination = reserved[".bak"]
        try:
            cls._copy(conn, destination)
        except BaseException:
            release((destination,))
            raise
        return destination

    @staticmethod
    def _connect_checked(path: Path, *, read_only: bool = False) -> sqlite3.Connection:
        target = f"{path.resolve().as_uri()}?mode=ro" if read_only else path
        conn = sqlite3.connect(target, uri=read_only, isolation_level=None)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            status = conn.execute("PRAGMA quick_check").fetchone()[0]
            if status != "ok":
                raise _CorruptDatabase(f"quick_check failed: {status}")
        except sqlite3.DatabaseError:
            conn.close()
            raise
        return conn

    @staticmethod
    def _migrate(conn: sqlite3.Connection, current: int) -> None:
        for version, script in MIGRATIONS:
            if version <= current:
                continue
            statements = [s.strip() for s in script.split(";") if s.strip()]
            conn.execute("BEGIN IMMEDIATE")
            try:
                if conn.execute("PRAGMA user_version").fetchone()[0] < version:
                    for statement in statements:
                        conn.execute(statement)
                    conn.execute(f"PRAGMA user_version = {int(version)}")
                conn.execute("COMMIT")
            except BaseException:
                conn.execute("ROLLBACK")
                raise

    @staticmethod
    def _copy(conn: sqlite3.Connection, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=f".{destination.name}.", delete=False) as handle:
            tmp = Path(handle.name)
        try:
            with closing(sqlite3.connect(tmp)) as target:
                conn.backup(target)
            tmp.replace(destination)
        finally:
            tmp.unlink(missing_ok=True)

    @property
    def schema_version(self) -> int:
        return self._conn.execute("PRAGMA user_version").fetchone()[0]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> Database:
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def backup(self, destination: Path) -> Path:
        """Consistent online copy via the SQLite backup API (atomic rename)."""
        destination = Path(destination)
        if destination.exists() and destination.samefile(self.path):
            raise StorageError("The active database cannot be its own backup.")
        self._copy(self._conn, destination)
        return destination

    def restore(self, source: Path) -> Path:
        """Validate and migrate a backup, including its game records, before replacing live data."""
        source = Path(source)
        try:
            with closing(self._connect_checked(source, read_only=True)) as candidate:
                version = candidate.execute("PRAGMA user_version").fetchone()[0]
                if not 1 <= version <= SCHEMA_VERSION:
                    raise StorageError(f"Backup {source} has unsupported schema v{version}.")
                with tempfile.TemporaryDirectory(prefix=".restore-", dir=self.path.parent) as directory:
                    staged_path = Path(directory) / "staged.sqlite3"
                    with closing(sqlite3.connect(staged_path, isolation_level=None)) as staged:
                        candidate.backup(staged)
                        self._migrate(staged, version)
                        staged.execute("SELECT id, created_utc, initial_fen, moves_uci, pgn, result, mode, "
                                       "bot_color, bot_name, bot_preset, resigned_by, draw_claim, declared_move, engine_ref, profile_id, session_snapshot, favorite FROM games LIMIT 0")
                        staged.execute("SELECT id, pack_id, puzzle_id, attempted_utc, solved, mistakes, "
                                       "hints_used, duration_ms FROM puzzle_attempts LIMIT 0")
                        staged.execute("SELECT pack_id, puzzle_id, attempts, solved, clean_solves, "
                                       "best_duration_ms, last_attempt_utc FROM puzzle_progress LIMIT 0")
                        staged_db = Database(staged, staged_path, recovered_from=None, migration_backup=None)
                        for (game_id,) in staged.execute("SELECT id FROM games"):
                            staged_db.load_game(game_id)
                        staged_db.load_session()
                        staged.execute("SELECT game_id, tag FROM game_tags LIMIT 0")
                        staged_db._validate_archive_labels()
                        if staged.execute("PRAGMA foreign_key_check").fetchone():
                            raise StorageError("Backup contains invalid references.")
                        for candidate in staged_db.training_candidates():
                            staged_db._validate_training_candidate(candidate)
                        staged_db.training_chains()
                        staged_db.training_attempts()
                        for (chain_id,) in staged.execute("SELECT chain_id FROM training_checkpoints"):
                            saved = staged_db.load_training_checkpoint(chain_id)
                            if saved is None:
                                raise StorageError("Missing training checkpoint.")
                            checkpoint, _, _ = saved
                            try:
                                staged_db._validate_training_checkpoint(checkpoint)
                                for attempt in checkpoint.attempts:
                                    staged_db._verify_chain_attempt(attempt)
                            except ValueError as error:
                                raise StorageError(f"Invalid saved training chain: {error}") from error
                        for report in staged_db.analysis_reports():
                            staged_db.load_analysis_report(report.run_id)
                        staged_db.analysis_training_candidates()
                        for row in staged.execute("SELECT * FROM saved_positions"):
                            staged_db._read_saved_position(row)
                        for entry in staged_db.personal_exercises(include_archived=True, include_history=True):
                            try:
                                entry.exercise.verify_rule_proof()
                            except ValueError as error:
                                raise StorageError(f"Invalid personal exercise proof: {error}") from error
                        try:
                            staged_db.studies.validate_all()
                            staged_db.repertoires.validate_all()
                        except (ValueError, TypeError, KeyError, RecursionError) as error:
                            raise StorageError(f"Invalid study backup: {error}") from error
                        safety = self._stamped_copy(self._conn, self.path, "pre-restore")
                        staged.backup(self._conn)
        except (OSError, sqlite3.Error, StorageError) as error:
            raise StorageError(f"Cannot restore backup {source}: {error}") from error
        return safety

    def save_position(
        self, draft: PositionDraft, *, title: str, note: str = "", source: str | None = None,
        archived: bool = False, existing: SavedPosition | None = None,
    ) -> SavedPosition:
        """Store an editable snapshot using a compare-and-swap revision."""
        entry = SavedPosition(
            existing.position_id if existing else str(uuid4()), existing.revision + 1 if existing else 1,
            draft, title.strip(), note, _now(), source, archived,
        )
        values = (entry.revision, draft.draft_fen(), entry.title, entry.note, entry.modified_utc,
                  entry.source, int(entry.archived))
        if existing is None:
            self._conn.execute("INSERT INTO saved_positions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               (entry.position_id, *values))
        else:
            changed = self._conn.execute(
                "UPDATE saved_positions SET revision = ?, draft_fen = ?, title = ?, note = ?, "
                "modified_utc = ?, source = ?, archived = ? WHERE position_id = ? AND revision = ?",
                (*values, existing.position_id, existing.revision),
            )
            if changed.rowcount != 1:
                raise SessionConflict("This saved position has changed. Reopen it or save a copy.")
        return entry

    @staticmethod
    def _read_saved_position(row: tuple) -> SavedPosition:
        position_id, revision, fen, title, note, modified, source, archived = row
        try:
            if not isinstance(fen, str) or len(fen) > 4096 or type(archived) is not int or archived not in (0, 1):
                raise ValueError("Invalid saved position format.")
            draft = PositionDraft.from_fen(fen)
            if draft.draft_fen() != fen:
                raise ValueError("Noncanonical saved position.")
            return SavedPosition(position_id, revision, draft, title, note, modified, source, bool(archived))
        except (TypeError, ValueError, AttributeError) as error:
            raise StorageError(f"Invalid saved position: {error}") from error

    def load_position(self, position_id: str) -> SavedPosition | None:
        row = self._conn.execute(
            "SELECT * FROM saved_positions WHERE position_id = ?", (position_id,),
        ).fetchone()
        return self._read_saved_position(row) if row else None

    def saved_positions(self, *, include_archived: bool = False, offset: int = 0,
                        limit: int | None = 100) -> tuple[SavedPosition, ...]:
        if (type(offset) is not int or offset < 0
                or (limit is not None and (type(limit) is not int or not 1 <= limit <= 200))):
            raise ValueError("Invalid saved-position page.")
        rows = self._conn.execute(
            "SELECT * FROM saved_positions WHERE (? OR archived = 0) "
            "ORDER BY archived, modified_utc DESC, position_id LIMIT ? OFFSET ?",
            (include_archived, -1 if limit is None else limit, offset),
        )
        return tuple(self._read_saved_position(row) for row in rows)

    def delete_position(self, entry: SavedPosition) -> None:
        # Derived content owns its own immutable source snapshot.
        changed = self._conn.execute("DELETE FROM saved_positions WHERE position_id = ? AND revision = ?",
                                     (entry.position_id, entry.revision))
        if changed.rowcount != 1:
            raise SessionConflict("This saved position has changed. Reopen it before deleting.")

    def save_session(self, snapshot: GameSessionSnapshot) -> None:
        payload = snapshot.encode()
        self._conn.execute(
            "INSERT INTO active_session(slot, snapshot) VALUES (1, ?) "
            "ON CONFLICT(slot) DO UPDATE SET snapshot = excluded.snapshot",
            (payload,),
        )

    def compare_and_save_session(self, snapshot: GameSessionSnapshot, expected: str | None) -> str:
        """Replace only the exact checkpoint this instance last observed."""
        payload = snapshot.encode()
        if expected is None:
            changed = self._conn.execute(
                "INSERT INTO active_session(slot, snapshot) VALUES (1, ?) ON CONFLICT(slot) DO NOTHING",
                (payload,),
            )
        else:
            changed = self._conn.execute(
                "UPDATE active_session SET snapshot = ? WHERE slot = 1 AND snapshot = ?", (payload, expected),
            )
        if changed.rowcount != 1:
            raise SessionConflict("The active game was changed by another window.")
        return payload

    def session_payload(self) -> str | None:
        row = self._conn.execute(
            "SELECT CASE WHEN length(CAST(snapshot AS BLOB)) <= ? THEN snapshot END "
            "FROM active_session WHERE slot = 1", (MAX_SNAPSHOT_BYTES,),
        ).fetchone()
        if row is None:
            return None
        if not isinstance(row[0], str):
            raise StorageError("Invalid session snapshot size or storage type.")
        return row[0]

    def load_session(self) -> tuple[GameSessionSnapshot, ChessGame] | None:
        payload = self.session_payload()
        return self.decode_session(payload) if payload is not None else None

    @staticmethod
    def decode_session(payload: str) -> tuple[GameSessionSnapshot, ChessGame]:
        try:
            snapshot = GameSessionSnapshot.decode(payload)
            return snapshot, snapshot.restore_game()
        except (ValueError, RecursionError) as error:
            raise StorageError(f"Cannot read game session: {error}") from error

    # ----- games -------------------------------------------------------
    @staticmethod
    def _validate_archive_snapshot(
        snapshot: GameSessionSnapshot, game: ChessGame, result: str, *,
        mode: str, bot_color: str | None, bot_preset: str | None, engine_ref: str | None,
    ) -> None:
        restored = snapshot.restore_game()
        bot = snapshot.setup.bot_color
        archive_mode = snapshot.setup.mode.value if bot is None else f"{snapshot.setup.mode.value}-{bot.opposite.name.lower()}"
        if (mode, bot_color, bot_preset, engine_ref) != (
            archive_mode, bot.value if bot else None, snapshot.bot_preset, snapshot.engine_ref,
        ):
            raise ValueError("Archive session differs from the recorded game setup.")
        if (restored.initial_state != game.initial_state or restored.state != game.state
                or restored.moves != game.moves or restored.outcome() != game.outcome()
                or export_pgn(restored).rsplit(maxsplit=1)[-1] != result):
            raise ValueError("Archive session differs from the recorded game.")

    def save_game(
        self,
        game: ChessGame,
        *,
        mode: str,
        bot_color: str | None = None,
        bot_name: str | None = None,
        bot_preset: str | None = None,
        engine_ref: str | None = None,
        headers: dict[str, str] | None = None,
        result: str | None = None,
        session_snapshot: GameSessionSnapshot | None = None,
        clock_annotations: tuple[int | None, ...] = (),
    ) -> int:
        outcome = game.outcome()
        has_termination = outcome.resigned_by is not None or outcome.claimed_draw is not None
        if has_termination and result is not None:
            if result == "*":
                raise ChessError("An explicit termination requires a final PGN result.")
            game.record_result(result)
        if session_snapshot is not None and session_snapshot.clock is not None:
            clock_annotations = session_snapshot.clock.move_annotations(len(game.moves))
        pgn = export_pgn(game, headers, result, clock_annotations=clock_annotations)
        result = pgn.rsplit(maxsplit=1)[-1]
        payload = None
        if session_snapshot is not None:
            payload = session_snapshot.encode()
            self._validate_archive_snapshot(
                GameSessionSnapshot.decode(payload), game, result,
                mode=mode, bot_color=bot_color, bot_preset=bot_preset, engine_ref=engine_ref,
            )
        statement = (
            "INSERT INTO games (created_utc, initial_fen, moves_uci, pgn, result, mode, bot_color, bot_name, bot_preset,"
            " resigned_by, draw_claim, declared_move, engine_ref, session_snapshot) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
        )
        fields = (
            _now(), to_fen(game.initial_state), " ".join(m.to_uci() for m in game.moves), pgn, result,
            mode, bot_color, bot_name, bot_preset, outcome.resigned_by.value if outcome.resigned_by else None,
            outcome.claimed_draw.name if outcome.claimed_draw else None,
            outcome.declared_move.to_uci() if outcome.declared_move else None, engine_ref, payload,
        )
        if session_snapshot is None or session_snapshot.lifecycle is not SessionLifecycle.FINISHED:
            return int(self._conn.execute(statement, fields).lastrowid)

        # One writer at a time checks for and archives this exact finished session.
        with self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            prior = self._conn.execute(
                "SELECT id FROM games WHERE session_snapshot = ? ORDER BY id LIMIT 1", (payload,),
            ).fetchone()
            if prior is not None:
                return int(prior[0])
            return int(self._conn.execute(statement, fields).lastrowid)

    def load_game(self, game_id: int) -> SavedGame:
        row = self._conn.execute(
            "SELECT id, created_utc, initial_fen, moves_uci, pgn, result, mode, bot_color, bot_name, bot_preset,"
            " resigned_by, draw_claim, declared_move, engine_ref, session_snapshot FROM games WHERE id = ?", (game_id,)
        ).fetchone()
        if row is None:
            raise StorageError(f"No saved game with id {game_id}.")
        try:
            moves = tuple(Move.from_uci(token) for token in row[3].split())
            # Older imports ignored a lone FEN or Variant tag. The saved FEN and moves still have to match.
            pgn = parse_pgn(row[4], historical_headers=True)
            resigned_by, draw_claim, declared_move, engine_ref, payload = row[10:]
            saved = SavedGame(
                row[0], row[1], row[2], moves, *row[4:10], pgn_tags=pgn.tags,
                resigned_by=Color(resigned_by) if resigned_by is not None else None,
                draw_claim=DrawClaim[draw_claim] if draw_claim is not None else None,
                declared_move=Move.from_uci(declared_move) if declared_move is not None else None,
                engine_ref=engine_ref,
                session_snapshot=GameSessionSnapshot.decode(payload) if payload is not None else None,
                clock_annotations=pgn.clock_annotations,
            )
            if (pgn.moves != saved.moves or pgn.initial_state != parse_fen(saved.initial_fen)
                    or pgn.result != saved.result):
                raise StorageError(f"Saved game {game_id}: PGN and stored game data disagree.")
            if (saved.resigned_by and saved.draw_claim) or (saved.declared_move and saved.draw_claim is None):
                raise StorageError(f"Saved game {game_id}: invalid termination metadata.")
            if saved.resigned_by or saved.draw_claim:
                if saved.result == "*":
                    raise StorageError(f"Saved game {game_id}: termination requires a final result.")
                saved.to_game()
            if saved.session_snapshot is not None:
                clock = saved.session_snapshot.clock
                if saved.clock_annotations and (clock is None
                        or clock.move_annotations(len(saved.moves)) != saved.clock_annotations):
                    raise StorageError(f"Saved game {game_id}: PGN and stored clock data disagree.")
                self._validate_archive_snapshot(
                    saved.session_snapshot, saved.to_game(), saved.result, mode=saved.mode,
                    bot_color=saved.bot_color, bot_preset=saved.bot_preset, engine_ref=saved.engine_ref,
                )
        except (ValueError, KeyError, AttributeError, TypeError, RecursionError) as error:
            raise StorageError(f"Saved game {game_id} failed validation: {error}") from error
        return saved

    def list_games(self) -> list[tuple[int, str, str, str]]:
        return [tuple(r) for r in self._conn.execute(
            "SELECT id, created_utc, result, mode FROM games ORDER BY id DESC"
        )]

    def dashboard_counts(self) -> tuple[int, int, int, int]:
        return self._conn.execute(
            "SELECT (SELECT COUNT(*) FROM games),"
            " (SELECT COUNT(*) FROM studies WHERE archived=0),"
            " (SELECT COUNT(*) FROM saved_positions WHERE archived=0),"
            " (SELECT COUNT(*) FROM repertoires WHERE archived=0)"
        ).fetchone()

    def game_summaries(
        self, *, archived_from: str | None = None, archived_before: str | None = None,
        mode: str | None = None, result: str | None = None, engine_ref: str | None = None,
        bot_preset: str | None = None, time_control: TimeControl | None = None,
        has_analysis: bool | None = None, has_training: bool | None = None,
        favorite: bool | None = None, tag: str | None = None, limit: int | None = None,
    ) -> list[GameSummary]:
        if limit is not None and (type(limit) is not int or limit < 1):
            raise ValueError("Invalid game summary limit.")
        query = "SELECT id, created_utc, result, pgn, favorite"
        if time_control is not None:
            query += ", session_snapshot"
        clauses = []
        parameters = []
        for field, operator, value in (
            ("created_utc", ">=", archived_from), ("created_utc", "<", archived_before),
            ("mode", "=", mode), ("result", "=", result), ("engine_ref", "=", engine_ref),
            ("bot_preset", "=", bot_preset), ("favorite", "=", favorite),
        ):
            if value is not None:
                clauses.append(f"g.{field} {operator} ?")
                parameters.append(value)
        for table, required in (("analysis_reports", has_analysis), ("training_candidates", has_training)):
            if required is not None:
                condition = f"EXISTS (SELECT 1 FROM {table} WHERE source_game_id = g.id)"
                if table == "training_candidates":
                    condition = (
                        f"({condition} OR EXISTS (SELECT 1 FROM analysis_training_candidates WHERE source_game_id = g.id))"
                    )
                clauses.append(condition if required else f"NOT {condition}")
        if tag is not None:
            clauses.append("EXISTS (SELECT 1 FROM game_tags WHERE game_id = g.id AND tag = ?)")
            parameters.append(unicodedata.normalize("NFC", tag))
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        query += f" FROM games AS g{where} ORDER BY id DESC"
        if limit is not None and time_control is None:
            query += " LIMIT ?"
            parameters.append(limit)
        summaries = []
        for game_id, created, game_result, pgn, is_favorite, *snapshot in self._conn.execute(query, parameters):
            try:
                tags = read_pgn_headers(pgn)
            except (ChessError, AttributeError, TypeError):
                tags = {}
            if time_control is not None:
                if snapshot[0] is None:
                    base, initial_ms = divmod(time_control.initial_ms, 1000)
                    increment, increment_ms = divmod(time_control.increment_ms, 1000)
                    tags_matching = {f"{base}+{increment}"}
                    if increment == 0:
                        tags_matching.add(str(base))
                    if initial_ms or increment_ms or tags.get("TimeControl") not in tags_matching:
                        continue
                else:
                    try:
                        if GameSessionSnapshot.decode(snapshot[0]).setup.time_control != time_control:
                            continue
                    except (TypeError, ValueError, RecursionError):
                        continue
            summaries.append(GameSummary(
                game_id, created, game_result, tags.get("White", ""), tags.get("Black", ""), tags.get("Event", ""),
                bool(is_favorite),
            ))
            if len(summaries) == limit:
                break
        return summaries

    def archive_tags(self) -> tuple[str, ...]:
        return tuple(row[0] for row in self._conn.execute("SELECT DISTINCT tag FROM game_tags ORDER BY tag"))

    def archive_labels(self, game_id: int) -> ArchiveLabels:
        fields = self._conn.execute(
            "SELECT g.favorite, t.tag FROM games g LEFT JOIN game_tags t ON t.game_id = g.id "
            "WHERE g.id = ? ORDER BY t.tag", (game_id,),
        ).fetchall()
        if not fields:
            raise StorageError(f"No saved game with id {game_id}.")
        return ArchiveLabels(bool(fields[0][0]), tuple(tag for _, tag in fields if tag is not None))

    @staticmethod
    def _check_archive_labels(favorite: bool, tags: tuple[str, ...]) -> None:
        if (type(favorite) is not bool or len(tags) > 20
                or any(not isinstance(tag, str) or not 1 <= len(tag) <= 64 or tag != tag.strip()
                       or any(ord(char) < 32 for char in tag) for tag in tags)):
            raise ValueError("Invalid archive favorite or tags.")

    def _validate_archive_labels(self) -> None:
        for (game_id,) in self._conn.execute("SELECT DISTINCT game_id FROM game_tags"):
            labels = self.archive_labels(game_id)
            try:
                self._check_archive_labels(labels.favorite, labels.tags)
            except ValueError as error:
                raise StorageError(f"Invalid archive labels for game {game_id}.") from error

    def set_archive_labels(self, game_id: int, *, favorite: bool, tags: tuple[str, ...] = (),
                           expected: ArchiveLabels | None = None) -> None:
        self._check_archive_labels(favorite, tags)
        tags = tuple(sorted({unicodedata.normalize("NFC", tag) for tag in tags}))
        with self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            if expected is not None and self.archive_labels(game_id) != expected:
                raise SessionConflict("Archive labels changed. Refresh before editing.")
            cursor = self._conn.execute("UPDATE games SET favorite = ? WHERE id = ?", (favorite, game_id))
            if cursor.rowcount != 1:
                raise StorageError(f"No saved game with id {game_id}.")
            self._conn.execute("DELETE FROM game_tags WHERE game_id = ?", (game_id,))
            self._conn.executemany("INSERT INTO game_tags (game_id, tag) VALUES (?, ?)",
                                   ((game_id, tag) for tag in tags))

    def delete_game(self, game_id: int) -> None:
        self._conn.execute("DELETE FROM games WHERE id = ?", (game_id,))

    def import_pgn(self, text: str, *, mode: str = "imported", max_plies: int | None = None) -> int:
        document = parse_pgn(text, max_plies=max_plies)
        tags = {k: v for k, v in document.tags if k not in ("SetUp", "FEN", "Result")}
        return self.save_game(
            document.new_game(), mode=mode, headers=tags, result=document.result,
            clock_annotations=document.clock_annotations,
        )

    def import_pgn_file(self, source: Path) -> int:
        """Import one UTF-8 PGN game after size, text and move validation."""
        if not source.is_file():
            raise StorageError("Choose a regular PGN file.")
        with source.open("rb") as handle:
            data = handle.read(MAX_PGN_FILE_BYTES + 1)
        if len(data) > MAX_PGN_FILE_BYTES:
            raise StorageError(f"PGN file exceeds {MAX_PGN_FILE_BYTES // 1024} KiB.")
        text = data.decode("utf-8-sig")
        if not text.strip() or any(ord(char) < 32 and char not in "\t\n\r" for char in text):
            raise StorageError("PGN file is empty or contains invalid control characters.")
        return self.import_pgn(text, max_plies=MAX_PGN_FILE_PLIES)

    def export_pgn_file(self, game_id: int, destination: Path) -> None:
        """Export one validated game and replace the destination atomically."""
        if destination.suffix.lower() != ".pgn":
            raise StorageError("Choose a destination with the .pgn extension.")
        if destination.exists() and destination.samefile(self.path):
            raise StorageError("The active database cannot be overwritten.")
        write_atomic_export(destination, self.export_pgn([game_id]).encode("utf-8"))

    def export_pgn(self, game_ids: list[int] | None = None) -> str:
        ids = game_ids if game_ids is not None else [r[0] for r in reversed(self.list_games())]
        return "\n\n".join(self.load_game(i).pgn for i in ids) + ("\n" if ids else "")

    def save_analysis_report(self, game_id: int, progress: AnalysisProgress) -> None:
        source = self.load_game(game_id).to_game()
        payload = encode_report(progress, source)
        name = progress.results[0].configuration.engine_name
        values = progress.job_id, game_id, _now(), name, progress.total, payload
        cursor = self._conn.execute(
            "INSERT INTO analysis_reports(run_id, source_game_id, created_utc, engine_name, position_count, report) "
            "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(run_id) DO NOTHING", values,
        )
        if not cursor.rowcount:
            existing = self._conn.execute(
                "SELECT source_game_id, report FROM analysis_reports WHERE run_id = ?", (progress.job_id,),
            ).fetchone()
            if existing != (game_id, payload):
                raise StorageError("Analysis run identifier already refers to a different report.")

    def analysis_reports(self) -> tuple[AnalysisReportSummary, ...]:
        rows = self._conn.execute(
            "SELECT run_id, source_game_id, created_utc, engine_name, position_count "
            "FROM analysis_reports ORDER BY created_utc DESC, rowid DESC"
        )
        return tuple(AnalysisReportSummary(*row) for row in rows)

    def load_analysis_report(self, run_id: str) -> tuple[int, AnalysisProgress]:
        row = self._conn.execute(
            "SELECT source_game_id, engine_name, position_count, "
            "CASE WHEN length(CAST(report AS BLOB)) <= ? THEN report END "
            "FROM analysis_reports WHERE run_id = ?", (MAX_REPORT_BYTES, run_id),
        ).fetchone()
        if row is None:
            raise StorageError("Analysis report is no longer available.")
        game_id, engine_name, count, payload = row
        try:
            report = decode_report(payload, self.load_game(game_id).to_game())
            if (report.job_id, report.results[0].configuration.engine_name, report.total) != (run_id, engine_name, count):
                raise ValueError("Analysis index differs from the saved report.")
        except ValueError as error:
            raise StorageError(f"Invalid saved analysis: {error}") from error
        return game_id, report

    def save_analysis_training_candidate(self, report_id: str, ply: int) -> AnalysisTrainingCandidate:
        game_id, report = self.load_analysis_report(report_id)
        candidate = AnalysisTrainingCandidate.from_report(game_id, report, ply)
        payload = candidate.encode()
        AnalysisTrainingCandidate.decode(payload)
        inserted = self._conn.execute(
            "INSERT INTO analysis_training_candidates (candidate_id, source_game_id, source_report_id, payload) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(candidate_id) DO NOTHING",
            (candidate.candidate_id, game_id, report_id, payload),
        )
        if inserted.rowcount:
            return candidate
        stored = self._conn.execute(
            "SELECT payload FROM analysis_training_candidates WHERE candidate_id = ?", (candidate.candidate_id,),
        ).fetchone()
        if stored is None:
            raise StorageError("The duplicate training candidate is no longer available.")
        try:
            return AnalysisTrainingCandidate.decode(stored[0])
        except (TypeError, ValueError) as error:
            raise StorageError(f"Invalid analysis training candidate: {error}") from error

    def analysis_training_candidates(self) -> tuple[AnalysisTrainingCandidate, ...]:
        rows = self._conn.execute(
            "SELECT candidate_id, source_game_id, source_report_id, "
            "CASE WHEN length(CAST(payload AS BLOB)) <= ? THEN payload END "
            "FROM analysis_training_candidates WHERE source_kind = 'archive' ORDER BY rowid DESC", (MAX_CANDIDATE_BYTES,),
        )
        candidates = []
        try:
            for identity, game_id, report_id, payload in rows:
                candidate = AnalysisTrainingCandidate.decode(payload)
                if (identity != candidate.candidate_id
                        or (game_id is not None and game_id != candidate.source_game_id)
                        or (report_id is not None and report_id != candidate.report_id)):
                    raise ValueError("Training candidate index differs from its provenance.")
                candidates.append(candidate)
        except (ValueError, TypeError) as error:
            raise StorageError(f"Invalid analysis training candidate: {error}") from error
        return tuple(candidates)

    def update_candidate_practice(self, candidate_id: str) -> None:
        candidate = self._analysis_candidate(candidate_id)
        if candidate.status is CandidateStatus.LEGAL_POSITION:
            self._replace_candidate_status(candidate, CandidateStatus.FREE_PRACTICE)

    def record_candidate_validation(self, candidate_id: str, *, validated: bool, note: str) -> None:
        if not isinstance(note, str) or not 1 <= len(note) <= 1024:
            raise ValueError("Invalid candidate validation note.")
        candidate = self._analysis_candidate(candidate_id)
        status = CandidateStatus.VALIDATED_EXERCISE if validated else CandidateStatus.FREE_PRACTICE
        if candidate.status in (CandidateStatus.PERSONAL_PUZZLE, CandidateStatus.VALIDATED_EXERCISE):
            status = candidate.status
        self._replace_candidate_status(candidate, status, note=note)

    def _analysis_candidate(self, candidate_id: str) -> AnalysisTrainingCandidate:
        row = self._conn.execute(
            "SELECT payload FROM analysis_training_candidates WHERE candidate_id = ?", (candidate_id,),
        ).fetchone()
        if row is None:
            raise StorageError("The analysis training candidate is missing.")
        candidate = AnalysisTrainingCandidate.decode(row[0])
        if candidate.candidate_id != candidate_id:
            raise StorageError("Analysis training candidate identity differs.")
        return candidate

    def _replace_candidate_status(
        self, candidate: AnalysisTrainingCandidate, status: CandidateStatus, *, note: str | None = None,
    ) -> None:
        changed = self._conn.execute(
            "UPDATE analysis_training_candidates SET payload = ? WHERE candidate_id = ? AND payload = ?",
            (replace(candidate, status=status, validation_note=note).encode(), candidate.candidate_id, candidate.encode()),
        )
        if changed.rowcount != 1:
            raise StorageError("The training candidate changed in another window.")

    def save_personal_exercise(self, exercise: PersonalExercise) -> PersonalExercise:
        """Save a content revision idempotently while preserving existing provenance."""
        exercise.validate()
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            candidate = self._analysis_candidate(exercise.candidate_id) if exercise.source is None else None
            if exercise.source is not None:
                exercise.verify_rule_proof()
                source_payload = json.dumps(exercise.source.encode(), separators=(",", ":"))
                self._conn.execute(
                    "INSERT INTO analysis_training_candidates (candidate_id, payload, source_kind) "
                    "VALUES (?, ?, ?) ON CONFLICT(candidate_id) DO NOTHING",
                    (exercise.candidate_id, source_payload, exercise.source.kind),
                )
                self._verify_local_exercise_source(exercise)
            if candidate is not None and (exercise.source_game_id, exercise.report_id, exercise.initial_fen, exercise.history,
                    exercise.played_move) != (
                candidate.source_game_id, candidate.report_id, candidate.result.initial_fen,
                candidate.result.history, candidate.played_move,
            ):
                raise StorageError("The exercise does not match its training candidate.")
            old = self._conn.execute(
                "SELECT revision, checksum, payload FROM personal_exercise_revisions WHERE exercise_id = ? "
                "ORDER BY revision DESC LIMIT 1", (exercise.exercise_id,),
            ).fetchone()
            if old is not None and old[1] == exercise.content_sha256:
                saved = PersonalExercise.decode(old[2])
            else:
                saved = replace(exercise, revision=old[0] + 1 if old else 1)
                self._conn.execute(
                    "INSERT INTO personal_exercise_revisions VALUES (?, ?, ?, ?, ?, ?)",
                    (saved.exercise_id, saved.revision, saved.candidate_id, saved.content_sha256, saved.encode(), _now()),
                )
            self._conn.execute(
                "INSERT INTO personal_exercises (exercise_id) VALUES (?) ON CONFLICT(exercise_id) DO NOTHING",
                (saved.exercise_id,),
            )
            if candidate is not None and candidate.status is not CandidateStatus.PERSONAL_PUZZLE:
                self._replace_candidate_status(candidate, CandidateStatus.PERSONAL_PUZZLE)
            self._conn.execute("COMMIT")
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        return saved

    def _verify_local_exercise_source(self, exercise: PersonalExercise) -> None:
        source = exercise.source
        row = self._conn.execute(
            "SELECT source_kind, length(CAST(payload AS BLOB)), payload, source_game_id, source_report_id "
            "FROM analysis_training_candidates WHERE candidate_id = ?", (exercise.candidate_id,),
        ).fetchone()
        if (source is None or row is None or row[0] != source.kind or row[1] > 4096
                or row[3] is not None or row[4] is not None):
            raise StorageError("Invalid local exercise source index.")
        try:
            saved = json.loads(row[2])
            if not isinstance(saved, list) or len(saved) != 4 or saved[:3] != source.encode()[:3]:
                raise ValueError("The source identity differs.")
        except (ValueError, TypeError, RecursionError) as error:
            raise StorageError(f"Invalid local exercise source: {error}") from error

    def update_personal_exercise(
        self, exercise_id: str, *, title: str, note: str, favorite: bool, archived: bool, removed: bool = False,
    ) -> None:
        if len(title) > 120 or len(note) > 2048:
            raise ValueError("Personal exercise metadata is too long.")
        changed = self._conn.execute(
            "UPDATE personal_exercises SET title = ?, note = ?, favorite = ?, archived = ?, removed = ? "
            "WHERE exercise_id = ? AND removed = 0",
            (title, note, int(favorite), int(archived or removed), int(removed), exercise_id),
        )
        if changed.rowcount != 1:
            raise StorageError("The personal exercise no longer exists.")

    def edit_personal_exercise_details(
        self, exercise_id: str, *, title: str, note: str, expected_title: str, expected_note: str,
    ) -> None:
        """Edit descriptive fields without rewriting an exercise revision or its collection flags."""
        if len(title) > 120 or len(note) > 2048:
            raise ValueError("Personal exercise metadata is too long.")
        changed = self._conn.execute(
            "UPDATE personal_exercises SET title = ?, note = ? "
            "WHERE exercise_id = ? AND removed = 0 AND title = ? AND note = ?",
            (title, note, exercise_id, expected_title, expected_note),
        )
        if changed.rowcount != 1:
            raise StorageError("The exercise details changed or the exercise was removed.")

    def personal_exercise(self, key: PuzzleKey) -> PersonalExerciseEntry | None:
        identity = key.personal_revision
        if identity is None:
            return None
        row = self._conn.execute(
            "SELECT r.exercise_id, r.revision, r.candidate_id, r.checksum, r.payload, "
            "e.title, e.note, e.favorite, e.archived, e.removed, r.created_utc "
            "FROM personal_exercise_revisions r JOIN personal_exercises e USING(exercise_id) "
            "WHERE r.exercise_id = ? AND r.revision = ?", identity,
        ).fetchone()
        try:
            return self._read_personal_exercise(row) if row else None
        except (ValueError, TypeError) as error:
            raise StorageError(f"Invalid personal exercise: {error}") from error

    def _read_personal_exercise(self, row: tuple) -> PersonalExerciseEntry:
        identity, revision, candidate, checksum, payload, title, note, favorite, archived, removed, created = row
        exercise = PersonalExercise.decode(payload)
        if exercise.source is not None:
            self._verify_local_exercise_source(exercise)
        if ((exercise.exercise_id, exercise.revision, exercise.candidate_id, exercise.content_sha256)
                != (identity, revision, candidate, checksum)):
            raise StorageError("Stored personal exercise revision differs from its index.")
        return PersonalExerciseEntry(exercise, title, note, bool(favorite), bool(archived), bool(removed), created)

    def personal_exercises(
        self, *, include_archived: bool = False, include_history: bool = False,
        goal: ExerciseGoal | None = None, theme: str | None = None,
    ) -> tuple[PersonalExerciseEntry, ...]:
        rows = self._conn.execute(
            "SELECT r.exercise_id, r.revision, r.candidate_id, r.checksum, "
            "CASE WHEN length(CAST(r.payload AS BLOB)) <= ? THEN r.payload END, "
            "e.title, e.note, e.favorite, e.archived, e.removed, r.created_utc "
            "FROM personal_exercise_revisions r JOIN personal_exercises e USING(exercise_id) "
            "WHERE (? OR (e.archived = 0 AND e.removed = 0)) "
            "AND (? OR r.revision = (SELECT MAX(revision) FROM personal_exercise_revisions "
            "WHERE exercise_id = r.exercise_id)) ORDER BY r.created_utc DESC, r.exercise_id, r.revision",
            (MAX_EXERCISE_BYTES, include_archived, include_history),
        )
        try:
            entries = (self._read_personal_exercise(row) for row in rows)
            return tuple(entry for entry in entries if (goal is None or entry.exercise.goal is goal)
                         and (theme is None or theme in entry.exercise.themes))
        except (TypeError, ValueError) as error:
            raise StorageError(f"Invalid personal exercise: {error}") from error

    def _validate_training_candidate(self, candidate: TrainingCandidate) -> None:
        positions = self.load_game(candidate.source_game_id).to_game().played_positions()
        if candidate.ply >= len(positions) or to_fen(positions[candidate.ply]) != candidate.fen:
            raise StorageError("Training position does not match the saved game.")

    def save_training_candidate(self, candidate: TrainingCandidate) -> None:
        self._validate_training_candidate(candidate)
        self._conn.execute(
            "INSERT INTO training_candidates(source_game_id, ply, fen) VALUES (?, ?, ?) "
            "ON CONFLICT(source_game_id, ply) DO NOTHING",
            (candidate.source_game_id, candidate.ply, candidate.fen),
        )

    def training_candidates(self) -> tuple[TrainingCandidate, ...]:
        rows = self._conn.execute(
            "SELECT source_game_id, ply, fen FROM training_candidates ORDER BY source_game_id DESC, ply"
        )
        try:
            return tuple(TrainingCandidate(*row) for row in rows)
        except (ValueError, TypeError) as error:
            raise StorageError(f"Invalid training candidate: {error}") from error

    def training_chains(self) -> tuple[TrainingChain, ...]:
        return tuple(self._decode_chain(chain_id, payload) for chain_id, payload in self._conn.execute(
            "SELECT chain_id, payload FROM training_chain_definitions ORDER BY chain_id"
        ))

    @staticmethod
    def _decode_chain(chain_id: str, payload: str) -> TrainingChain:
        chain = TrainingChain.decode(payload)
        if chain.chain_id != chain_id or chain_id == DEMO_MATE_CHAIN.chain_id:
            raise StorageError("Invalid training chain identity.")
        return chain

    def completed_training_chains(self) -> frozenset[str]:
        return frozenset(row[0] for row in self._conn.execute(
            "SELECT DISTINCT chain_id FROM training_chain_completions WHERE passed = 1"
        ))

    def _check_prerequisite_dag(self, chain: TrainingChain) -> None:
        if chain.chain_id in chain.prerequisites or len(set(chain.prerequisites)) != len(chain.prerequisites):
            raise ValueError("Invalid or duplicate chain prerequisites.")
        known: dict[str, tuple[str, ...]] = {DEMO_MATE_CHAIN.chain_id: DEMO_MATE_CHAIN.prerequisites}
        for row_id, payload in self._conn.execute("SELECT chain_id, payload FROM training_chain_definitions"):
            known[row_id] = self._decode_chain(row_id, payload).prerequisites
        for prereq in chain.prerequisites:
            if prereq not in known:
                raise ValueError(f"Unknown prerequisite chain {prereq!r}.")
        known[chain.chain_id] = chain.prerequisites
        # Iterative cycle detection from chain.chain_id
        stack = list(chain.prerequisites)
        visited: set[str] = set()
        while stack:
            current = stack.pop()
            if current == chain.chain_id:
                raise ValueError("Prerequisite cycle detected.")
            if current in visited:
                continue
            visited.add(current)
            if len(visited) > 1000:
                raise ValueError("Prerequisite graph limit exceeded.")
            stack.extend(known.get(current, ()))

    def chain_eligibility(self, chain_id: str) -> ChainEligibility:
        if chain_id == DEMO_MATE_CHAIN.chain_id:
            return ChainEligibility(chain_id, "eligible")
        row = self._conn.execute(
            "SELECT payload FROM training_chain_definitions WHERE chain_id = ?", (chain_id,),
        ).fetchone()
        if row is None:
            return ChainEligibility(chain_id, "unavailable", reason="Chain definition not found.")
        chain = self._decode_chain(chain_id, row[0])
        completed = self.completed_training_chains()
        missing = tuple(req for req in chain.prerequisites if req not in completed)
        if missing:
            return ChainEligibility(chain_id, "blocked", missing, "Unmet prerequisites.")
        return ChainEligibility(chain_id, "eligible")

    def save_training_chain(self, chain: TrainingChain, catalog: Mapping[PuzzleKey, TrainingTask]) -> None:
        if chain.chain_id == DEMO_MATE_CHAIN.chain_id:
            raise StorageError("The bundled chain cannot be replaced.")
        payload = chain.encode()
        self._decode_chain(chain.chain_id, payload)
        self._check_prerequisite_dag(chain)
        try:
            tasks = tuple(catalog[key] for key in chain.tasks)
        except KeyError as error:
            raise ValueError(f"Training task missing from catalog: {error}") from error
        signature = chain._signature(tasks)
        changed = self._conn.execute(
            "INSERT INTO training_chain_definitions VALUES (?, ?, ?) ON CONFLICT(chain_id) DO NOTHING",
            (chain.chain_id, signature, payload),
        )
        if changed.rowcount != 1:
            stored = self._conn.execute(
                "SELECT signature, payload FROM training_chain_definitions WHERE chain_id = ?", (chain.chain_id,),
            ).fetchone()
            if stored != (signature, payload):
                raise StorageError("This chain ID already has a different definition.")

    def _validate_training_checkpoint(
        self, checkpoint: TrainingCheckpoint, catalog: Mapping[PuzzleKey, TrainingTask] | None = None,
    ) -> TrainingChain:
        if checkpoint.chain_id == DEMO_MATE_CHAIN.chain_id:
            DEMO_MATE_CHAIN.resume(demo_chain_catalog(load_demo_pack()), checkpoint)
            return DEMO_MATE_CHAIN
        row = self._conn.execute(
            "SELECT signature, payload FROM training_chain_definitions WHERE chain_id = ?", (checkpoint.chain_id,),
        ).fetchone()
        if row is None or row[0] != checkpoint.signature:
            raise ValueError("Unknown or changed training chain.")
        chain = self._decode_chain(checkpoint.chain_id, row[1])
        keys = tuple(item.key for item in checkpoint.attempts)
        if checkpoint.active:
            keys += (checkpoint.active.started.key,)
        if keys != chain.tasks[:len(keys)]:
            raise ValueError("Checkpoint tasks do not match the chain.")
        if catalog is not None:
            chain.resume(catalog, checkpoint, completed_chains=self.completed_training_chains())
        else:
            for key in chain.tasks:
                if key.personal_revision is None:
                    continue
                entry = self.personal_exercise(key)
                if entry is None:
                    raise ValueError("The saved chain references a missing personal revision.")
                if checkpoint.active is not None and checkpoint.active.started.key == key:
                    checkpoint.active.restore(PuzzleSession(entry.exercise, clock=lambda: 0.0))
        return chain

    @staticmethod
    def _chain_attempt_values(attempt: TrainingAttempt) -> tuple:
        return (attempt.key.pack_id, attempt.key.puzzle_id, attempt.recorded_at.isoformat(),
                int(attempt.status is AttemptStatus.SOLVED), attempt.mistakes, attempt.hints_used,
                attempt.duration_ms)

    def _verify_chain_attempt(self, attempt: TrainingAttempt) -> None:
        row = self._conn.execute(
            "SELECT pack_id, puzzle_id, attempted_utc, solved, mistakes, hints_used, duration_ms, status, themes, rating "
            "FROM puzzle_attempts WHERE attempt_uid = ?", (attempt.attempt_id,),
        ).fetchone()
        if row is None and not attempt.counted and attempt.themes is None:
            return  # Historical checkpoints did not persist ungraded attempts.
        themes = json.dumps(attempt.themes, separators=(",", ":")) if attempt.themes is not None else None
        if (row is None or row[:7] != self._chain_attempt_values(attempt)
                or (row[7] is not None and row[7:] != (attempt.status.value, themes, attempt.rating))
                or (row[7] is None and (not attempt.counted or attempt.themes is not None))):
            raise StorageError("Training attempt differs from its checkpoint.")

    def record_training_attempt(self, attempt: TrainingAttempt) -> None:
        if attempt.status is AttemptStatus.STARTED:
            raise ValueError("A running attempt belongs in a checkpoint.")
        themes = json.dumps(attempt.themes, separators=(",", ":")) if attempt.themes is not None else None
        result = self._conn.execute(
            "INSERT INTO puzzle_attempts(pack_id, puzzle_id, attempted_utc, solved, mistakes, hints_used, "
            "duration_ms, attempt_uid, status, themes, rating) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(attempt_uid) DO NOTHING",
            (*self._chain_attempt_values(attempt), attempt.attempt_id, attempt.status, themes, attempt.rating),
        )
        if not result.rowcount:
            self._verify_chain_attempt(attempt)

    def training_attempts(self, pack_id: str | None = None) -> tuple[TrainingAttempt, ...]:
        result = []
        rows = self._conn.execute(
            "SELECT id, pack_id, puzzle_id, attempted_utc, solved, mistakes, hints_used, duration_ms, "
            "attempt_uid, status, themes, rating FROM puzzle_attempts WHERE (? IS NULL OR pack_id = ?) ORDER BY id",
            (pack_id, pack_id),
        )
        try:
            for row in rows:
                attempt = TrainingAttempt.from_legacy(*row[:8])
                uid, status, themes, rating = row[8:]
                if status is not None:
                    decoded_themes = json.loads(themes) if themes is not None else None
                    if decoded_themes is not None and not isinstance(decoded_themes, list):
                        raise ValueError("Invalid historical theme snapshot.")
                    attempt = replace(attempt, attempt_id=uid, status=AttemptStatus(status),
                                      themes=tuple(decoded_themes) if decoded_themes is not None else None, rating=rating)
                    if attempt.status is AttemptStatus.STARTED or (attempt.status is AttemptStatus.SOLVED) != bool(row[4]):
                        raise ValueError("Inconsistent persisted attempt status.")
                result.append(attempt)
        except (ValueError, OverflowError, TypeError) as error:
            raise StorageError(f"Invalid training history: {error}") from error
        return tuple(result)

    def save_training_checkpoint(
        self, checkpoint: TrainingCheckpoint, *, expected_revision: int, hint_stage: int,
        catalog: Mapping[PuzzleKey, TrainingTask] | None = None,
    ) -> int:
        """Save the session and grade each completed attempt exactly once."""
        if checkpoint.chain_id != DEMO_MATE_CHAIN.chain_id and catalog is None:
            raise ValueError("A local task resolver is required for checkpoint writes.")
        chain = self._validate_training_checkpoint(checkpoint, catalog)
        payload = checkpoint.encode()
        revision = expected_revision + 1
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            if self._conn.execute(
                "SELECT 1 FROM training_session_outcomes WHERE session_id = ? AND outcome = 'aborted'",
                (checkpoint.session_id,),
            ).fetchone():
                raise SessionConflict("An aborted training session cannot be resumed by a late update.")
            previous = self.load_training_checkpoint(checkpoint.chain_id)
            if (previous[1] if previous else 0) != expected_revision:
                raise StorageError("The training chain was changed by another window.")
            if previous is not None:
                old = previous[0]
                if old.session_id == checkpoint.session_id:
                    if checkpoint.attempts[:len(old.attempts)] != old.attempts:
                        raise StorageError("Saved training attempts cannot be changed.")
                elif len(old.attempts) < len(chain.tasks):
                    raise StorageError("Complete or keep the existing training session before restarting.")
            self._conn.execute(
                "INSERT INTO training_checkpoints(chain_id, revision, hint_stage, payload) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(chain_id) DO UPDATE SET revision = excluded.revision, "
                "hint_stage = excluded.hint_stage, payload = excluded.payload",
                (checkpoint.chain_id, revision, hint_stage, payload),
            )
            for attempt in checkpoint.attempts:
                self.record_training_attempt(attempt)
            if len(checkpoint.attempts) == len(chain.tasks):
                passed = all(
                    attempt.clean if chain.completion.value == "clean" else attempt.status is AttemptStatus.SOLVED
                    for attempt in checkpoint.attempts
                )
                self._conn.execute(
                    "INSERT INTO training_chain_completions VALUES (?, ?, ?, ?) ON CONFLICT(session_id) DO NOTHING",
                    (checkpoint.session_id, checkpoint.chain_id, checkpoint.attempts[-1].recorded_at.isoformat(),
                     int(passed)),
                )
                self._conn.execute(
                    "INSERT INTO training_session_outcomes(session_id, chain_id, outcome, started_utc, ended_utc, attempts_count, definition_signature, source_snapshot) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(session_id) DO NOTHING",
                    (
                        checkpoint.session_id,
                        checkpoint.chain_id,
                        "completed_passed" if passed else "completed_not_passed",
                        checkpoint.attempts[0].recorded_at.isoformat() if checkpoint.attempts else None,
                        checkpoint.attempts[-1].recorded_at.isoformat(),
                        len(checkpoint.attempts),
                        checkpoint.signature,
                        json.dumps([k.source.value for k in chain.tasks], separators=(",", ":")),
                    ),
                )
            self._conn.execute("COMMIT")
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        return revision

    def abort_training_session(
        self,
        chain_id: str,
        *,
        expected_revision: int,
        session_id: str,
        aborted_at: datetime,
        replacement: TrainingCheckpoint | None = None,
        catalog: Mapping[PuzzleKey, TrainingTask] | None = None,
    ) -> int:
        """Abort the old session and optionally install a fresh checkpoint atomically."""

        if replacement is not None and (
            replacement.chain_id != chain_id or replacement.session_id == session_id
            or replacement.attempts or replacement.active is None or catalog is None
        ):
            raise ValueError("A replacement must start a fresh attempt in the same chain.")
        if aborted_at.utcoffset() is None:
            raise ValueError("Abort timestamp must be timezone-aware.")
        ended = aborted_at.astimezone(timezone.utc).isoformat()
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            current = self.load_training_checkpoint(chain_id)
            if current is None or current[1] != expected_revision:
                raise SessionConflict("The training checkpoint changed before abort.")
            checkpoint, _, _ = current
            if checkpoint.session_id != session_id:
                raise SessionConflict("Session ID mismatch during abort.")
            if replacement is not None:
                self._validate_training_checkpoint(replacement, catalog)
                if self._conn.execute(
                    "SELECT 1 FROM training_session_outcomes WHERE session_id = ?", (replacement.session_id,),
                ).fetchone():
                    raise SessionConflict("Replacement training session already ended.")
            if checkpoint.active is not None:
                active = checkpoint.active
                finished = TrainingAttempt(
                    attempt_id=active.started.attempt_id,
                    key=active.started.key,
                    recorded_at=max(aborted_at, active.started.recorded_at),
                    status=(AttemptStatus.ABANDONED if active.status is AttemptStatus.STARTED else active.status),
                    mistakes=active.mistakes,
                    hints_used=active.hints_used,
                    duration_ms=active.elapsed_ms,
                    themes=active.started.themes,
                    rating=active.started.rating,
                )
                self.record_training_attempt(finished)
            self._conn.execute(
                "INSERT INTO training_session_outcomes(session_id, chain_id, outcome, started_utc, ended_utc, attempts_count, definition_signature, source_snapshot) "
                "VALUES (?, ?, 'aborted', ?, ?, ?, ?, NULL) ON CONFLICT(session_id) DO NOTHING",
                (
                    session_id,
                    chain_id,
                    checkpoint.attempts[0].recorded_at.isoformat() if checkpoint.attempts else ended,
                    ended,
                    len(checkpoint.attempts),
                    checkpoint.signature,
                ),
            )
            if replacement is None:
                self._conn.execute("DELETE FROM training_checkpoints WHERE chain_id = ?", (chain_id,))
            else:
                self._conn.execute(
                    "UPDATE training_checkpoints SET revision=?, hint_stage=0, payload=? WHERE chain_id=?",
                    (expected_revision + 1, replacement.encode(), chain_id),
                )
            self._conn.execute("COMMIT")
        except BaseException:
            self._conn.execute("ROLLBACK")
            raise
        return expected_revision + 1

    def training_session_outcomes(self, *, chain_id: str | None = None) -> tuple[ChainSessionOutcome, ...]:
        if chain_id is None:
            rows = self._conn.execute(
                "SELECT session_id, chain_id, outcome, ended_utc, attempts_count, started_utc, definition_signature, source_snapshot "
                "FROM training_session_outcomes ORDER BY ended_utc, session_id"
            )
        else:
            rows = self._conn.execute(
                "SELECT session_id, chain_id, outcome, ended_utc, attempts_count, started_utc, definition_signature, source_snapshot "
                "FROM training_session_outcomes WHERE chain_id = ? ORDER BY ended_utc, session_id",
                (chain_id,),
            )
        return tuple(
            ChainSessionOutcome(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7])
            for r in rows
        )

    def load_training_checkpoint(self, chain_id: str) -> tuple[TrainingCheckpoint, int, int] | None:
        row = self._conn.execute(
            "SELECT revision, hint_stage, CASE WHEN length(CAST(payload AS BLOB)) <= ? THEN payload END "
            "FROM training_checkpoints WHERE chain_id = ?", (MAX_TRAINING_CHECKPOINT_BYTES, chain_id),
        ).fetchone()
        if row is None:
            return None
        revision, hint_stage, payload = row
        try:
            checkpoint = TrainingCheckpoint.decode(payload)
            if (checkpoint.chain_id != chain_id or type(revision) is not int or revision < 1
                    or type(hint_stage) is not int or not 0 <= hint_stage <= 2):
                raise ValueError("Invalid training checkpoint index.")
        except (TypeError, ValueError) as error:
            raise StorageError(f"Invalid saved training chain: {error}") from error
        return checkpoint, revision, hint_stage

    # ----- puzzles -----------------------------------------------------
    def record_puzzle_attempt(
        self, pack_id: str, puzzle_id: str, *, solved: bool, mistakes: int, hints_used: int,
        duration_ms: int | None,
    ) -> None:
        self._conn.execute(
            "INSERT INTO puzzle_attempts (pack_id, puzzle_id, attempted_utc, solved, mistakes, hints_used, duration_ms)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (pack_id, puzzle_id, _now(), int(solved), mistakes, hints_used, duration_ms),
        )

    def puzzle_progress(self, pack_id: str, puzzle_id: str) -> PuzzleProgress | None:
        row = self._conn.execute(
            "SELECT pack_id, puzzle_id, attempts, solved, clean_solves, best_duration_ms, last_attempt_utc"
            " FROM puzzle_progress WHERE pack_id = ? AND puzzle_id = ?", (pack_id, puzzle_id)
        ).fetchone()
        if row is None:
            return None
        return PuzzleProgress(row[0], row[1], row[2], bool(row[3]), row[4], row[5], row[6])

    def solved_puzzle_ids(self, pack_id: str) -> set[str]:
        return {r[0] for r in self._conn.execute(
            "SELECT puzzle_id FROM puzzle_progress WHERE pack_id = ? AND solved = 1", (pack_id,)
        )}

    def puzzle_training_ids(self, pack_id: str) -> tuple[set[str], set[str]]:
        """Return solved ids and attempted ids still missing a clean solve."""
        solved: set[str] = set()
        review: set[str] = set()
        for puzzle_id, was_solved, clean_solves in self._conn.execute(
            "SELECT puzzle_id, solved, clean_solves FROM puzzle_progress WHERE pack_id = ?", (pack_id,),
        ):
            if was_solved:
                solved.add(puzzle_id)
            if not clean_solves:
                review.add(puzzle_id)
        return solved, review

    def due_puzzle_ids(self, pack_id: str, *, now: datetime) -> set[str]:
        """Project due reviews from the attempts of the selected pack."""
        if now.utcoffset() is None:
            raise ValueError("Review time must include a timezone.")
        progress = summarize_attempts(
            attempt for attempt in self.training_attempts(pack_id) if attempt.recorded_at <= now
        )
        return {key.puzzle_id for key, item in progress.items() if item.due_at <= now}

    def latest_puzzle_attempt(self, pack_id: str, puzzle_id: str) -> PuzzleAttempt | None:
        row = self._conn.execute(
            "SELECT solved, mistakes, hints_used, duration_ms FROM puzzle_attempts"
            " WHERE pack_id = ? AND puzzle_id = ? AND (status IS NULL OR status IN ('solved','revealed','unsolved'))"
            " ORDER BY id DESC LIMIT 1", (pack_id, puzzle_id),
        ).fetchone()
        return PuzzleAttempt(bool(row[0]), row[1], row[2], row[3]) if row is not None else None

    def statistics(self) -> Statistics:
        games = self._conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
        attempted, solved, clean = self._conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(solved), 0), COALESCE(SUM(clean_solves > 0), 0) FROM puzzle_progress"
        ).fetchone()
        return Statistics(games, attempted, solved, clean)
