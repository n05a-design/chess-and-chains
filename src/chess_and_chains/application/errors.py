"""Unified typed error, recovery, and lifecycle contracts (F25.6).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from ..chess import ChessError, FenError, PGNError
from ..engines.bot import EngineConfigError
from ..storage.database import SessionConflict, StorageError
from ..storage.openings import RepertoireConflict
from ..storage.studies import StudyConflict


class ErrorCategory(StrEnum):
    INVALID_INPUT = "invalid-input"
    INVALID_STATE = "invalid-state"
    CONFLICT = "conflict"
    UNAVAILABLE_SOURCE = "unavailable-source"
    ENGINE_UNAVAILABLE = "engine-unavailable"
    ENGINE_TIMEOUT = "engine-timeout"
    CANCELLED = "cancelled"
    BUSY = "busy"
    STORAGE_FAILURE = "storage-failure"
    CORRUPT_DATA = "corrupt-data"
    UNSUPPORTED_VERSION = "unsupported-version"
    INTERNAL = "internal"


class RecoveryAction(StrEnum):
    NONE = "none"
    RETRY = "retry"
    RELOAD = "reload"
    SAVE_COPY = "save-copy"
    SELECT_SOURCE = "select-source"
    CANCEL = "cancel"


@dataclass(frozen=True, slots=True)
class AppErrorInfo:
    category: ErrorCategory
    reason_code: str
    message_key: str
    detail: str = ""
    retryable: bool = False
    recovery_actions: tuple[RecoveryAction, ...] = (RecoveryAction.NONE,)
    entity_id: str | None = None
    expected_revision: int | None = None


SHUTDOWN_SEQUENCE: tuple[str, ...] = (
    "lock_actions",
    "cancel_jobs",
    "flush_session",
    "stop_workers",
    "close_db_locks",
    "destroy_ui",
)


class CommandInputError(ValueError):
    """The caller provided an invalid command argument."""


def map_exception(
    exc: BaseException,
    *,
    entity_id: str | None = None,
    expected_revision: int | None = None,
) -> AppErrorInfo:
    """Map domain, storage, or engine exceptions to typed AppErrorInfo without swallowing."""
    detail = str(exc)
    if isinstance(exc, (SessionConflict, StudyConflict, RepertoireConflict)):
        return AppErrorInfo(
            category=ErrorCategory.CONFLICT,
            reason_code="revision-conflict",
            message_key="error.conflict",
            detail=detail,
            retryable=True,
            recovery_actions=(RecoveryAction.RELOAD, RecoveryAction.SAVE_COPY, RecoveryAction.CANCEL),
            entity_id=entity_id,
            expected_revision=expected_revision,
        )
    if isinstance(exc, (FenError, PGNError, ChessError)):
        return AppErrorInfo(
            category=ErrorCategory.INVALID_INPUT,
            reason_code="chess-validation-error",
            message_key="error.invalid_input",
            detail=detail,
            retryable=False,
            recovery_actions=(RecoveryAction.CANCEL,),
            entity_id=entity_id,
        )
    if isinstance(exc, EngineConfigError):
        return AppErrorInfo(
            category=ErrorCategory.ENGINE_UNAVAILABLE,
            reason_code="engine-unavailable",
            message_key="error.engine_unavailable",
            detail=detail,
            retryable=True,
            recovery_actions=(RecoveryAction.SELECT_SOURCE, RecoveryAction.CANCEL),
            entity_id=entity_id,
        )
    if isinstance(exc, TimeoutError):
        return AppErrorInfo(
            category=ErrorCategory.ENGINE_TIMEOUT,
            reason_code="timeout",
            message_key="error.timeout",
            detail=detail,
            retryable=True,
            recovery_actions=(RecoveryAction.RETRY, RecoveryAction.CANCEL),
            entity_id=entity_id,
        )
    if isinstance(exc, StorageError):
        lower = detail.lower()
        if "newer than this app supports" in lower or "unsupported" in lower:
            cat = ErrorCategory.UNSUPPORTED_VERSION
            code = "unsupported-schema"
        elif "corrupt" in lower or "invalid" in lower:
            cat = ErrorCategory.CORRUPT_DATA
            code = "corrupt-data"
        else:
            cat = ErrorCategory.STORAGE_FAILURE
            code = "storage-failure"
        return AppErrorInfo(
            category=cat,
            reason_code=code,
            message_key=f"error.{code.replace('-', '_')}",
            detail=detail,
            retryable=cat is ErrorCategory.STORAGE_FAILURE,
            recovery_actions=(RecoveryAction.RETRY, RecoveryAction.CANCEL),
            entity_id=entity_id,
        )
    if isinstance(exc, KeyError):
        return AppErrorInfo(
            category=ErrorCategory.UNAVAILABLE_SOURCE,
            reason_code="source-not-found",
            message_key="error.unavailable_source",
            detail=detail,
            retryable=False,
            recovery_actions=(RecoveryAction.SELECT_SOURCE, RecoveryAction.RELOAD),
            entity_id=entity_id,
        )
    if isinstance(exc, CommandInputError):
        return AppErrorInfo(ErrorCategory.INVALID_INPUT, "invalid-input", "error.invalid_input",
                            detail=detail, entity_id=entity_id, expected_revision=expected_revision)
    if isinstance(exc, ValueError):
        return AppErrorInfo(
            category=ErrorCategory.INVALID_STATE,
            reason_code="invalid-state",
            message_key="error.invalid_state",
            detail=detail,
            retryable=False,
            recovery_actions=(RecoveryAction.CANCEL,),
            entity_id=entity_id,
        )
    return AppErrorInfo(
        category=ErrorCategory.INTERNAL,
        reason_code="internal-error",
        message_key="error.internal",
        detail=detail,
        retryable=False,
        recovery_actions=(RecoveryAction.CANCEL,),
        entity_id=entity_id,
    )
