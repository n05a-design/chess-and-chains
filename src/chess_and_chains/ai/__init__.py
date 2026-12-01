"""Optional, local-first AI coaching layer for Chess & Chains."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

from .coach import (
    ExplanationSessionCache,
    LocalChessCoach,
    build_deterministic_explanation,
    explanation_cache_key,
)
from .context import build_context_packet
from .lm_studio import LOOPBACK_HOSTS, LMStudioProvider, LMStudioSecurityError
from .models import (
    AIConfig,
    AIProvider,
    AIResponse,
    AIStatus,
    ChessContextPacket,
    ExplanationLevel,
    PromptTemplateId,
    TIMEOUT_PROFILES,
    TimeoutProfile,
    ValidatedExplanation,
    ValidationIssue,
)
from .prompts import PROMPT_LIBRARY_VERSION, render_prompt
from .validator import validate_explanation
from .validator import VALIDATION_VERSION

__all__ = [
    "AIConfig",
    "AIProvider",
    "AIResponse",
    "AIStatus",
    "ChessContextPacket",
    "ExplanationLevel",
    "ExplanationSessionCache",
    "LMStudioProvider",
    "LMStudioSecurityError",
    "LOOPBACK_HOSTS",
    "LocalChessCoach",
    "PROMPT_LIBRARY_VERSION",
    "PromptTemplateId",
    "TIMEOUT_PROFILES",
    "TimeoutProfile",
    "ValidatedExplanation",
    "VALIDATION_VERSION",
    "ValidationIssue",
    "build_deterministic_explanation",
    "build_context_packet",
    "explanation_cache_key",
    "render_prompt",
    "validate_explanation",
]
