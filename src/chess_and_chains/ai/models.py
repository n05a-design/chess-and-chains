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


class TimeoutProfile(StrEnum):
    FAST = "fast"
    STANDARD = "standard"
    DEEP = "deep"
    BENCHMARK = "benchmark"


TIMEOUT_PROFILES: dict[TimeoutProfile, tuple[float, float]] = {
    TimeoutProfile.FAST: (3.0, 20.0),
    TimeoutProfile.STANDARD: (3.0, 60.0),
    TimeoutProfile.DEEP: (5.0, 180.0),
    TimeoutProfile.BENCHMARK: (5.0, 300.0),
}


@dataclass(frozen=True, slots=True)
class AIConfig:
    base_url: str = "http://127.0.0.1:1234"
    model: str = ""
    timeout_seconds: float = 60.0
    timeout_profile: TimeoutProfile = TimeoutProfile.STANDARD
    reasoning: str | None = None
    max_tokens: int = 512
    max_response_bytes: int = 2 * 1024 * 1024
    temperature: float = 0.2
    enabled: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.model, str) or len(self.model) > 256 or any(c in self.model for c in "\r\n\0"):
            raise ValueError("Invalid local model identifier.")
        if not isinstance(self.timeout_profile, TimeoutProfile):
            raise ValueError("Unsupported local AI timeout profile.")
        if type(self.enabled) is not bool:
            raise ValueError("AI enabled must be a boolean.")
        if type(self.max_tokens) is not int or not 1 <= self.max_tokens <= 8192:
            raise ValueError("AI max_tokens must be between 1 and 8192.")
        if type(self.max_response_bytes) is not int or not 1 <= self.max_response_bytes <= 8 * 1024 * 1024:
            raise ValueError("AI response limit must be between 1 byte and 8 MiB.")
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError("AI temperature must be between 0 and 2.")

    def effective_timeouts(self) -> tuple[float, float]:
        conn_t, read_t = TIMEOUT_PROFILES[self.timeout_profile]
        return conn_t, max(read_t, self.timeout_seconds) if self.timeout_profile is TimeoutProfile.STANDARD else read_t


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
    engine_version: str | None = None
    engine_eval_text: str | None = None
    engine_score_kind: str | None = None
    engine_score_value: int | None = None
    engine_score_bound: str | None = None
    engine_score_perspective: str | None = None
    engine_depth: int | None = None
    best_move_san: str | None = None
    principal_variation_san: tuple[str, ...] = ()
    candidate_lines: tuple[str, ...] = ()
    puzzle_themes: tuple[str, ...] = ()
    puzzle_start_fen: str | None = None
    puzzle_solution_san: tuple[str, ...] = ()
    knowledge_facts: tuple[str, ...] = ()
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
    confidence: str = "unrated"
    caveats: tuple[str, ...] = ()
    illegal_moves_blocked: tuple[str, ...] = ()
    factual_warnings: tuple[str, ...] = ()
    raw_text: str = ""
    latency_ms: int = 0
    error: str | None = None
    source: str = "model"
    engine_facts: tuple[str, ...] = ()
    calculated_alternative: tuple[str, ...] = ()
    learning_prompt: str = ""
    knowledge_facts: tuple[str, ...] = ()
    verified_solution_san: tuple[str, ...] = ()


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
