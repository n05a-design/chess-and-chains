"""Generate deterministic repertoire PGNs and their expected lines as NDJSON.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import json

from chess_and_chains.chess import INITIAL_FEN, ChessRules, Move, parse_fen
from chess_and_chains.chess.openings import RepertoireGraph, RepertoireMetadata
from chess_and_chains.chess.position_identity import opening_position_key


def fixture(label: str, title: str, fen: str, lines: list[str], *, exported: int | None = None) -> dict:
    rules = ChessRules()
    root = parse_fen(fen)
    repertoire = RepertoireGraph(RepertoireMetadata(
        label, title, root.turn, "", fen, 1, False, "2026-11-30T00:00:00Z",
    ))
    moves_by_position: dict[str, list[str]] = {}
    for line in lines:
        state = root
        for uci in line.split():
            key = opening_position_key(state, rules)
            existing = moves_by_position.setdefault(key, [])
            move = Move.from_uci(uci)
            if uci not in existing:
                repertoire, _ = repertoire.add_move(state, move, priority=len(existing))
                existing.append(uci)
            state = rules.apply(state, move)
    return dict(
        label=label, title=title, fen=None if fen == INITIAL_FEN else fen,
        lines=[line.split() for line in lines[:exported]], pgn=repertoire.export_pgn(),
    )


def main() -> None:
    rules = ChessRules()
    root = rules.initial_state()
    wide = [
        f"{white.to_uci()} {black.to_uci()}"
        for white in rules.legal_moves(root)
        for black in rules.legal_moves(rules.apply(root, white))[:11]
    ]
    cases = (
        fixture("empty", "Empty repertoire", INITIAL_FEN, [""]),
        fixture("nested", 'Analyse "RAV" \\ Reihe', INITIAL_FEN,
                ["e2e4 e7e5 g1f3", "e2e4 c7c5 g1f3", "d2d4 d7d5 c2c4", "d2d4 g8f6"]),
        fixture("transpositions", "Two move orders", INITIAL_FEN, [
            f"{prefix} {reply}" for prefix in ("d2d4 g8f6 c2c4", "c2c4 g8f6 d2d4")
            for reply in ("e7e6", "g7g6")
        ]),
        fixture("black-castling", "Black to move", "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 12",
                ["e8g8", "e8c8"]),
        fixture("en-passant", "En passant", "8/2k5/8/3pP3/8/8/8/4K3 w - d6 0 2",
                ["e5d6", "e5e6"]),
        fixture("promotion", "Promotion", "1n5k/P7/8/8/8/8/6p1/K7 w - - 0 1",
                ["a7b8q", "a7a8n"]),
        fixture("wide", "Export limit", INITIAL_FEN, wide, exported=200),
    )
    for case in cases:
        print(json.dumps(case))


if __name__ == "__main__":
    main()
