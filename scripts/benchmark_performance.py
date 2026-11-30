"""Reproducible performance benchmark runner for Chess & Chains core operations."""
from __future__ import annotations

import argparse
import json
import statistics
import tempfile
import time
from pathlib import Path

from chess_and_chains.chess import ChessGame, Move, parse_fen
from chess_and_chains.chess.knowledge import all_topics, learning_path
from chess_and_chains.puzzles.catalog import PuzzleCatalog
from chess_and_chains.resources import ResourceManager, ResourceStatus


def _stats(samples_ms: list[float]) -> dict[str, float]:
    ordered = sorted(samples_ms)
    idx_95 = min(len(ordered) - 1, max(0, int(0.95 * (len(ordered) - 1))))
    return {
        "iterations": len(ordered),
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[idx_95], 3),
        "min_ms": round(ordered[0], 3),
        "max_ms": round(ordered[-1], 3),
    }


def _bench(fn, iterations: int = 20) -> dict[str, float]:
    samples: list[float] = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return _stats(samples)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        default=str(Path.home() / "AppData" / "Local" / "ChessAndChains" / "antigravity-master-2026-11-30" / "performance-benchmark.json"),
    )
    args = parser.parse_args()

    def chess_cycle() -> None:
        g = ChessGame()
        for uci in ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"):
            _ = g.rules.legal_moves(g.state)
            g.play(Move.from_uci(uci))
        for _ in range(5):
            g.undo()

    def knowledge_cycle() -> None:
        topics = all_topics()
        _ = learning_path()
        for t in topics:
            parse_fen(t.example_fen)

    mgr = ResourceManager()

    def resource_fast_diag() -> None:
        mgr.diagnostics(verify_hashes=False)

    results: dict[str, object] = {
        "chess_move_gen_play_undo_5ply": _bench(chess_cycle, 20),
        "knowledge_16_topics_fen_path": _bench(knowledge_cycle, 20),
        "resource_manager_fast_diagnostics": _bench(resource_fast_diag, 20),
    }

    pack_diag = mgr.check_puzzle_pack(verify_hash=False)
    if pack_diag.status is ResourceStatus.AVAILABLE and pack_diag.path is not None:
        with tempfile.TemporaryDirectory() as tmp:
            indexed = PuzzleCatalog.open(pack_diag.path, Path(tmp) / "catalog", "lichess-core-20k")
            results["puzzle_catalog_select_20k"] = _bench(
                lambda: indexed.catalog.select(theme="fork", minimum=1200)[:50], 20
            )
            if hasattr(indexed.catalog, "close"):
                indexed.catalog.close()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
