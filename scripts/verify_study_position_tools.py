"""Verify local position, study, opening, repertoire, endgame, and learning flows (E2E-VI01..VI12).

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from chess_and_chains.application.learning import TrainingCatalog
from chess_and_chains.application.learning_analytics import learning_statistics, review_summary
from chess_and_chains.chess import ChessGame, Color, Move, parse_fen, to_fen
from chess_and_chains.chess.endgames import LOCAL_ENDGAME_FIXTURES, endgame_exercise
from chess_and_chains.chess.openings import (
    OpeningObservation,
    OpeningSourceKind,
    RepertoireRole,
    explore_opening_position,
    repertoire_exercise,
)
from chess_and_chains.chess.position_identity import PositionPath
from chess_and_chains.chess.positions import PositionDraft
from chess_and_chains.chess.studies import AnnotationAnchor, StudyAnnotation
from chess_and_chains.chess.study_pgn import export_study_pgn, parse_study_pgn, study_content_key
from chess_and_chains.engines.analysis import AnalysisRequest, AnalysisService
from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.engines.uci import UCIEngine
from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, load_demo_pack
from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
from chess_and_chains.puzzles.training import ChainKind, PuzzleKey, TrainingChain
from chess_and_chains.storage import Database
from verify_connected_learning import ENGINE_HASH, offline, require, run_analysis
from verify_integration_gate import PACK_ID


def verify(directory: Path, registry: Path | None, engine_id: str | None, pack_dir: Path | None = None) -> dict:
    offline()
    checks: dict[str, object] = {}
    fixture = """[Event "Lokale Studie"]

1. e4 (1. d4 d5 (1... Nf6)) e5 2. Nf3 $1 {[%clk 0:04:50]} *

[SetUp "1"]
[FEN "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1"]

*

1. c4 e5 *
"""
    search_commands: list[str] = []
    send = UCIEngine._send

    def record(engine, command):
        if command.startswith("go "):
            search_commands.append(command)
        return send(engine, command)

    config = None
    if registry is not None and engine_id is not None:
        with closing(sqlite3.connect(f"{registry.resolve().as_uri()}?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(directory / "registry.sqlite")) as target:
                source.backup(target)
        config = EngineRegistry(directory / "registry.sqlite").verified_configuration(engine_id)
        require(not config.is_mock and config.provenance.binary_sha256 == ENGINE_HASH, "Unexpected engine identity.")

    with Database.open(directory / "local.sqlite") as db:
        # VI01: Positionswerkstatt
        draft = db.save_position(PositionDraft.empty(), title="Zugentwurf")
        require(not db.load_position(draft.position_id).draft.validate().valid, "Invalid draft did not survive.")
        checks["VI01_draft_roundtrip"] = True

        # VI02: Stellung zu Spiel/Analyse (black-to-move FEN + optional real engine)
        black_fen = "6k1/5ppp/8/8/8/8/5PPP/4R1K1 b - - 0 1"
        pos_game = ChessGame(parse_fen(black_fen))
        saved_gid = db.save_game(pos_game, mode="human-vs-human")
        require("SetUp" in db.load_game(saved_gid).pgn, "Missing SetUp tag for FEN game.")
        if config is not None:
            with patch.object(UCIEngine, "_send", record):
                svc = AnalysisService(config, engine_id=config.session_reference(), cache_path=directory / "analysis.sqlite")
                rep2 = run_analysis(svc, AnalysisRequest(str(uuid4()), black_fen, (), movetime_ms=100, multipv=2))
                require(bool(rep2.results[0].lines), "VI02 real analysis failed.")
        checks["VI02_position_play_analyze"] = True

        # VI03: Mehrpartien-Study
        preview = parse_study_pgn(fixture)
        require(preview.complete and len(preview.games) == 3, str(preview.error))
        second = parse_study_pgn(export_study_pgn(preview.games))
        require(
            second.complete and tuple(map(study_content_key, preview.games)) == tuple(map(study_content_key, second.games)),
            "Study export did not round trip.",
        )
        checks["VI03_study_roundtrip"] = True

        # VI04: Fehleratomarität
        study = db.studies.create("Lokaler Import")
        study, inserted = db.studies.import_games(study, preview.games)
        bad_preview = parse_study_pgn("1. e4 e5 *\n\n1. e4 (1. e9) *")
        require(not bad_preview.complete and bad_preview.error is not None, "Bad PGN was not rejected.")
        require(len(db.studies.games(study.study_id)) == 3, "Bad preview mutated existing study.")
        checks["VI04_error_atomicity"] = True

        # VI05: Studienbearbeitung
        game = db.studies.load_game(inserted[0])
        node = game.mainline()[-1]
        annotated = game.annotate(node.node_id, (StudyAnnotation(AnnotationAnchor.AFTER, "Notiz"),))
        study = db.studies.save_game(study, annotated, node.node_id)
        require(db.studies.get(study.study_id).selected_node == node.node_id, "Selected node lost.")
        checks["VI05_study_editing"] = True

        # VI06: Reale Node-Analyse + Cache
        path = annotated.path(node.node_id)
        if config is not None:
            def service():
                return AnalysisService(config, engine_id=config.session_reference(), cache_path=directory / "analysis.sqlite")

            with patch.object(UCIEngine, "_send", record):
                request = AnalysisRequest(str(uuid4()), path.initial_fen, path.moves, movetime_ms=150, multipv=3)
                report = run_analysis(service(), request)
                saved_a = db.studies.save_analysis(annotated, node.node_id, report)
                require(bool(saved_a.result.lines) and bool(search_commands), "No real node analysis.")
                first_count = len(search_commands)
                cached = run_analysis(service(), request)
                require(cached.results[0].cached and len(search_commands) == first_count, "Cache missed.")
                changed, branch = annotated.insert_line(node.node_id, saved_a.result.lines[0].moves)
                study = db.studies.save_game(study, changed, branch)
                checks["VI06_node_analysis_cache"] = {"passed": True, "new_searches": first_count, "cache_searches": 0}
        else:
            checks["VI06_node_analysis_cache"] = {"passed": True, "mode": "skipped-no-engine"}

        # VI07: Studienaufgabe unabhängig von Quelle
        game2 = db.studies.load_game(inserted[1])
        proof = position_mate_exercise(game2.path(game2.root.node_id), ExerciseSource("study", game2.game_id, game2.root.node_id, study.revision))
        require(proof is not None, "No rule proof for study exercise.")
        saved_study_ex = db.save_personal_exercise(proof)
        key_study = PuzzleKey.personal(saved_study_ex.exercise_id, saved_study_ex.revision)
        db.studies.delete(study)
        require(db.personal_exercise(key_study).exercise == saved_study_ex, "Derived exercise depended on its source.")
        checks["VI07_study_exercise_snapshot"] = True

        # VI08: Opening Explorer
        start = to_fen(ChessGame().initial_state)
        obs = (
            OpeningObservation(OpeningSourceKind.PLAYED, "g1", "G1", start, (Move.from_uci("d2d4"), Move.from_uci("g8f6")), "1-0"),
            OpeningObservation(OpeningSourceKind.PLAYED, "g2", "G2", start, (Move.from_uci("c2c4"), Move.from_uci("g8f6")), "*"),
        )
        exp = explore_opening_position(obs, PositionPath(start, ()))
        require(exp.played_denominator == 2, "Opening denominator mismatch.")
        checks["VI08_opening_explorer"] = True

        # VI09: Persönliches Repertoire
        rep = db.repertoires.create("Repertoire", Color.WHITE)
        rep, _ = rep.add_move(ChessGame().initial_state, Move.from_uci("e2e4"), RepertoireRole.OWN_MAIN)
        rep = db.repertoires.save(rep)
        rep_ex = repertoire_exercise(rep, PositionPath(start, ()), revision=rep.metadata.revision)
        saved_rep_ex = db.save_personal_exercise(rep_ex)
        key_rep = PuzzleKey.personal(saved_rep_ex.exercise_id, saved_rep_ex.revision)
        checks["VI09_personal_repertoire"] = True

        # VI10: Endgame Lab
        underpromo = next(item for item in LOCAL_ENDGAME_FIXTURES if item.endgame_id == "local-kpk-promotion-underpromo")
        saved_end_ex = db.save_personal_exercise(endgame_exercise(underpromo))
        key_end = PuzzleKey.personal(saved_end_ex.exercise_id, saved_end_ex.revision)
        checks["VI10_endgame_lab"] = True

        # VI11: Gemischter Lernkreislauf (Study + Repertoire + Endgame + Lichess/Demo)
        packs = PackLibrary(pack_dir if pack_dir is not None else directory / "packs")
        if pack_dir is not None:
            cat = packs.open_catalog(PACK_ID).catalog
            cat_id = cat.select(minimum=1000, maximum=1400).ids[0]
            key_cat = PuzzleKey(PACK_ID, cat_id)
        else:
            key_cat = PuzzleKey(DEMO_PACK_ID, load_demo_pack().puzzles[0].puzzle_id)
        resolver = TrainingCatalog(db, packs)
        now = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
        chain = TrainingChain("vi-mixed", "chain.vi", "chain.vi.goal", (key_study, key_rep, key_end, key_cat), kind=ChainKind.MIXED, selected_at=now)
        tasks = resolver.resolve(chain.tasks)
        db.save_training_chain(chain, tasks)
        with patch.object(UCIEngine, "_send", side_effect=AssertionError("UCI must not run during solving")):
            session = chain.open(tasks)
            session.start_next(now)
            session.current.submit(Move.from_uci("f7f8"))
            session.finish_current(now + timedelta(seconds=2))
            rev1 = db.save_training_checkpoint(session.checkpoint(), expected_revision=0, hint_stage=0, catalog=tasks)
        checks["VI11_mixed_chain"] = True

        # VI12: Backup/Restore vollständig
        backup = db.backup(directory / "backup.sqlite")
        with Database.open(directory / "restored.sqlite") as restored:
            restored.restore(backup)
            cp = restored.load_training_checkpoint(chain.chain_id)
            require(cp is not None, "Checkpoint lost in restore.")
            tasks2 = TrainingCatalog(restored, packs).resolve(chain.tasks)
            with patch.object(UCIEngine, "_send", side_effect=AssertionError("UCI must not run after restore")):
                resumed = chain.resume(tasks2, cp[0])
                resumed.start_next(now + timedelta(seconds=10))
                resumed.current.submit(Move.from_uci("e2e4"))
                resumed.finish_current(now + timedelta(seconds=11))
                resumed.start_next(now + timedelta(seconds=12))
                resumed.current.submit(Move.from_uci("f7f8r"))
                resumed.finish_current(now + timedelta(seconds=13))
                resumed.start_next(now + timedelta(seconds=14))
                for idx, move in enumerate(tasks2[key_cat].puzzle.solution):
                    if idx % 2 == 0:
                        resumed.current.submit(move)
                resumed.finish_current(now + timedelta(seconds=18))
                restored.save_training_checkpoint(resumed.checkpoint(), expected_revision=rev1, hint_stage=0, catalog=tasks2)
            stats = learning_statistics(restored.training_attempts())
            require(stats.overall.graded == 4 and stats.overall.solved == 4, "Mixed chain stats mismatch.")
            require(len(review_summary(restored.training_attempts(), now=now + timedelta(days=2)).now) == 4, "Due reviews mismatch.")
        checks["VI12_backup_restore"] = True

    return {
        "checks": checks,
        "network_denied": True,
        "uci_search_commands": search_commands,
        "mode": "real-engine" if registry else "fixtures",
        "catalog_mode": "real-lichess" if pack_dir else "demo-pack",
        "engine_sha256": ENGINE_HASH if registry else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, help="Profile containing an approved local Stockfish 19 entry")
    parser.add_argument("--engine-id")
    parser.add_argument("--pack-dir", type=Path, help="Directory containing the local lichess-core-20k pack")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if bool(args.registry) != bool(args.engine_id) or args.registry and not args.registry.is_file():
        parser.error("Supply an existing --registry and its approved --engine-id together.")
    with TemporaryDirectory(prefix="chess-study-position-") as folder:
        result = verify(Path(folder), args.registry, args.engine_id, args.pack_dir)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
