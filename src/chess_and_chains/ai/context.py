"""Build validated ChessContextPacket instances from ChessGame and AnalysisResult."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from ..chess import ChessError, ChessGame, Color, PieceType, parse_fen, parse_san, to_fen, to_san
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
    probe = ChessGame(game.state, rules=game.rules)
    for mv in moves[:8]:
        try:
            if mv not in probe.rules.legal_moves(probe.state):
                return ()
            san = to_san(probe.state, mv)
            probe.play(mv)
            san_moves.append(san)
        except (ChessError, ValueError):
            return ()
    return tuple(san_moves)


def build_context_packet(
    game: ChessGame,
    analysis: AnalysisResult | None = None,
    *,
    puzzle_themes: tuple[str, ...] = (),
    puzzle_solution_san: tuple[str, ...] = (),
    user_move_san: str | None = None,
    untrusted_pgn_comment: str | None = None,
    language: str = "de",
    level: ExplanationLevel = ExplanationLevel.INTERMEDIATE,
    puzzle_start_fen: str | None = None,
) -> ChessContextPacket:
    """Create a factual, chess-core-grounded context packet for the local AI."""
    state = game.state
    fen = to_fen(state)
    if analysis is not None and analysis.fen != fen:
        raise ValueError("Analysis result does not match the selected position.")
    moves = game.rules.legal_moves(state)
    legal_san = tuple(to_san(state, mv) for mv in moves)
    legal_uci = tuple(mv.to_uci() for mv in moves)
    last_san = None
    if game.moves:
        history_probe = ChessGame(game.initial_state, rules=game.rules)
        try:
            for historical_move in game.moves:
                if historical_move not in history_probe.rules.legal_moves(history_probe.state):
                    raise ValueError("Game history contains an illegal move.")
                last_san = to_san(history_probe.state, historical_move)
                history_probe.play(historical_move)
            if to_fen(history_probe.state) != fen:
                raise ValueError("Game history does not match the selected position.")
        except ChessError as error:
            raise ValueError("Game history could not be validated.") from error

    best_san: str | None = None
    pv_san: tuple[str, ...] = ()
    candidate_lines: list[str] = []
    engine_name: str | None = None
    engine_version: str | None = None
    engine_score_kind: str | None = None
    engine_score_value: int | None = None
    engine_score_bound: str | None = None
    engine_score_perspective: str | None = None
    engine_depth: int | None = None
    if analysis is not None:
        engine_name = analysis.configuration.engine_name
        engine_version = analysis.configuration.engine_version
        if analysis.lines and analysis.lines[0].evaluation is not None:
            score = analysis.lines[0].evaluation
            engine_score_kind = score.kind.value
            engine_score_value = score.value
            engine_score_bound = score.bound.value
            engine_score_perspective = score.perspective.name.lower()
            engine_depth = analysis.lines[0].depth
        if analysis.best_move is not None and analysis.best_move in moves:
            try:
                best_san = to_san(state, analysis.best_move)
            except ChessError:
                best_san = None
        if analysis.lines:
            pv_san = _pv_to_san(game, analysis.lines[0].moves)
            for line in analysis.lines[:3]:
                line_san = _pv_to_san(game, line.moves)
                if line_san:
                    candidate_lines.append(f"#{line.rank}: {' '.join(line_san)}")

    if len(puzzle_solution_san) > 128 or any(
        not isinstance(move, str) or not move or len(move) > 16 for move in puzzle_solution_san
    ):
        raise ValueError("Puzzle solution context is invalid.")
    validated_solution: list[str] = []
    if puzzle_solution_san:
        if not isinstance(puzzle_start_fen, str) or len(puzzle_start_fen) > 256:
            raise ValueError("Puzzle solution start position is missing or invalid.")
        try:
            solution_probe = ChessGame(parse_fen(puzzle_start_fen), rules=game.rules)
            for san in puzzle_solution_san:
                move = parse_san(solution_probe.state, san, solution_probe.rules)
                validated_solution.append(to_san(solution_probe.state, move, solution_probe.rules))
                solution_probe.play(move)
        except (ChessError, ValueError) as error:
            raise ValueError("Puzzle solution contains an illegal or ambiguous move.") from error
        if pv_san and best_san is not None and analysis.lines[0].moves[0] != analysis.best_move:
            best_san = None

    facts: list[str] = []
    if puzzle_themes:
        is_de = language.lower().startswith("de")
        for topic in topics_for_puzzle_themes(puzzle_themes)[:2]:
            facts.extend(topic.facts_de if is_de else topic.facts_en)

    return ChessContextPacket(
        fen=fen,
        side_to_move="white" if state.turn is Color.WHITE else "black",
        move_number=state.fullmove_number,
        legal_moves_san=legal_san,
        legal_moves_uci=legal_uci,
        last_move_san=last_san,
        material_summary=_material_summary(game),
        game_status=game.outcome().status.value,
        engine_name=engine_name,
        engine_version=engine_version,
        engine_eval_text=_format_eval(analysis),
        engine_score_kind=engine_score_kind,
        engine_score_value=engine_score_value,
        engine_score_bound=engine_score_bound,
        engine_score_perspective=engine_score_perspective,
        engine_depth=engine_depth,
        best_move_san=best_san,
        principal_variation_san=pv_san,
        candidate_lines=tuple(candidate_lines),
        puzzle_themes=tuple(puzzle_themes),
        puzzle_start_fen=puzzle_start_fen,
        puzzle_solution_san=tuple(validated_solution),
        knowledge_facts=tuple(facts[:4]),
        user_move_san=user_move_san,
        untrusted_pgn_comment=untrusted_pgn_comment,
        language=language,
        level=level,
    )
