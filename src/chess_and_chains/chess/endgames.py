"""Tk-free Endgame Lab classification, evidence levels, and local exercises.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .game import ChessGame
from .model import ChessError, Color, GameState, GameStatus, Move, PieceType
from .notation import parse_fen, to_fen
from .position_identity import PositionPath
from .rules import ChessRules
from ..puzzles.mate_proof import prove_forced_mate


class EndgameCategory(StrEnum):
    KQK = "kqk"
    KRK = "krk"
    KPK = "kpk"
    PAWN_ENDGAME = "pawn-endgame"
    ROOK_ENDGAME = "rook-endgame"
    MINOR_ENDGAME = "minor-endgame"
    MIXED_ENDGAME = "mixed-endgame"


class EndgameGoal(StrEnum):
    MATE_IN_ONE = "mate-in-one"
    ELEMENTARY_MATE = "elementary-mate"
    PROMOTION = "promotion"
    DEFEND = "defend"
    DRAW_HOLD = "draw-hold"
    CONVERSION = "conversion"


class EndgameEvidence(StrEnum):
    RULES_STATE = "rules-state"
    BOUNDED_RULE_PROOF = "bounded-rule-proof"
    ENGINE_ESTIMATE = "engine-estimate"
    CURATED_GOAL = "curated-goal"
    UNKNOWN_FREE = "unknown-free"


@dataclass(frozen=True, slots=True)
class EndgameAssessment:
    category: EndgameCategory
    evidence: EndgameEvidence
    terminal_status: GameStatus
    mate_in: int | None = None
    mate_lines: tuple[tuple[Move, ...], ...] = ()
    positions_checked: int = 0


@dataclass(frozen=True, slots=True)
class LocalEndgamePosition:
    endgame_id: str
    title: str
    fen: str
    goal: EndgameGoal
    evidence: EndgameEvidence
    themes: tuple[str, ...]
    solution_lines: tuple[tuple[str, ...], ...] = ()
    origin: str = "authored/local"
    note: str = ""


@dataclass(frozen=True, slots=True)
class EndgameItemView:
    endgame_id: str
    title: str
    fen: str
    category: EndgameCategory
    goal: EndgameGoal
    evidence: EndgameEvidence
    origin: str
    side_to_move: Color
    themes: tuple[str, ...]
    note: str = ""
    trainable: bool = False


@dataclass(frozen=True, slots=True)
class EndgameCollectionView:
    items: tuple[EndgameItemView, ...]
    total_count: int
    category_filter: EndgameCategory | None = None
    goal_filter: EndgameGoal | None = None
    origin_filter: str | None = None
    theme_filter: str | None = None


def classify_endgame_material(state: GameState) -> EndgameCategory:
    """Classify endgame material strictly from the board squares."""
    counts: dict[tuple[Color, PieceType], int] = {}
    for piece in state.board:
        if piece is not None and piece.kind is not PieceType.KING:
            counts[(piece.color, piece.kind)] = counts.get((piece.color, piece.kind), 0) + 1

    total = sum(counts.values())
    w_q = counts.get((Color.WHITE, PieceType.QUEEN), 0)
    b_q = counts.get((Color.BLACK, PieceType.QUEEN), 0)
    w_r = counts.get((Color.WHITE, PieceType.ROOK), 0)
    b_r = counts.get((Color.BLACK, PieceType.ROOK), 0)
    w_p = counts.get((Color.WHITE, PieceType.PAWN), 0)
    b_p = counts.get((Color.BLACK, PieceType.PAWN), 0)
    minors = (
        counts.get((Color.WHITE, PieceType.BISHOP), 0)
        + counts.get((Color.BLACK, PieceType.BISHOP), 0)
        + counts.get((Color.WHITE, PieceType.KNIGHT), 0)
        + counts.get((Color.BLACK, PieceType.KNIGHT), 0)
    )

    if total == 1 and (w_q == 1 or b_q == 1):
        return EndgameCategory.KQK
    if total == 1 and (w_r == 1 or b_r == 1):
        return EndgameCategory.KRK
    if total == 1 and (w_p == 1 or b_p == 1):
        return EndgameCategory.KPK
    if total == (w_p + b_p):
        return EndgameCategory.PAWN_ENDGAME
    if w_q == 0 and b_q == 0 and minors == 0 and (w_r + b_r) > 0:
        return EndgameCategory.ROOK_ENDGAME
    if w_q == 0 and b_q == 0 and (w_r + b_r) == 0 and minors > 0:
        return EndgameCategory.MINOR_ENDGAME
    return EndgameCategory.MIXED_ENDGAME


def assess_endgame_position(state: GameState) -> EndgameAssessment:
    """Assess an endgame position using only local rules and bounded mate proof."""
    category = classify_endgame_material(state)
    outcome = ChessGame(state, adjudicate_forced_capture_draws=False).outcome()
    if outcome.status is not GameStatus.ACTIVE:
        return EndgameAssessment(category, EndgameEvidence.RULES_STATE, outcome.status)
    proof = prove_forced_mate(state, (), max_moves=1, node_budget=5_000)
    if proof is not None:
        return EndgameAssessment(
            category,
            EndgameEvidence.BOUNDED_RULE_PROOF,
            outcome.status,
            mate_in=proof.mate_in,
            mate_lines=proof.lines,
            positions_checked=proof.positions_checked,
        )
    return EndgameAssessment(category, EndgameEvidence.UNKNOWN_FREE, outcome.status)


LOCAL_ENDGAME_FIXTURES: tuple[LocalEndgamePosition, ...] = (
    LocalEndgamePosition(
        endgame_id="local-kqk-dual-mate",
        title="Queen mate with two solutions",
        fen="7k/5Q2/6K1/8/8/8/8/8 w - - 0 1",
        goal=EndgameGoal.MATE_IN_ONE,
        evidence=EndgameEvidence.BOUNDED_RULE_PROOF,
        themes=("endgame", "queenEndgame", "mateIn1"),
        solution_lines=(("f7g7",), ("f7f8",)),
        note="Multiple legal mate-in-one moves proved by local rules.",
    ),
    LocalEndgamePosition(
        endgame_id="local-krk-backrank-mate",
        title="Rook back-rank mate",
        fen="6k1/8/6K1/8/8/8/8/R7 w - - 0 1",
        goal=EndgameGoal.MATE_IN_ONE,
        evidence=EndgameEvidence.BOUNDED_RULE_PROOF,
        themes=("endgame", "rookEndgame", "mateIn1"),
        solution_lines=(("a1a8",),),
        note="Elementary rook mate on the back rank.",
    ),
    LocalEndgamePosition(
        endgame_id="local-kpk-promotion-underpromo",
        title="Underpromotion to avoid stalemate",
        fen="7k/5P2/5K2/8/8/8/8/8 w - - 0 1",
        goal=EndgameGoal.PROMOTION,
        evidence=EndgameEvidence.CURATED_GOAL,
        themes=("endgame", "pawnEndgame", "underpromotion"),
        solution_lines=(("f7f8r",),),
        note="Promoting to a queen or bishop/knight; rook keeps winning checkmate net without stalemate.",
    ),
    LocalEndgamePosition(
        endgame_id="local-kpk-opposition",
        title="King and pawn opposition",
        fen="4k3/8/4K3/4P3/8/8/8/8 w - - 0 1",
        goal=EndgameGoal.PROMOTION,
        evidence=EndgameEvidence.UNKNOWN_FREE,
        themes=("endgame", "pawnEndgame"),
        note="Free practice: white to move and advance with opposition.",
    ),
    LocalEndgamePosition(
        endgame_id="local-pawn-breakthrough",
        title="Multi-pawn king race",
        fen="8/5ppp/8/8/8/8/PPP5/4K2k w - - 0 1",
        goal=EndgameGoal.CONVERSION,
        evidence=EndgameEvidence.UNKNOWN_FREE,
        themes=("endgame", "pawnEndgame"),
        note="Free practice: pawn majority race.",
    ),
    LocalEndgamePosition(
        endgame_id="local-rook-lucena-setup",
        title="Rook and pawn promotion shield",
        fen="1K1k4/1P6/8/8/8/8/2R5/4r3 w - - 0 1",
        goal=EndgameGoal.CONVERSION,
        evidence=EndgameEvidence.UNKNOWN_FREE,
        themes=("endgame", "rookEndgame"),
        note="Free practice: rook endgame technique.",
    ),
    LocalEndgamePosition(
        endgame_id="local-rook-draw-check",
        title="Perpetual check defense",
        fen="6k1/5p2/6p1/8/8/8/1r4P1/R5K1 b - - 0 1",
        goal=EndgameGoal.DRAW_HOLD,
        evidence=EndgameEvidence.UNKNOWN_FREE,
        themes=("endgame", "rookEndgame", "defensiveMove"),
        note="Free practice: active rook defense.",
    ),
    LocalEndgamePosition(
        endgame_id="local-minor-knight-mate",
        title="Knight smothered-style mate",
        fen="7k/7p/6K1/6N1/8/8/8/8 w - - 0 1",
        goal=EndgameGoal.MATE_IN_ONE,
        evidence=EndgameEvidence.BOUNDED_RULE_PROOF,
        themes=("endgame", "minorEndgame", "mateIn1"),
        solution_lines=(("g5f7",),),
        note="Minor piece mate in one.",
    ),
    LocalEndgamePosition(
        endgame_id="local-minor-bishop-pair",
        title="Bishop pair coordination",
        fen="7k/8/5K2/8/4B3/3B4/8/8 w - - 0 1",
        goal=EndgameGoal.ELEMENTARY_MATE,
        evidence=EndgameEvidence.UNKNOWN_FREE,
        themes=("endgame", "minorEndgame"),
        note="Free practice: driving the king to the corner with two bishops.",
    ),
    LocalEndgamePosition(
        endgame_id="local-mixed-queen-vs-pawn",
        title="Queen vs seventh-rank pawn",
        fen="8/2P5/3K4/8/8/8/6q1/4k3 b - - 0 1",
        goal=EndgameGoal.DEFEND,
        evidence=EndgameEvidence.UNKNOWN_FREE,
        themes=("endgame", "mixedEndgame"),
        note="Free practice: queen against pawn on the 7th rank.",
    ),
    LocalEndgamePosition(
        endgame_id="local-kqk-stalemate-trap",
        title="Avoid stalemate in KQ vs K",
        fen="7k/5Q2/6K1/8/8/8/8/8 w - - 0 1",
        goal=EndgameGoal.ELEMENTARY_MATE,
        evidence=EndgameEvidence.BOUNDED_RULE_PROOF,
        themes=("endgame", "queenEndgame", "mateIn1"),
        solution_lines=(("f7g7",), ("f7f8",)),
        note="Careful checkmate without stalemate.",
    ),
    LocalEndgamePosition(
        endgame_id="local-dead-bare-kings",
        title="Insufficient material draw",
        fen="8/8/4k3/8/8/4K3/8/8 w - - 0 1",
        goal=EndgameGoal.DRAW_HOLD,
        evidence=EndgameEvidence.RULES_STATE,
        themes=("endgame",),
        note="Terminal dead position by rules.",
    ),
)


def build_endgame_collection(
    extra_items: tuple[LocalEndgamePosition, ...] = (),
    *,
    category_filter: EndgameCategory | None = None,
    goal_filter: EndgameGoal | None = None,
    origin_filter: str | None = None,
    theme_filter: str | None = None,
) -> EndgameCollectionView:
    views: list[EndgameItemView] = []
    for item in (*LOCAL_ENDGAME_FIXTURES, *extra_items):
        try:
            state = parse_fen(item.fen)
        except ChessError:
            continue
        assessment = assess_endgame_position(state)
        if category_filter is not None and assessment.category is not category_filter:
            continue
        if goal_filter is not None and item.goal is not goal_filter:
            continue
        if origin_filter is not None and item.origin != origin_filter:
            continue
        if theme_filter is not None and theme_filter not in item.themes:
            continue
        trainable = assessment.evidence is EndgameEvidence.BOUNDED_RULE_PROOF or (
            item.evidence is EndgameEvidence.CURATED_GOAL and bool(item.solution_lines)
        )
        views.append(
            EndgameItemView(
                endgame_id=item.endgame_id,
                title=item.title,
                fen=to_fen(state),
                category=assessment.category,
                goal=item.goal,
                evidence=assessment.evidence if assessment.evidence in (EndgameEvidence.RULES_STATE, EndgameEvidence.BOUNDED_RULE_PROOF) else item.evidence,
                origin=item.origin,
                side_to_move=state.turn,
                themes=item.themes,
                note=item.note,
                trainable=trainable,
            )
        )
    return EndgameCollectionView(
        items=tuple(views),
        total_count=len(views),
        category_filter=category_filter,
        goal_filter=goal_filter,
        origin_filter=origin_filter,
        theme_filter=theme_filter,
    )


def endgame_exercise(item: LocalEndgamePosition, *, revision: int = 1):
    """Convert a rule-proved or curated endgame item into a V-compatible PersonalExercise."""
    from ..puzzles.personal import ExerciseGoal, ExerciseSource, PersonalExercise, ProofMethod

    state = parse_fen(item.fen)
    assessment = assess_endgame_position(state)
    if assessment.evidence is EndgameEvidence.BOUNDED_RULE_PROOF and assessment.mate_in is not None:
        source = ExerciseSource("endgame", item.endgame_id, "rules", revision)
        return PersonalExercise(
            candidate_id=source.key,
            source_game_id=None,
            report_id=None,
            initial_fen=to_fen(state),
            history=(),
            played_move=None,
            goal=ExerciseGoal.MATE,
            method=ProofMethod.RULES,
            lines=assessment.mate_lines,
            themes=item.themes,
            revision=revision,
            mate_in=assessment.mate_in,
            nodes=assessment.positions_checked,
            source=source,
        )
    if item.evidence is EndgameEvidence.CURATED_GOAL and item.solution_lines:
        source = ExerciseSource("endgame", item.endgame_id, "curated", revision)
        lines = tuple(tuple(Move.from_uci(uci) for uci in line) for line in item.solution_lines)
        return PersonalExercise(
            candidate_id=source.key,
            source_game_id=None,
            report_id=None,
            initial_fen=to_fen(state),
            history=(),
            played_move=None,
            goal=ExerciseGoal.ENDGAME_GOAL,
            method=ProofMethod.CURATED,
            lines=lines,
            themes=item.themes,
            revision=revision,
            source=source,
        )
    return None
