"""High-level local chess coach orchestrating context, prompts, provider, and validation."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from collections import OrderedDict
from dataclasses import asdict, replace
from hashlib import sha256
import json
from threading import Event, RLock

from ..chess import ChessGame, to_fen
from ..engines.analysis import AnalysisResult
from .context import build_context_packet
from .models import (
    AIConfig,
    AIProvider,
    AIStatus,
    ExplanationLevel,
    PromptTemplateId,
    ValidatedExplanation,
)
from .prompts import render_prompt
from .validator import validate_explanation
from .validator import VALIDATION_VERSION


class ExplanationSessionCache:
    """Small in-memory cache containing only validated, displayable explanations."""

    def __init__(self, maximum_entries: int = 32) -> None:
        if type(maximum_entries) is not int or maximum_entries < 1:
            raise ValueError("Cache capacity must be a positive integer.")
        self.maximum_entries = maximum_entries
        self._items: OrderedDict[str, ValidatedExplanation] = OrderedDict()
        self._lock = RLock()

    def get(self, key: str) -> ValidatedExplanation | None:
        with self._lock:
            result = self._items.get(key)
            if result is not None:
                self._items.move_to_end(key)
            return result

    def put(self, key: str, explanation: ValidatedExplanation) -> None:
        if not explanation.ok:
            return
        with self._lock:
            self._items[key] = explanation
            self._items.move_to_end(key)
            while len(self._items) > self.maximum_entries:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()


def explanation_cache_key(
    game: ChessGame,
    analysis: AnalysisResult | None,
    config: AIConfig,
    *,
    template_id: PromptTemplateId,
    language: str,
    level: ExplanationLevel,
    puzzle_themes: tuple[str, ...] = (),
    puzzle_start_fen: str | None = None,
    puzzle_solution_san: tuple[str, ...] = (),
    user_move_san: str | None = None,
    untrusted_pgn_comment: str | None = None,
    context_identity: str = "",
) -> str:
    from .prompts import PROMPT_LIBRARY_VERSION

    analysis_identity = None
    if analysis is not None:
        analysis_identity = {
            "initial_fen": analysis.initial_fen,
            "fen": analysis.fen,
            "history": [move.to_uci() for move in analysis.history],
            "configuration": asdict(analysis.configuration),
            "lines": [
                {
                    "rank": line.rank,
                    "moves": [move.to_uci() for move in line.moves],
                    "evaluation": asdict(line.evaluation) if line.evaluation is not None else None,
                    "depth": line.depth,
                }
                for line in analysis.lines
            ],
            "best_move": analysis.best_move.to_uci() if analysis.best_move is not None else None,
        }
    payload = {
        "fen": to_fen(game.state),
        "initial_fen": to_fen(game.initial_state),
        "history": [move.to_uci() for move in game.moves],
        "analysis": analysis_identity,
        "prompt_version": PROMPT_LIBRARY_VERSION,
        "validation_version": VALIDATION_VERSION,
        "template_id": template_id.value,
        "language": language,
        "level": level.value,
        "provider": "lm_studio",
        "endpoint": config.base_url,
        "model": config.model,
        "timeout_profile": config.timeout_profile.value,
        "temperature": config.temperature,
        "max_tokens": config.max_tokens,
        "reasoning": config.reasoning,
        "puzzle_themes": puzzle_themes,
        "puzzle_start_fen": puzzle_start_fen,
        "puzzle_solution_san": puzzle_solution_san,
        "user_move_san": user_move_san,
        "untrusted_pgn_comment": untrusted_pgn_comment,
        "context_identity": context_identity,
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return sha256(encoded).hexdigest()


def build_deterministic_explanation(
    game: ChessGame,
    analysis: AnalysisResult | None = None,
    *,
    language: str = "en",
    puzzle_themes: tuple[str, ...] = (),
    puzzle_start_fen: str | None = None,
    puzzle_solution_san: tuple[str, ...] = (),
) -> ValidatedExplanation:
    """Compose a clearly labelled, non-AI explanation from verified game/engine data."""
    is_de = language.lower().startswith("de")
    engine_facts: list[str] = []
    alternatives: tuple[str, ...] = ()
    actual_move = None
    try:
        context = build_context_packet(
            game, analysis, puzzle_themes=puzzle_themes,
            puzzle_start_fen=puzzle_start_fen,
            puzzle_solution_san=puzzle_solution_san, language=language,
        )
    except ValueError:
        return ValidatedExplanation(
            ok=False,
            status=AIStatus.ERROR,
            error="The selected analysis does not match the current position.",
            factual_warnings=("invalid_analysis_context",),
            source="deterministic",
        )

    if context.last_move_san:
        actual_move = context.last_move_san
    if analysis is not None:
        configuration = analysis.configuration
        engine_name = configuration.engine_name
        if configuration.is_mock:
            engine_name = f"{engine_name} ({'Mock-Engine' if is_de else 'mock engine'})"
        elif configuration.engine_version:
            engine_name = f"{engine_name} {configuration.engine_version}"
        engine_facts.append(
            f"{'Engine' if is_de else 'Engine'}: {engine_name}"
        )
        if context.engine_eval_text is not None:
            engine_facts.append(
                f"{'Bewertung' if is_de else 'Evaluation'}: {context.engine_eval_text}"
            )
        if context.engine_depth is not None:
            engine_facts.append(
                f"{'Suchtiefe' if is_de else 'Depth'}: {context.engine_depth}"
            )
        if context.best_move_san is not None:
            alternatives = context.principal_variation_san or (context.best_move_san,)
            engine_facts.append(
                f"{'Berechneter bester Zug' if is_de else 'Calculated best move'}: {context.best_move_san}"
            )
    if actual_move:
        summary = (
            f"Tatsächlich gespielter Zug: {actual_move}."
            if is_de else f"Played move in the recorded game: {actual_move}."
        )
    else:
        summary = (
            "Stellung und Zugrecht stammen aus dem geprüften Schachkern."
            if is_de else "Position and side to move come from the deterministic chess core."
        )
    key_idea = (
        "Keine strategische Deutung durch ein Sprachmodell; Engine-Daten sind separat ausgewiesen."
        if is_de else "No language-model strategy claim; engine facts are shown separately."
    )
    learning_prompt = (
        "Welche legalen Kandidatenzüge würdest du vor der nächsten Engine-Suche vergleichen?"
        if is_de else "Which legal candidate moves would you compare before the next engine search?"
    )
    caveats = (
        ("Die Zusammenfassung ist deterministisch und keine vollständige Schachbewertung.",)
        if is_de else ("This deterministic summary is not a complete chess evaluation.",)
    )
    if analysis is None:
        caveats += (
            ("Für diese Stellung liegen keine Engine-Ergebnisse vor.",)
            if is_de else ("No engine results are available for this position.",)
        )
    return ValidatedExplanation(
        ok=True,
        status=AIStatus.AVAILABLE,
        summary=summary,
        key_idea=key_idea,
        referenced_moves_san=(actual_move,) if actual_move else (),
        caveats=caveats,
        confidence="unrated",
        source="deterministic",
        engine_facts=tuple(engine_facts),
        calculated_alternative=alternatives,
        learning_prompt=learning_prompt,
        knowledge_facts=context.knowledge_facts,
        verified_solution_san=context.puzzle_solution_san,
    )


class LocalChessCoach:
    """Optional coaching layer over deterministic chess rules and Stockfish analysis."""

    def __init__(self, provider: AIProvider | None = None, config: AIConfig | None = None) -> None:
        self.config = config or AIConfig()
        self.provider = provider

    def explain(
        self,
        game: ChessGame,
        analysis: AnalysisResult | None = None,
        *,
        template_id: PromptTemplateId = PromptTemplateId.POSITION_ANALYSIS,
        puzzle_themes: tuple[str, ...] = (),
        puzzle_start_fen: str | None = None,
        puzzle_solution_san: tuple[str, ...] = (),
        user_move_san: str | None = None,
        untrusted_pgn_comment: str | None = None,
        language: str = "de",
        level: ExplanationLevel = ExplanationLevel.INTERMEDIATE,
        cancel_event: Event | None = None,
    ) -> ValidatedExplanation:
        if not self.config.enabled:
            return ValidatedExplanation(
                ok=False, status=AIStatus.DISABLED, error="Local AI explanation is disabled."
            )
        if self.provider is None:
            return ValidatedExplanation(
                ok=False, status=AIStatus.UNREACHABLE, error="No AI provider is configured."
            )

        try:
            context = build_context_packet(
                game,
                analysis,
                puzzle_themes=puzzle_themes,
                puzzle_start_fen=puzzle_start_fen,
                puzzle_solution_san=puzzle_solution_san,
                user_move_san=user_move_san,
                untrusted_pgn_comment=untrusted_pgn_comment,
                language=language,
                level=level,
            )
        except ValueError as error:
            return ValidatedExplanation(
                ok=False,
                status=AIStatus.ERROR,
                error=str(error),
                factual_warnings=("invalid_analysis_context",),
            )
        system_prompt, user_prompt = render_prompt(template_id, context)
        response = self.provider.chat(
            system_prompt,
            user_prompt,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            cancel_event=cancel_event,
        )
        if response.status is not AIStatus.AVAILABLE:
            return ValidatedExplanation(
                ok=False,
                status=response.status,
                latency_ms=response.latency_ms,
                error=response.error or f"AI provider status: {response.status.value}",
            )
        if response.model != self.config.model:
            return ValidatedExplanation(
                ok=False,
                status=AIStatus.ERROR,
                latency_ms=response.latency_ms,
                factual_warnings=("provider_model_mismatch",),
                error="The provider response model did not match the selected local model.",
            )
        validated = validate_explanation(
            response.raw_text,
            game,
            analysis,
            latency_ms=response.latency_ms,
        )
        return replace(
            validated,
            knowledge_facts=context.knowledge_facts,
            verified_solution_san=context.puzzle_solution_san,
        )
