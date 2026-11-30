"""Export deterministic positions and expected chess facts for a separate oracle.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
import json
from random import Random

from chess_and_chains.chess import ChessRules, parse_fen, to_fen, to_san
from chess_and_chains.chess.model import square_name
from chess_and_chains.chess.notation import parse_san


POSITIONS = {
    "castling": "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
    "en-passant": "8/2k5/8/3pP3/8/8/8/4K3 w - d6 0 2",
    "pinned-en-passant": "8/8/8/KPp4r/8/8/8/4k3 w - c6 0 2",
    "promotions": "1n5k/P7/8/8/8/8/6p1/K7 w - - 0 1",
    "double-check": "4k3/8/8/8/1b6/8/4r3/4K3 w - - 0 1",
    "mate": "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1",
    "stalemate": "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1",
    "same-color-bishops": "4k3/8/8/2b5/8/8/5B2/4K3 w - - 0 1",
    "two-knights": "k7/2K5/2N5/3N4/8/8/8/8 w - - 0 1",
    "kiwipete": "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
}


def record_line(rules, label, initial, *, rng=None, plies=0):
    state = initial
    line = []
    for index in range(plies + 1):
        legal = rules.legal_moves(state)
        move = rng.choice(legal) if legal and index < plies else None
        candidates = legal if rng is None else (() if move is None else (move,))
        notation = {candidate.to_uci(): to_san(state, candidate, rules) for candidate in candidates}
        for uci, san in notation.items():
            assert parse_san(state, san, rules).to_uci() == uci, (label, index, san)
        fen = to_fen(state)
        assert parse_fen(fen) == state, (label, index, fen)
        fields = fen.split()
        ep = rules.position_key(state)[3]
        fields[3] = "-" if ep is None else square_name(ep)
        line.append(
            dict(fen=" ".join(fields), raw_fen=fen, moves=sorted(m.to_uci() for m in legal),
                 check=rules.is_in_check(state), san=notation, played=move.to_uci() if move else None)
        )
        if move is None:
            break
        state = rules.apply(state, move)
    return dict(label=label, initial=to_fen(initial), positions=line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, default=20, choices=range(1, 65), metavar="1..64")
    parser.add_argument("--plies", type=int, default=180, choices=range(1, 401), metavar="1..400")
    args = parser.parse_args()
    rules = ChessRules()
    for label, fen in POSITIONS.items():
        print(json.dumps(record_line(rules, label, parse_fen(fen))))
    for seed in range(args.seeds):
        print(json.dumps(record_line(rules, f"seed-{seed}", rules.initial_state(), rng=Random(seed), plies=args.plies)))


if __name__ == "__main__":
    main()
