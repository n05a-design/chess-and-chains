"""Cross-feature navigation routes and workspace state contracts (F25.3).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import json


class WorkspaceArea(StrEnum):
    HOME = "home"
    PLAY = "play"
    TRAINING = "training"
    PROGRESS = "progress"
    ANALYSIS = "analysis"
    ANALYZE = "analyze"
    PUZZLE = "puzzle"
    LIBRARY = "library"
    STUDY = "study"
    POSITION = "position"
    OPENING = "opening"
    ENDGAME = "endgame"
    SETTINGS = "settings"


class OpenIntent(StrEnum):
    RESUME = "resume"
    REPLAY = "replay"
    NEW_FROM_POSITION = "new-from-position"
    INSPECT = "inspect"
    EDIT_COPY = "edit-copy"
    ANALYZE = "analyze"
    PRACTICE = "practice"


@dataclass(frozen=True, slots=True)
class AppRoute:
    area: WorkspaceArea
    intent: OpenIntent = OpenIntent.INSPECT
    entity_kind: str | None = None
    entity_id: str | None = None
    anchor: str | None = None
    revision: int | None = None

    def __post_init__(self) -> None:
        for field_val in (self.entity_kind, self.entity_id, self.anchor):
            if field_val is not None and (not isinstance(field_val, str) or len(field_val) > 256 or "\x00" in field_val):
                raise ValueError("Invalid route identifier.")
        if self.revision is not None and (type(self.revision) is not int or self.revision < 1):
            raise ValueError("Invalid route revision.")

    def encode(self) -> str:
        return json.dumps(
            {
                "area": self.area.value,
                "intent": self.intent.value,
                "kind": self.entity_kind,
                "id": self.entity_id,
                "anchor": self.anchor,
                "rev": self.revision,
            },
            separators=(",", ":"),
        )

    @classmethod
    def decode(cls, payload: str) -> tuple[AppRoute, bool]:
        """Decode a persisted route; returns (route, used_fallback)."""
        default = cls(WorkspaceArea.PLAY, OpenIntent.INSPECT)
        try:
            raw = json.loads(payload)
            if not isinstance(raw, dict):
                return default, True
            route = cls(
                area=WorkspaceArea(raw["area"]),
                intent=OpenIntent(raw.get("intent", OpenIntent.INSPECT.value)),
                entity_kind=raw.get("kind"),
                entity_id=raw.get("id"),
                anchor=raw.get("anchor"),
                revision=raw.get("rev"),
            )
            return route, False
        except (ValueError, KeyError, TypeError):
            return default, True


class NavigationState:
    """Bounded route history stack that preserves active session state."""

    MAX_HISTORY = 32

    def __init__(self, initial: AppRoute | None = None) -> None:
        self._stack: list[AppRoute] = [initial or AppRoute(WorkspaceArea.PLAY, OpenIntent.INSPECT)]
        self.stale_notice: str | None = None

    @property
    def current(self) -> AppRoute:
        return self._stack[-1]

    @property
    def history(self) -> tuple[AppRoute, ...]:
        return tuple(self._stack)

    def open(self, route: AppRoute) -> AppRoute:
        self.stale_notice = None
        if route != self._stack[-1]:
            self._stack.append(route)
            if len(self._stack) > self.MAX_HISTORY:
                del self._stack[:-self.MAX_HISTORY]
        return route

    def replace_current(self, route: AppRoute) -> AppRoute:
        self.stale_notice = None
        self._stack[-1] = route
        return route

    def back(self) -> AppRoute:
        if len(self._stack) > 1:
            self._stack.pop()
        return self._stack[-1]

    def invalidate_entity(self, entity_kind: str, entity_id: str) -> bool:
        """Remove routes pointing to a deleted/archived entity and report if current changed."""
        before = self._stack[-1]
        filtered = [
            route for route in self._stack
            if not (route.entity_kind == entity_kind and route.entity_id == entity_id)
        ]
        if not filtered:
            filtered = [AppRoute(WorkspaceArea.PLAY, OpenIntent.INSPECT)]
        self._stack = filtered
        changed = self._stack[-1] != before
        if changed:
            self.stale_notice = f"{entity_kind}:{entity_id}"
        return changed
