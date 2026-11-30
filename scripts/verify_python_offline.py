"""Verify selected local workflows under a CPython socket audit hook.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import json
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory

from chess_and_chains.chess import ChessGame, export_pgn
from chess_and_chains.puzzles import PuzzleSession, load_demo_pack
from chess_and_chains.storage import Database


class NetworkAttempt(RuntimeError):
    pass


def main() -> int:
    events = []

    def guard(event, _args):
        if event.startswith("socket."):
            if event == "socket.__new__":
                return
            events.append(event)
            raise NetworkAttempt(event)

    sys.addaudithook(guard)
    with socket.socket() as probe:
        try:
            probe.connect(("127.0.0.1", 9))
        except NetworkAttempt:
            if events != ["socket.connect"]:
                raise RuntimeError("Unexpected CPython socket audit control.")
        else:
            raise RuntimeError("CPython socket audit hook did not block the control.")
    events.clear()

    with TemporaryDirectory() as directory, Database.open(Path(directory) / "offline.sqlite3") as db:
        game = ChessGame()
        game.play_uci("e2e4")
        game.play_uci("e7e5")
        game_id = db.import_pgn(export_pgn(game))
        if db.load_game(game_id).to_game().moves != game.moves:
            raise RuntimeError("Archived game did not round-trip.")

        pack = load_demo_pack()
        for puzzle in pack.puzzles:
            session = PuzzleSession(puzzle)
            for move in puzzle.solution[::2]:
                session.submit(move)
            if not session.solved:
                raise RuntimeError(f"Demo puzzle {puzzle.puzzle_id} did not solve.")

    if events:
        raise NetworkAttempt(", ".join(events))
    print(json.dumps({"scope": "CPython socket audit in this process", "control": "blocked",
                      "pgn_archive_roundtrip": True, "demo_puzzles": len(pack.puzzles),
                      "workload_socket_events": len(events)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
