"""Exercise seeded games and the reusable process lifecycle of the local mock.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
import json
from random import Random
from time import perf_counter

from chess_and_chains.chess import ChessGame, ChessRules, GameStatus, export_pgn, parse_fen, parse_pgn, to_fen
from chess_and_chains.engines.bot import EngineConfig
from chess_and_chains.engines.uci import UCIEngine


def measure_games(count: int, plies: int) -> dict[str, int | float]:
    started = perf_counter()
    fen_roundtrips = 0
    for seed in range(count):
        rng = Random(seed)
        game = ChessGame()
        for _ in range(plies):
            if game.outcome().status is not GameStatus.ACTIVE:
                break
            game.play(rng.choice(game.rules.legal_moves(game.state)))
            if parse_fen(to_fen(game.state)) != game.state:
                raise RuntimeError(f"FEN differs after seed {seed}, ply {len(game.moves)}.")
            fen_roundtrips += 1
        restored = parse_pgn(export_pgn(game)).new_game()
        if restored.state != game.state or restored.moves != game.moves:
            raise RuntimeError(f"PGN differs after seed {seed}.")
        if game.moves:
            expected = game.state
            game.undo()
            if game.redo() != expected:
                raise RuntimeError(f"Redo differs after seed {seed}.")
    return {"games": count, "fen_roundtrips": fen_roundtrips, "game_seconds": round(perf_counter() - started, 3)}


def measure_engine_cycles(count: int) -> dict[str, int | float]:
    started = perf_counter()
    rules = ChessRules()
    legal = rules.legal_moves(rules.initial_state())
    engine = UCIEngine(EngineConfig.mock().command, startup_timeout=5, command_timeout=5)
    for index in range(count):
        with engine:
            engine.is_ready()
            engine.set_position()
            if engine.go_nodes(64, legal) not in legal:
                raise RuntimeError(f"Missing legal mock move in cycle {index}.")
        if engine.running:
            raise RuntimeError(f"Mock process still running after cycle {index}.")
    return {"mock_engine_cycles": count, "engine_seconds": round(perf_counter() - started, 3)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--games", type=int, default=120)
    parser.add_argument("--plies", type=int, default=40)
    parser.add_argument("--mock-cycles", type=int, default=100)
    args = parser.parse_args()
    if min(args.games, args.plies, args.mock_cycles) < 1:
        parser.error("Game count, ply limit and mock cycle count must be positive.")
    print(json.dumps(measure_games(args.games, args.plies) | measure_engine_cycles(args.mock_cycles)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
