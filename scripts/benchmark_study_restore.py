"""Measure semantic study and repertoire restore with synthetic local profiles.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import UUID

from chess_and_chains.chess import INITIAL_FEN, ChessRules, Color
from chess_and_chains.chess.studies import AnnotationAnchor, StudyAnnotation, StudyGame, StudyNode
from chess_and_chains.chess.study_pgn import parse_study_pgn, study_content_key
from chess_and_chains.storage import Database, DataLayout
from chess_and_chains.storage.backup_bundle import restore_backup, write_backup


def make_study(depth: int) -> StudyGame:
    rules = ChessRules()
    root = StudyNode(str(UUID(int=1)))
    nodes = [root]
    note = StudyAnnotation(AnnotationAnchor.AFTER, "Lokale Anmerkung [%clk 0:05:00]")

    def expand(state, parent, remaining):
        if remaining:
            for move in rules.legal_moves(state):
                number = len(nodes) + 1
                annotations = (note,) if number % 103 == 0 else ()
                node = StudyNode(str(UUID(int=number)), parent.node_id, move, annotations)
                nodes.append(node)
                expand(rules.apply(state, move), node, remaining - 1)

    expand(rules.initial_state(), root, depth)
    return StudyGame(str(UUID(int=0)), INITIAL_FEN, (("Event", "Synthetic study"), ("Result", "*")),
                     "*", tuple(nodes), "*")


def measure(directory: Path, depth: int) -> dict:
    tree = make_study(depth)
    key = study_content_key(tree)
    source, target = DataLayout(directory / "source"), DataLayout(directory / "target")
    report = {"depth": depth, "nodes": len(tree.nodes)}
    start = perf_counter()
    with Database.open(source.database) as db:
        _, (study_game_id,) = db.studies.create_from_import("Large study", (tree,))
        repertoire = db.repertoires.create('Study "Paths"', Color.WHITE).import_study_game(tree, max_plies=1)
        repertoire_id = db.repertoires.save(repertoire).metadata.repertoire_id
        if db.studies.search_games(text="Synthetic study")[0].game_id != study_game_id:
            raise RuntimeError("Study metadata did not survive the import.")
    report["import_seconds"] = round(perf_counter() - start, 3)
    bundle = directory / "profile.zip"
    start = perf_counter()
    write_backup(source, bundle)
    report["backup_seconds"] = round(perf_counter() - start, 3)
    report["backup_bytes"] = bundle.stat().st_size
    start = perf_counter()
    restore_backup(target, bundle)
    with Database.open(target.database) as db:
        loaded = db.studies.load_game(study_game_id)
        if study_content_key(loaded) != key:
            raise RuntimeError("Restored study differs from its source.")
        repertoire = db.repertoires.load(repertoire_id)
        preview = parse_study_pgn(repertoire.export_pgn())
        if preview.error is not None:
            raise RuntimeError("Restored repertoire cannot be exchanged as PGN.") from preview.error
        (pgn_game,) = preview.games
        source_prefix = f"study:{study_game_id}:"
        if (
            len(pgn_game.children()[pgn_game.root.node_id]) != 20
            or len(repertoire.edges) != 20
            or not all(edge.source_ref.startswith(source_prefix) for edge in repertoire.edges)
        ):
            raise RuntimeError("Restored repertoire lost moves or source links.")
    report["restore_seconds"] = round(perf_counter() - start, 3)
    report["repertoire_edges"] = len(repertoire.edges)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth", type=int, choices=(1, 2, 3), default=2)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        print(json.dumps(measure(Path(directory), args.depth)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
