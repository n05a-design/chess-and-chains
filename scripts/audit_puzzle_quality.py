"""Report exact content duplicates and final-ply mate evidence in a local pack.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path

from chess_and_chains.chess import ChessRules, to_fen
from chess_and_chains.puzzles import Puzzle, PuzzleSession, read_pack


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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pack", type=Path, help="Directory of a locally available puzzle pack")
    parser.add_argument("--sample-size", type=int, default=50, help="Maximum final-ply mate checks")
    args = parser.parse_args()
    if args.sample_size < 0:
        parser.error("--sample-size must be non-negative")

    pack = read_pack(args.pack)
    puzzles = sorted(pack.puzzles, key=lambda puzzle: puzzle.puzzle_id)
    rules = ChessRules()
    by_content = defaultdict(list)
    for puzzle in puzzles:
        identity = to_fen(puzzle.start_state(rules)), puzzle.solution
        by_content[identity].append(puzzle.puzzle_id)

    mate_sample = []
    for puzzle in puzzles[:args.sample_size]:
        scripted = puzzle.solution[-1].to_uci()
        mates = final_mates(puzzle)
        mate_sample.append({
            "id": puzzle.puzzle_id,
            "scripted_final_move": scripted,
            "scripted_final_move_is_mate": scripted in mates,
            "alternative_final_mates": [move for move in mates if move != scripted],
        })

    print(json.dumps({
        "manifest": pack.manifest.to_dict(),
        "verified_puzzles": len(puzzles),
        "exact_content_duplicate_groups": [ids for ids in by_content.values() if len(ids) > 1],
        "final_ply_mate_sample": mate_sample,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
