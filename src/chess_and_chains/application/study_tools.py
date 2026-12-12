"""Typed, Tk-free application contracts for Study & Position Tools (VI).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ..chess import GameState, GameStatus, Move
from ..chess.endgames import (
    EndgameCategory,
    EndgameCollectionView,
    EndgameEvidence,
    EndgameGoal,
    EndgameItemView,
    build_endgame_collection,
)
from ..chess.openings import (
    OpeningExplorerView,
    OpeningMoveStat,
    RepertoireGraphView,
    RepertoireSummary,
)
from ..chess.positions import PositionDraft, PositionLaunchRequest, PositionValidationReport
from ..chess.studies import StudyAnnotation, StudyGame
from ..puzzles.personal import PersonalExercise
from ..storage.positions import SavedPosition
from ..storage.studies import StoredStudyAnalysis, StudyGameSummary, StudyLibrarySummary, StudyRepository


@dataclass(frozen=True, slots=True)
class StudyOpenRequest:
    database: Path
    study_id: str
    game_id: str
    revision: int
    node_id: str | None


@dataclass(frozen=True, slots=True)
class OpenedStudy:
    game: StudyGame
    node_id: str
    state: GameState
    moves: tuple[Move, ...]
    last_move: Move | None
    in_check: bool
    rows: tuple[tuple[str, str | None, str], ...]
    notation: tuple[tuple[str, tuple[str, str]], ...]
    structure: tuple[tuple[str, str | None, Move | None], ...]


def load_study(request: StudyOpenRequest, checkpoint: Callable[[], None]) -> OpenedStudy:
    game, notation = StudyRepository.read_game(
        request.database, request.study_id, request.game_id, request.revision, checkpoint,
    )
    node_id = request.node_id if request.node_id is not None and (request.node_id == game.root.node_id or request.node_id in notation) else game.root.node_id
    position = game.path(node_id).replay(historical=True, checkpoint=checkpoint)
    moves = position.rules.legal_moves(position.state) if position.outcome().status is GameStatus.ACTIVE else ()
    checkpoint()
    return OpenedStudy(
        game, node_id, position.state, tuple(moves), position.moves[-1] if position.moves else None,
        position.rules.is_in_check(position.state),
        tuple((node.node_id, node.parent_id, " ".join(notation.get(node.node_id, ()))) for node in game.nodes),
        tuple(notation.items()),
        tuple((node.node_id, node.parent_id, node.move) for node in game.nodes),
    )


@dataclass(frozen=True, slots=True)
class PositionEditorView:
    draft_id: str | None
    revision: int
    fen: str
    report: PositionValidationReport
    playable: bool
    terminal: bool


@dataclass(frozen=True, slots=True)
class PositionSummary:
    position_id: str
    revision: int
    title: str
    fen: str
    source: str
    modified_utc: str
    valid: bool


@dataclass(frozen=True, slots=True)
class StudyNodeView:
    game_id: str
    node_id: str
    parent_id: str | None
    uci: str | None
    fen: str
    path_fingerprint: str
    annotations: tuple[StudyAnnotation, ...]
    has_analysis: bool


@dataclass(frozen=True, slots=True)
class StudyTreeView:
    game_id: str
    root_id: str
    selected_node_id: str
    node_count: int
    mainline_ids: tuple[str, ...]
    selected_view: StudyNodeView


@dataclass(frozen=True, slots=True)
class StudyAnalysisView:
    run_id: str
    node_id: str
    path_fingerprint: str
    saved_at: str
    cached: bool
    line_count: int


@dataclass(frozen=True, slots=True)
class StudyLearningLink:
    exercise_id: str
    revision: int
    source_kind: str
    source_id: str
    anchor: str
    source_revision: int | None
    goal: str
    method: str


@dataclass(frozen=True, slots=True)
class BentoPointData:
    """Generic numeric/optional point mapping compatible with future Glide Bento."""

    point_id: str
    label: str
    value: float | None
    denominator: int


def build_position_summary(saved: SavedPosition) -> PositionSummary:
    report = saved.draft.validate()
    return PositionSummary(
        position_id=saved.position_id,
        revision=saved.revision,
        title=saved.title,
        fen=saved.draft.draft_fen(),
        source=saved.source,
        modified_utc=saved.modified_utc,
        valid=report.valid,
    )


def build_study_tree_view(
    study_game: StudyGame,
    selected_node_id: str,
    *,
    analyses: tuple[StoredStudyAnalysis, ...] = (),
) -> StudyTreeView:
    node = next(item for item in study_game.nodes if item.node_id == selected_node_id)
    path = study_game.path(selected_node_id)
    state = path.replay(historical=True).state
    from ..chess import to_fen

    node_view = StudyNodeView(
        game_id=study_game.game_id,
        node_id=node.node_id,
        parent_id=node.parent_id,
        uci=node.move.to_uci() if node.move else None,
        fen=to_fen(state),
        path_fingerprint=path.fingerprint,
        annotations=node.annotations,
        has_analysis=bool(analyses),
    )
    return StudyTreeView(
        game_id=study_game.game_id,
        root_id=study_game.root.node_id,
        selected_node_id=selected_node_id,
        node_count=len(study_game.nodes),
        mainline_ids=tuple(item.node_id for item in study_game.mainline()),
        selected_view=node_view,
    )


def build_study_learning_link(exercise: PersonalExercise) -> StudyLearningLink | None:
    if exercise.source is None:
        return None
    return StudyLearningLink(
        exercise_id=exercise.exercise_id,
        revision=exercise.revision,
        source_kind=exercise.source.kind,
        source_id=exercise.source.source_id,
        anchor=exercise.source.anchor,
        source_revision=exercise.source.revision,
        goal=exercise.goal.value,
        method=exercise.method.value,
    )


def bento_points_for_opening_moves(view: OpeningExplorerView) -> tuple[BentoPointData, ...]:
    """Map OpeningExplorerView moves to generic numeric points preserving None."""
    return tuple(
        BentoPointData(
            point_id=move.uci,
            label=move.san,
            value=move.played_share,
            denominator=view.played_denominator,
        )
        for move in view.moves
    )


__all__ = [
    "BentoPointData",
    "EndgameCategory",
    "EndgameCollectionView",
    "EndgameEvidence",
    "EndgameGoal",
    "EndgameItemView",
    "OpeningExplorerView",
    "OpeningMoveStat",
    "PositionDraft",
    "PositionEditorView",
    "PositionLaunchRequest",
    "PositionSummary",
    "PositionValidationReport",
    "RepertoireGraphView",
    "RepertoireSummary",
    "StudyAnalysisView",
    "StudyGameSummary",
    "StudyLearningLink",
    "StudyLibrarySummary",
    "StudyNodeView",
    "StudyTreeView",
    "bento_points_for_opening_moves",
    "build_endgame_collection",
    "build_position_summary",
    "build_study_learning_link",
    "build_study_tree_view",
]
