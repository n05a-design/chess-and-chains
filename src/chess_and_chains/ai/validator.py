"""Strictly validate structured AI output against the chess and engine context."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import json
import re
from typing import Any

from ..chess import ChessError, ChessGame, Move, parse_fen, to_fen, to_san
from ..engines.analysis import AnalysisResult, EvaluationKind, ScoreBound
from .models import AIStatus, ValidatedExplanation

VALIDATION_VERSION = "2.0.0"
MAX_RESPONSE_BYTES = 16 * 1024
MAX_SUMMARY_LENGTH = 1200
MAX_KEY_IDEA_LENGTH = 1800
MAX_MOVE_REFERENCES = 16
MAX_MOTIFS = 8
MAX_CAVEATS = 8
MAX_LIST_ITEM_LENGTH = 160

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_SAN_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:O-O-O|O-O|"
    r"[KQRBN][a-h]?[1-9]?x?[a-h][1-9](?:=[QRBN])?[+#]?|"
    r"[a-h](?:x[a-h])?[1-9](?:=[QRBN])?[+#]?)(?![A-Za-z0-9])"
)
_UCI_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])[a-h][1-8][a-h][1-8][qrbn]?(?![A-Za-z0-9])")
_MATE_CLAIM_RE = re.compile(
    r"\b(schachmatt|matt(?:\s+in\s+\d+)?|mate(?:\s+in\s+\d+)?|checkmate)\b",
    re.IGNORECASE,
)
_MATE_DISTANCE_RE = re.compile(r"\b(?:matt|mate)\s+in\s+(\d+)\b", re.IGNORECASE)
_SCORE_CLAIM_RE = re.compile(r"(?<![A-Za-z0-9])(?:M[+-]\d+|[+-]\d+\.\d{1,2})(?![A-Za-z0-9])", re.IGNORECASE)
_BEST_MOVE_CLAIM_RE = re.compile(
    r"\b(?:best\s+move|bester\s+zug|beste\s+zug|engine\s+recommends|engine\s+empfiehlt)\b",
    re.IGNORECASE,
)
_ENGINE_MOVE_CLAIM_RE = re.compile(
    r"\b(?:best\s+move|bester\s+zug|beste\s+zug|engine\s+recommends|engine\s+empfiehlt)\b"
    r"(?:\s+(?:is|ist))?\s*[:=]?\s*("
    r"O-O-O|O-O|[KQRBN][a-h]?[1-9]?x?[a-h][1-9](?:=[QRBN])?[+#]?|"
    r"[a-h](?:x[a-h])?[1-9](?:=[QRBN])?[+#]?"
    r")",
    re.IGNORECASE,
)


class _DuplicateJSONKey(ValueError):
    pass


def _pairs_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateJSONKey(key)
        result[key] = value
    return result


def _strip_think_blocks(raw_text: str) -> str:
    return _THINK_BLOCK_RE.sub("", raw_text).strip()


def _extract_json_object(raw_text: str) -> dict[str, Any] | None:
    text = _strip_think_blocks(raw_text)
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) < 3 or lines[-1].strip() != "```" or lines[0].strip().lower() not in ("```", "```json"):
            return None
        text = "\n".join(lines[1:-1]).strip()
    try:
        parsed = json.loads(text, object_pairs_hook=_pairs_without_duplicates)
    except (json.JSONDecodeError, _DuplicateJSONKey, RecursionError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _string_field(payload: dict[str, Any], key: str, maximum: int) -> str | None:
    value = payload.get(key)
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or len(value) > maximum or "\0" in value:
        return None
    return value


def _string_list(
    payload: dict[str, Any], key: str, *, maximum_items: int, maximum_length: int,
) -> tuple[str, ...] | None:
    value = payload.get(key)
    if not isinstance(value, list) or len(value) > maximum_items:
        return None
    result: list[str] = []
    for item in value:
        if not isinstance(item, str):
            return None
        clean = item.strip()
        if not clean or len(clean) > maximum_length or "\0" in clean:
            return None
        result.append(clean)
    return tuple(result)


def _add_position_moves(
    state_game: ChessGame,
    san_to_uci: dict[str, set[str]],
    authorized_uci: set[str],
) -> None:
    for move in state_game.rules.legal_moves(state_game.state):
        san_to_uci.setdefault(to_san(state_game.state, move), set()).add(move.to_uci())
        authorized_uci.add(move.to_uci())


def _authorized_moves(
    game: ChessGame,
    analysis: AnalysisResult | None,
) -> tuple[dict[str, set[str]], set[str]]:
    san_to_uci: dict[str, set[str]] = {}
    authorized_uci: set[str] = set()
    _add_position_moves(game, san_to_uci, authorized_uci)

    history = ChessGame(game.initial_state, rules=game.rules)
    try:
        with history.replay_record():
            for move in game.moves:
                _add_position_moves(history, san_to_uci, authorized_uci)
                if move not in history.rules.legal_moves(history.state):
                    return san_to_uci, authorized_uci
                history.play(move)
        if to_fen(history.state) != to_fen(game.state):
            return san_to_uci, authorized_uci
    except (ChessError, ValueError):
        return san_to_uci, authorized_uci

    if analysis is None or analysis.fen != to_fen(game.state):
        return san_to_uci, authorized_uci

    historical = ChessGame(parse_fen(analysis.initial_fen), rules=game.rules)
    try:
        with historical.replay_record():
            for move in analysis.history:
                _add_position_moves(historical, san_to_uci, authorized_uci)
                if move not in historical.rules.legal_moves(historical.state):
                    return san_to_uci, authorized_uci
                historical.play(move)
        if to_fen(historical.state) != analysis.fen:
            return san_to_uci, authorized_uci
    except (ChessError, ValueError):
        return san_to_uci, authorized_uci

    for line in analysis.lines:
        variation = ChessGame(game.state, rules=game.rules)
        try:
            with variation.replay_record():
                for move in line.moves:
                    _add_position_moves(variation, san_to_uci, authorized_uci)
                    if move not in variation.rules.legal_moves(variation.state):
                        break
                    variation.play(move)
        except (ChessError, ValueError):
            continue
    return san_to_uci, authorized_uci


def _matched_engine_scores(text: str, analysis: AnalysisResult | None) -> bool:
    claims = _SCORE_CLAIM_RE.findall(text)
    if not claims:
        return True
    if analysis is None or analysis.configuration.is_mock:
        return False
    exact_scores = [
        line.evaluation
        for line in analysis.lines
        if line.evaluation is not None and line.evaluation.bound is ScoreBound.EXACT
    ]
    for claim in claims:
        matched = False
        for score in exact_scores:
            if score.kind is EvaluationKind.MATE:
                expected = f"M{score.value:+d}"
                matched = claim.upper() == expected.upper()
            else:
                try:
                    expected = Decimal(score.value) / Decimal(100)
                    matched = Decimal(claim) == expected
                except InvalidOperation:
                    matched = False
            if matched:
                break
        if not matched:
            return False
    return True


def _mate_claim_is_supported(text: str, analysis: AnalysisResult | None) -> bool:
    if not _MATE_CLAIM_RE.search(text):
        return True
    if analysis is None or analysis.configuration.is_mock or not analysis.lines:
        return False
    score = analysis.lines[0].evaluation
    if score is None or score.kind is not EvaluationKind.MATE or score.bound is not ScoreBound.EXACT:
        return False
    distances = [int(value) for value in _MATE_DISTANCE_RE.findall(text)]
    return all(distance == abs(score.value) for distance in distances)


def _failure(
    error: str,
    *,
    blocked_moves: tuple[str, ...] = (),
    warnings: tuple[str, ...] = (),
    latency_ms: int = 0,
) -> ValidatedExplanation:
    return ValidatedExplanation(
        ok=False,
        status=AIStatus.ERROR,
        illegal_moves_blocked=blocked_moves,
        factual_warnings=warnings,
        latency_ms=latency_ms,
        error=error,
        confidence="unrated",
        raw_text="",
    )


def validate_explanation(
    raw_text: str,
    game: ChessGame,
    analysis: AnalysisResult | None = None,
    *,
    latency_ms: int = 0,
) -> ValidatedExplanation:
    """Accept only bounded schema-valid output whose move and engine claims are supported."""
    try:
        if not isinstance(raw_text, str) or len(raw_text.encode("utf-8")) > MAX_RESPONSE_BYTES:
            return _failure("Model response exceeded the validation limit.", warnings=("response_too_large",))
    except UnicodeEncodeError:
        return _failure("Model response is not valid UTF-8.", warnings=("invalid_text_encoding",))

    parsed = _extract_json_object(raw_text)
    required = {
        "summary", "key_idea", "referenced_moves_san", "tactical_motifs", "caveats",
    }
    if parsed is None or set(parsed) != required:
        return _failure(
            "Model response was not a single valid explanation object.",
            warnings=("invalid_json_schema",),
            latency_ms=latency_ms,
        )

    summary = _string_field(parsed, "summary", MAX_SUMMARY_LENGTH)
    key_idea = _string_field(parsed, "key_idea", MAX_KEY_IDEA_LENGTH)
    raw_moves = _string_list(
        parsed, "referenced_moves_san", maximum_items=MAX_MOVE_REFERENCES,
        maximum_length=MAX_LIST_ITEM_LENGTH,
    )
    motifs = _string_list(
        parsed, "tactical_motifs", maximum_items=MAX_MOTIFS,
        maximum_length=MAX_LIST_ITEM_LENGTH,
    )
    caveats = _string_list(
        parsed, "caveats", maximum_items=MAX_CAVEATS,
        maximum_length=MAX_LIST_ITEM_LENGTH,
    )
    if summary is None or key_idea is None or raw_moves is None or motifs is None or caveats is None:
        return _failure(
            "Model response contains missing, mistyped, or oversized fields.",
            warnings=("invalid_field_type_or_limit",),
            latency_ms=latency_ms,
        )

    san_to_uci, authorized_uci = _authorized_moves(game, analysis)
    valid_moves: list[str] = []
    blocked_moves: list[str] = []
    for token in raw_moves:
        normalized = token.strip().rstrip(".,;:!?")
        if normalized not in san_to_uci:
            blocked_moves.append(token)
        elif normalized not in valid_moves:
            valid_moves.append(normalized)

    prose = f"{summary} {key_idea}"
    for match in _SAN_TOKEN_RE.finditer(prose):
        token = match.group(0).rstrip(".,;:!?")
        if token not in san_to_uci:
            blocked_moves.append(token)
        elif token not in valid_moves:
            valid_moves.append(token)
    for match in _UCI_TOKEN_RE.finditer(prose):
        token = match.group(0)
        if token not in authorized_uci:
            blocked_moves.append(token)
        else:
            canonical = next((san for san, uci in san_to_uci.items() if token in uci), None)
            if canonical is not None and canonical not in valid_moves:
                valid_moves.append(canonical)

    if blocked_moves:
        return _failure(
            "Model explanation referenced a move not verified in the supplied game or analysis.",
            blocked_moves=tuple(dict.fromkeys(blocked_moves)),
            warnings=("unverified_move_reference",),
            latency_ms=latency_ms,
        )
    if not _mate_claim_is_supported(prose, analysis):
        return _failure(
            "A mate claim was not supported by an exact engine result.",
            warnings=("unsupported_mate_claim",),
            latency_ms=latency_ms,
        )
    if not _matched_engine_scores(prose, analysis):
        return _failure(
            "An engine score claim was not supported by an exact engine result.",
            warnings=("unsupported_engine_score",),
            latency_ms=latency_ms,
        )
    if _BEST_MOVE_CLAIM_RE.search(prose):
        if analysis is None or analysis.configuration.is_mock or analysis.best_move is None:
            return _failure(
                "The engine recommendation was not available.",
                warnings=("unsupported_engine_recommendation",),
                latency_ms=latency_ms,
            )
        recommendation_claims = _ENGINE_MOVE_CLAIM_RE.findall(prose)
        try:
            best_san = to_san(game.state, analysis.best_move)
        except ChessError:
            best_san = ""
        normalized_claims = tuple(
            claim.rstrip(".,;:!?") for claim in recommendation_claims
        )
        if (
            not best_san
            or best_san not in valid_moves
            or not normalized_claims
            or any(claim != best_san for claim in normalized_claims)
        ):
            return _failure(
                "The stated engine recommendation did not match the recorded best move.",
                warnings=("mismatched_engine_recommendation",),
                latency_ms=latency_ms,
            )

    return ValidatedExplanation(
        ok=True,
        status=AIStatus.AVAILABLE,
        summary=summary,
        key_idea=key_idea,
        referenced_moves_san=tuple(valid_moves),
        tactical_motifs=motifs,
        confidence="unrated",
        caveats=caveats,
        latency_ms=latency_ms,
        source="model",
    )
