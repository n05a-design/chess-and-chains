"""High-level local chess coach orchestrating context, prompts, provider, and validation."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from threading import Event

from ..chess import ChessGame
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

        context = build_context_packet(
            game,
            analysis,
            puzzle_themes=puzzle_themes,
            user_move_san=user_move_san,
            untrusted_pgn_comment=untrusted_pgn_comment,
            language=language,
            level=level,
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
                raw_text=response.raw_text,
                latency_ms=response.latency_ms,
                error=response.error or f"AI provider status: {response.status.value}",
            )
        return validate_explanation(
            response.raw_text,
            game,
            analysis,
            latency_ms=response.latency_ms,
        )
