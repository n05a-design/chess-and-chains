"""Tk-free Opening Explorer and Personal Repertoire domain models.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from enum import StrEnum
from hashlib import sha256
from textwrap import fill
from uuid import uuid4

from .game import ChessGame
from .model import ChessError, Color, GameState, Move
from .notation import parse_fen, to_fen, to_san
from .position_identity import PositionPath, opening_position_key
from .rules import ChessRules
from .studies import MAX_STUDY_NODES, StudyGame, StudyNode
from .study_pgn import export_study_pgn

DEFAULT_OPENING_MAX_PLIES = 24
MAX_OPENING_MAX_PLIES = 128
DEFAULT_REPERTOIRE_MAX_PLIES = 40
MAX_REPERTOIRE_EDGES = 10_000
MAX_SOURCE_REFS_PER_MOVE = 25


class OpeningSourceKind(StrEnum):
    PLAYED = "played"
    STUDY_GAME = "study-game"
    STUDY_VARIANT = "study-variant"
    REPERTOIRE = "repertoire"


class RepertoireRole(StrEnum):
    OWN_MAIN = "own-main"
    OWN_ALT = "own-alt"
    OPPONENT_EXPECTED = "opponent-expected"
    SIDELINE = "sideline"


@dataclass(frozen=True, slots=True)
class OpeningSourceRef:
    kind: OpeningSourceKind
    source_id: str
    label: str
    plies: int = 0


@dataclass(frozen=True, slots=True)
class OpeningObservation:
    """One linear or branch observation fed into the local Opening Explorer."""

    source_kind: OpeningSourceKind
    source_id: str
    label: str
    initial_fen: str
    moves: tuple[Move, ...]
    result: str = "*"
    tags: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class OpeningMoveStat:
    uci: str
    san: str
    target_key: str
    played_games: int
    played_wins_white: int
    played_draws: int
    played_wins_black: int
    played_unknown: int
    played_share: float | None
    decided_games: int
    study_variants: int
    repertoire_roles: tuple[RepertoireRole, ...]
    source_refs: tuple[OpeningSourceRef, ...]
    repertoire_priority: int | None = None


@dataclass(frozen=True, slots=True)
class OpeningExplorerView:
    position_key: str
    initial_fen: str
    path_uci: tuple[str, ...]
    source_filter: str
    color_perspective: str
    max_plies: int
    played_denominator: int
    total_matching_games: int
    moves: tuple[OpeningMoveStat, ...]
    opening_names: tuple[str, ...]
    sources: tuple[OpeningSourceRef, ...]


def _extract_opening_names(tags: tuple[tuple[str, str], ...]) -> list[str]:
    eco = ""
    opening = ""
    for key, value in tags:
        clean = value.strip()
        if not clean or clean == "?":
            continue
        if key == "ECO" and not eco:
            eco = clean
        elif key == "Opening" and not opening:
            opening = clean
    if eco and opening:
        return [f"{eco} {opening}"]
    if opening:
        return [opening]
    if eco:
        return [eco]
    return []


def explore_opening_position(
    observations: tuple[OpeningObservation, ...] | list[OpeningObservation],
    path: PositionPath,
    *,
    repertoire: RepertoireGraph | None = None,
    source_filter: str = "all",
    color_perspective: str = "both",
    max_plies: int = DEFAULT_OPENING_MAX_PLIES,
) -> OpeningExplorerView:
    """Aggregate local played games, study lines, and repertoire edges for a position."""
    if source_filter not in ("all", "played", "studies", "repertoire"):
        raise ValueError("Unsupported opening explorer source filter.")
    if color_perspective not in ("both", "white", "black"):
        raise ValueError("Unsupported opening explorer color perspective.")
    if type(max_plies) is not int or not 1 <= max_plies <= MAX_OPENING_MAX_PLIES:
        raise ValueError("Invalid opening explorer ply limit.")

    rules = ChessRules()
    current_game = path.replay(historical=True)
    current_state = current_game.state
    target_pos_key = opening_position_key(current_state, rules)
    legal_moves = {move.to_uci(): move for move in rules.legal_moves(current_state)}

    # Per-move accumulators
    played_seen: dict[str, set[str]] = defaultdict(set)
    played_outcomes: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])  # W, D, B, ?
    study_seen: dict[str, set[str]] = defaultdict(set)
    move_refs: dict[str, list[OpeningSourceRef]] = defaultdict(list)
    matching_sources: list[OpeningSourceRef] = []
    seen_matching: set[tuple[str, str]] = set()
    opening_names: list[str] = []
    seen_names: set[str] = set()
    played_games_at_pos: set[str] = set()

    for obs in observations:
        if source_filter == "played" and obs.source_kind is not OpeningSourceKind.PLAYED:
            continue
        if source_filter == "studies" and obs.source_kind not in (
            OpeningSourceKind.STUDY_GAME,
            OpeningSourceKind.STUDY_VARIANT,
        ):
            continue
        if source_filter == "repertoire":
            continue

        try:
            game = ChessGame(parse_fen(obs.initial_fen), adjudicate_forced_capture_draws=False)
        except ChessError:
            continue

        limit = min(len(obs.moves), max_plies)
        matched_pos = False
        for ply in range(limit + 1):
            pos_key = opening_position_key(game.state, rules)
            if pos_key == target_pos_key:
                matched_pos = True
                if (obs.source_kind, obs.source_id) not in seen_matching:
                    seen_matching.add((obs.source_kind, obs.source_id))
                    matching_sources.append(
                        OpeningSourceRef(obs.source_kind, obs.source_id, obs.label, ply)
                    )
                for name in _extract_opening_names(obs.tags):
                    if name not in seen_names:
                        seen_names.add(name)
                        opening_names.append(name)

                if ply < limit:
                    next_move = obs.moves[ply]
                    uci = next_move.to_uci()
                    if uci in legal_moves:
                        if obs.source_kind is OpeningSourceKind.PLAYED:
                            played_games_at_pos.add(obs.source_id)
                            if obs.source_id not in played_seen[uci]:
                                played_seen[uci].add(obs.source_id)
                                counts = played_outcomes[uci]
                                if obs.result == "1-0":
                                    counts[0] += 1
                                elif obs.result == "1/2-1/2":
                                    counts[1] += 1
                                elif obs.result == "0-1":
                                    counts[2] += 1
                                else:
                                    counts[3] += 1
                        else:
                            study_seen[uci].add(obs.source_id)
                        if len(move_refs[uci]) < MAX_SOURCE_REFS_PER_MOVE:
                            move_refs[uci].append(
                                OpeningSourceRef(obs.source_kind, obs.source_id, obs.label, ply + 1)
                            )
            if ply < limit:
                try:
                    game.play(obs.moves[ply])
                except ChessError:
                    break
        if matched_pos:
            pass

    rep_edges_by_uci: dict[str, list[RepertoireRole]] = defaultdict(list)
    rep_priorities_by_uci: dict[str, list[int]] = defaultdict(list)
    if repertoire is not None and source_filter in ("all", "repertoire"):
        for edge in repertoire.edges_from(target_pos_key):
            if edge.move_uci in legal_moves:
                rep_edges_by_uci[edge.move_uci].append(edge.role)
                rep_priorities_by_uci[edge.move_uci].append(edge.priority)
                if len(move_refs[edge.move_uci]) < MAX_SOURCE_REFS_PER_MOVE:
                    move_refs[edge.move_uci].append(
                        OpeningSourceRef(
                            OpeningSourceKind.REPERTOIRE,
                            repertoire.metadata.repertoire_id,
                            repertoire.metadata.title,
                            len(path.moves) + 1,
                        )
                    )

    all_ucis = set(played_seen) | set(study_seen) | set(rep_edges_by_uci)
    played_denom = len(played_games_at_pos)

    stats: list[OpeningMoveStat] = []
    for uci in sorted(all_ucis):
        move = legal_moves[uci]
        san = to_san(current_state, move, rules)
        next_state = rules.apply(current_state, move)
        target_key = opening_position_key(next_state, rules)
        p_count = len(played_seen[uci])
        w_wins, draws, b_wins, unknown = played_outcomes[uci]
        decided = w_wins + draws + b_wins
        share = (p_count / played_denom) if played_denom > 0 else None
        stats.append(
            OpeningMoveStat(
                uci=uci,
                san=san,
                target_key=target_key,
                played_games=p_count,
                played_wins_white=w_wins,
                played_draws=draws,
                played_wins_black=b_wins,
                played_unknown=unknown,
                played_share=share,
                decided_games=decided,
                study_variants=len(study_seen[uci]),
                repertoire_roles=tuple(rep_edges_by_uci.get(uci, ())),
                repertoire_priority=min(rep_priorities_by_uci[uci]) if uci in rep_priorities_by_uci else None,
                source_refs=tuple(move_refs[uci]),
            )
        )

    if source_filter == "repertoire" and repertoire is not None:
        stats.sort(key=lambda item: (
            item.repertoire_priority is None,
            item.repertoire_priority if item.repertoire_priority is not None else 0,
            item.uci,
        ))
    else:
        stats.sort(key=lambda item: (-item.played_games, -item.study_variants, -len(item.repertoire_roles), item.uci))
    return OpeningExplorerView(
        position_key=target_pos_key,
        initial_fen=path.initial_fen,
        path_uci=tuple(move.to_uci() for move in path.moves),
        source_filter=source_filter,
        color_perspective=color_perspective,
        max_plies=max_plies,
        played_denominator=played_denom,
        total_matching_games=len(matching_sources),
        moves=tuple(stats),
        opening_names=tuple(opening_names),
        sources=tuple(matching_sources[:50]),
    )


@dataclass(frozen=True, slots=True)
class RepertoireMetadata:
    repertoire_id: str
    title: str
    color: Color
    description: str
    root_fen: str
    revision: int
    archived: bool
    modified_at: str

    def __post_init__(self) -> None:
        if not self.repertoire_id or not self.title.strip() or len(self.title) > 120:
            raise ValueError("Invalid repertoire title or ID.")
        if len(self.description) > 4096:
            raise ValueError("Repertoire description exceeds 4096 characters.")
        if type(self.revision) is not int or self.revision < 1:
            raise ValueError("Invalid repertoire revision.")
        object.__setattr__(self, "root_fen", to_fen(parse_fen(self.root_fen)))


@dataclass(frozen=True, slots=True)
class RepertoireEdge:
    edge_id: str
    from_key: str
    move_uci: str
    to_key: str
    role: RepertoireRole
    priority: int = 0
    note: str = ""
    source_ref: str | None = None

    def __post_init__(self) -> None:
        if not self.edge_id or not self.from_key or not self.to_key:
            raise ValueError("Repertoire edge requires valid position keys.")
        Move.from_uci(self.move_uci)
        if type(self.priority) is not int or not -1000 <= self.priority <= 1000:
            raise ValueError("Invalid repertoire edge priority.")
        if len(self.note) > 2048 or "\x00" in self.note:
            raise ValueError("Invalid repertoire edge note.")


@dataclass(frozen=True, slots=True)
class RepertoireSummary:
    repertoire_id: str
    title: str
    color: Color
    edge_count: int
    position_count: int
    revision: int
    archived: bool
    modified_at: str


@dataclass(frozen=True, slots=True)
class RepertoireGraphView:
    repertoire_id: str
    title: str
    color: Color
    revision: int
    current_key: str
    outgoing: tuple[RepertoireEdge, ...]
    transposition_count: int
    edge_count: int


class RepertoireGraph:
    """Directed position/move graph for a personal opening repertoire."""

    def __init__(self, metadata: RepertoireMetadata, edges: tuple[RepertoireEdge, ...] = ()) -> None:
        if len(edges) > MAX_REPERTOIRE_EDGES:
            raise ValueError("Repertoire edge limit exceeded.")
        self.metadata = metadata
        seen: set[tuple[str, str]] = set()
        clean: list[RepertoireEdge] = []
        for edge in edges:
            key = (edge.from_key, edge.move_uci)
            if key in seen:
                raise ValueError("Duplicate repertoire edge for position and move.")
            seen.add(key)
            clean.append(edge)
        self.edges: tuple[RepertoireEdge, ...] = tuple(clean)

    @property
    def root_key(self) -> str:
        return opening_position_key(parse_fen(self.metadata.root_fen))

    def edges_from(self, position_key: str) -> tuple[RepertoireEdge, ...]:
        return tuple(
            sorted(
                (edge for edge in self.edges if edge.from_key == position_key),
                key=lambda item: (item.priority, item.role, item.move_uci),
            )
        )

    def incoming_count(self, position_key: str) -> int:
        return sum(1 for edge in self.edges if edge.to_key == position_key)

    def own_moves_at(self, state: GameState) -> tuple[Move, ...]:
        if state.turn is not self.metadata.color:
            return ()
        key = opening_position_key(state)
        return tuple(
            Move.from_uci(edge.move_uci)
            for edge in self.edges_from(key)
            if edge.role in (RepertoireRole.OWN_MAIN, RepertoireRole.OWN_ALT)
        )

    def opponent_replies_at(self, state: GameState) -> tuple[Move, ...]:
        if state.turn is self.metadata.color:
            return ()
        key = opening_position_key(state)
        return tuple(
            Move.from_uci(edge.move_uci)
            for edge in self.edges_from(key)
            if edge.role is RepertoireRole.OPPONENT_EXPECTED
        )

    def add_move(
        self,
        from_state: GameState,
        move: Move,
        role: RepertoireRole | None = None,
        *,
        priority: int = 0,
        note: str = "",
        source_ref: str | None = None,
    ) -> tuple[RepertoireGraph, RepertoireEdge]:
        rules = ChessRules()
        if move not in rules.legal_moves(from_state):
            raise ChessError("Illegal move for repertoire position.")
        is_own = from_state.turn is self.metadata.color
        if role is None:
            role = RepertoireRole.OWN_MAIN if is_own else RepertoireRole.OPPONENT_EXPECTED
        if is_own and role is RepertoireRole.OPPONENT_EXPECTED:
            raise ValueError("Own turn cannot have opponent-expected role.")
        if not is_own and role in (RepertoireRole.OWN_MAIN, RepertoireRole.OWN_ALT):
            raise ValueError("Opponent turn cannot have own-move role.")

        from_key = opening_position_key(from_state, rules)
        next_state = rules.apply(from_state, move)
        to_key = opening_position_key(next_state, rules)
        uci = move.to_uci()

        updated: list[RepertoireEdge] = []
        existing: RepertoireEdge | None = None
        for edge in self.edges:
            if edge.from_key == from_key and edge.move_uci == uci:
                existing = replace(edge, role=role, priority=priority, note=note, source_ref=source_ref)
                updated.append(existing)
            else:
                updated.append(edge)
        if existing is None:
            if len(updated) >= MAX_REPERTOIRE_EDGES:
                raise ValueError("Repertoire edge limit exceeded.")
            existing = RepertoireEdge(str(uuid4()), from_key, uci, to_key, role, priority, note, source_ref)
            updated.append(existing)
        return RepertoireGraph(self.metadata, tuple(updated)), existing

    def remove_edge(self, edge_id: str) -> RepertoireGraph:
        kept = tuple(edge for edge in self.edges if edge.edge_id != edge_id)
        if len(kept) == len(self.edges):
            raise KeyError("Repertoire edge not found.")
        return RepertoireGraph(self.metadata, kept)

    def reorder_edge(self, edge_id: str, direction: int) -> RepertoireGraph:
        """Move one edge up (-1) or down (+1) among moves from the same position."""
        if type(direction) is not int or direction not in (-1, 1):
            raise ValueError("Repertoire edge direction must be -1 or 1.")
        selected = next((edge for edge in self.edges if edge.edge_id == edge_id), None)
        if selected is None:
            raise KeyError("Repertoire edge not found.")
        siblings = list(self.edges_from(selected.from_key))
        index = next(i for i, edge in enumerate(siblings) if edge.edge_id == edge_id)
        target = index + direction
        if not 0 <= target < len(siblings):
            return self
        siblings[index], siblings[target] = siblings[target], siblings[index]
        priorities = {edge.edge_id: priority for priority, edge in enumerate(siblings)}
        return RepertoireGraph(
            self.metadata,
            tuple(
                replace(edge, priority=priorities[edge.edge_id])
                if edge.edge_id in priorities else edge
                for edge in self.edges
            ),
        )

    def import_study_game(
        self,
        study_game: StudyGame,
        *,
        max_plies: int = DEFAULT_REPERTOIRE_MAX_PLIES,
    ) -> RepertoireGraph:
        if type(max_plies) is not int or not 1 <= max_plies <= MAX_OPENING_MAX_PLIES:
            raise ValueError("Invalid repertoire import ply limit.")
        rules = ChessRules()
        graph = self
        children = study_game.children()
        root_state = parse_fen(study_game.initial_fen)
        stack: list[tuple[str, GameState, int]] = [(study_game.root.node_id, root_state, 0)]
        while stack:
            node_id, state, depth = stack.pop()
            if depth >= max_plies:
                continue
            for index, child in enumerate(children.get(node_id, ())):
                assert child.move is not None
                is_own = state.turn is self.metadata.color
                role = (
                    (RepertoireRole.OWN_MAIN if index == 0 else RepertoireRole.OWN_ALT)
                    if is_own
                    else (RepertoireRole.OPPONENT_EXPECTED if index == 0 else RepertoireRole.SIDELINE)
                )
                graph, _ = graph.add_move(
                    state,
                    child.move,
                    role,
                    priority=index,
                    source_ref=f"study:{study_game.game_id}:{child.node_id}",
                )
                next_state = rules.apply(state, child.move)
                stack.append((child.node_id, next_state, depth + 1))
        return graph

    def export_pgn(self, *, max_plies: int = DEFAULT_REPERTOIRE_MAX_PLIES) -> str:
        """Export bounded, cycle-safe lines as standard PGN with metadata notice."""
        if type(max_plies) is not int or not 0 <= max_plies <= MAX_OPENING_MAX_PLIES:
            raise ValueError("Invalid repertoire export ply limit.")
        rules = ChessRules()
        root_state = parse_fen(self.metadata.root_fen)
        tags = (
            ("Event", self.metadata.title),
            ("Site", "Local Repertoire"),
            ("Date", "????.??.??"),
            ("Round", "-"),
            ("White", "Owner" if self.metadata.color is Color.WHITE else "?"),
            ("Black", "Owner" if self.metadata.color is Color.BLACK else "?"),
            ("Result", "*"),
            ("RepertoireNotice", "Repertoire export: internal roles and notes remain in profile backup."),
        )

        root = StudyNode(str(uuid4()))
        nodes = [root]
        by_position: dict[str, list[RepertoireEdge]] = defaultdict(list)
        for edge in sorted(self.edges, key=lambda item: (item.priority, item.role, item.move_uci)):
            by_position[edge.from_key].append(edge)
        leaves = 0

        def expand(state: GameState, parent: StudyNode, key: str, seen: frozenset[str], depth: int) -> None:
            nonlocal leaves
            outgoing = by_position.get(key, ()) if depth < max_plies else ()
            legal = set(rules.legal_moves(state)) if outgoing else ()
            added = False
            for edge in outgoing:
                if leaves >= 200 or len(nodes) >= MAX_STUDY_NODES:
                    break
                move = Move.from_uci(edge.move_uci)
                if move not in legal:
                    continue
                next_state = rules.apply(state, move)
                next_key = opening_position_key(next_state, rules)
                if next_key in seen:
                    continue
                child = StudyNode(str(uuid4()), parent.node_id, move)
                nodes.append(child)
                added = True
                expand(next_state, child, next_key, seen | {next_key}, depth + 1)
            if not added:
                leaves += 1

        root_key = opening_position_key(root_state, rules)
        expand(root_state, root, root_key, frozenset({root_key}), 0)
        game = StudyGame(str(uuid4()), self.metadata.root_fen, tags, "*", tuple(nodes))
        headers, _, movetext = export_study_pgn((game,)).partition("\n\n")
        wrapped = fill(movetext.strip(), width=79, break_long_words=False, break_on_hyphens=False)
        return f"{headers}\n\n{wrapped}\n\n"

    def view(self, current_state: GameState) -> RepertoireGraphView:
        key = opening_position_key(current_state)
        return RepertoireGraphView(
            repertoire_id=self.metadata.repertoire_id,
            title=self.metadata.title,
            color=self.metadata.color,
            revision=self.metadata.revision,
            current_key=key,
            outgoing=self.edges_from(key),
            transposition_count=max(0, self.incoming_count(key) - 1),
            edge_count=len(self.edges),
        )

    def solution_policy_hash(self, position_key: str) -> str:
        """Hash only the accepted own moves and opponent replies for training revision."""
        relevant = sorted(
            (edge.move_uci, edge.role)
            for edge in self.edges_from(position_key)
            if edge.role in (RepertoireRole.OWN_MAIN, RepertoireRole.OWN_ALT, RepertoireRole.OPPONENT_EXPECTED)
        )
        return sha256(repr(relevant).encode("utf-8")).hexdigest()


def repertoire_exercise(
    graph: RepertoireGraph,
    path: PositionPath,
    *,
    revision: int = 1,
):
    """Build a V-compatible PersonalExercise for own repertoire moves at a position."""
    from ..puzzles.personal import ExerciseGoal, ExerciseSource, PersonalExercise, ProofMethod

    game = path.replay(historical=True)
    state = game.state
    if state.turn is not graph.metadata.color:
        return None
    own_moves = graph.own_moves_at(state)
    if not own_moves:
        return None
    pos_key = opening_position_key(state)
    source = ExerciseSource("repertoire", graph.metadata.repertoire_id, pos_key, revision)
    return PersonalExercise(
        candidate_id=source.key,
        source_game_id=None,
        report_id=None,
        initial_fen=path.initial_fen,
        history=path.moves,
        played_move=None,
        goal=ExerciseGoal.REPERTOIRE_RECALL,
        method=ProofMethod.REPERTOIRE,
        lines=tuple((move,) for move in own_moves),
        themes=("opening", "repertoireRecall"),
        revision=revision,
        source=source,
    )
