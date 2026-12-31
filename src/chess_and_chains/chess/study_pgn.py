"""Bounded, location-aware PGN import/export for complete study trees.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import re
from uuid import uuid4

from .game import ChessGame
from .model import ChessError, PGNError
from .notation import _pgn_initial_state, parse_san, to_fen, to_san
from .position_identity import MAX_POSITION_PATH_PLIES
from .rules import INITIAL_FEN
from .studies import (
    MAX_COMMENT_BYTES, MAX_STUDY_NODES, RESULTS, AnnotationAnchor, StudyAnnotation,
    StudyGame, StudyNode, validate_study_result,
)

MAX_PGN_BYTES = 16 * 1024 * 1024
MAX_PGN_GAMES = 1000
MAX_PGN_NODES = 100_000
MAX_PGN_DEPTH = 128
MAX_PGN_TOKENS = 750_000
MAX_TAG_BYTES = 4096
MAX_ANNOTATION_BYTES = 8 * 1024 * 1024
_NAGS = {"!": 1, "?": 2, "!!": 3, "??": 4, "!?": 5, "?!": 6}
_TAG = re.compile(r'\[[ \t]*([A-Za-z0-9_]+)[ \t]+"((?:\\["\\]|[^"\\\r\n])*)"[ \t]*\]')
_NUMBER = re.compile(r"[0-9]{1,10}\.(?:\.\.)?")
_ATOM = re.compile(r'[^\s(){};\[\]$]+')


@dataclass(frozen=True, slots=True)
class PGNLimits:
    bytes: int = MAX_PGN_BYTES
    games: int = MAX_PGN_GAMES
    nodes: int = MAX_PGN_NODES
    nodes_per_game: int = MAX_STUDY_NODES
    depth: int = MAX_PGN_DEPTH
    tokens: int = MAX_PGN_TOKENS
    annotation_bytes: int = MAX_ANNOTATION_BYTES

    def __post_init__(self):
        ceilings = (MAX_PGN_BYTES, MAX_PGN_GAMES, MAX_PGN_NODES, MAX_STUDY_NODES, MAX_PGN_DEPTH,
                    MAX_PGN_TOKENS, MAX_ANNOTATION_BYTES)
        values = (self.bytes, self.games, self.nodes, self.nodes_per_game, self.depth, self.tokens, self.annotation_bytes)
        if any(type(value) is not int or not 1 <= value <= bound for value, bound in zip(values, ceilings, strict=True)):
            raise ValueError("Invalid PGN resource budget.")


@dataclass(frozen=True, slots=True)
class PGNToken:
    kind: str
    value: str
    line: int
    column: int
    tag: str | None = None


class StudyPGNError(PGNError):
    def __init__(self, message: str, game: int, token: PGNToken) -> None:
        self.game = game
        self.token = token
        super().__init__(f"Game {game}, {token.line}:{token.column}: {message} ({token.value[:60]!r})")


@dataclass(frozen=True, slots=True)
class StudyPGNPreview:
    games: tuple[StudyGame, ...]
    error: StudyPGNError | None = None
    warnings: tuple[str, ...] = ()

    @property
    def complete(self) -> bool:
        return self.error is None


def _tokens(text: str) -> Iterator[PGNToken]:
    cursor, line, column = 0, 1, 1
    while cursor < len(text):
        start = cursor
        first = text[cursor]
        tag = None
        if first.isspace():
            kind, value = "", ""
            cursor += 1
        elif first == "%" and column == 1:
            kind, value = "", ""
            cursor = text.find("\n", cursor)
            if cursor < 0:
                cursor = len(text)
        elif first in "{;":
            delimiter = "}" if first == "{" else "\n"
            end = text.find(delimiter, cursor + 1)
            if end == -1 and first == "{":
                yield PGNToken("error", "Unterminated PGN comment.", line, column)
                return
            if end == -1:
                end = len(text)
            value = text[cursor + 1:end]
            kind = "comment"
            cursor = end + (first == "{")
        elif first == "[":
            match = _TAG.match(text, cursor)
            if not match:
                yield PGNToken("error", "Malformed PGN tag pair.", line, column)
                return
            tag, value = match.groups()
            value = re.sub(r'\\(["\\])', r'\1', value)
            kind, cursor = "tag", match.end()
        elif first in "()":
            kind, value = first, first
            cursor += 1
        elif first == "$":
            digits = re.match(r"\$[0-9]{1,3}(?![0-9])", text[cursor:cursor + 6])
            if not digits:
                yield PGNToken("error", "Malformed NAG.", line, column)
                return
            kind, value = "nag", digits[0][1:]
            cursor += len(digits[0])
        else:
            number = _NUMBER.match(text, cursor)
            match = number or _ATOM.match(text, cursor)
            if not match or match.end() - cursor > 64:
                yield PGNToken("error", "Invalid or oversized PGN token.", line, column)
                return
            value, cursor = match[0], match.end()
            if value in _NAGS:
                kind, value = "nag", str(_NAGS[value])
            else:
                kind = "number" if number else "result" if value in RESULTS else "san"
        if kind:
            yield PGNToken(kind, value, line, column, tag)
        span = text[start:cursor]
        lines = span.count("\n")
        line += lines
        column = len(span.rsplit("\n", 1)[-1]) + 1 if lines else column + cursor - start
    yield PGNToken("eof", "", line, column)


def read_study_pgn(path: Path, limits: PGNLimits = PGNLimits(), *,
                   cancelled: Callable[[], bool] = lambda: False) -> StudyPGNPreview:
    if not path.is_file():
        raise PGNError("Choose a regular PGN file.")
    with path.open("rb") as stream:
        return parse_study_pgn(stream.read(limits.bytes + 1), limits, cancelled=cancelled)


def parse_study_pgn(data: str | bytes, limits: PGNLimits = PGNLimits(), *,
                    cancelled: Callable[[], bool] = lambda: False) -> StudyPGNPreview:
    games: list[StudyGame] = []
    warnings: list[str] = []
    token = PGNToken("input", "", 1, 1)
    game_number = 1
    try:
        if len(data) > limits.bytes or isinstance(data, str) and len(data.encode("utf-8")) > limits.bytes:
            raise PGNError("PGN exceeds its byte budget.")
        text = data.decode("utf-8-sig") if isinstance(data, bytes) else data.removeprefix("\ufeff")
        if "\x00" in text:
            raise PGNError("PGN contains a NUL character.")
        lexer = iter(_tokens(text.replace("\r\n", "\n").replace("\r", "\n")))
        count, total_nodes, annotation_bytes = 0, 0, 0

        def advance() -> PGNToken:
            nonlocal count, annotation_bytes, token
            token = next(lexer)
            count += 1
            if cancelled():
                raise PGNError("PGN import cancelled.")
            if count > limits.tokens:
                raise PGNError("PGN exceeds its token budget.")
            if token.kind == "comment":
                size = len(token.value.encode("utf-8"))
                annotation_bytes += size
                if size > MAX_COMMENT_BYTES or annotation_bytes > limits.annotation_bytes:
                    raise PGNError("PGN exceeds its comment budget.")
            return token

        advance()
        while token.kind != "eof":
            if token.kind == "error":
                raise PGNError(token.value)
            if len(games) >= limits.games:
                raise PGNError("PGN exceeds its game limit.")
            game, game_warnings = _parse_game(
                lambda: token, advance, limits,
                min(limits.nodes_per_game, limits.nodes - total_nodes),
            )
            total_nodes += len(game.nodes)
            games.append(game)
            warnings.extend(f"Game {game_number}: {warning}" for warning in game_warnings)
            game_number += 1
    except (ChessError, UnicodeError) as error:
        return StudyPGNPreview(tuple(games), StudyPGNError(str(error), game_number, token), tuple(warnings))
    return StudyPGNPreview(tuple(games), warnings=tuple(warnings))


def _parse_game(current, advance, limits: PGNLimits, available_nodes: int) -> tuple[StudyGame, tuple[str, ...]]:
    if available_nodes < 1:
        raise PGNError("PGN exceeds its study-node limit.")
    tags: dict[str, str] = {}
    while current().kind == "tag":
        token = current()
        if token.tag in tags or len(token.tag) > 128 or len(tags) >= 256 or len(token.value.encode("utf-8")) > MAX_TAG_BYTES:
            raise PGNError("Duplicate or oversized PGN tags.")
        tags[token.tag] = token.value
        advance()
    game = ChessGame(_pgn_initial_state(tags), adjudicate_forced_capture_draws=False)
    if "FEN" in tags:
        tags["FEN"] = to_fen(game.initial_state)
    root = StudyNode(str(uuid4()))
    nodes = [root]
    notes: dict[str, list[StudyAnnotation]] = {}
    frames: list[tuple[StudyNode, int, str]] = []
    parent: str = root.node_id
    last: StudyNode | None = None
    pending: list[StudyAnnotation] = []
    after_number = False
    warnings: list[str] = []
    while True:
        token = current()
        if token.kind == "error":
            raise PGNError(token.value)
        if token.kind in ("eof", "tag"):
            raise PGNError("Missing movetext termination marker.")
        if token.kind == "result":
            if frames or pending:
                raise PGNError("Unexpected result inside an incomplete variation.")
            result = token.value
            if tags.get("Result", result) != result:
                raise PGNError("Tag and movetext results disagree.")
            validate_study_result(game, result)
            tags["Result"] = result
            advance()
            while current().kind == "comment":
                notes.setdefault(root.node_id, []).append(StudyAnnotation(AnnotationAnchor.END, current().value))
                advance()
            break
        if token.kind == "number":
            after_number = True
        elif token.kind == "comment":
            if last is None and not frames and not after_number:
                notes.setdefault(root.node_id, []).append(StudyAnnotation(AnnotationAnchor.ROOT, token.value))
            elif last is None or after_number:
                pending.append(StudyAnnotation(AnnotationAnchor.BEFORE, token.value))
            else:
                notes.setdefault(last.node_id, []).append(StudyAnnotation(AnnotationAnchor.AFTER, token.value))
        elif token.kind == "nag":
            if last is None or after_number:
                raise PGNError("A NAG must follow a chess move.")
            notes.setdefault(last.node_id, []).append(StudyAnnotation(AnnotationAnchor.AFTER, nag=int(token.value)))
        elif token.kind == "(":
            if last is None or pending or after_number or len(frames) >= limits.depth:
                raise PGNError("Invalid or excessively nested variation.")
            frames.append((last, len(game.moves) - 1, parent))
            game.undo()
            assert last.parent_id is not None
            parent = last.parent_id
            last = None
        elif token.kind == ")":
            if not frames or last is None or pending:
                raise PGNError("Unbalanced or empty variation.")
            last, depth, parent = frames.pop()
            while len(game.moves) > depth:
                game.undo()
            assert last.move is not None
            game.play(last.move)
            after_number = False
        else:
            if len(nodes) >= available_nodes:
                raise PGNError("PGN exceeds its study-node limit.")
            short = re.search(r"[!?]+$", token.value)
            san = token.value[:short.start()] if short else token.value
            if short and short[0] not in _NAGS:
                raise PGNError("Unknown short annotation.")
            move = parse_san(game.state, san, game.rules)
            canonical = to_san(game.state, move, game.rules)
            if san.endswith(("+", "#")) and san[-1] != canonical[-1]:
                raise PGNError("Incorrect SAN check or mate suffix.")
            if san != canonical and len(warnings) < 32:
                warnings.append(f"{token.line}:{token.column} SAN {san!r} normalized to {canonical!r}.")
            game.play(move)
            if len(game.moves) > MAX_POSITION_PATH_PLIES:
                raise PGNError("Study path exceeds its halfmove limit.")
            last = StudyNode(str(uuid4()), parent, move)
            nodes.append(last)
            if pending:
                notes[last.node_id] = pending
                pending = []
            if short:
                notes.setdefault(last.node_id, []).append(StudyAnnotation(AnnotationAnchor.AFTER, nag=_NAGS[short[0]]))
            parent, after_number = last.node_id, False
        advance()
    annotated = tuple(replace(node, annotations=tuple(notes.get(node.node_id, ()))) for node in nodes)
    return StudyGame(str(uuid4()), to_fen(game.initial_state), tuple(tags.items()), result, annotated, result), tuple(warnings)


def export_study_pgn(games: tuple[StudyGame, ...]) -> str:
    """Export every branch and PGN annotation, with canonical token formatting."""
    documents = []
    for game in games:
        notation, children = game.notation(), game.children()
        tags = dict(game.tags)
        tags["Result"] = game.result
        if game.initial_fen != INITIAL_FEN:
            tags.update(SetUp="1", FEN=game.initial_fen)
        standard = ("Event", "Site", "Date", "Round", "White", "Black", "Result")
        keys = [name for name in standard if name in tags] + sorted(set(tags) - set(standard))
        headers = []
        for name in keys:
            value = tags[name]
            if not re.fullmatch(r"[A-Za-z0-9_]{1,128}", name) or any(char in value for char in "\r\n\x00"):
                raise PGNError("A study tag cannot be exported in PGN.")
            value = value.replace("\\", "\\\\").replace('"', '\\"')
            headers.append(f'[{name} "{value}"]')
        movetext = [_comment(note) for note in game.root.annotations if note.anchor is AnnotationAnchor.ROOT]
        initial = children.get(game.root.node_id, ())
        tasks: list[str | tuple[StudyNode, tuple[StudyNode, ...]]] = [(initial[0], initial[1:])] if initial else []
        while tasks:
            task = tasks.pop()
            if isinstance(task, str):
                movetext.append(task)
                continue
            node, siblings = task
            number, san = notation[node.node_id]
            movetext.append(number)
            movetext.extend(_comment(note) for note in node.annotations if note.anchor is AnnotationAnchor.BEFORE)
            movetext.append(san)
            movetext.extend(_comment(note) for note in node.annotations if note.anchor is AnnotationAnchor.AFTER)
            downstream = children.get(node.node_id, ())
            if downstream:
                tasks.append((downstream[0], downstream[1:]))
            for sibling in reversed(siblings):
                tasks.extend((")", (sibling, ()), "("))
        movetext.append(game.result)
        movetext.extend(_comment(note) for note in game.root.annotations if note.anchor is AnnotationAnchor.END)
        documents.append("\n".join(headers) + "\n\n" + " ".join(movetext))
    result = "\n\n".join(documents) + "\n"
    if len(result.encode("utf-8")) > MAX_PGN_BYTES:
        raise PGNError("Study export exceeds its byte budget.")
    return result


def _comment(note: StudyAnnotation) -> str:
    if note.nag is not None:
        return f"${note.nag}"
    text = note.text
    assert text is not None
    if "}" in text:
        if "\n" in text:
            raise PGNError("A multiline comment containing a closing brace cannot be exported losslessly.")
        return ";" + text + "\n"
    return "{" + text + "}"


def study_content_key(game: StudyGame) -> str:
    return sha256(export_study_pgn((game,)).encode("utf-8")).hexdigest()
