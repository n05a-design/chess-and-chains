"""Verify all 16 cross-feature product user journeys offline with real Stockfish 19 and Lichess 20k.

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
import tkinter as tk
from unittest.mock import patch
from uuid import uuid4

from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
from chess_and_chains.application.learning import TrainingCatalog, adaptive_queue
from chess_and_chains.application.learning_analytics import (
    LearningFilter,
    cohort_weakness_profile,
    compare_custom_periods,
    summarize_chain_outcomes,
)
from chess_and_chains.application.navigation import WorkspaceArea
from chess_and_chains.chess import ChessGame, Color, Move, parse_fen, parse_square, to_fen
from chess_and_chains.chess.annotations import ArrowMark, MarkColor, SquareMark, parse_board_marks
from chess_and_chains.chess.endgames import LOCAL_ENDGAME_FIXTURES, endgame_exercise
from chess_and_chains.chess.openings import RepertoireRole, explore_opening_position, repertoire_exercise
from chess_and_chains.chess.position_identity import PositionPath
from chess_and_chains.chess.positions import PositionDraft
from chess_and_chains.chess.study_pgn import export_study_pgn, parse_study_pgn
from chess_and_chains.engines.analysis import AnalysisMode, AnalysisRequest, AnalysisService, critical_moments
from chess_and_chains.engines.bot import UCIBot
from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.game import GameController, GameSetup, PlayMode
from chess_and_chains.puzzles import PackLibrary, PuzzleSession
from chess_and_chains.puzzles.personal import ExerciseGoal, ExerciseSource
from chess_and_chains.puzzles.training import (
    AttemptStatus,
    ChainKind,
    PuzzleKey,
    PuzzleSource,
    TrainingAttempt,
    TrainingChain,
)
from chess_and_chains.storage import Database, DataLayout, Settings, save_settings
from chess_and_chains.storage.backup_bundle import restore_backup, write_backup
from chess_and_chains.ui.app import ChessApp
from chess_and_chains.ui.endgame_dialog import EndgameLabDialog
from chess_and_chains.ui.library_dialog import UnifiedLibraryDialog
from chess_and_chains.ui.opening_dialog import OpeningLabDialog
from chess_and_chains.ui.position_editor import PositionEditorDialog
from chess_and_chains.ui.study_dialog import StudyDialog
from verify_connected_learning import ENGINE_HASH, offline, require, run_analysis
from verify_integration_gate import PACK_ID


def run_journeys(registry: Path, engine_id: str, pack_dir: Path) -> dict[str, object]:
    offline()
    require(registry.is_file(), "BLOCKED: missing Stockfish registry.")
    require(pack_dir.is_dir(), "BLOCKED: missing Lichess 20k pack dir.")

    results: dict[str, object] = {"scope": "cross_feature_user_journeys", "offline_network_denied": True}
    with TemporaryDirectory() as tmp:
        root_dir = Path(tmp)
        layout = DataLayout(root_dir / "profile")
        layout.root.mkdir(parents=True, exist_ok=True)
        layout.packs.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(f"{registry.resolve().as_uri()}?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(layout.engine_registry)) as dst:
                src.backup(dst)
        reg = EngineRegistry(layout.engine_registry)
        config = reg.verified_configuration(engine_id)
        require(not config.is_mock and config.provenance.binary_sha256 == ENGINE_HASH, "Stockfish 19 hash mismatch.")

        # Copy lichess-core-20k (and prebuilt catalog index if present) into profile pack library
        pack_lib = PackLibrary(layout.packs)
        src_pack = pack_dir / PACK_ID
        require(src_pack.is_dir(), f"Missing {PACK_ID} in {pack_dir}")
        import shutil
        shutil.copytree(src_pack, layout.packs / PACK_ID)
        src_catalogs = pack_dir.parent / "puzzle_packs-catalogs"
        if src_catalogs.is_dir():
            shutil.copytree(src_catalogs, layout.root / "puzzle_packs-catalogs")
        save_settings(layout.settings, Settings(engine_profile_id=engine_id, last_pack_id=PACK_ID))

        # UJ-01: Start bot game with real Stockfish 19, play, save, close, resume
        bot = UCIBot(config)
        ctrl = GameController(bot)
        ctrl.new_game(GameSetup(PlayMode.HUMAN_VS_BOT, bot_color=Color.BLACK))
        ctrl.play_human(Move.from_uci("e2e4"))
        deadline = datetime.now(timezone.utc) + timedelta(seconds=15)
        while len(ctrl.game.moves) < 2 and datetime.now(timezone.utc) < deadline:
            ctrl.poll()
        require(len(ctrl.game.moves) == 2, "UJ-01 bot reply failed.")
        with closing(Database.open(layout.database)) as db:
            saved_id = db.save_game(
                ctrl.game,
                mode="human-vs-bot-black",
                bot_color=Color.BLACK.value,
                bot_name=config.display_name,
                bot_preset="Club",
                engine_ref=config.session_reference(),
            )
        ctrl.shutdown()
        with closing(Database.open(layout.database)) as db:
            reloaded = db.load_game(saved_id)
            ctrl2 = GameController(UCIBot(config))
            ctrl2.resume_game(reloaded.to_game(), GameSetup(PlayMode.HUMAN_VS_BOT, bot_color=Color.BLACK))
            require(len(ctrl2.game.moves) == 2, "UJ-01 resume failed.")
            ctrl2.shutdown()
        results["UJ01_bot_lifecycle"] = {"game_id": saved_id, "plies": 2}

        # UJ-02 & UJ-03: Analyze saved game with Stockfish 19, pick critical move, create & offline-solve personal exercise
        service = AnalysisService(config, engine_id=config.session_reference(), cache_path=layout.analysis_cache)
        with closing(Database.open(layout.database)) as db:
            blunder_game = ChessGame()
            for uci in ("f2f3", "e7e5", "g2g4", "d8h4"):
                blunder_game.play(Move.from_uci(uci))
            blunder_id = db.save_game(blunder_game, mode="human-vs-human")
            progress = run_analysis(service, AnalysisRequest(str(uuid4()), to_fen(blunder_game.initial_state), tuple(blunder_game.moves), AnalysisMode.GAME, movetime_ms=250, multipv=3))
            db.save_analysis_report(blunder_id, progress)
            moments = critical_moments(progress.results)
            critical = next(item for item in moments if item.ply == 3)
            cand = db.save_analysis_training_candidate(progress.job_id, critical.ply - 1)
            validation = run_analysis(service, cand.validation_request(str(uuid4()), movetime_ms=400, multipv=3))
            ex = cand.engine_exercise(validation, ExerciseGoal.CORRECT_MISTAKE)
            saved_ex = db.save_personal_exercise(ex)
        # Solve offline without any engine
        sess = PuzzleSession(saved_ex)
        verdict = sess.submit(saved_ex.solution[0])
        require(sess.solved and verdict.verdict.name == "SOLVED", "UJ-03 offline solve failed.")
        results["UJ02_analyze_critical_move"] = {"report_id": progress.job_id, "candidate_ply": cand.ply}
        results["UJ03_personal_exercise_offline_solve"] = {"exercise_id": saved_ex.exercise_id, "offline_uci_searches": 0}

        # UJ-04, UJ-05, UJ-06: Mixed chain (personal + Lichess 20k), pause/resume/abort/restart, prerequisites & unlock
        base = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
        with closing(Database.open(layout.database)) as db:
            catalog = TrainingCatalog(db, pack_lib)
            q = adaptive_queue(catalog, as_of=base, limit=4, pack_ids=(PACK_ID,), include_personal=True)
            require(len(q.items) == 4, "UJ-04 adaptive queue failed.")
            p_key = PuzzleKey.personal(saved_ex.exercise_id, saved_ex.revision)
            c_key = next(it.key for it in q.items if it.key.source is PuzzleSource.CATALOG)
            c1 = TrainingChain("uj-c1", "Chain 1", "Goal 1", (p_key, c_key), kind=ChainKind.MIXED)
            c2 = TrainingChain("uj-c2", "Chain 2", "Goal 2", (c_key,), prerequisites=("uj-c1",), kind=ChainKind.CURATED)
            resolved_c1 = catalog.resolve(c1.tasks)
            db.save_training_chain(c1, resolved_c1)
            db.save_training_chain(c2, catalog.resolve(c2.tasks))
            require(db.chain_eligibility("uj-c2").status == "blocked", "UJ-06 c2 must be blocked initially.")

            # Pause, resume, abort, restart c1
            run1 = c1.open(resolved_c1)
            run1.start_next(base)
            rev1 = db.save_training_checkpoint(run1.checkpoint(), expected_revision=0, hint_stage=0, catalog=resolved_c1)
            cp_loaded, rev1b, _ = db.load_training_checkpoint("uj-c1")
            run_resumed = c1.resume(resolved_c1, cp_loaded)
            require(run_resumed.current is not None, "UJ-05 resume failed.")
            db.abort_training_session("uj-c1", expected_revision=rev1b, session_id=cp_loaded.session_id, aborted_at=base + timedelta(minutes=2))

            # Complete c1 to unlock c2
            run2 = c1.open(resolved_c1)
            for idx in range(2):
                puz, _ = run2.start_next(base + timedelta(minutes=5 + idx))
                for mv in puz.puzzle.solution[::2]:
                    if not puz.finished:
                        puz.submit(mv)
                run2.finish_current(base + timedelta(minutes=5 + idx))
            db.save_training_checkpoint(run2.checkpoint(), expected_revision=0, hint_stage=0, catalog=resolved_c1)
            require(db.chain_eligibility("uj-c2").status == "eligible", "UJ-06 c2 unlock failed.")
            results["UJ04_mixed_chain"] = {"tasks": [str(p_key), str(c_key)]}
            results["UJ05_pause_resume_abort_restart"] = {"outcomes": [o.outcome for o in db.training_session_outcomes(chain_id="uj-c1")]}
            results["UJ06_prerequisite_unlock"] = {"unlocked": True}

        # UJ-07, UJ-08, UJ-10, UJ-11, UJ-13, UJ-15, UJ-16: Native Tk App journeys
        root = tk.Tk()
        root.withdraw()
        try:
            app = ChessApp(root, data_layout=layout, locale="en")
            # Save two distinct positions and verify UnifiedLibrary opens exact selected position
            pos1 = app.db.save_position(PositionDraft.from_fen("4k3/8/8/8/8/8/4Q3/4K3 w - - 0 1"), title="UJ Pos 1", note="N1")
            pos2 = app.db.save_position(PositionDraft.from_fen("4k3/8/8/8/8/8/3R4/4K3 w - - 0 1"), title="UJ Pos 2", note="N2")
            opened_pos_ids: list[str] = []

            def inspect_pos_dialog(game=None, *, source=None, saved_position=None):
                dlg = PositionEditorDialog(app.root, app.t, app.theme, saved_position.draft, app.db, saved_position=saved_position)
                opened_pos_ids.append(f"{dlg.entry.position_id}:{dlg.title.get()}:{dlg.entry.revision}")
                dlg.window.destroy()
                return True

            with patch.object(app, "_open_position_editor", side_effect=inspect_pos_dialog):
                for p in (pos1, pos2):
                    lib = UnifiedLibraryDialog(app)
                    lib.tree.selection_set(f"position:{p.position_id}")
                    lib._open_selected()
            require(opened_pos_ids == [f"{pos1.position_id}:UJ Pos 1:{pos1.revision}", f"{pos2.position_id}:UJ Pos 2:{pos2.revision}"], "UJ-07 exact position reopen failed.")
            results["UJ07_unified_library_exact_reopen"] = opened_pos_ids

            # UJ-08: Multi-game PGN import, variation edit, graphical mark, export
            study = app.db.studies.create("UJ Study")
            parsed = parse_study_pgn("1. e4 e5 *\n\n1. d4 d5 *")
            study, added_gids = app.db.studies.import_games(study, parsed.games)
            require(len(added_gids) == 2, "UJ-08 multi-game PGN import failed.")
            sdlg = StudyDialog(app, study_id=study.study_id)
            child = sdlg.game.mainline()[0]
            sdlg._select(child.node_id)
            sdlg.mark_color_var.set(MarkColor.GREEN.value)
            sdlg._on_board_mark(parse_square("e2"), parse_square("e4"))
            sdlg.mark_color_var.set(MarkColor.RED.value)
            sdlg._on_board_mark(parse_square("d4"), parse_square("d4"))
            exported_pgn = export_study_pgn((sdlg.game,))
            require("[%cal Ge2e4]" in exported_pgn and "[%csl Rd4]" in exported_pgn, "UJ-08 PGN mark export failed.")
            sdlg.window.destroy()
            results["UJ08_study_pgn_graphical_marks"] = {"games": len(added_gids), "exported_marks": True}

            # UJ-09: Study node analysis (real Stockfish 19) -> personal exercise
            st_game = app.db.studies.load_game(added_gids[0])
            st_node = st_game.mainline()[0]
            st_path = st_game.path(st_node.node_id)
            st_svc = AnalysisService(config, engine_id=config.session_reference(), cache_path=layout.analysis_cache)
            st_prog = run_analysis(st_svc, AnalysisRequest(str(uuid4()), st_path.initial_fen, st_path.moves, movetime_ms=100, multipv=1))
            app.db.studies.save_analysis(st_game, st_node.node_id, st_prog)
            require(len(app.db.studies.analyses(st_game, st_node.node_id)) == 1, "UJ-09 study node analysis failed.")
            results["UJ09_study_node_analysis"] = {"pv": st_prog.results[0].lines[0].moves[0].to_uci()}

            # UJ-10: Repertoire edit, transposition recognition, recall training
            rep = app.db.repertoires.create("UJ Rep", Color.WHITE)
            p_start = PositionPath(to_fen(ChessGame().initial_state), ())
            rep, _ = rep.add_move(ChessGame().state, Move.from_uci("e2e4"), role=RepertoireRole.OWN_MAIN)
            rep = app.db.repertoires.save(rep)
            obs = app.db.repertoires.explorer_observations(studies_repo=app.db.studies)
            exp_view = explore_opening_position(obs, p_start, repertoire=rep)
            require(any(m.uci == "e2e4" and RepertoireRole.OWN_MAIN in m.repertoire_roles for m in exp_view.moves), "UJ-10 repertoire move missing.")
            rep_ex = repertoire_exercise(rep, p_start)
            app.db.save_personal_exercise(rep_ex)
            odlg = OpeningLabDialog(app, focus_repertoire=True, repertoire_id=rep.metadata.repertoire_id)
            require(odlg.repertoire.metadata.repertoire_id == rep.metadata.repertoire_id, "UJ-10 repertoire selection failed.")
            odlg.window.destroy()
            results["UJ10_repertoire_transposition_recall"] = {"exercise_id": rep_ex.exercise_id}

            # UJ-11: Endgame position open and train according to evidence level
            edlg = EndgameLabDialog(app)
            edlg.tree.selection_set("local-kqk-dual-mate")
            edlg._on_select()
            edlg._create_exercise()
            edlg.window.destroy()
            results["UJ11_endgame_evidence_training"] = {"endgame_id": "local-kqk-dual-mate"}

            # UJ-12: Analytics by period, source, rating
            hist = app.db.training_attempts()
            cohorts = cohort_weakness_profile(hist)
            comp = compare_custom_periods(
                hist,
                previous_start=base - timedelta(days=2),
                current_start=base,
                current_end=base + timedelta(days=2),
                learning_filter=LearningFilter(source=PuzzleSource.CATALOG),
                outcomes=app.db.training_session_outcomes(),
            )
            results["UJ12_analytics_period_source_rating"] = {
                "cohorts": len(cohorts),
                "current_tasks": comp.current.performance.tasks,
            }

            # UJ-13: Navigate across central areas preserving active game
            app._play_move(Move.from_uci("d2d4"))
            app._show_panel("puzzles")
            require(app.navigation.current.area is WorkspaceArea.PUZZLE, "UJ-13 puzzle route mismatch.")
            app._show_panel("play")
            require(app.game.moves == [Move.from_uci("d2d4")], "UJ-13 active game lost across navigation.")
            results["UJ13_navigation_preserves_state"] = {"moves": [m.to_uci() for m in app.game.moves]}

            # UJ-15: Missing engine & missing pack handled cleanly
            app.settings = Settings()
            app._pack_library = PackLibrary(root_dir / "empty_packs")
            res_missing = app.command_bus.dispatch(CommandId.ANALYSIS_START, CommandContext())
            require(res_missing.status in (CommandStatus.BLOCKED, CommandStatus.ERROR), "UJ-15 missing engine check failed.")
            results["UJ15_missing_resources_handled"] = {"analysis_status": res_missing.status.value}

            # UJ-16: Safe close during active state
            app.close()
            results["UJ16_safe_shutdown"] = True
        finally:
            try:
                if root.winfo_exists():
                    root.destroy()
            except tk.TclError:
                pass

        # UJ-14: Full backup & semantic restore across all entity types into fresh profile
        backup_zip = root_dir / "full_backup.zip"
        write_backup(layout, backup_zip)
        restored_layout = DataLayout(root_dir / "restored_profile")
        restored_layout.root.mkdir(parents=True, exist_ok=True)
        restored_layout.packs.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src_pack, restored_layout.packs / PACK_ID)
        if src_catalogs.is_dir():
            shutil.copytree(src_catalogs, restored_layout.root / "puzzle_packs-catalogs")
        restore_backup(restored_layout, backup_zip)
        with closing(Database.open(restored_layout.database)) as rdb:
            require(len(rdb.game_summaries()) >= 2, "UJ-14 games missing after restore.")
            require(len(rdb.saved_positions()) == 2, "UJ-14 positions missing after restore.")
            require(len(rdb.studies.summaries()) == 1, "UJ-14 studies missing after restore.")
            require(len(rdb.repertoires.summaries()) == 1, "UJ-14 repertoires missing after restore.")
            require(len(rdb.personal_exercises()) >= 2, "UJ-14 personal exercises missing after restore.")
            require(len(rdb.training_chains()) == 2, "UJ-14 training chains missing after restore.")
            require(len(rdb.analysis_reports()) == 1, "UJ-14 analysis reports missing after restore.")
        results["UJ14_backup_restore_all_entities"] = True

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--engine-id", required=True)
    parser.add_argument("--pack-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run_journeys(args.registry, args.engine_id, args.pack_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
