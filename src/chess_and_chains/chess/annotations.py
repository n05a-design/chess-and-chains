"""Structured PGN board mark annotations ([%cal] and [%csl]) (VI-R1).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import re

MAX_MARKS_PER_NODE = 256
_DIRECTIVE_RE = re.compile(r"\[%(cal|csl)\s+([^\]]*)\]")
_SQUARE_RE = re.compile(r"^[a-h][1-8]$")


class MarkColor(StrEnum):
    GREEN = "G"
    RED = "R"
    YELLOW = "Y"
    BLUE = "B"


@dataclass(frozen=True, slots=True)
class ArrowMark:
    color: MarkColor
    start: str
    end: str

    def __post_init__(self) -> None:
        if not _SQUARE_RE.fullmatch(self.start) or not _SQUARE_RE.fullmatch(self.end) or self.start == self.end:
            raise ValueError("Invalid arrow mark coordinates.")

    def encode(self) -> str:
        return f"{self.color.value}{self.start}{self.end}"


@dataclass(frozen=True, slots=True)
class SquareMark:
    color: MarkColor
    square: str

    def __post_init__(self) -> None:
        if not _SQUARE_RE.fullmatch(self.square):
            raise ValueError("Invalid square mark coordinate.")

    def encode(self) -> str:
        return f"{self.color.value}{self.square}"


@dataclass(frozen=True, slots=True)
class ParsedMarks:
    arrows: tuple[ArrowMark, ...]
    squares: tuple[SquareMark, ...]
    malformed: tuple[str, ...] = ()


def parse_board_marks(text: str) -> ParsedMarks:
    """Extract [%cal] and [%csl] marks while preserving malformed tokens for diagnostics."""
    arrows: list[ArrowMark] = []
    squares: list[SquareMark] = []
    malformed: list[str] = []
    for match in _DIRECTIVE_RE.finditer(text):
        kind, body = match.group(1), match.group(2)
        for raw_token in body.split(","):
            token = raw_token.strip()
            if not token:
                continue
            if len(arrows) + len(squares) >= MAX_MARKS_PER_NODE:
                malformed.append(token)
                continue
            try:
                color = MarkColor(token[0].upper())
                if kind == "cal" and len(token) == 5:
                    arrows.append(ArrowMark(color, token[1:3].lower(), token[3:5].lower()))
                elif kind == "csl" and len(token) == 3:
                    squares.append(SquareMark(color, token[1:3].lower()))
                else:
                    malformed.append(token)
            except ValueError:
                malformed.append(token)
    return ParsedMarks(tuple(arrows), tuple(squares), tuple(malformed))


def update_board_marks(
    text: str,
    arrows: tuple[ArrowMark, ...],
    squares: tuple[SquareMark, ...],
) -> str:
    """Replace valid [%cal]/[%csl] directives while keeping prose and other directives intact."""
    if len(arrows) + len(squares) > MAX_MARKS_PER_NODE:
        raise ValueError("Board mark limit exceeded.")
    cleaned = _DIRECTIVE_RE.sub("", text).strip()
    parts: list[str] = [cleaned] if cleaned else []
    if arrows:
        parts.append(f"[%cal {','.join(a.encode() for a in arrows)}]")
    if squares:
        parts.append(f"[%csl {','.join(s.encode() for s in squares)}]")
    return " ".join(parts)
