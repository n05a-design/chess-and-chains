"""Verify local position and study flows under a process network sandbox.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from chess_and_chains.chess import Move
from chess_and_chains.chess.positions import PositionDraft
from chess_and_chains.chess.study_pgn import export_study_pgn, parse_study_pgn, study_content_key
from chess_and_chains.engines.analysis import AnalysisRequest, AnalysisService
from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.engines.uci import UCIEngine
from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
from chess_and_chains.puzzles.training import PuzzleKey
from chess_and_chains.storage import Database
from verify_connected_learning import ENGINE_HASH, offline, require, run_analysis


def verify(directory: Path, registry: Path | None, engine_id: str | None) -> dict:
    offline()
    checks = {}
    fixture = """[Event "Lokale Studie"]

1. e4 (1. d4 d5 (1... Nf6)) e5 2. Nf3 $1 {[%clk 0:04:50]} *

[SetUp "1"]
[FEN "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1"]

*

1. c4 e5 *
"""
    search_commands = []
    send = UCIEngine._send

    def record(engine, command):
        if command.startswith("go "):
            search_commands.append(command)
        return send(engine, command)

    with Database.open(directory / "local.sqlite") as db:
        draft = db.save_position(PositionDraft.empty(), title="Zugentwurf")
        require(not db.load_position(draft.position_id).draft.validate().valid, "Invalid draft did not survive.")
        checks["VI01_draft_roundtrip"] = True
        preview = parse_study_pgn(fixture)
        require(preview.complete and len(preview.games) == 3, str(preview.error))
        second = parse_study_pgn(export_study_pgn(preview.games))
        require(second.complete and tuple(map(study_content_key, preview.games)) ==
                tuple(map(study_content_key, second.games)), "Study export did not round trip.")
        checks["VI03_study_roundtrip"] = True
        study, inserted = db.studies.import_games(db.studies.create("Lokaler Import"), preview.games)
        game = db.studies.load_game(inserted[0])
        node = game.mainline()[-1]
        path = game.path(node.node_id)
        if registry is not None and engine_id is not None:
            with closing(sqlite3.connect(f"{registry.resolve().as_uri()}?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(directory / "registry.sqlite")) as target:
                    source.backup(target)
            config = EngineRegistry(directory / "registry.sqlite").verified_configuration(engine_id)
            require(not config.is_mock and config.provenance.binary_sha256 == ENGINE_HASH, "Unexpected engine identity.")

            def service():
                return AnalysisService(config, engine_id=config.session_reference(),
                                       cache_path=directory / "analysis.sqlite")

            with patch.object(UCIEngine, "_send", record):
                request = AnalysisRequest(str(uuid4()), path.initial_fen, path.moves, movetime_ms=150, multipv=3)
                report = run_analysis(service(), request)
                saved = db.studies.save_analysis(game, node.node_id, report)
                require(bool(saved.result.lines) and bool(search_commands), "No real node analysis.")
                first_count = len(search_commands)
                cached = run_analysis(service(), request)
                require(cached.results[0].cached and len(search_commands) == first_count,
                        "Reopened cache performed additional UCI searches.")
                changed, branch = game.insert_line(node.node_id, saved.result.lines[0].moves)
                study = db.studies.save_game(study, changed, branch)
                require(db.studies.analyses(changed, node.node_id)[0].path_fingerprint == path.fingerprint,
                        "Saved node analysis differs after branch insertion.")
                checks["VI06_node_analysis_cache"] = {"passed": True, "new_searches": first_count, "cache_searches": 0,
                                                       "path": path.fingerprint}
        game2 = db.studies.load_game(inserted[1])
        proof = position_mate_exercise(game2.path(game2.root.node_id),
                                      ExerciseSource("study", game2.game_id, game2.root.node_id, study.revision))
        require(proof is not None, "No rule proof for study exercise.")
        saved = db.save_personal_exercise(proof)
        key = PuzzleKey.personal(saved.exercise_id, saved.revision)
        db.studies.delete(study)
        require(db.personal_exercise(key).exercise == saved, "Derived exercise depended on its source.")
        checks["VI07_study_exercise_snapshot"] = True
        backup = db.backup(directory / "backup.sqlite")
        with Database.open(directory / "restored.sqlite") as restored:
            restored.restore(backup)
            require(restored.personal_exercise(key).exercise == saved, "Restore lost study exercise.")
    return {"checks": checks, "network_denied": True, "uci_search_commands": search_commands,
            "mode": "real-engine" if registry else "fixtures", "engine_sha256": ENGINE_HASH if registry else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, help="Profile containing an approved local Stockfish 19 entry")
    parser.add_argument("--engine-id")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if bool(args.registry) != bool(args.engine_id) or args.registry and not args.registry.is_file():
        parser.error("Supply an existing --registry and its approved --engine-id together.")
    with TemporaryDirectory(prefix="chess-study-position-") as folder:
        result = verify(Path(folder), args.registry, args.engine_id)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
