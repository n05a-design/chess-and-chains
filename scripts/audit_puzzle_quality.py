"""Report exact content duplicates and final-ply mate evidence in a local pack.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from collections.abc import Iterable
import json
from pathlib import Path
import re

from chess_and_chains.chess import ChessRules, to_fen
from chess_and_chains.puzzles import Puzzle, PuzzleSession, read_pack
from chess_and_chains.puzzles.mate_proof import prove_forced_mate


MATE_TAGS = {f"mateIn{distance}": distance for distance in (2, 3)}
MATE_DISTANCE = re.compile(r"mateIn[1-9][0-9]*")


def content_duplicate_groups(puzzles: Iterable[Puzzle]) -> tuple[list[list[str]], list[list[str]]]:
    rules = ChessRules()
    exact = defaultdict(list)
    playable = defaultdict(list)
    for puzzle in puzzles:
        state = puzzle.start_state(rules)
        exact[to_fen(state), puzzle.solution].append(puzzle.puzzle_id)
        playable[rules.position_key(state), puzzle.solution].append(puzzle.puzzle_id)
    return (
        [ids for ids in exact.values() if len(ids) > 1],
        [ids for ids in playable.values() if len(ids) > 1],
    )


def final_mates(puzzle: Puzzle) -> list[str]:
    session = PuzzleSession(puzzle)
    for move in puzzle.solution[::2][:-1]:
        session.submit(move)
    state = session.state
    rules = session.game.rules
    mates = []
    for move in session.legal_moves():
        child = rules.apply(state, move)
        if rules.is_in_check(child) and not rules.legal_moves(child):
            mates.append(move.to_uci())
    return sorted(mates)


def forced_mate_evidence(puzzle: Puzzle, node_budget: int) -> dict | None:
    """Check tagged multi-move mates against all legal defenses."""
    tags = {theme for theme in puzzle.themes if MATE_DISTANCE.fullmatch(theme)}
    if len(tags) > 1:
        return {"id": puzzle.puzzle_id, "status": "conflicting_mate_tags"}
    claimed = MATE_TAGS.get(next(iter(tags), ""))
    if claimed is None:
        return None
    proof = prove_forced_mate(
        puzzle.initial_state(), (puzzle.setup_move,), max_moves=claimed, node_budget=node_budget,
    )
    evidence = {"id": puzzle.puzzle_id, "claimed_mate_in": claimed, "node_budget": node_budget}
    if proof is None:
        return {**evidence, "status": "unresolved_within_limits"}
    lines = [[move.to_uci() for move in line] for line in proof.lines]
    scripted = puzzle.solution[0].to_uci()
    return {
        **evidence,
        "status": "proven" if proof.mate_in == claimed else "shorter_mate_proven",
        "proven_mate_in": proof.mate_in,
        "positions_checked": proof.positions_checked,
        "scripted_first_move": scripted,
        "scripted_first_move_matches_shortest_proof": any(line[0] == scripted for line in lines),
        "shortest_mate_lines": lines,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pack", type=Path, help="Directory of a locally available puzzle pack")
    parser.add_argument("--sample-size", type=int, default=50, help="Maximum final-ply mate checks")
    parser.add_argument("--prove-mates", action="store_true", help="Prove tagged mate-in-two and mate-in-three in the sample")
    parser.add_argument("--node-budget", type=int, default=10_000, help="Maximum proof nodes per sampled task")
    args = parser.parse_args()
    if args.sample_size < 0:
        parser.error("--sample-size must be non-negative")
    if not 1 <= args.node_budget <= 50_000:
        parser.error("--node-budget must be between 1 and 50000")

    pack = read_pack(args.pack)
    puzzles = sorted(pack.puzzles, key=lambda puzzle: puzzle.puzzle_id)
    exact_groups, playable_groups = content_duplicate_groups(puzzles)

    mate_sample = []
    proof_sample = []
    for puzzle in puzzles[:args.sample_size]:
        scripted = puzzle.solution[-1].to_uci()
        mates = final_mates(puzzle)
        mate_sample.append({
            "id": puzzle.puzzle_id,
            "scripted_final_move": scripted,
            "scripted_final_move_is_mate": scripted in mates,
            "alternative_final_mates": [move for move in mates if move != scripted],
        })
        if args.prove_mates and (evidence := forced_mate_evidence(puzzle, args.node_budget)) is not None:
            proof_sample.append(evidence)

    print(json.dumps({
        "manifest": pack.manifest.to_dict(),
        "verified_puzzles": len(puzzles),
        "exact_content_duplicate_groups": exact_groups,
        "playable_content_duplicate_groups": playable_groups,
        "final_ply_mate_sample": mate_sample,
        "forced_mate_sample": proof_sample,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
