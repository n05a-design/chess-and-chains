"""Build validated ChessContextPacket instances from ChessGame and AnalysisResult."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from ..chess import ChessGame, Color, PieceType, to_fen, to_san
from ..chess.knowledge import topics_for_puzzle_themes
from ..chess.material import PIECE_MATERIAL_VALUES
from ..engines.analysis import AnalysisResult, EvaluationKind, ScoreBound
from .models import ChessContextPacket, ExplanationLevel


def _material_summary(game: ChessGame) -> str:
    white_score = 0
    black_score = 0
    for piece in game.state.board:
        if piece is None or piece.kind is PieceType.KING:
            continue
        val = PIECE_MATERIAL_VALUES.get(piece.kind, 0)
        if piece.color is Color.WHITE:
            white_score += val
        else:
            black_score += val
    diff = white_score - black_score
    return f"White={white_score}, Black={black_score} (diff={diff:+d})"


def _format_eval(analysis: AnalysisResult | None) -> str | None:
    if analysis is None or not analysis.lines:
        return None
    ev = analysis.lines[0].evaluation
    if ev is None:
        return None
    bound = {ScoreBound.EXACT: "", ScoreBound.LOWER: ">=", ScoreBound.UPPER: "<="}[ev.bound]
    if ev.kind is EvaluationKind.CENTIPAWNS:
        return f"{bound}{ev.value / 100:+.2f} (White perspective)"
    return f"{bound}M{ev.value:+d} (White perspective)"


def _pv_to_san(game: ChessGame, moves: tuple) -> tuple[str, ...]:
    if not moves:
        return ()
    san_moves: list[str] = []
    probe = ChessGame(game.state)
    for mv in moves[:8]:
        try:
            san = to_san(probe.state, mv)
            probe.play(mv)
            san_moves.append(san)
        except Exception:
            break
    return tuple(san_moves)


def build_context_packet(
    game: ChessGame,
    analysis: AnalysisResult | None = None,
    *,
    puzzle_themes: tuple[str, ...] = (),
    user_move_san: str | None = None,
    untrusted_pgn_comment: str | None = None,
    language: str = "de",
    level: ExplanationLevel = ExplanationLevel.INTERMEDIATE,
) -> ChessContextPacket:
    """Create a factual, chess-core-grounded context packet for the local AI."""
    state = game.state
    moves = game.rules.legal_moves(state)
    legal_san = tuple(to_san(state, mv) for mv in moves)
    legal_uci = tuple(mv.to_uci() for mv in moves)
    last_san = game.san_history[-1] if getattr(game, "san_history", None) else None

    best_san: str | None = None
    pv_san: tuple[str, ...] = ()
    candidate_lines: list[str] = []
    engine_name: str | None = None
    if analysis is not None:
        engine_name = analysis.configuration.engine_name
        if analysis.best_move is not None:
            try:
                best_san = to_san(state, analysis.best_move)
            except Exception:
                best_san = analysis.best_move.to_uci()
        if analysis.lines:
            pv_san = _pv_to_san(game, analysis.lines[0].moves)
            for line in analysis.lines[:3]:
                line_san = _pv_to_san(game, line.moves)
                if line_san:
                    candidate_lines.append(f"#{line.rank}: {' '.join(line_san)}")

    facts: list[str] = []
    if puzzle_themes:
        is_de = language.lower().startswith("de")
        for topic in topics_for_puzzle_themes(puzzle_themes)[:2]:
            facts.extend(topic.facts_de if is_de else topic.facts_en)

    return ChessContextPacket(
        fen=to_fen(state),
        side_to_move="white" if state.turn is Color.WHITE else "black",
        move_number=state.fullmove_number,
        legal_moves_san=legal_san,
        legal_moves_uci=legal_uci,
        last_move_san=last_san,
        material_summary=_material_summary(game),
        game_status=game.outcome().status.value,
        engine_name=engine_name,
        engine_eval_text=_format_eval(analysis),
        best_move_san=best_san,
        principal_variation_san=pv_san,
        candidate_lines=tuple(candidate_lines),
        puzzle_themes=tuple(puzzle_themes),
        knowledge_facts=tuple(facts[:4]),
        user_move_san=user_move_san,
        untrusted_pgn_comment=untrusted_pgn_comment,
        language=language,
        level=level,
    )
