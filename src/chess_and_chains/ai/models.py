"""Provider-independent AI coaching models and protocols."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from threading import Event
from typing import Protocol


class AIStatus(StrEnum):
    AVAILABLE = "available"
    UNREACHABLE = "unreachable"
    MODEL_NOT_LOADED = "model_not_loaded"
    BUSY = "busy"
    DISABLED = "disabled"
    ERROR = "error"


class ExplanationLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class PromptTemplateId(StrEnum):
    POSITION_ANALYSIS = "position_analysis"
    MOVE_EXPLANATION = "move_explanation"
    ERROR_ANALYSIS = "error_analysis"
    PUZZLE_HINT = "puzzle_hint"
    PUZZLE_SOLUTION = "puzzle_solution"
    GAME_SUMMARY = "game_summary"
    RULE_EXPLANATION = "rule_explanation"
    OPENING_CONCEPT = "opening_concept"
    ENDGAME_CONCEPT = "endgame_concept"


@dataclass(frozen=True, slots=True)
class AIConfig:
    base_url: str = "http://127.0.0.1:1234"
    model: str = "qwen/qwen3.8-27b"
    timeout_seconds: float = 60.0
    max_tokens: int = 512
    temperature: float = 0.2
    enabled: bool = True


@dataclass(frozen=True, slots=True)
class ChessContextPacket:
    fen: str
    side_to_move: str
    move_number: int
    legal_moves_san: tuple[str, ...]
    legal_moves_uci: tuple[str, ...]
    last_move_san: str | None = None
    material_summary: str = ""
    game_status: str = "active"
    engine_name: str | None = None
    engine_eval_text: str | None = None
    best_move_san: str | None = None
    principal_variation_san: tuple[str, ...] = ()
    candidate_lines: tuple[str, ...] = ()
    puzzle_themes: tuple[str, ...] = ()
    user_move_san: str | None = None
    untrusted_pgn_comment: str | None = None
    language: str = "de"
    level: ExplanationLevel = ExplanationLevel.INTERMEDIATE


@dataclass(frozen=True, slots=True)
class AIResponse:
    status: AIStatus
    model: str
    raw_text: str = ""
    latency_ms: int = 0
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class ValidatedExplanation:
    ok: bool
    status: AIStatus
    summary: str = ""
    key_idea: str = ""
    referenced_moves_san: tuple[str, ...] = ()
    tactical_motifs: tuple[str, ...] = ()
    confidence: str = "low"
    caveats: tuple[str, ...] = ()
    illegal_moves_blocked: tuple[str, ...] = ()
    factual_warnings: tuple[str, ...] = ()
    raw_text: str = ""
    latency_ms: int = 0
    error: str | None = None


class AIProvider(Protocol):
    def health_check(self) -> AIStatus:
        ...

    def list_models(self) -> tuple[str, ...]:
        ...

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        max_tokens: int | None = None,
        temperature: float | None = None,
        cancel_event: Event | None = None,
    ) -> AIResponse:
        ...
