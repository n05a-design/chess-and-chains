"""Immutable study trees over core chess moves, with stable node identities.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, replace
from functools import lru_cache
from enum import StrEnum
from uuid import UUID, uuid4

from .game import ChessGame
from .model import ChessError, Color, GameStatus, Move, PGNError
from .notation import parse_fen, to_fen, to_san
from .position_identity import MAX_POSITION_PATH_PLIES, PositionPath

MAX_STUDY_NODES = 20_000
MAX_COMMENT_BYTES = 65_536
_notation_checkpoint: ContextVar[Callable[[], None] | None] = ContextVar("study_notation_checkpoint", default=None)
RESULTS = frozenset(("*", "1-0", "0-1", "1/2-1/2"))


class AnnotationAnchor(StrEnum):
    ROOT = "root"
    BEFORE = "before"
    AFTER = "after"
    END = "end"


@dataclass(frozen=True, slots=True)
class StudyAnnotation:
    anchor: AnnotationAnchor
    text: str | None = None
    nag: int | None = None

    def __post_init__(self):
        if not isinstance(self.anchor, AnnotationAnchor) or (self.text is None) == (self.nag is None):
            raise PGNError("Invalid study annotation.")
        if self.nag is not None and (type(self.nag) is not int or not 0 <= self.nag <= 255
                                     or self.anchor is not AnnotationAnchor.AFTER):
            raise PGNError("Invalid NAG.")
        if self.text is not None and (not isinstance(self.text, str) or "\x00" in self.text
                                      or len(self.text.encode("utf-8")) > MAX_COMMENT_BYTES):
            raise PGNError("Invalid study comment.")


@dataclass(frozen=True, slots=True)
class StudyNode:
    node_id: str
    parent_id: str | None = None
    move: Move | None = None
    annotations: tuple[StudyAnnotation, ...] = ()

    def __post_init__(self):
        if (str(UUID(self.node_id)) != self.node_id
                or (self.parent_id is None) != (self.move is None)
                or (self.move is not None and not isinstance(self.move, Move))
                or not isinstance(self.annotations, tuple)
                or any(not isinstance(note, StudyAnnotation) for note in self.annotations)):
            raise PGNError("Invalid study node.")
        if any((note.anchor in (AnnotationAnchor.ROOT, AnnotationAnchor.END)) != (self.parent_id is None)
               for note in self.annotations):
            raise PGNError("Annotations do not match their study node.")


@dataclass(frozen=True, slots=True)
class StudyGame:
    game_id: str
    initial_fen: str
    tags: tuple[tuple[str, str], ...]
    result: str
    nodes: tuple[StudyNode, ...]
    original_result: str | None = None

    def __post_init__(self):
        if (str(UUID(self.game_id)) != self.game_id or self.result not in RESULTS
                or (self.original_result is not None and self.original_result not in RESULTS)
                or not isinstance(self.nodes, tuple)
                or not 1 <= len(self.nodes) <= MAX_STUDY_NODES
                or self.nodes[0].parent_id is not None or len(dict(self.tags)) != len(self.tags)
                or dict(self.tags).get("Result", self.result) != self.result
                or to_fen(parse_fen(self.initial_fen)) != self.initial_fen):
            raise PGNError("Invalid study game.")
        depths = {}
        for node in self.nodes:
            if node.node_id in depths or (node is not self.nodes[0] and node.parent_id not in depths):
                raise PGNError("Duplicate, cyclic, or unreachable study node.")
            depth = depths[node.parent_id] + 1 if node.parent_id else 0
            if depth > MAX_POSITION_PATH_PLIES:
                raise PGNError("Study path exceeds its halfmove limit.")
            depths[node.node_id] = depth

    @classmethod
    def from_path(cls, path: PositionPath, tags: tuple[tuple[str, str], ...] = (), result: str = "*") -> StudyGame:
        nodes = [StudyNode(str(uuid4()))]
        for move in path.moves:
            nodes.append(StudyNode(str(uuid4()), nodes[-1].node_id, move))
        path.replay(historical=True)
        metadata = dict(tags)
        metadata["Result"] = result
        return cls(str(uuid4()), path.initial_fen, tuple(metadata.items()), result, tuple(nodes), result)

    @property
    def root(self) -> StudyNode:
        return self.nodes[0]

    def children(self) -> dict[str, tuple[StudyNode, ...]]:
        ordered: dict[str, list[StudyNode]] = defaultdict(list)
        for node in self.nodes[1:]:
            assert node.parent_id is not None
            ordered[node.parent_id].append(node)
        return {parent: tuple(items) for parent, items in ordered.items()}

    def path(self, node_id: str) -> PositionPath:
        by_id = {node.node_id: node for node in self.nodes}
        moves: list[Move] = []
        node = by_id[node_id]
        while node.parent_id is not None:
            assert node.move is not None
            moves.append(node.move)
            node = by_id[node.parent_id]
        return PositionPath(self.initial_fen, tuple(reversed(moves)))

    def mainline(self) -> tuple[StudyNode, ...]:
        children = self.children()
        line: list[StudyNode] = []
        parent = self.root
        while children.get(parent.node_id):
            parent = children[parent.node_id][0]
            line.append(parent)
        return tuple(line)

    def notation(self, *, checkpoint: Callable[[], None] | None = None) -> dict[str, tuple[str, str]]:
        """Validate all branches iteratively and derive move numbers and SAN.

        The result is a pure function of the immutable game. Opening a study
        validates it while loading and again while rendering, so the last few
        successful results are reused (package E). Invalid games are never
        cached and raise on every call; callers receive their own copy.
        """
        if checkpoint is None:
            return dict(_cached_notation(self))
        checkpoint()
        token = _notation_checkpoint.set(checkpoint)
        try:
            return dict(_cached_notation(self))
        finally:
            _notation_checkpoint.reset(token)

    def _compute_notation(self) -> dict[str, tuple[str, str]]:
        game = ChessGame(parse_fen(self.initial_fen), adjudicate_forced_capture_draws=False)
        children = self.children()
        pending: list[StudyNode | None] = list(reversed(children.get(self.root.node_id, ())))
        result: dict[str, tuple[str, str]] = {}
        checkpoint = _notation_checkpoint.get()
        while pending:
            if checkpoint is not None:
                checkpoint()
            node = pending.pop()
            if node is None:
                game.undo()
                continue
            assert node.move is not None
            state = game.state
            suffix = "." if state.turn is Color.WHITE else "..."
            result[node.node_id] = (f"{state.fullmove_number}{suffix}", to_san(state, node.move, game.rules))
            game.play(node.move)
            pending.append(None)
            pending.extend(reversed(children.get(node.node_id, ())))
        last = self.mainline()
        position = self.path(last[-1].node_id if last else self.root.node_id).replay(
            historical=True, checkpoint=checkpoint,
        )
        validate_study_result(position, self.result)
        return result

    def annotate(self, node_id: str, annotations: tuple[StudyAnnotation, ...]) -> StudyGame:
        if not any(node.node_id == node_id for node in self.nodes):
            raise KeyError(node_id)
        return replace(self, nodes=tuple(replace(node, annotations=annotations) if node.node_id == node_id
                                         else node for node in self.nodes))

    def insert_line(self, parent_id: str, moves: tuple[Move, ...]) -> tuple[StudyGame, str]:
        game = self.path(parent_id).replay()
        children = self.children()
        nodes = list(self.nodes)
        for move in moves:
            game.play(move)
            match = next((child for child in children.get(parent_id, ()) if child.move == move), None)
            if match is None:
                match = StudyNode(str(uuid4()), parent_id, move)
                nodes.append(match)
            parent_id = match.node_id
        changed = replace(self, nodes=tuple(nodes))
        if self.result != "*" and self.mainline() != changed.mainline():
            changed = changed._reset_result()
        return changed, parent_id

    def move_branch(self, node_id: str, index: int) -> StudyGame:
        node = next(node for node in self.nodes if node.node_id == node_id)
        if node.parent_id is None:
            return self
        siblings = list(self.children()[node.parent_id])
        if type(index) is not int or not 0 <= index < len(siblings):
            raise PGNError("Invalid study branch ordering.")
        if siblings.index(node) == index:
            return self
        siblings.remove(node)
        siblings.insert(index, node)
        # Rebuild parent-before-child order so descendants remain reachable.
        children = self.children()
        children[node.parent_id] = tuple(siblings)
        stack, ordered = [self.root], []
        while stack:
            current = stack.pop()
            ordered.append(current)
            stack.extend(reversed(children.get(current.node_id, ())))
        changed = replace(self, nodes=tuple(ordered))
        return changed._reset_result() if self.mainline() != changed.mainline() else changed

    def remove_branch(self, node_id: str) -> tuple[StudyGame, str, int]:
        target = next(node for node in self.nodes if node.node_id == node_id)
        if target.parent_id is None:
            raise PGNError("Cannot remove a study root.")
        removed = {node_id}
        for node in self.nodes:
            if node.parent_id in removed:
                removed.add(node.node_id)
        changed = replace(self, nodes=tuple(node for node in self.nodes if node.node_id not in removed))
        if any(node.node_id in removed for node in self.mainline()):
            changed = changed._reset_result()
        return changed, target.parent_id, len(removed)

    def _reset_result(self) -> StudyGame:
        return replace(self, result="*", tags=tuple({**dict(self.tags), "Result": "*"}.items()),
                       original_result=self.original_result or self.result)


def validate_study_result(game: ChessGame, result: str) -> None:
    outcome = game.outcome()
    if result == "*":
        return
    if outcome.status is GameStatus.STALEMATE and result != "1/2-1/2":
        raise ChessError("PGN result contradicts stalemate.")
    if outcome.status is GameStatus.CHECKMATE and result != ("1-0" if outcome.winner is Color.WHITE else "0-1"):
        raise ChessError("PGN result contradicts checkmate.")


@lru_cache(maxsize=4)
def _cached_notation(game: StudyGame) -> dict[str, tuple[str, str]]:
    return game._compute_notation()
