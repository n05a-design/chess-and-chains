"""Typed, Tk-free Application Command System (F25.1).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Generic, TypeVar

from .errors import AppErrorInfo, CommandInputError, ErrorCategory, RecoveryAction, map_exception

T = TypeVar("T")


class CommandId(StrEnum):
    PLAY_NEW = "play.new"
    PLAY_RESUME = "play.resume"
    PLAY_MOVE = "play.move"
    PLAY_UNDO = "play.undo"
    PLAY_REDO = "play.redo"
    PLAY_RESIGN = "play.resign"
    PLAY_CLAIM_DRAW = "play.claim_draw"
    PLAY_SAVE = "play.save"
    ARCHIVE_OPEN = "archive.open"
    ANALYSIS_START = "analysis.start"
    ANALYSIS_CANCEL = "analysis.cancel"
    POSITION_OPEN_EDITOR = "position.open_editor"
    POSITION_LAUNCH = "position.launch"
    STUDY_OPEN = "study.open"
    STUDY_IMPORT = "study.import"
    STUDY_ANNOTATE = "study.annotate"
    OPENING_EXPLORE = "opening.explore"
    REPERTOIRE_ADD_MOVE = "repertoire.add_move"
    REPERTOIRE_TRAIN = "repertoire.train"
    ENDGAME_OPEN = "endgame.open"
    ENDGAME_TRAIN = "endgame.train"
    LEARNING_QUEUE = "learning.queue"
    LEARNING_OPEN_CHAIN = "learning.open_chain"
    LEARNING_ABORT_CHAIN = "learning.abort_chain"
    LEARNING_RESTART_CHAIN = "learning.restart_chain"
    LEARNING_EDIT_METADATA = "learning.edit_metadata"
    LIBRARY_SEARCH = "library.search"
    LIBRARY_OPEN = "library.open"
    PROFILE_BACKUP = "profile.backup"
    PROFILE_RESTORE = "profile.restore"
    NAVIGATE_OPEN = "navigate.open"
    NAVIGATE_BACK = "navigate.back"


class CommandStatus(StrEnum):
    OK = "ok"
    NEEDS_CONFIRMATION = "needs-confirmation"
    BLOCKED = "blocked"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class CommandContext:
    profile_id: str = "local"
    entity_id: str | None = None
    expected_revision: int | None = None
    session_id: str | None = None
    generation: int | None = None
    request_id: str | None = None
    confirmed: bool = False


@dataclass(frozen=True, slots=True)
class CommandAvailability:
    available: bool
    reason_code: str = ""
    message_key: str = ""


@dataclass(frozen=True, slots=True)
class ConfirmationPrompt:
    reason_code: str
    message_key: str
    target_id: str | None = None
    target_revision: int | None = None
    consequences_key: str = ""
    target_session_id: str | None = None
    target_generation: int | None = None


@dataclass(frozen=True, slots=True)
class CommandResult(Generic[T]):
    status: CommandStatus
    command_id: CommandId
    data: T | None = None
    error: AppErrorInfo | None = None
    confirmation: ConfirmationPrompt | None = None
    route: str | None = None


CommandHandler = Callable[[CommandContext, Mapping[str, Any]], CommandResult[Any]]
AvailabilityChecker = Callable[[CommandContext, Mapping[str, Any]], CommandAvailability]


@dataclass(slots=True)
class _Registration:
    handler: CommandHandler
    availability: AvailabilityChecker | None = None


class ApplicationBus:
    """Explicitly injected command dispatcher without Tk or global state."""

    def __init__(self) -> None:
        self._handlers: dict[CommandId, _Registration] = {}
        self._pending: set[tuple[str, CommandId, str]] = set()
        self._completed: OrderedDict[tuple[str, CommandId, str], None] = OrderedDict()

    def register(
        self,
        command_id: CommandId,
        handler: CommandHandler,
        *,
        availability: AvailabilityChecker | None = None,
    ) -> None:
        self._handlers[command_id] = _Registration(handler, availability)

    def registered_ids(self) -> tuple[CommandId, ...]:
        return tuple(self._handlers.keys())

    def availability(
        self,
        command_id: CommandId,
        context: CommandContext,
        payload: Mapping[str, Any] | None = None,
    ) -> CommandAvailability:
        reg = self._handlers.get(command_id)
        if reg is None:
            return CommandAvailability(False, "unknown-command", "error.unknown_command")
        if reg.availability is None:
            return CommandAvailability(True)
        return reg.availability(context, payload or {})

    def dispatch(
        self,
        command_id: CommandId,
        context: CommandContext,
        payload: Mapping[str, Any] | None = None,
    ) -> CommandResult[Any]:
        reg = self._handlers.get(command_id)
        if reg is None:
            return CommandResult(
                status=CommandStatus.ERROR,
                command_id=command_id,
                error=AppErrorInfo(
                    category=ErrorCategory.UNAVAILABLE_SOURCE,
                    reason_code="unknown-command",
                    message_key="error.unknown_command",
                    detail=f"Command {command_id} is not registered.",
                    recovery_actions=(RecoveryAction.NONE,),
                ),
            )
        try:
            if payload is not None and (not isinstance(payload, Mapping)
                                        or any(not isinstance(key, str) for key in payload)):
                raise CommandInputError("Command payload must be a mapping with string keys.")
            if context.expected_revision is not None and (
                type(context.expected_revision) is not int or context.expected_revision < 0
            ):
                raise CommandInputError("Invalid expected revision.")
            if context.request_id is not None and (
                not isinstance(context.request_id, str) or not 1 <= len(context.request_id) <= 128
            ):
                raise CommandInputError("Invalid command request identity.")
            data = dict(payload or {})
            avail = self.availability(command_id, context, data)
            if not avail.available:
                return CommandResult(
                    status=CommandStatus.BLOCKED,
                    command_id=command_id,
                    error=AppErrorInfo(
                        category=ErrorCategory.INVALID_STATE,
                        reason_code=avail.reason_code or "blocked",
                        message_key=avail.message_key or "error.blocked",
                        entity_id=context.entity_id,
                        expected_revision=context.expected_revision,
                    ),
                )
            if context.request_id is None:
                return reg.handler(context, data)
            identity = (context.profile_id, command_id, context.request_id)
            if identity in self._pending or identity in self._completed:
                return CommandResult(CommandStatus.BLOCKED, command_id, error=AppErrorInfo(
                    ErrorCategory.INVALID_STATE, "duplicate-request", "error.duplicate_request",
                ))
            self._pending.add(identity)
            try:
                result = reg.handler(context, data)
                if result.status is CommandStatus.OK:
                    self._completed[identity] = None
                    if len(self._completed) > 256:
                        self._completed.popitem(last=False)
                return result
            finally:
                self._pending.discard(identity)
        except Exception as exc:  # noqa: BLE001 - mapped to typed AppErrorInfo
            return CommandResult(
                status=CommandStatus.ERROR,
                command_id=command_id,
                error=map_exception(
                    exc,
                    entity_id=context.entity_id,
                    expected_revision=context.expected_revision,
                ),
            )
