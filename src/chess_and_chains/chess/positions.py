"""Editable local position drafts and explicit launch validation.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from .game import ChessGame
from .model import CastlingRights, ChessError, Color, FenError, GameState, GameStatus, Piece, PieceType
from .notation import parse_fen_fields, to_fen, validate_fen_position
from .position_identity import MAX_POSITION_FEN_CHARS, PositionPath

MAX_POSITION_COUNTER = 1_000_000
MAX_EDITOR_HISTORY = 128


class PositionStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    TERMINAL = "terminal"


@dataclass(frozen=True, slots=True)
class PositionIssue:
    code: str
    message: str
    squares: tuple[int, ...] = ()
    severity: str = "error"


@dataclass(frozen=True, slots=True)
class PositionValidationReport:
    status: PositionStatus
    issues: tuple[PositionIssue, ...] = ()
    outcome: GameStatus | None = None
    history_verified: bool = False

    @property
    def valid(self) -> bool:
        return self.status is not PositionStatus.DRAFT


class PositionIntent(StrEnum):
    PLAY = "play"
    ANALYZE = "analyze"
    FREE_PRACTICE = "practice"
    CREATE_EXERCISE = "exercise"
    ADD_TO_STUDY = "study"
    ADD_TO_ENDGAME = "endgame"


@dataclass(frozen=True, slots=True)
class PositionLaunchRequest:
    intent: PositionIntent
    path: PositionPath
    source_id: str | None = None
    source_revision: int | None = None


@dataclass(frozen=True, slots=True)
class PositionDraft:
    """A structurally readable board. Rule validity is evaluated separately."""

    board: tuple[Piece | None, ...]
    turn: Color = Color.WHITE
    castling_rights: CastlingRights = CastlingRights.NONE
    en_passant: int | None = None
    halfmove_clock: int = 0
    fullmove_number: int = 1

    @classmethod
    def empty(cls) -> PositionDraft:
        return cls((None,) * 64)

    @classmethod
    def from_state(cls, state: GameState) -> PositionDraft:
        return cls(state.board, state.turn, state.castling_rights, state.en_passant,
                   state.halfmove_clock, state.fullmove_number)

    @classmethod
    def from_fen(cls, text: str) -> PositionDraft:
        if not isinstance(text, str) or len(text) > MAX_POSITION_FEN_CHARS:
            raise FenError("FEN exceeds 4 KiB.")
        line = text.removeprefix("\ufeff").strip(" \t\r\n")
        if not line.isascii() or any(char != "\t" and not " " <= char <= "~" for char in line):
            raise FenError("Enter exactly one FEN line using ASCII characters.")
        counters = line.split()[-2:]
        if len(counters) != 2 or any(not field.isdecimal() or len(field) > 7 for field in counters):
            raise FenError("Invalid FEN move counters.", code="counters")
        return cls.from_state(parse_fen_fields(line))

    def __post_init__(self) -> None:
        self.board_state()
        if max(self.halfmove_clock, self.fullmove_number) > MAX_POSITION_COUNTER:
            raise FenError("Move counters may not exceed 1,000,000.", code="counters")
        if not 0 <= int(self.castling_rights) <= 15:
            raise FenError("Invalid FEN castling rights.", code="castling")

    def board_state(self) -> GameState:
        """Structural view for drawing or evaluating a draft."""
        return GameState(self.board, self.turn, self.castling_rights, self.en_passant,
                         self.halfmove_clock, self.fullmove_number)

    def place(self, square: int, piece: Piece | None) -> PositionDraft:
        self._check_square(square)
        board = list(self.board)
        board[square] = piece
        return replace(self, board=tuple(board))

    def move_piece(self, source: int, destination: int) -> PositionDraft:
        self._check_square(source)
        self._check_square(destination)
        if source == destination or self.board[source] is None:
            return self
        board = list(self.board)
        board[destination], board[source] = board[source], None
        return replace(self, board=tuple(board))

    @staticmethod
    def _check_square(square: int) -> None:
        if type(square) is not int or not 0 <= square < 64:
            raise ChessError("Invalid editor square.")

    def validate(self) -> PositionValidationReport:
        state = self.board_state()
        problems: list[PositionIssue] = []
        try:
            validate_fen_position(state)
        except FenError as error:
            problems.append(PositionIssue(error.code, str(error), error.squares))
        for color in Color:
            pieces = [(square, piece) for square, piece in enumerate(self.board)
                      if piece is not None and piece.color is color]
            pawns = [square for square, piece in pieces if piece.kind is PieceType.PAWN]
            if len(pieces) > 16 or len(pawns) > 8:
                problems.append(PositionIssue("material", "At most sixteen pieces and eight pawns per side.",
                                              tuple(square for square, _ in pieces)))
        if self.en_passant is not None and self.halfmove_clock != 0:
            problems.append(PositionIssue("en-passant-counter", "A double pawn move resets the halfmove clock.",
                                          (self.en_passant,)))
        if problems:
            return PositionValidationReport(PositionStatus.DRAFT, tuple(problems))
        status = ChessGame(state).outcome().status
        return PositionValidationReport(
            PositionStatus.ACTIVE if status is GameStatus.ACTIVE else PositionStatus.TERMINAL,
            outcome=status,
        )

    def draft_fen(self) -> str:
        """Internal draft encoding, including structurally readable incomplete boards."""
        return to_fen(self.board_state())

    def export_fen(self) -> str:
        report = self.validate()
        if not report.valid:
            raise FenError(report.issues[0].message, code=report.issues[0].code, squares=report.issues[0].squares)
        return self.draft_fen()

    def launch(self, intent: PositionIntent, *, source_id: str | None = None,
               source_revision: int | None = None, source_path: PositionPath | None = None) -> PositionLaunchRequest:
        report = self.validate()
        if not report.valid or (report.status is PositionStatus.TERMINAL
                                and intent not in (PositionIntent.ADD_TO_STUDY, PositionIntent.ADD_TO_ENDGAME)):
            raise FenError("This position is unsuitable for the requested action.", code="not-playable")
        fen = self.draft_fen()
        path = (
            source_path
            if source_path is not None
            and intent in (PositionIntent.ANALYZE, PositionIntent.CREATE_EXERCISE)
            and to_fen(source_path.replay(historical=True).state) == fen
            else PositionPath(fen)
        )
        return PositionLaunchRequest(intent, path, source_id, source_revision)


@dataclass(frozen=True, slots=True)
class PositionEditorView:
    draft: PositionDraft
    revision: int
    validation: PositionValidationReport
    can_undo: bool
    can_redo: bool


class PositionEditor:
    """Local undo/redo independent of the live controller."""

    def __init__(self, draft: PositionDraft) -> None:
        self.draft = draft
        self.revision = 0
        self._undo: list[PositionDraft] = []
        self._redo: list[PositionDraft] = []

    def apply(self, draft: PositionDraft) -> None:
        if draft != self.draft:
            self._undo.append(self.draft)
            if len(self._undo) > MAX_EDITOR_HISTORY:
                del self._undo[0]
            self._redo.clear()
            self.draft = draft
            self.revision += 1

    def undo(self) -> None:
        if self._undo:
            self._redo.append(self.draft)
            self.draft = self._undo.pop()
            self.revision += 1

    def redo(self) -> None:
        if self._redo:
            self._undo.append(self.draft)
            self.draft = self._redo.pop()
            self.revision += 1

    def view(self) -> PositionEditorView:
        return PositionEditorView(self.draft, self.revision, self.draft.validate(), bool(self._undo), bool(self._redo))
