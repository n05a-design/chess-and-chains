"""FEN, SAN, and mainline PGN notation for the chess domain."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterator, Mapping

from .model import (
    CastlingRights,
    ChessError,
    Color,
    FenError,
    GameState,
    GameStatus,
    IllegalMoveError,
    Move,
    PGNError,
    Piece,
    PieceType,
    parse_square,
    square_name,
)
from .rules import INITIAL_FEN, ChessRules, RulesPort

if TYPE_CHECKING:
    from .game import ChessGame

_PIECES = {piece.value.lower(): piece for piece in PieceType}
_CASTLING = {
    "K": CastlingRights.WHITE_KINGSIDE,
    "Q": CastlingRights.WHITE_QUEENSIDE,
    "k": CastlingRights.BLACK_KINGSIDE,
    "q": CastlingRights.BLACK_QUEENSIDE,
}
_RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}
_HEADER = re.compile(r'^\[([A-Za-z0-9_]+)\s+"((?:\\.|[^"\\])*)"\]\s*$')


@dataclass(frozen=True, slots=True)
class PGNDocument:
    tags: tuple[tuple[str, str], ...]
    initial_state: GameState
    moves: tuple[Move, ...]
    result: str
    clock_annotations: tuple[int | None, ...] = ()

    def new_game(self, rules: ChessRules | None = None) -> ChessGame:
        from .game import ChessGame

        game = ChessGame(self.initial_state, rules=rules)
        with game.replay_record():
            for move in self.moves:
                game.play(move)
        game.record_result(self.result, historical=True)
        return game


def parse_fen(fen: str) -> GameState:
    state = parse_fen_fields(fen)
    validate_fen_position(state)
    return state


def parse_fen_fields(fen: str) -> GameState:
    """Read the FEN fields independently of the playable-position checks."""
    fields = fen.strip().split()
    if len(fields) != 6:
        raise FenError("FEN must contain six fields.")
    placement, active, castling, ep_field, halfmove_text, fullmove_text = fields
    ranks = placement.split("/")
    if len(ranks) != 8:
        raise FenError("FEN piece placement must contain eight ranks.")
    board: list[Piece | None] = [None] * 64
    for fen_rank, rank_text in enumerate(ranks):
        file_pos = 0
        rank = 7 - fen_rank
        for symbol in rank_text:
            if symbol in "12345678":
                file_pos += int(symbol)
            else:
                kind = _PIECES.get(symbol.lower())
                if kind is None or file_pos >= 8:
                    raise FenError(f"Invalid FEN piece placement: {placement!r}")
                color = Color.WHITE if symbol.isupper() else Color.BLACK
                board[rank * 8 + file_pos] = Piece(color, kind)
                file_pos += 1
            if file_pos > 8:
                raise FenError(f"FEN rank expands beyond eight squares: {rank_text!r}")
        if file_pos != 8:
            raise FenError(f"FEN rank does not expand to eight squares: {rank_text!r}")
    try:
        turn = Color(active)
        rights = CastlingRights.NONE
        if castling != "-":
            for symbol in castling:
                if symbol not in _CASTLING or rights & _CASTLING[symbol]:
                    raise FenError(f"Invalid FEN castling rights: {castling!r}")
                rights |= _CASTLING[symbol]
        ep = None if ep_field == "-" else parse_square(ep_field)
        halfmove_clock = int(halfmove_text)
        fullmove_number = int(fullmove_text)
    except (ValueError, ChessError) as exc:
        if isinstance(exc, FenError):
            raise
        raise FenError("Invalid FEN active color, castling, en-passant, or counters.") from exc
    if halfmove_clock < 0 or fullmove_number < 1:
        raise FenError("FEN counters must be non-negative and fullmove number positive.")
    return GameState(tuple(board), turn, rights, ep, halfmove_clock, fullmove_number)


def validate_fen_position(state: GameState) -> None:
    kings: dict[Color, list[int]] = {color: [] for color in Color}
    for square, piece in enumerate(state.board):
        if piece is None:
            continue
        if piece.kind is PieceType.KING:
            kings[piece.color].append(square)
        if piece.kind is PieceType.PAWN and square // 8 in (0, 7):
            raise FenError("Pawns cannot occupy the first or eighth rank.", code="pawn-rank", squares=(square,))
    if any(len(squares) != 1 for squares in kings.values()):
        raise FenError("FEN must contain exactly one king of each color.", code="kings",
                       squares=tuple(square for color in Color if len(kings[color]) != 1 for square in kings[color]))
    white_king, black_king = kings[Color.WHITE][0], kings[Color.BLACK][0]
    if max(abs(white_king % 8 - black_king % 8), abs(white_king // 8 - black_king // 8)) <= 1:
        raise FenError("Kings cannot be adjacent.", code="adjacent-kings", squares=(white_king, black_king))

    for right, king_square, rook_square in (
        (CastlingRights.WHITE_KINGSIDE, 4, 7),
        (CastlingRights.WHITE_QUEENSIDE, 4, 0),
        (CastlingRights.BLACK_KINGSIDE, 60, 63),
        (CastlingRights.BLACK_QUEENSIDE, 60, 56),
    ):
        if state.castling_rights & right:
            color = Color.WHITE if right in (
                CastlingRights.WHITE_KINGSIDE,
                CastlingRights.WHITE_QUEENSIDE,
            ) else Color.BLACK
            if state.board[king_square] != Piece(color, PieceType.KING):
                raise FenError("Castling right requires the king on its original square.", code="castling", squares=(king_square,))
            if state.board[rook_square] != Piece(color, PieceType.ROOK):
                raise FenError("Castling right requires the corresponding rook.", code="castling", squares=(rook_square,))

    if state.en_passant is not None:
        expected_rank = 5 if state.turn is Color.WHITE else 2
        if state.en_passant // 8 != expected_rank or state.board[state.en_passant] is not None:
            raise FenError("Invalid en-passant target square.", code="en-passant", squares=(state.en_passant,))
        captured_square = state.en_passant - 8 if state.turn is Color.WHITE else state.en_passant + 8
        source_square = state.en_passant + 8 if state.turn is Color.WHITE else state.en_passant - 8
        moved_color = state.turn.opposite
        if state.board[captured_square] != Piece(moved_color, PieceType.PAWN):
            raise FenError("En-passant target has no pawn that just advanced two squares.", code="en-passant", squares=(captured_square,))
        if state.board[source_square] is not None:
            raise FenError("En-passant pawn's source square must be empty.", code="en-passant", squares=(source_square,))

    rules = ChessRules()
    if rules.is_in_check(state, state.turn.opposite):
        raise FenError("The side that just moved cannot still be in check.", code="inactive-check", squares=(state.king_square(state.turn.opposite),))


def to_fen(state: GameState) -> str:
    ranks: list[str] = []
    for rank in range(7, -1, -1):
        empty = 0
        text = ""
        for file_pos in range(8):
            piece = state.board[rank * 8 + file_pos]
            if piece is None:
                empty += 1
            else:
                if empty:
                    text += str(empty)
                    empty = 0
                text += piece.fen_symbol
        if empty:
            text += str(empty)
        ranks.append(text)
    castling = "".join(
        symbol for symbol, right in _CASTLING.items() if state.castling_rights & right
    ) or "-"
    ep = square_name(state.en_passant) if state.en_passant is not None else "-"
    return (
        f"{'/'.join(ranks)} {state.turn.value} {castling} {ep} "
        f"{state.halfmove_clock} {state.fullmove_number}"
    )


def to_san(state: GameState, move: Move, rules: RulesPort | None = None) -> str:
    chess_rules = rules or ChessRules()
    legal = chess_rules.legal_moves(state)
    if move not in legal:
        raise IllegalMoveError(f"Illegal move {move.to_uci()} in this position.")
    piece = state.board[move.from_square]
    if piece is None:
        raise IllegalMoveError("Cannot format a move from an empty square.")
    if piece.kind is PieceType.KING and abs(move.to_square - move.from_square) == 2:
        san = "O-O" if move.to_square % 8 == 6 else "O-O-O"
    else:
        capture = (
            state.board[move.to_square] is not None
            or (
                piece.kind is PieceType.PAWN
                and move.to_square == state.en_passant
                and move.from_square % 8 != move.to_square % 8
            )
        )
        san = "" if piece.kind is PieceType.PAWN else piece.kind.value.upper()
        alternatives = [
            candidate
            for candidate in legal
            if candidate != move
            and candidate.from_square != move.from_square
            and candidate.to_square == move.to_square
            and state.board[candidate.from_square] == piece
        ] if piece.kind is not PieceType.PAWN else []
        if alternatives:
            same_file = any(candidate.from_square % 8 == move.from_square % 8 for candidate in alternatives)
            same_rank = any(candidate.from_square // 8 == move.from_square // 8 for candidate in alternatives)
            if not same_file:
                san += chr(ord("a") + move.from_square % 8)
            elif not same_rank:
                san += str(move.from_square // 8 + 1)
            else:
                san += square_name(move.from_square)
        if piece.kind is PieceType.PAWN and capture:
            san += chr(ord("a") + move.from_square % 8)
        if capture:
            san += "x"
        san += square_name(move.to_square)
        if move.promotion is not None:
            san += f"={move.promotion.value.upper()}"
    next_state = chess_rules.apply(state, move)
    if chess_rules.is_in_check(next_state):
        san += "#" if not chess_rules.legal_moves(next_state) else "+"
    return san


_SAN = re.compile(
    r"^(?P<piece>[KQRBN])?(?P<file>[a-h])?(?P<rank>[1-8])?(?P<capture>x)?"
    r"(?P<to>[a-h][1-8])(?:=?(?P<promotion>[QRBN]))?$"
)


def parse_san(state: GameState, text: str, rules: RulesPort | None = None) -> Move:
    """Parse one SAN token structurally against the legal moves of ``state``.

    Accepts check/annotation suffixes, ``0-0`` castling, ``e.p.`` and
    promotion without ``=`` (``e8Q``). Captures must be marked with ``x``.
    """
    chess_rules = rules or ChessRules()
    token = text.strip()
    token = re.sub(r"[!?]+$", "", token)
    token = re.sub(r"[+#]+$", "", token)
    token = re.sub(r"\s*e\.p\.$", "", token)
    legal = chess_rules.legal_moves(state)
    castle = token.replace("0", "O")
    if castle in ("O-O", "O-O-O"):
        king = state.king_square(state.turn)
        target_file = 6 if castle == "O-O" else 2
        matches = [
            move for move in legal
            if move.from_square == king
            and abs(move.to_square - move.from_square) == 2
            and move.to_square % 8 == target_file
        ]
    else:
        parsed = _SAN.match(token)
        if parsed is None:
            raise PGNError(f"Invalid or ambiguous SAN move: {text!r}")
        kind = _PIECES[parsed["piece"].lower()] if parsed["piece"] else PieceType.PAWN
        to_square = parse_square(parsed["to"])
        promotion = _PIECES[parsed["promotion"].lower()] if parsed["promotion"] else None
        wants_capture = parsed["capture"] is not None
        matches = []
        for move in legal:
            piece = state.board[move.from_square]
            if piece is None or piece.kind is not kind or move.to_square != to_square:
                continue
            if move.promotion is not promotion:
                continue
            if parsed["file"] and move.from_square % 8 != ord(parsed["file"]) - ord("a"):
                continue
            if parsed["rank"] and move.from_square // 8 != int(parsed["rank"]) - 1:
                continue
            is_capture = state.board[to_square] is not None or (
                kind is PieceType.PAWN and move.from_square % 8 != to_square % 8
            )
            if is_capture != wants_capture:
                continue
            if kind is PieceType.PAWN and is_capture and not parsed["file"]:
                continue
            matches.append(move)
    if len(matches) != 1:
        raise PGNError(f"Invalid or ambiguous SAN move: {text!r}")
    return matches[0]


def _split_pgn_headers(lines: Iterator[str]) -> tuple[dict[str, str], str]:
    tag_map: dict[str, str] = {}
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        match = _HEADER.match(stripped)
        if not match:
            return tag_map, line
        key, raw_value = match.groups()
        if key in tag_map:
            raise PGNError(f"Duplicate PGN tag: {key}")
        tag_map[key] = re.sub(r'\\(["\\])', r"\1", raw_value)
    return tag_map, ""


def read_pgn_headers(text: str) -> dict[str, str]:
    """Read display metadata without parsing or replaying moves."""
    return _split_pgn_headers(_pgn_lines(text))[0]


def _pgn_lines(text: str) -> Iterator[str]:
    # PGN treats a percent sign in column one as a line escape.
    return (line for line in text.removeprefix("\ufeff").splitlines() if not line.startswith("%"))


_CLOCK_COMMENT = re.compile(r"\[%clk\s+([0-9]{1,6}):([0-5][0-9]):([0-5][0-9])(?:\.([0-9]{1,3}))?\s*\]")
_MAX_CLOCK_ANNOTATION_MS = 3_600_000_000_000


def _clock_comment(milliseconds: int) -> str:
    seconds, fraction = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    decimals = f".{fraction:03d}" if fraction else ""
    return f"{{[%clk {hours}:{minutes:02d}:{seconds:02d}{decimals}]}}"


def _pgn_initial_state(tags: dict[str, str], *, historical_headers: bool = False) -> GameState:
    if not historical_headers and tags.get("Variant", "Standard").casefold() not in ("standard", "chess"):
        raise PGNError("Only standard chess is supported.")
    setup = tags.get("SetUp", "0")
    if (setup not in ("0", "1") or (setup == "1" and "FEN" not in tags)
            or (setup == "0" and "FEN" in tags and not historical_headers)):
        raise PGNError("Invalid SetUp/FEN tag combination.")
    try:
        return parse_fen(tags["FEN"] if setup == "1" else INITIAL_FEN)
    except FenError as exc:
        raise PGNError(f"Invalid PGN starting position: {exc}") from exc


def parse_pgn(
    text: str, rules: ChessRules | None = None, *, max_plies: int | None = None,
    historical_headers: bool = False,
) -> PGNDocument:
    if "\0" in text:
        raise PGNError("PGN must not contain NUL characters.")
    chess_rules = rules or ChessRules()
    lines = _pgn_lines(text)
    tag_map, first_move_line = _split_pgn_headers(lines)
    initial = _pgn_initial_state(tag_map, historical_headers=historical_headers)

    movetext = _remove_comments_and_variations("\n".join((first_move_line, *lines)))
    tokens = re.sub(r"(\S)(\$\d+)", r"\1 \2", movetext).split()
    from .game import ChessGame

    game = ChessGame(initial, rules=chess_rules)
    result_token: str | None = None
    clocks: list[int | None] = []
    clock_target = False
    with game.replay_record():
        for token_index, raw_token in enumerate(tokens):
            if raw_token.startswith("\0"):
                if clock_target:
                    value = int(raw_token[1:])
                    if clocks[-1] is not None and clocks[-1] != value:
                        raise PGNError("Conflicting clock annotations for one move.")
                    clocks[-1] = value
                continue
            token = re.sub(r"^\d+\.(?:\.\.)?", "", raw_token)
            if not token or token == "...":
                clock_target = False
                continue
            if token.startswith("$") and token[1:].isdigit():
                continue
            if token in _RESULTS:
                result_token = token
                if any(re.sub(r"^\d+\.(?:\.\.)?", "", trailing) for trailing in tokens[token_index + 1 :]
                       if not trailing.startswith("\0")):
                    raise PGNError("Unexpected movetext after the game result.")
                break
            if max_plies is not None and len(game.moves) >= max_plies:
                raise PGNError(f"PGN exceeds the limit of {max_plies} half-moves.")
            try:
                game.play(parse_san(game.state, token, chess_rules))
                clocks.append(None)
                clock_target = True
            except ChessError as exc:
                raise PGNError(f"Invalid PGN move {token!r}: {exc}") from exc
        tag_result = tag_map.get("Result")
        if tag_result is not None and tag_result not in _RESULTS:
            raise PGNError(f"Invalid PGN Result tag: {tag_result!r}")
        if result_token is not None and tag_result not in (None, "*", result_token):
            raise PGNError("PGN movetext result conflicts with the Result tag.")
        result = result_token or tag_result or "*"
        final = game.outcome()
        if result != "*" and final.status is not GameStatus.ACTIVE and final.status not in (
            GameStatus.DRAW_CLAIMED,
            GameStatus.RESIGNED,
        ):
            expected = _game_result(game)
            if result != expected:
                raise PGNError(
                    f"PGN result {result} contradicts the final position ({final.status.name.lower()})."
                )
    return PGNDocument(tuple(tag_map.items()), initial, tuple(game.moves), result,
                       tuple(clocks) if any(value is not None for value in clocks) else ())


def export_pgn(
    game: ChessGame,
    headers: Mapping[str, str] | None = None,
    result: str | None = None,
    rules: RulesPort | None = None,
    *, clock_annotations: tuple[int | None, ...] = (),
) -> str:
    chess_rules = rules or game.rules
    tag_map = {
        "Event": "*",
        "Site": "?",
        "Date": "????.??.??",
        "Round": "?",
        "White": "White",
        "Black": "Black",
    }
    if headers:
        tag_map.update(headers)
    final_result = result if result is not None else _game_result(game)
    if final_result not in _RESULTS:
        raise PGNError(f"Invalid PGN result: {final_result!r}")
    tag_map["Result"] = final_result
    if game.initial_state != chess_rules.initial_state():
        tag_map["SetUp"] = "1"
        tag_map["FEN"] = to_fen(game.initial_state)
    else:
        tag_map.pop("SetUp", None)
        tag_map.pop("FEN", None)
    header_lines: list[str] = []
    for key, value in tag_map.items():
        if not re.fullmatch(r"[A-Za-z0-9_]+", key) or "\n" in value or "\r" in value:
            raise PGNError(f"Invalid PGN tag: {key!r}")
        escaped_value = value.replace("\\", "\\\\").replace('"', '\\"')
        header_lines.append(f'[{key} "{escaped_value}"]')
    header_text = "\n".join(header_lines)
    if clock_annotations and (len(clock_annotations) != len(game.moves) or any(
        value is not None and (type(value) is not int or not 0 <= value < _MAX_CLOCK_ANNOTATION_MS)
        for value in clock_annotations
    )):
        raise PGNError("Invalid PGN clock annotations.")
    state = game.initial_state
    san_tokens: list[str] = []
    for index, move in enumerate(game.moves):
        if state.turn is Color.WHITE:
            san_tokens.append(f"{state.fullmove_number}.")
        elif not san_tokens:
            san_tokens.append(f"{state.fullmove_number}...")
        san_tokens.append(to_san(state, move, chess_rules))
        if clock_annotations and clock_annotations[index] is not None:
            clock = clock_annotations[index]
            assert clock is not None
            san_tokens.append(_clock_comment(clock))
        state = chess_rules.apply(state, move)
    san_tokens.append(final_result)
    return f"{header_text}\n\n{' '.join(san_tokens)}"


def _remove_comments_and_variations(text: str) -> str:
    output: list[str] = []
    variation_depth = 0
    comment_start = None
    line_comment = False
    for index, character in enumerate(text):
        if line_comment:
            if character == "\n":
                line_comment = False
                if variation_depth == 0 and comment_start is None:
                    output.append(character)
            continue
        if comment_start is not None:
            if character == "}":
                if variation_depth == 0:
                    for match in _CLOCK_COMMENT.finditer(text, comment_start, index):
                        hours, minutes, seconds, fraction = match.groups()
                        value = ((int(hours) * 60 + int(minutes)) * 60 + int(seconds)) * 1000
                        value += int((fraction or "").ljust(3, "0"))
                        output.append(f" \0{value} ")
                    output.append(" ")
                comment_start = None
            continue
        if character == ";":
            line_comment = True
            if variation_depth == 0:
                output.append(" ")
        elif character == "{":
            comment_start = index + 1
            if variation_depth == 0:
                output.append(" ")
        elif character == "}":
            raise PGNError("Unmatched PGN comment terminator.")
        elif character == "(":
            if variation_depth == 0:
                output.append(" ")
            variation_depth += 1
        elif character == ")":
            if variation_depth == 0:
                raise PGNError("Unmatched PGN variation terminator.")
            variation_depth -= 1
            if variation_depth == 0:
                output.append(" ")
        elif variation_depth == 0:
            output.append(character)
    if comment_start is not None:
        raise PGNError("Unterminated PGN brace comment.")
    if variation_depth:
        raise PGNError("Unterminated PGN variation.")
    return "".join(output)


def _game_result(game: ChessGame) -> str:
    outcome = game.outcome()
    if outcome.status is GameStatus.ACTIVE:
        return "*"
    if outcome.winner is Color.WHITE:
        return "1-0"
    if outcome.winner is Color.BLACK:
        return "0-1"
    return "1/2-1/2"
