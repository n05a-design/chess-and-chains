"""Saved position DTO for the existing local profile.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from ..chess.positions import PositionDraft


@dataclass(frozen=True, slots=True)
class SavedPosition:
    position_id: str
    revision: int
    draft: PositionDraft
    title: str
    note: str
    modified_utc: str
    source: str | None = None
    archived: bool = False

    def __post_init__(self) -> None:
        if (str(UUID(self.position_id)) != self.position_id or type(self.revision) is not int
                or not 1 <= self.revision <= 999_999_999 or not isinstance(self.draft, PositionDraft)
                or not isinstance(self.title, str) or not 1 <= len(self.title.strip()) <= 120
                or len(self.title) > 120 or not isinstance(self.note, str) or len(self.note) > 2048
                or "\x00" in self.title or "\x00" in self.note
                or type(self.archived) is not bool
                or (self.source is not None and (not isinstance(self.source, str)
                    or not 1 <= len(self.source) <= 256 or not self.source.isprintable()))):
            raise ValueError("Invalid saved position metadata.")
        if datetime.fromisoformat(self.modified_utc).utcoffset() is None:
            raise ValueError("Saved positions require a timezone-aware timestamp.")
