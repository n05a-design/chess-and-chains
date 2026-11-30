"""Measure archive paging and verify offline backup/restore on synthetic games.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from chess_and_chains.chess import ChessGame
from chess_and_chains.game.clock import TimeControl
from chess_and_chains.storage import Database, DataLayout
from chess_and_chains.storage.backup_bundle import restore_backup, write_backup


def measure(profile: Path, count: int) -> dict:
    source, target = DataLayout(profile / "source"), DataLayout(profile / "target")
    game = ChessGame()
    game.play_uci("e2e4")
    game.play_uci("e7e5")
    control = TimeControl(60_000, 2_000)
    report = {"games": count, "page_size": 20}
    start = perf_counter()
    with Database.open(source.database) as db:
        with db._conn:
            db._conn.execute("BEGIN")
            for index in range(count):
                db.save_game(game, mode="human-vs-human", headers={
                    "White": "Local Fixture",
                    "Black": f"Player {index}",
                    "TimeControl": "60+2" if index % 2 else "90+3",
                })
        report["build_seconds"] = round(perf_counter() - start, 3)
        expected = None
        for name, limit in (("full_scan", None), ("bounded_page", 20)):
            readings = []
            for _ in range(5):
                start = perf_counter()
                rows = db.game_summaries(time_control=control, limit=limit)[:20]
                readings.append(perf_counter() - start)
                ids = [row.id for row in rows]
                if len(ids) != 20 or expected is not None and ids != expected:
                    raise RuntimeError("Archive paging changed the selected games.")
                expected = ids
            report[f"{name}_median_ms"] = round(median(readings) * 1000, 3)
    bundle = profile / "games.zip"
    start = perf_counter()
    write_backup(source, bundle)
    report["backup_seconds"] = round(perf_counter() - start, 3)
    report["backup_bytes"] = bundle.stat().st_size
    start = perf_counter()
    restore_backup(target, bundle)
    with Database.open(target.database) as db:
        if db.statistics().games_saved != count or db.load_game(count).to_game().moves != game.moves:
            raise RuntimeError("Restored archive is incomplete.")
    report["restore_seconds"] = round(perf_counter() - start, 3)
    report["database_bytes"] = target.database.stat().st_size
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=int, default=1000)
    args = parser.parse_args()
    if not 40 <= args.games <= 10_000:
        parser.error("--games must be in 40..10000")
    with TemporaryDirectory() as directory:
        print(json.dumps(measure(Path(directory), args.games)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
