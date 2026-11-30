"""Validate AI explanations against the deterministic chess core and Stockfish data."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import json
import re

from ..chess import ChessGame, parse_san, to_san
from ..engines.analysis import AnalysisResult, EvaluationKind
from .models import AIStatus, ValidatedExplanation

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_SAN_TOKEN_RE = re.compile(
    r"\b(O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?|[a-h](?:x[a-h])?[1-8](?:=[QRBN])?[+#]?)\b"
)
_MATE_CLAIM_RE = re.compile(r"\b(schachmatt|matt\s+in\s+\d+|mate\s+in\s+\d+|checkmate)\b", re.IGNORECASE)


def _strip_think_blocks(raw_text: str) -> str:
    return _THINK_BLOCK_RE.sub("", raw_text).strip()


def _extract_json_object(raw_text: str) -> dict | None:
    text = _strip_think_blocks(raw_text)
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip().startswith("```"):
            text = "\n".join(lines[1:-1]).strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def _is_legal_san(game: ChessGame, token: str, legal_san_set: set[str]) -> bool:
    clean = token.strip().rstrip(".,;:!?")
    if clean in legal_san_set:
        return True
    try:
        parse_san(game.state, clean)
        return True
    except Exception:
        return False


def validate_explanation(
    raw_text: str,
    game: ChessGame,
    analysis: AnalysisResult | None = None,
    *,
    latency_ms: int = 0,
) -> ValidatedExplanation:
    """Validate structured AI output, blocking illegal moves and flagging factual contradictions."""
    legal_san_set = {to_san(game.state, mv) for mv in game.rules.legal_moves(game.state)}
    parsed = _extract_json_object(raw_text)

    factual_warnings: list[str] = []
    if parsed is None:
        summary = raw_text.strip()
        key_idea = ""
        raw_moves: list[str] = []
        motifs: tuple[str, ...] = ()
        confidence = "low"
        caveats: tuple[str, ...] = ("Model output was not valid JSON; fallback text used.",)
        factual_warnings.append("non_json_output")
    else:
        summary = str(parsed.get("summary") or "").strip()
        key_idea = str(parsed.get("key_idea") or "").strip()
        raw_moves = [str(m).strip() for m in (parsed.get("referenced_moves_san") or []) if str(m).strip()]
        motifs = tuple(str(m).strip() for m in (parsed.get("tactical_motifs") or []) if str(m).strip())
        conf = str(parsed.get("confidence") or "medium").lower()
        confidence = conf if conf in {"high", "medium", "low"} else "medium"
        caveats = tuple(str(c).strip() for c in (parsed.get("caveats") or []) if str(c).strip())

    valid_moves: list[str] = []
    blocked_moves: list[str] = []
    seen: set[str] = set()

    for token in raw_moves:
        if token in seen:
            continue
        seen.add(token)
        if _is_legal_san(game, token, legal_san_set):
            valid_moves.append(token)
        else:
            blocked_moves.append(token)

    # Also scan summary + key_idea for inline SAN move claims
    for match in _SAN_TOKEN_RE.finditer(f"{summary} {key_idea}"):
        token = match.group(1)
        if token in seen:
            continue
        seen.add(token)
        if _is_legal_san(game, token, legal_san_set):
            valid_moves.append(token)
        else:
            blocked_moves.append(token)

    if blocked_moves:
        factual_warnings.append(f"Blocked illegal/unverified move(s): {', '.join(blocked_moves)}")

    # Check Stockfish consistency: if AI claims mate when Stockfish has no mate score
    if analysis is not None and analysis.lines and analysis.lines[0].evaluation is not None:
        ev = analysis.lines[0].evaluation
        if ev.kind is not EvaluationKind.MATE and _MATE_CLAIM_RE.search(f"{summary} {key_idea}"):
            factual_warnings.append("AI text mentions checkmate, but Stockfish evaluation is not a mate score.")

    return ValidatedExplanation(
        ok=bool(summary),
        status=AIStatus.AVAILABLE,
        summary=summary,
        key_idea=key_idea,
        referenced_moves_san=tuple(valid_moves),
        tactical_motifs=motifs,
        confidence=confidence,
        caveats=caveats,
        illegal_moves_blocked=tuple(blocked_moves),
        factual_warnings=tuple(factual_warnings),
        raw_text=raw_text,
        latency_ms=latency_ms,
    )
