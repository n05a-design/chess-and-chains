"""Offline acceptance for the original F26.3 workflows from Order VII.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from shutil import copytree
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
import traceback
from uuid import uuid4

from chess_and_chains.application.learning import TrainingCatalog
from chess_and_chains.chess import ChessGame, Color, Move, parse_square, to_fen
from chess_and_chains.chess.annotations import MarkColor
from chess_and_chains.chess.endgames import EndgameEvidence
from chess_and_chains.chess.openings import explore_opening_position, repertoire_exercise
from chess_and_chains.chess.position_identity import PositionPath
from chess_and_chains.chess.study_pgn import export_study_pgn, parse_study_pgn
from chess_and_chains.engines.analysis import AnalysisMode, AnalysisRequest, AnalysisService, critical_moments
from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.engines.uci import UCIEngine
from chess_and_chains.puzzles import DEMO_PACK_ID, PackLibrary, PuzzleSession, load_demo_pack
from chess_and_chains.puzzles.training import ChainCompletion, ChainKind, PuzzleKey, TrainingChain
from chess_and_chains.storage import DataLayout, Database
from chess_and_chains.puzzles.personal import ExerciseGoal
from verify_connected_learning import ENGINE_HASH, offline, require, run_analysis
from verify_integration_gate import PACK_ID, PAYLOAD_SHA
from unittest.mock import patch

START = to_fen(ChessGame().initial_state)
WHEN = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
EXPECTED = {
    "E2E-VII01": "Empty → Unavailable → Ready in one native profile with real assets and no mock fallback",
    "E2E-VII02": "Timed Stockfish game → Save/Resume → native Library and Study → same game, clock, redo and generation",
    "E2E-VII03": "Archive → analyse → reload → zero-search cache hit → critical move → validated personal exercise",
    "E2E-VII04": "Incomplete Draft → validate/save → Study/Analyse/Play → stale and cancelled handoff",
    "E2E-VII05": "Import multi-game PGN → edit RAV and graphical marks → export/reimport with semantic equality",
    "E2E-VII06": "Analyse study node → accept PV → exercise → distinct paths to same position with CAS and evidence",
    "E2E-VII07": "Archive and study opening sources → transposition → edit and persist repertoire → recall",
    "E2E-VII08": "Classify curated and unknown positions → train only with supported evidence",
    "E2E-VII09": "Four personal sources plus real catalogue → pause/resume with exact revisions and zero UCI while solving",
    "E2E-VII10": "Store locked B → fail CLEAN prerequisite A → pass A → unlock and start B once",
    "E2E-VII11": "Two active chains → abort/restart one → replay request → preserve other and unique outcomes",
    "E2E-VII12": "Historical attempts and outcomes → rating/source/period comparisons → deterministic adaptive queue",
    "E2E-VII13": "Four Library types → filter/select/edit → CAS and source deletion → preserve exercise and attempts",
    "E2E-VII14": "V14 mixed profile → migrate/backup/restore without pack → solve personal → reinstall same pack",
    "E2E-VII15": "CAS conflict, abort and late analysis, restore and import errors without partial mutation",
    "E2E-VII16": "Same archived game and exercise through Play → Analyze → Understand → Study → Train → Review → Apply → reopen",
}


@contextmanager
def native_app(directory: Path):
    import tkinter as tk
    from chess_and_chains.ui.app import ChessApp

    root = tk.Tk()
    root.withdraw()
    app = None
    try:
        app = ChessApp(root, data_layout=DataLayout(directory), locale="en")
        yield app
    finally:
        if app is not None:
            app.close()
        else:
            root.destroy()



def copy_registry(source: Path, target: Path) -> None:
    with closing(sqlite3.connect(f"{source.resolve().as_uri()}?mode=ro", uri=True)) as original:
        with closing(sqlite3.connect(target)) as clone:
            original.backup(clone)


def copy_catalogue(pack: Path, root: Path) -> PackLibrary:
    target = root / "puzzle_packs"
    copytree(pack, target)
    catalog_index = pack.with_name(f"{pack.name}-catalogs")
    if catalog_index.is_dir():
        copytree(catalog_index, root / "puzzle_packs-catalogs")
    return PackLibrary(target)


def dashboard_resources(directory, config, pack, evidence, searches):
    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.application.viewmodels import ViewStatus
    from chess_and_chains.ui.dashboard_dialog import DashboardDialog

    evidence["layer"] = "native_tk_and_application_commands"
    evidence["data"] = "isolated profile, approved local Stockfish 19 and 20,000 local Lichess puzzles"
    evidence["input"] = {"empty_profile": True, "catalogue_id": PACK_ID, "engine": config.session_reference()}
    checks = evidence["assertions"]
    with native_app(directory / "profile") as app:
        dialog = DashboardDialog(app)

        def statuses():
            return {notice.reason_code: notice.status for notice in dialog.view.notices}

        require(statuses() == {"engine": ViewStatus.UNAVAILABLE, "pack": ViewStatus.UNAVAILABLE,
                               "empty-profile": ViewStatus.EMPTY} and not dialog.items.get_children(),
                "Empty profile did not distinguish missing resources from empty collections.")
        require(app.command_bus.dispatch(CommandId.ANALYSIS_START, CommandContext()).status is CommandStatus.BLOCKED
                and app.controller.provider is None, "Missing engine allowed a fall-back search.")
        checks.append("Empty profile lists no records and missing resources are unavailable, not numeric zeroes")
        checks.append("Analysis command blocks missing engine without creating a provider")

        library = copy_catalogue(pack, app.layout.root)
        app._activate_pack(library.open_catalog(PACK_ID))
        copy_registry(directory.parent / "registry.sqlite", app.layout.engine_registry)
        app.engine_registry = EngineRegistry(app.layout.engine_registry)
        profile_id = config.registry_reference.split(":")[1]
        app._store_settings(engine_profile_id=profile_id)
        require(app._configured_engine(app.settings).session_reference() == config.session_reference(),
                "Loaded registry selected another engine.")
        app._play_move(Move.from_uci("e2e4"))
        saved = app.command_bus.dispatch(CommandId.PLAY_SAVE, CommandContext())
        require(saved.status is CommandStatus.OK, "Unable to save dashboard record.")
        dialog.refresh()
        require(statuses() == {"engine": ViewStatus.READY, "pack": ViewStatus.READY}
                and dialog.items.get_children() == (f"game:{saved.data}",),
                "Dashboard did not refresh to the same saved game and ready local resources.")
        require(not searches, "A dashboard projection started a UCI search.")
        checks.append("Explicit local provisioning changes both resources to Ready in the original window")
        checks.append("New archive record retains its saved ID and refreshing starts no UCI search")
        dialog.window.destroy()
        evidence["output"] = {"archive_id": saved.data, "catalogue_id": app.pack.manifest.pack_id,
                              "engine_id": profile_id}
    evidence["executed"] = ["open native dashboard in empty profile", "exercise missing-engine command",
                            "provision existing engine and catalogue locally", "save one game and refresh same window"]


def timed_bot_navigation(directory, config, _pack, evidence, searches):
    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.game.clock import TimeControl

    evidence["layer"] = "native_tk_and_real_uci"
    evidence["data"] = "new timed game with approved local Stockfish 19"
    profile = directory / "profile"
    profile.mkdir()
    engine_id = config.registry_reference.split(":")[1]
    copy_registry(directory.parent / "registry.sqlite", DataLayout(profile).engine_registry)
    evidence["input"] = {"engine_id": engine_id, "time_control": "60+2", "human_move": "e2e4"}
    checks = evidence["assertions"]

    with native_app(profile) as app:
        app._store_settings(engine_profile_id=engine_id)
        app.mode_var.set("human-vs-bot-white")
        result = app.command_bus.dispatch(CommandId.PLAY_NEW, CommandContext(), {"time_control": TimeControl(60000, 2000)})
        require(result.status is CommandStatus.OK, f"Unable to start real bot: {result.error}.")
        app._play_move(Move.from_uci("e2e4"))
        end = perf_counter() + 20
        while len(app.game.moves) < 2 and perf_counter() < end:
            app.controller.poll()
            app.root.update_idletasks()
            sleep(0.01)
        require(len(app.game.moves) == 2 and len(searches) > 0, "Stockfish never returned a real legal move.")
        line = tuple(app.game.moves)
        app._undo()
        require(app.game.can_redo and not app.controller.view().clock_running, "Undo did not preserve paused redo state.")
        saved = app.command_bus.dispatch(CommandId.PLAY_SAVE, CommandContext())
        require(saved.status is CommandStatus.OK, f"Unable to archive timed game: {saved.error}.")
        archive = app.db.load_game(saved.data)
        snapshot = archive.session_snapshot
        require(snapshot is not None and snapshot.clock is not None and snapshot.engine_ref == config.session_reference(),
                "Archive lost engine provenance or clock timeline.")
        checks.append("Real Stockfish reply, paused undo state and engine provenance are in the saved archive")

    with native_app(profile) as app:
        resumed = app.db.load_session()[0]
        require(resumed.session_id == snapshot.session_id and app.game.can_redo,
                "Reopened profile did not restore the same archived session and redo history.")
        before = (app.game, tuple(app.game.moves), app.controller.clock_reading(),
                  app.game.can_undo, app.game.can_redo, app.controller.generation)
        dialogs = []

        def close_dialog(title):
            window = next((w for w in app.root.winfo_children()
                           if w.winfo_class() == "Toplevel" and w.title() == title), None)
            if window is not None:
                dialogs.append(title)
                window.destroy()

        for label, handler in (("library.unified_title", app._open_unified_library),
                               ("study.title", app._open_studies)):
            title = app.t(label)
            app.scope.after(10, lambda name=title: close_dialog(name))
            handler()
        after = (app.game, tuple(app.game.moves), app.controller.clock_reading(),
                 app.game.can_undo, app.game.can_redo, app.controller.generation)
        require(len(dialogs) == 2 and before == after, "Library or Study mutated the resumed game, clock or generation.")
        require(app.db.load_session()[0].session_id == snapshot.session_id, "Navigation replaced the saved session ID.")
        app._redo()
        if len(app.game.moves) != len(line) and app.game.can_redo:
            app._redo()
        require(tuple(app.game.moves) == line, "Redo did not restore the exact legal timed game line.")
        checks.extend(("Real native Library and Study dialogs leave game, clock and generation unchanged",
                       "Restored redo reproduces both original moves"))
        evidence["output"] = {"archive_id": archive.id, "session_id": resumed.session_id,
                              "generation_across_navigation": before[-1], "moves": [move.to_uci() for move in line]}
    evidence["executed"] = ["play a timed real-bot game and undo", "archive and reopen playable session",
                            "open and close native Library and Study", "compare game and clock then redo"]

def moves(*uci: str) -> tuple[Move, ...]:
    return tuple(Move.from_uci(move) for move in uci)


def archived_analysis(directory, config, _pack, evidence, searches, *,
                      database_path: Path | None = None, archive_id: int | None = None):
    evidence["layer"] = "headless_storage_and_real_uci"
    evidence["data"] = "synthetic legal game with approved local Stockfish 19"
    evidence["input"] = {"moves": ["f2f3", "e7e5", "g2g4", "d8h4"], "engine": config.session_reference()}
    checks = evidence["assertions"]

    with closing(Database.open(database_path or directory / "game.sqlite")) as db:
        if archive_id is None:
            game = PositionPath(START, moves(*evidence["input"]["moves"])).replay()
            archive_id = db.save_game(game, mode="human-vs-human")
        game_id = archive_id
        reloaded = db.load_game(game_id)
        require(tuple(move.to_uci() for move in reloaded.moves) == tuple(evidence["input"]["moves"]), "Archive replay changed the move history.")
        checks.append("Archived game reload has the exact original history")
        request = AnalysisRequest(str(uuid4()), START, tuple(reloaded.to_game().moves), AnalysisMode.GAME,
                                  movetime_ms=250, multipv=3)

        def service():
            return AnalysisService(config, engine_id=config.session_reference(), cache_path=directory / "cache.sqlite")

        report = run_analysis(service(), request)
        first = len(searches)
        require(first > 0, "Initial archive analysis did not start Stockfish searches.")
        db.save_analysis_report(game_id, report)
        saved_id, reopened = db.load_analysis_report(report.job_id)
        require(saved_id == game_id and reopened.results == report.results and len(searches) == first,
                "Stored report changed or reopened a UCI search.")
        checks.append("Stored report belongs to the same archive and opening it starts zero searches")

        cached = run_analysis(service(), replace(request, job_id=str(uuid4())))
        require(len(searches) == first and all(result.cached or result.outcome != "active" for result in cached.results),
                "Compatible archive query started additional searches.")
        require(tuple((r.history, r.lines) for r in cached.results) == tuple((r.history, r.lines) for r in report.results),
                "Cache hit lost path or score evidence.")
        checks.append("Fresh service finds persistent cache hits for the same paths and scores")
        critical = next(item for item in critical_moments(report.results) if item.ply == 3)
        candidate = db.save_analysis_training_candidate(report.job_id, critical.ply - 1)
        validated = run_analysis(service(), candidate.validation_request(str(uuid4()), movetime_ms=400, multipv=3))
        exercise = db.save_personal_exercise(candidate.engine_exercise(validated, ExerciseGoal.CORRECT_MISTAKE))
        require(exercise.history == candidate.result.history and exercise.revision == 1 and len(searches) > first,
                "Candidate validation changed the path, revision or real-engine proof.")
        checks.append("Critical move candidate is validated by additional real UCI searches")
        key = PuzzleKey.personal(exercise.exercise_id, exercise.revision)
        require(db.personal_exercise(key).exercise == exercise, "Validated exercise did not survive reload.")
        checks.append("Validated exercise reopens at the same revision")
        evidence["output"] = {"game_id": game_id, "report_id": report.job_id, "critical_ply": critical.ply,
                              "exercise_id": exercise.exercise_id, "revision": exercise.revision}
        evidence["searches_by_step"] = {"first": first, "reopen": 0, "cached": 0, "validation": len(searches) - first}
        evidence["executed"] = ["save and reload archive", "run and persist real analysis", "reopen original report",
                                "repeat compatible analysis with fresh service", "validate and reload exercise"]


def study_roundtrip(directory, _config, _pack, evidence, searches):
    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.ui.study_dialog import StudyDialog

    evidence["layer"] = "native_tk_and_repository"
    evidence["data"] = "synthetic two-game PGN with nested variations and foreign directives"
    pgn = ('[Event "Study A"]\n\n1. e4 $1 {Grüße [%clk 0:01:00] [%unknown 5]} '
           '(1. d4 d5 (1... Nf6) 2. c4) 1... e5 *\n\n[Event "Study B"]\n\n1. c4 c5 *')
    evidence["input"] = {"pgn": pgn}
    checks = evidence["assertions"]

    with native_app(directory / "profile") as app:
        result = app.command_bus.dispatch(CommandId.STUDY_IMPORT, CommandContext(), {"pgn_text": pgn})
        require(result.status is CommandStatus.OK and len(result.data["added"]) == 2, "Two-game import command failed.")
        checks.append("Native app's Study import command stores both games")
        ids = result.data["added"]
        dialog = StudyDialog(app, study_id=result.data["study_id"])
        require(dialog.game.game_id == ids[0], "Study opens an unexpected game.")
        node = next(node for node in dialog.game.nodes
                    if node.move == Move.from_uci("d7d5"))
        dialog._select(node.node_id)
        dialog._play(moves("g1f3"))
        require(dialog.game.path(dialog.node_id).moves == moves("d2d4", "d7d5", "g1f3"),
                "Nested alternative was not added.")
        main = dialog.game.mainline()[0]
        dialog._select(main.node_id)
        fingerprint = dialog.game.path(main.node_id).fingerprint
        dialog.mark_color_var.set(MarkColor.GREEN.value)
        dialog._on_board_mark(parse_square("e2"), parse_square("e4"))
        dialog.mark_color_var.set(MarkColor.RED.value)
        dialog._on_board_mark(parse_square("d4"), parse_square("d4"))
        marked = dialog.game
        require(marked.path(main.node_id).fingerprint == fingerprint and marked.mainline()[0].node_id == main.node_id,
                "Graphic annotation changed the path or node identity.")
        checks.append("Native study board edits a nested variation and preserves the annotated node and path")
        dialog.window.destroy()
        current = tuple(app.db.studies.load_game(game_id) for game_id in ids)
        exported = export_study_pgn(current)
        require(all(token in exported for token in ("$1", "Grüße", "[%clk 0:01:00]", "[%unknown 5]",
                                                     "[%cal Ge2e4]", "[%csl Rd4]", "Nf6", "Nf3")),
                "Semantic annotations or nested moves missing in export.")
        parsed = parse_study_pgn(exported)
        require(parsed.complete and len(parsed.games) == 2 and export_study_pgn(parsed.games) == exported,
                "Study PGN lost semantic content on reimport.")
        require(not searches, "Annotation or PGN roundtrip unexpectedly started the engine.")
        checks.append("Canonical re-export equals PGN with both games, variations and original directives")
        checks.append("UCI search count remains zero")
        evidence["output"] = {"study_id": result.data["study_id"], "game_ids": ids, "node_id": main.node_id,
                              "path_fingerprint": fingerprint, "canonical_pgn": exported}
        evidence["executed"] = ["import via Study command", "edit nested variation and board marks in Tk",
                                "reload stored games", "export, reimport and compare canonical PGN"]


def repertoire_transposition(directory, _config, _pack, evidence, searches):
    from chess_and_chains.chess.openings import opening_position_key

    evidence["layer"] = "headless_storage_and_domain"
    evidence["data"] = "synthetic archive game and study PGN"
    played = PositionPath(START, moves("g1f3", "d7d5", "d2d4"))
    studied = PositionPath(START, moves("d2d4", "d7d5", "g1f3"))
    evidence["input"] = {"archive_path": played.fingerprint, "study_path": studied.fingerprint}
    checks = evidence["assertions"]

    with closing(Database.open(directory / "repertoire.sqlite")) as db:
        played_game = played.replay()
        played_game.play_uci("g8f6")
        game_id = db.save_game(played_game, mode="human-vs-human")
        study, study_games = db.studies.create_from_import(
            "Study path", parse_study_pgn("1. d4 d5 2. Nf3 e6 *").games,
        )
        pos_key = opening_position_key(played.replay().state)
        require(pos_key == opening_position_key(studied.replay().state) and played.fingerprint != studied.fingerprint,
                "Opening transposition did not retain both path identities.")
        checks.append("The distinct archive and study move orders transpose into the same opening position key")
        observations = db.repertoires.explorer_observations(studies_repo=db.studies)
        view = explore_opening_position(observations, played)
        stats = {row.uci: row for row in view.moves}
        require(view.played_denominator == 1 and stats["g8f6"].played_games == 1
                and stats["e7e6"].study_variants == 1 and stats["e7e6"].decided_games == 0,
                "Archive and study observations were mixed or acquired fictitious results.")
        checks.append("Explorer keeps archive counts and study-only evidence separate")

        repertoire = db.repertoires.create("Transposition repertoire", Color.WHITE)
        state = ChessGame()
        repertoire, edge = repertoire.add_move(state.state, Move.from_uci("g1f3"))
        repertoire = db.repertoires.save(repertoire)
        reopened = db.repertoires.load(repertoire.metadata.repertoire_id)
        require(reopened.edges == (edge,), "Repertoire edge did not remain stable after save/reload.")
        exercise = db.save_personal_exercise(repertoire_exercise(reopened, PositionPath(START, ())))
        session = PuzzleSession(exercise)
        session.submit(Move.from_uci("g1f3"))
        require(session.solved and not searches, "Recall did not solve the stored edge offline.")
        checks.append("Saved legal edge reopens exactly and its generated recall exercise solves offline")
        evidence["output"] = {"game_id": game_id, "study_id": study.study_id, "study_game": study_games[0],
                              "position_key": pos_key, "repertoire": reopened.metadata.repertoire_id,
                              "edge": edge.edge_id, "exercise": exercise.exercise_id}
        evidence["executed"] = ["save archive and study with different move orders", "compare positions and explorer sources",
                                "edit and reload repertoire graph", "generate and solve recall"]


def endgame_evidence(directory, _config, _pack, evidence, searches):
    from chess_and_chains.ui.endgame_dialog import EndgameLabDialog

    evidence["layer"] = "native_tk"
    evidence["data"] = "local curated endgame fixture and synthetic free position"
    fen = "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"
    evidence["input"] = {"fixture": "local-kqk-dual-mate", "free_fen": fen}
    checks = evidence["assertions"]

    with native_app(directory / "profile") as app:
        dialog = EndgameLabDialog(app, initial_fen=fen)
        items = {item.endgame_id: item for item in dialog._items}
        curated, free = items["local-kqk-dual-mate"], items["editor-snapshot"]
        require(curated.trainable and curated.evidence in (EndgameEvidence.BOUNDED_RULE_PROOF, EndgameEvidence.CURATED_GOAL)
                and not free.trainable and free.evidence is EndgameEvidence.UNKNOWN_FREE,
                "Endgame evidence advertises a solution for an unknown position.")
        checks.append("Native list distinguishes a trainable mate from an unknown free position")
        dialog.tree.selection_set(curated.endgame_id)
        dialog._on_select()
        dialog._create_exercise()
        exercise, = app.db.personal_exercises()
        dialog.tree.selection_set(free.endgame_id)
        dialog._on_select()
        dialog._create_exercise()
        require(app.db.personal_exercises() == (exercise,) and not searches, "Unknown endgame changed the graded collection.")
        checks.append("Only the curated selection creates a graded exercise and no UCI search runs")
        dialog.window.destroy()
        evidence["output"] = {"exercise_id": exercise.exercise.exercise_id, "free_evidence": free.evidence.value}
        evidence["executed"] = ["open real Endgame Lab with curated and free entries", "select and train curated position",
                                "select free position and verify grade/solution creation is refused"]


def chain_prerequisite(directory, _config, _pack, evidence, searches):
    evidence["layer"] = "headless_storage_and_domain"
    evidence["data"] = "bundled local legal tasks for deterministic CLEAN prerequisite"
    tasks = load_demo_pack().puzzles
    parent_key, child_key = (PuzzleKey(DEMO_PACK_ID, puzzle.puzzle_id) for puzzle in tasks[:2])
    parent = TrainingChain("original-a", "A", "Train cleanly", (parent_key,), kind=ChainKind.CURATED,
                           completion=ChainCompletion.CLEAN)
    child = TrainingChain("original-b", "B", "Unlocked", (child_key,), kind=ChainKind.CURATED,
                          prerequisites=(parent.chain_id,))
    evidence["input"] = {"parent": parent.chain_id, "child": child.chain_id,
                         "parent_task": str(parent_key), "child_task": str(child_key)}
    checks = evidence["assertions"]

    with closing(Database.open(directory / "chains.sqlite")) as db:
        catalog = TrainingCatalog(db, PackLibrary(directory / "packs")).resolve((parent_key, child_key))
        db.save_training_chain(parent, catalog)
        db.save_training_chain(child, catalog)
        require(db.chain_eligibility(child.chain_id).status == "blocked", "Unfinished prerequisite did not block B.")
        checks.append("B persists while A is unfinished and B cannot start")
        failed = parent.open(catalog)
        failed.start_next(WHEN)
        failed.current.hint()
        for move in catalog[parent_key].puzzle.solution[::2]:
            failed.current.submit(move)
        failed.finish_current(WHEN + timedelta(seconds=1))
        revision = db.save_training_checkpoint(failed.checkpoint(), expected_revision=0, hint_stage=0, catalog=catalog)
        require(db.chain_eligibility(child.chain_id).status == "blocked", "Hinted CLEAN attempt unlocked B.")
        checks.append("A exhausted with a hint remains not passed and leaves B locked")

        passed = parent.open(catalog)
        passed.start_next(WHEN + timedelta(seconds=2))
        for move in catalog[parent_key].puzzle.solution[::2]:
            passed.current.submit(move)
        passed.finish_current(WHEN + timedelta(seconds=3))
        revision = db.save_training_checkpoint(passed.checkpoint(), expected_revision=revision, hint_stage=0, catalog=catalog)
        db.save_training_checkpoint(passed.checkpoint(), expected_revision=revision, hint_stage=0, catalog=catalog)
        outcomes = db.training_session_outcomes(chain_id=parent.chain_id)
        require({outcome.outcome for outcome in outcomes} == {"completed_passed", "completed_not_passed"}
                and len(outcomes) == 2, "Completed checkpoint replay duplicated or lost a history entry.")
        require(db.chain_eligibility(child.chain_id).status == "eligible", "Passing A did not unlock B.")
        opened = child.open(catalog, completed_chains=db.completed_training_chains())
        opened.start_next(WHEN + timedelta(seconds=4))
        db.save_training_checkpoint(opened.checkpoint(), expected_revision=0, hint_stage=0, catalog=catalog)
        require(db.load_training_checkpoint(child.chain_id)[0].session_id == opened.checkpoint().session_id and not searches,
                "Opened B did not persist its new active session offline.")
        checks.append("Clean completion unlocks B once, and B's active checkpoint persists")
        evidence["output"] = {"parent_sessions": [outcome.session_id for outcome in outcomes],
                              "child_session": opened.checkpoint().session_id}
        evidence["executed"] = ["save A and locked B", "solve A with a hint", "check B is still blocked",
                                "solve A cleanly and replay final checkpoint", "start unlocked B"]


def mixed_sources(directory, config, pack, evidence, searches):
    from chess_and_chains.chess.endgames import LOCAL_ENDGAME_FIXTURES, endgame_exercise
    from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise

    archived = {"assertions": []}
    archived_analysis(directory, config, pack, archived, searches)
    evidence["layer"] = "headless_real_uci_and_catalogue"
    evidence["data"] = "real Stockfish and Lichess with local archive, study, repertoire and endgame fixtures"
    checks = evidence["assertions"]
    library = copy_catalogue(pack, directory)
    catalogue = library.open_catalog(PACK_ID)
    require(catalogue.manifest.count == 20_000, "Unexpected catalogue count.")
    archive_key = PuzzleKey.personal(archived["output"]["exercise_id"], archived["output"]["revision"])
    lichess_key = PuzzleKey(PACK_ID, catalogue.catalog.select().ids[0])
    with closing(Database.open(directory / "game.sqlite")) as db:
        study_fen = "7k/8/6K1/8/5Q2/8/8/8 w - - 0 1"
        study, study_games = db.studies.create_from_import("Mate from study", parse_study_pgn(
            f'[SetUp "1"]\n[FEN "{study_fen}"]\n\n*',
        ).games)
        game = db.studies.load_game(study_games[0])
        study_exercise = position_mate_exercise(
            game.path(game.root.node_id), ExerciseSource("study", game.game_id, game.root.node_id, study.revision),
        )
        require(study_exercise is not None, "Study position lacks its rule proof.")
        study_exercise = db.save_personal_exercise(study_exercise)
        rep = db.repertoires.create("Recall source", Color.WHITE)
        rep, _ = rep.add_move(ChessGame().state, Move.from_uci("e2e4"))
        rep = db.repertoires.save(rep)
        rep_exercise = db.save_personal_exercise(repertoire_exercise(rep, PositionPath(START, ())))
        endgame = next(item for item in LOCAL_ENDGAME_FIXTURES if item.endgame_id == "local-kqk-dual-mate")
        end_exercise = db.save_personal_exercise(endgame_exercise(endgame))
        keys = (
            archive_key,
            *(PuzzleKey.personal(ex.exercise_id, ex.revision) for ex in (study_exercise, rep_exercise, end_exercise)),
            lichess_key,
        )
        chain = TrainingChain("original-mixed", "Mixed", "Five sources", keys, kind=ChainKind.MIXED)
        tasks = TrainingCatalog(db, library).resolve(keys)
        db.save_training_chain(chain, tasks)
        before = len(searches)
        run = chain.open(tasks)
        run.start_next(WHEN)
        while run.current.expected_move is not None:
            run.current.submit(run.current.expected_move)
        run.finish_current(WHEN + timedelta(seconds=1))
        run.start_next(WHEN + timedelta(seconds=2))
        run.current.hint()
        checkpoint = run.checkpoint()
        revision = db.save_training_checkpoint(checkpoint, expected_revision=0, hint_stage=1, catalog=tasks)
    with closing(Database.open(directory / "game.sqlite")) as db:
        chain, = db.training_chains()
        tasks = TrainingCatalog(db, library).resolve(chain.tasks)
        loaded = db.load_training_checkpoint(chain.chain_id)
        require(loaded == (checkpoint, revision, 1) and chain.tasks == keys,
                "Reload changed checkpoint, hints, revision or exercise order.")
        run = chain.resume(tasks, loaded[0])
        require(run.checkpoint().session_id == checkpoint.session_id and run.attempts == checkpoint.attempts,
                "Resume replaced the session or prior grades.")
        for number, key in enumerate(keys[1:], 2):
            if run.current is None:
                run.start_next(WHEN + timedelta(seconds=number * 2))
            require(run.checkpoint().active.started.key == key, "Mixed task identity changed after resume.")
            while run.current.expected_move is not None:
                run.current.submit(run.current.expected_move)
            run.finish_current(WHEN + timedelta(seconds=number * 2 + 1))
        db.save_training_checkpoint(run.checkpoint(), expected_revision=revision, hint_stage=0, catalog=tasks)
        require(tuple(item.key for item in db.training_attempts()) == keys and len(searches) == before,
                "Mixed solve lost identity or started an engine.")
    checks.extend(("Five stored task identities include four distinct personal origins and real Lichess",
                   "Checkpoint, hint stage, attempts and session ID survive profile reopen",
                   "All five solved attempts persist once, in order, with zero searches"))
    evidence["input"] = {"archive_id": archived["output"]["game_id"], "study_id": study.study_id,
                         "repertoire": rep.metadata.repertoire_id, "endgame": endgame.endgame_id}
    evidence["output"] = {"chain_id": chain.chain_id, "session_id": checkpoint.session_id,
                          "task_keys": [str(key) for key in keys]}
    evidence["searches_by_step"] = {"analysis_and_validation": before, "solving_and_restore": 0}
    evidence["executed"] = ["validate archive-derived exercise and create all three other personal revisions",
                            "build mixed chain with verified catalogue", "solve and pause in second task",
                            "reopen profile and resume exact checkpoint", "solve remainder offline and persist results"]


def independent_chains(directory, _config, _pack, evidence, searches):
    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.puzzles.training import AttemptStatus
    from chess_and_chains.storage import SessionConflict

    evidence["layer"] = "native_application_commands_and_storage"
    evidence["data"] = "two independently active chains using three local demo tasks"
    keys = tuple(PuzzleKey(DEMO_PACK_ID, puzzle.puzzle_id) for puzzle in load_demo_pack().puzzles[:3])
    a = TrainingChain("chain-a", "A", "A", keys[:2])
    b = TrainingChain("chain-b", "B", "B", keys[2:])
    checks = evidence["assertions"]

    with native_app(directory / "profile") as app:
        db = app.db
        catalog = TrainingCatalog(db, app._pack_library).resolve(keys)
        for chain in (a, b):
            db.save_training_chain(chain, catalog)
        run_a = a.open(catalog)
        run_a.start_next(WHEN)
        for move in catalog[keys[0]].puzzle.solution[::2]:
            run_a.current.submit(move)
        run_a.finish_current(WHEN + timedelta(seconds=1))
        run_a.start_next(WHEN + timedelta(seconds=2))
        run_a.current.hint()
        old = run_a.checkpoint()
        db.save_training_checkpoint(old, expected_revision=0, hint_stage=1, catalog=catalog)
        run_b = b.open(catalog)
        run_b.start_next(WHEN)
        db.save_training_checkpoint(run_b.checkpoint(), expected_revision=0, hint_stage=0, catalog=catalog)
        other = db.load_training_checkpoint(b.chain_id)
        dispatch = app.command_bus.dispatch
        preview = dispatch(CommandId.LEARNING_ABORT_CHAIN, CommandContext(entity_id=a.chain_id))
        confirmation = preview.confirmation
        require(preview.status is CommandStatus.NEEDS_CONFIRMATION and confirmation.target_session_id == old.session_id,
                "Abort preview did not bind the exact active session.")
        context = CommandContext(entity_id=a.chain_id, session_id=confirmation.target_session_id,
                                 expected_revision=confirmation.target_revision, confirmed=True)
        aborted = dispatch(CommandId.LEARNING_ABORT_CHAIN, context)
        require(aborted.status is CommandStatus.OK and db.load_training_checkpoint(a.chain_id) is None,
                "Abort failed to release the active checkpoint.")
        checks.append("Confirmation for A is bound to its old session ID and revision")
        try:
            db.save_training_checkpoint(old, expected_revision=0, hint_stage=1, catalog=catalog)
        except SessionConflict:
            pass
        else:
            raise RuntimeError("A late callback recreated the aborted checkpoint.")
        checks.append("A late callback cannot recreate the terminal session even in an empty slot")
        restarted = dispatch(CommandId.LEARNING_RESTART_CHAIN, CommandContext(
            entity_id=a.chain_id, expected_revision=0, confirmed=True,
        ))
        require(restarted.status is CommandStatus.OK, f"Restart failed: {restarted.error}.")
        new = db.load_training_checkpoint(a.chain_id)[0]
        require(new.session_id != old.session_id and db.load_training_checkpoint(b.chain_id) == other,
                "Restart reused A's session or modified the independent B.")
        require(dispatch(CommandId.LEARNING_ABORT_CHAIN, context).status is CommandStatus.ERROR,
                "A repeated stale abort mutated the new session.")
        require(db.load_training_checkpoint(a.chain_id)[0] == new
                and db.load_training_checkpoint(b.chain_id) == other, "Repeat request changed a checkpoint.")
        outcomes = db.training_session_outcomes(chain_id=a.chain_id)
        attempts = db.training_attempts()
        require(len(outcomes) == 1 and outcomes[0].outcome == "aborted" and len(attempts) == 2
                and {attempt.status for attempt in attempts} == {AttemptStatus.SOLVED, AttemptStatus.ABANDONED}
                and not searches, "Abort history lost its graded attempt or duplicated records.")
        checks.extend(("A gets a fresh session and B remains unchanged", "Stale retry is rejected without mutation",
                       "There is exactly one aborted session, one previous graded attempt and one ungraded attempt"))
        restart_preview = dispatch(CommandId.LEARNING_RESTART_CHAIN, CommandContext(entity_id=a.chain_id))
        confirmation = restart_preview.confirmation
        require(restart_preview.status is CommandStatus.NEEDS_CONFIRMATION
                and confirmation.target_session_id == new.session_id, "Restart preview did not bind A's new active identity.")
        result = dispatch(CommandId.LEARNING_RESTART_CHAIN, CommandContext(
            entity_id=a.chain_id, session_id=confirmation.target_session_id,
            expected_revision=confirmation.target_revision, confirmed=True,
        ))
        replaced, revision, _ = db.load_training_checkpoint(a.chain_id)
        require(result.status is CommandStatus.OK and replaced.session_id != new.session_id
                and revision == confirmation.target_revision + 1 and db.load_training_checkpoint(b.chain_id) == other,
                "Direct atomic replacement failed or changed the independent chain.")
        require(len(db.training_session_outcomes(chain_id=a.chain_id)) == 2
                and sum(attempt.status is AttemptStatus.SOLVED for attempt in db.training_attempts()) == 1,
                "Direct restart duplicated a previously graded attempt.")
        checks.append("Restart of an active A replaces the checkpoint and writes its terminal history atomically")
        evidence["input"] = {"old_a": old.session_id, "independent_b": other[0].session_id}
        evidence["output"] = {"new_a": new.session_id, "direct_restart": replaced.session_id,
                              "attempt_ids": [attempt.attempt_id for attempt in db.training_attempts()]}
        evidence["executed"] = ["persist two active chains with previous grade for A", "preview and confirm A abort",
                                "inject stale callback into empty slot", "restart A through ApplicationBus",
                                "retry original abort and inspect independent B and history"]


def study_pv_identity(directory, config, _pack, evidence, searches):
    from chess_and_chains.chess.studies import StudyGame
    from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
    from chess_and_chains.storage.studies import StudyConflict

    evidence["layer"] = "headless_real_uci_and_study_repository"
    evidence["data"] = "two legal knight move orders to the same mate-in-one position"
    fen = "7k/8/6K1/8/5Q2/8/8/NN6 w - - 0 1"
    paths = (
        PositionPath(fen, moves("a1c2", "h8g8", "b1a3", "g8h8")),
        PositionPath(fen, moves("b1a3", "h8g8", "a1c2", "g8h8")),
    )
    evidence["input"] = {"path_ids": [path.fingerprint for path in paths], "engine": config.session_reference()}
    checks = evidence["assertions"]

    with closing(Database.open(directory / "study.sqlite")) as db:
        study, ids = db.studies.create_from_import("Two paths", tuple(StudyGame.from_path(path) for path in paths))
        first, second = (db.studies.load_game(identity) for identity in ids)
        nodes = first.mainline()[-1], second.mainline()[-1]
        resolved = first.path(nodes[0].node_id), second.path(nodes[1].node_id)
        require(to_fen(resolved[0].replay().state) == to_fen(resolved[1].replay().state)
                and resolved[0].fingerprint != resolved[1].fingerprint and nodes[0].node_id != nodes[1].node_id,
                "Distinct study nodes or paths collapsed to a board identity.")
        checks.append("Two persisted nodes share one FEN but retain distinct move-history identities")

        service = AnalysisService(config, engine_id=config.session_reference(), cache_path=directory / "node-cache.sqlite")
        requests = tuple(AnalysisRequest(str(uuid4()), path.initial_fen, path.moves, movetime_ms=120,
                                         multipv=1) for path in resolved)
        report_a = run_analysis(service, requests[0])
        count_a = len(searches)
        report_b = run_analysis(service, requests[1])
        count_b = len(searches)
        require(count_a > 0 and count_b > count_a and not report_b.results[0].cached,
                "Second history incorrectly reused the first path cache.")
        cached = run_analysis(service, replace(requests[0], job_id=str(uuid4())))
        require(cached.results[0].cached and len(searches) == count_b, "Exact path cache missed.")
        saved = db.studies.save_analysis(first, nodes[0].node_id, report_a)
        db.studies.save_analysis(second, nodes[1].node_id, report_b)
        checks.append("Unique paths search separately, then an exact same-path cache query starts zero UCI searches")

        accepted, pv_node = first.insert_line(nodes[0].node_id, saved.result.lines[0].moves)
        updated = db.studies.save_game(study, accepted, pv_node)
        try:
            db.studies.save_game(study, first, nodes[0].node_id)
        except StudyConflict:
            pass
        else:
            raise RuntimeError("An obsolete revision overwrote the accepted PV.")
        entry = db.studies.load_game(first.game_id)
        require(entry.path(pv_node).moves == (*resolved[0].moves, *saved.result.lines[0].moves)
                and db.studies.analyses(entry, nodes[0].node_id)[0].run_id == saved.run_id,
                "Accepted PV changed original node analysis or did not survive reload.")
        exercise = position_mate_exercise(
            entry.path(nodes[0].node_id), ExerciseSource("study", first.game_id, nodes[0].node_id, updated.revision),
        )
        require(exercise is not None, "The source node lacks the expected mate proof.")
        saved_exercise = db.save_personal_exercise(exercise)
        require(saved_exercise.source == exercise.source and saved_exercise.history == resolved[0].moves,
                "Exercise lost the analysed study history or source revision.")
        checks.extend(("PV acceptance persists with stable original node and evidence",
                       "Stale revision cannot overwrite the PV, and a derived exercise retains the source revision"))
        evidence["output"] = {"study_id": study.study_id, "node_ids": [node.node_id for node in nodes],
                              "accepted_pv_node": pv_node, "exercise_id": saved_exercise.exercise_id,
                              "source_revision": updated.revision}
        evidence["searches_by_step"] = {"first_history": count_a, "second_history": count_b - count_a, "exact_hit": 0}
        evidence["executed"] = ["persist two histories", "analyse both nodes with real UCI", "repeat exact cache query",
                                "accept PV with CAS then retry stale revision", "derive and persist exercise"]


def library_source_lifetime(directory, _config, _pack, evidence, searches):
    from chess_and_chains.application.library import LibraryAction
    from chess_and_chains.chess.positions import PositionDraft
    from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
    from chess_and_chains.puzzles.training import AttemptStatus, TrainingAttempt
    from chess_and_chains.ui.library_dialog import UnifiedLibraryDialog

    evidence["layer"] = "native_tk_application_and_storage"
    evidence["data"] = "four local metadata types, same-name position and study, derived exercise and solved attempt"
    checks = evidence["assertions"]
    with native_app(directory / "profile") as app:
        db = app.db
        fen = "7k/8/6K1/8/5Q2/8/8/8 w - - 0 1"
        study, ids = db.studies.create_from_import("Shared name", parse_study_pgn(f'[SetUp "1"]\n[FEN "{fen}"]\n\n*').games)
        pos = db.save_position(PositionDraft.from_fen(fen), title="Shared name")
        rep = db.repertoires.create("Repertoire", Color.WHITE)
        game_id = db.save_game(ChessGame(), mode="human-vs-human")
        source = db.studies.load_game(ids[0])
        exercise = position_mate_exercise(
            source.path(source.root.node_id), ExerciseSource("study", source.game_id, source.root.node_id, study.revision),
        )
        require(exercise is not None, "Expected a proven exercise from source study.")
        saved = db.save_personal_exercise(exercise)
        key = PuzzleKey.personal(saved.exercise_id, saved.revision)
        attempt = TrainingAttempt("source-deletion", key, WHEN, AttemptStatus.SOLVED)
        db.record_training_attempt(attempt)
        evidence["input"] = {"study": study.study_id, "position": pos.position_id, "game": game_id,
                             "repertoire": rep.metadata.repertoire_id, "exercise": str(key)}

        dlg = UnifiedLibraryDialog(app)
        require(dlg.page.total_count == 4, "Unified Library missed one of the four standard types.")
        dlg.query_var.set("shared name")
        dlg._refresh()
        require(set(dlg.tree.get_children()) == {f"study:{study.study_id}", f"position:{pos.position_id}"},
                "Same-named sources lost their independent identities.")
        dlg.tree.selection_set(f"study:{study.study_id}")
        dlg.tree.focus(f"study:{study.study_id}")
        with patch("chess_and_chains.ui.library_dialog.simpledialog.askstring", side_effect=("Shared name", "updated")):
            dlg._act(LibraryAction.EDIT_METADATA)
        new = db.studies.get(study.study_id)
        require(new.description == "updated" and new.revision == study.revision + 1
                and dlg.tree.selection() == (f"study:{study.study_id}",)
                and dlg.tree.focus() == f"study:{study.study_id}", "Edit changed the wrong entry or lost its selection.")
        checks.append("Native filtered selection updates the exact original, retaining its keyboard target and revision")
        db.studies.update(new, description="external change")
        with patch("chess_and_chains.ui.library_dialog.messagebox.askyesno", return_value=True):
            dlg._act(LibraryAction.DELETE)
        require(db.studies.get(study.study_id).description == "external change"
                and "changed" in dlg.status.cget("text"), "Stale native selection bypassed CAS.")
        checks.append("An intervening external edit blocks deletion and keeps the original data")

        dlg._refresh()
        dlg.tree.selection_set(f"study:{study.study_id}")
        with patch("chess_and_chains.ui.library_dialog.messagebox.askyesno", return_value=True):
            dlg._act(LibraryAction.DELETE)
        require(dlg.tree.get_children() == (f"position:{pos.position_id}",)
                and not db.studies.summaries()
                and db.personal_exercise(key).exercise == saved and db.training_attempts() == (attempt,)
                and not searches, "Source deletion altered personal attempt history or triggered an engine search.")
        checks.append("Deleting only the confirmed source retains the personal revision, attempts and same-name position")
        dlg.window.destroy()
        evidence["output"] = {"deleted_study": study.study_id, "surviving_exercise": str(key),
                              "surviving_attempt": attempt.attempt_id}
        evidence["executed"] = ["populate four native library kinds and select filtered study",
                                "edit metadata and verify selection", "detect stale delete",
                                "refresh, explicitly delete source and verify surviving history"]


def historical_recommendation(directory, _config, pack, evidence, searches):
    from zoneinfo import ZoneInfo

    from chess_and_chains.application.learning import adaptive_queue
    from chess_and_chains.application.learning_analytics import (
        LearningFilter, cohort_weakness_profile, compare_custom_periods, compare_learning_periods,
    )
    from chess_and_chains.puzzles.training import AttemptStatus, PuzzleSource, TrainingAttempt
    from chess_and_chains.storage.database import ChainSessionOutcome

    evidence["layer"] = "headless_storage_statistics_and_real_catalogue"
    evidence["data"] = "synthetic historical attempts and outcomes, real local catalogue"
    packs = copy_catalogue(pack, directory)
    catalogue = packs.open_catalog(PACK_ID).catalog
    selected = catalogue.select(theme="fork", minimum=1000, maximum=1399)
    personal = PuzzleKey.personal("a" * 64, 1)
    base = datetime(2026, 10, 27, 12, tzinfo=ZoneInfo("Europe/Berlin"))
    history = [
        TrainingAttempt(f"catalogue-{i}", PuzzleKey(PACK_ID, selected[i].puzzle_id),
                        base - timedelta(days=8), AttemptStatus.REVEALED, themes=("fork",), rating=selected[i].rating)
        for i in range(10)
    ]
    history.extend((
        TrainingAttempt("repeat", history[0].key, base - timedelta(days=1), AttemptStatus.SOLVED,
                        themes=("fork",), rating=history[0].rating),
        TrainingAttempt("personal", personal, base - timedelta(days=1), AttemptStatus.SOLVED, themes=("fork",)),
        TrainingAttempt("legacy", PuzzleKey("historical", "unknown"), base - timedelta(days=1),
                        AttemptStatus.SOLVED),
    ))
    ended_before = (base - timedelta(days=8)).isoformat()
    ended_current = (base - timedelta(days=1)).isoformat()
    outcomes = (ChainSessionOutcome("prior", "chain", "completed_passed", ended_before, 1),
                ChainSessionOutcome("current", "chain", "completed_not_passed", ended_current, 1),
                ChainSessionOutcome("aborted", "chain", "aborted", ended_current, 0))
    checks = evidence["assertions"]
    with closing(Database.open(directory / "analytics.sqlite")) as db:
        for attempt in history:
            db.record_training_attempt(attempt)
        replay = db.training_attempts()
        require(replay == tuple(history) and replay[-2].rating is None and replay[-1].themes is None,
                "Historical missing metadata or personal rating was rewritten.")
        current_start = base.replace(hour=0) - timedelta(days=7)
        current_end = base.replace(hour=0)
        filt = LearningFilter(source=PuzzleSource.CATALOG, pack_id=PACK_ID, maximum_rating=1399,
                              start=current_start)
        comparison = compare_custom_periods(replay, previous_start=current_start - timedelta(days=7),
                                            current_start=current_start, current_end=current_end,
                                            learning_filter=filt, outcomes=(*outcomes, outcomes[-1]))
        require(comparison.current.performance.first_tasks == 0
                and comparison.current.performance.first_clean_rate is None
                and comparison.current.performance.repeat_solve_rate == 1.0
                and sum(point.performance.first_tasks for point in comparison.daily) == 0
                and comparison.current_chains.aborted == 1 and comparison.current_chains.completed_not_passed == 1
                and comparison.previous_chains.completed_passed == 1,
                "Custom period, first/repeat status or unique outcomes differ from expected.")
        checks.append("Filtered daily history preserves a repeat across the DST boundary, missing denominators and unique outcomes")
        for days, first_tasks in ((7, 2), (30, 12), (90, 12)):
            selected_period = compare_learning_periods(replay, as_of=base, days=days)
            require(selected_period.current.performance.first_tasks == first_tasks
                    and len(selected_period.daily) == days, f"Unexpected {days}-day historical result.")
        checks.append("7/30/90 complete UTC day windows match defined denominators")
        cohorts = cohort_weakness_profile(replay)
        catalogue_cohort = next(row for row in cohorts if row.cohort.pack_id == PACK_ID)
        personal_cohort = next(row for row in cohorts if row.cohort.source is PuzzleSource.PERSONAL)
        require(catalogue_cohort.weakness.priority == "high" and personal_cohort.cohort.rating_band == "unrated"
                and personal_cohort.weakness.priority == "insufficient-data", "Cohort assignment differs.")
        options = dict(as_of=base, pack_ids=(PACK_ID,), include_personal=False, minimum_rating=1000,
                       maximum_rating=1399, seed=10, limit=5, weakness_only=True)
        resolver = TrainingCatalog(db, packs)
        queue = adaptive_queue(resolver, **options)
        require(queue == adaptive_queue(resolver, **options) and len(queue.items) == 5
                and all(item.reason == "weak-theme" and item.key.pack_id == PACK_ID for item in queue.items),
                "Adaptive selection did not consistently apply the measured weakness.")
        resolved = resolver.resolve(tuple(item.key for item in queue.items))
        require(all("fork" in task.puzzle.themes and 1000 <= task.puzzle.rating <= 1399
                    for task in resolved.values()) and not searches, "Adaptive selection violated the measured filter.")
        checks.append("Real adaptive queue deterministically recommends only the high-priority pack/rating/theme cohort")
        evidence["input"] = {"attempt_ids": [attempt.attempt_id for attempt in history],
                             "outcome_ids": [item.session_id for item in outcomes]}
        evidence["output"] = {"queue": [str(item.key) for item in queue.items], "rating": "1000–1399"}
        evidence["executed"] = ["persist mixed history and missing metadata", "assert custom and UTC windows",
                                "compare rated and unrated cohort", "resolve the actual recommended catalogue IDs"]


def migrate_and_restore(directory, _config, pack, evidence, searches):
    from chess_and_chains.chess.positions import PositionDraft
    from chess_and_chains.puzzles.personal import ExerciseSource, position_mate_exercise
    from chess_and_chains.storage.backup_bundle import restore_backup, write_backup
    from chess_and_chains.storage.database import SCHEMA_VERSION

    evidence["layer"] = "headless_migration_backup_and_real_catalogue"
    evidence["data"] = "generated V14 mixed profile and real local catalogue"
    source = DataLayout(directory / "source")
    pack_library = copy_catalogue(pack, source.root)
    cat = pack_library.open_catalog(PACK_ID).catalog
    cat_key = PuzzleKey(PACK_ID, cat.select().ids[0])
    checks = evidence["assertions"]
    with closing(Database.open(source.database)) as db:
        fen = "7k/8/6K1/8/5Q2/8/8/8 w - - 0 1"
        position = db.save_position(PositionDraft.from_fen(fen), title="Legacy position")
        study, ids = db.studies.create_from_import("Legacy study", parse_study_pgn(
            f'[SetUp "1"]\n[FEN "{fen}"]\n\n{{[%csl Gf4] Legacy}} *',
        ).games)
        stored_game = db.studies.load_game(ids[0])
        personal = db.save_personal_exercise(position_mate_exercise(
            stored_game.path(stored_game.root.node_id),
            ExerciseSource("study", stored_game.game_id, stored_game.root.node_id, study.revision),
        ))
        key = PuzzleKey.personal(personal.exercise_id, personal.revision)
        rep = db.repertoires.create("Legacy repertoire", Color.WHITE)
        rep, _ = rep.add_move(ChessGame().state, Move.from_uci("e2e4"))
        rep = db.repertoires.save(rep)
        chain = TrainingChain("legacy-mixed", "Legacy", "Restore", (key, cat_key), kind=ChainKind.MIXED)
        catalog = TrainingCatalog(db, pack_library).resolve(chain.tasks)
        db.save_training_chain(chain, catalog)
        run = chain.open(catalog)
        for index in range(2):
            run.start_next(WHEN + timedelta(seconds=index * 2))
            while run.current.expected_move is not None:
                run.current.submit(run.current.expected_move)
            run.finish_current(WHEN + timedelta(seconds=index * 2 + 1))
        cp = run.checkpoint()
        db.save_training_checkpoint(cp, expected_revision=0, hint_stage=0, catalog=catalog)
        attempts = db.training_attempts()
        # V15 added only this table and its index. Legacy completion rows already exist.
        db._conn.execute("DROP TABLE training_session_outcomes")
        db._conn.execute("PRAGMA user_version=14")

    with closing(Database.open(source.database)) as db:
        require(db._conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 15
                and db.migration_backup is not None, "V14 migration or pre-migration backup missing.")
        outcome, = db.training_session_outcomes()
        require(outcome.session_id == cp.session_id and outcome.outcome == "completed_passed"
                and outcome.started_utc is None, "Legacy completion identity or unknown fields changed.")
        checks.append("Real migration backfills legacy identifier and leaves unknown metadata unknown")
    backup = directory / "mix.zip"
    write_backup(source, backup)
    target = DataLayout(directory / "target")
    restored = restore_backup(target, backup)
    require(restored.missing_packs == (PACK_ID,), "Restore did not report the missing original catalogue.")
    with closing(Database.open(target.database)) as db:
        require(db.load_position(position.position_id) == position
                and db.studies.load_game(ids[0]) == stored_game
                and db.repertoires.load(rep.metadata.repertoire_id).edges == rep.edges
                and db.training_attempts() == attempts and db.training_session_outcomes() == (outcome,)
                and db.load_training_checkpoint(chain.chain_id)[0] == cp,
                "Restore changed state, annotations, repertoire or history.")
        solved = PuzzleSession(db.personal_exercise(key).exercise)
        solved.submit(solved.expected_move)
        require(solved.solved, "Personal exercise cannot be solved without its external catalogue.")
        checks.append("Missing pack is explicit and all persisted entities retain their semantics")
        checks.append("Exact personal exercise revision remains playable offline before reinstall")
        target_library = copy_catalogue(pack, target.root)
        installed = target_library.open_catalog(PACK_ID)
        require(installed.manifest.sha256 == PAYLOAD_SHA
                and TrainingCatalog(db, target_library).resolve(chain.tasks)[cat_key].key == cat_key
                and not searches, "Restored catalogue or its task identity changed.")
        checks.append("Reinstalled verified catalogue rebinds the exact task ID with zero UCI searches")
        evidence["input"] = {"schema": 14, "study": study.study_id, "position": position.position_id,
                             "repertoire": rep.metadata.repertoire_id, "session": cp.session_id}
        evidence["output"] = {"schema": 15, "restored_exercise": str(key), "restored_catalogue_task": str(cat_key)}
        evidence["executed"] = ["create representative legacy data and migrate", "write portable backup",
                                "restore into fresh profile without pack", "compare data and solve personal exercise",
                                "restore real catalogue and resolve unchanged task key"]


def position_intents(directory, config, _pack, evidence, searches):
    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.chess.positions import PositionDraft, PositionIntent
    from chess_and_chains.ui.study_dialog import StudyDialog
    from glide_shell import modal_session

    evidence["layer"] = "native_tk_application_and_real_uci"
    evidence["data"] = "incomplete synthetic draft to legal mate position with approved Stockfish"
    checks = evidence["assertions"]
    profile = DataLayout(directory / "profile")
    copy_registry(directory.parent / "registry.sqlite", profile.engine_registry)
    fen = "7k/8/6K1/8/5Q2/8/8/8 w - - 0 1"
    with native_app(profile.root) as app:
        app._store_settings(engine_profile_id=config.registry_reference.split(":")[1])
        app._play_move(Move.from_uci("e2e4"))
        active = app.game
        invalid = app.db.save_position(PositionDraft.empty(), title="Draft")
        try:
            invalid.draft.launch(PositionIntent.ANALYZE, source_id=invalid.position_id,
                                 source_revision=invalid.revision)
        except ValueError:
            pass
        else:
            raise RuntimeError("Incomplete draft produced an analysis request.")
        require(not searches and app.game is active, "Incomplete draft affected Play or started analysis.")
        valid = app.db.save_position(PositionDraft.from_fen(fen), title="Legal Draft", existing=invalid)
        require(valid.position_id == invalid.position_id and valid.revision == invalid.revision + 1,
                "Completing the draft changed its identity or lost its revision.")
        checks.append("Invalid draft never reaches UCI, and validation/save advances the same entity")
        dispatch = app.command_bus.dispatch

        def launch(intent, entry=valid):
            payload = {"request": entry.draft.launch(intent, source_id=entry.position_id,
                                                     source_revision=entry.revision)}
            return dispatch(CommandId.POSITION_LAUNCH, CommandContext(), payload)

        target = app.db.studies.create("Position transfer")
        init_study = StudyDialog.__init__
        wait_modal = modal_session.wait_modal
        failures = []

        def build_study(dialog, *args, **kwargs):
            init_study(dialog, *args, **kwargs)

            def accept():
                try:
                    dialog._accept_incoming()
                except Exception as error:
                    failures.append(error)
                finally:
                    dialog.window.destroy()

            app.scope.after(10, accept)

        with patch.object(StudyDialog, "__init__", build_study):
            added = launch(PositionIntent.ADD_TO_STUDY)
        require(added.status is CommandStatus.OK and not failures, "Native Study did not accept the incoming position.")
        study_game, = app.db.studies.games(target.study_id)
        require(app.db.studies.load_game(study_game.game_id).initial_fen == fen and app.game is active,
                "Study transition changed the active game or used another position.")

        analysed = []

        def inspect_analysis(root, window, *args, **kwargs):
            job = app._analysis_dialog_job
            if job is None:
                return wait_modal(root, window, *args, **kwargs)
            deadline = perf_counter() + 15

            def finish():
                progress = job.progress()
                if progress.status.value == "running" and perf_counter() < deadline:
                    app.scope.after(30, finish)
                else:
                    analysed.append(progress)
                    window.destroy()

            app.scope.after(20, finish)
            return wait_modal(root, window, *args, **kwargs)

        with patch.object(modal_session, "wait_modal", inspect_analysis):
            analysed_status = launch(PositionIntent.ANALYZE)
        require(analysed_status.status is CommandStatus.OK and len(analysed) == 1
                and analysed[0].status.value == "completed" and analysed[0].results[0].fen == fen
                and app.game is active and searches, "Analysis did not use the saved draft's FEN.")
        checks.append("Study and real analysis use the same saved draft and leave Play intact")

        newest = app.db.save_position(valid.draft, title="Edited elsewhere", existing=valid)
        stale = launch(PositionIntent.PLAY)
        require(stale.status is CommandStatus.ERROR and app.game is active, "Stale confirmation reached Play.")
        with patch.object(app, "_choose_item", side_effect=(0, 0)), patch(
            "chess_and_chains.ui.app.messagebox.askyesnocancel", return_value=None,
        ):
            cancelled = launch(PositionIntent.PLAY, newest)
        require(cancelled.status is CommandStatus.BLOCKED and app.game is active,
                "Cancelling Play changed the active game or returned OK.")
        with patch.object(app, "_choose_item", side_effect=(0, 0)), patch(
            "chess_and_chains.ui.app.messagebox.askyesnocancel", return_value=False,
        ):
            confirmed = launch(PositionIntent.PLAY, newest)
        require(confirmed.status is CommandStatus.OK and app.game is not active and to_fen(app.game.state) == fen,
                "Explicit Play accepted a different position.")
        checks.append("Stale and cancelled Play preserve the original game; explicit acceptance plays the saved FEN")
        evidence["input"] = {"draft_id": invalid.position_id, "empty_revision": invalid.revision}
        evidence["output"] = {"latest_revision": newest.revision, "study_game": study_game.game_id,
                              "analysis_id": analysed[0].job_id, "play_fen": fen}
        evidence["executed"] = ["validate and save the same draft", "accept its Study handoff in Tk",
                                "complete real modal analysis", "simulate stale and cancelled handoff",
                                "make explicit Play choices using controlled dialog responses"]


def recovery_barriers(directory, config, _pack, evidence, searches):
    from threading import Event

    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.chess.positions import PositionDraft
    from chess_and_chains.engines.analysis import JobStatus
    from chess_and_chains.storage import StorageError
    from chess_and_chains.storage.backup_bundle import restore_backup
    from glide_shell import modal_session

    evidence["layer"] = "native_application_recovery_real_uci_and_backup"
    evidence["data"] = "real local engine with controlled late UCI search, bad PGN and bad ZIP fixtures"
    profile = DataLayout(directory / "profile")
    copy_registry(directory.parent / "registry.sqlite", profile.engine_registry)
    checks = evidence["assertions"]
    with native_app(profile.root) as app:
        dispatch = app.command_bus.dispatch
        require(dispatch(CommandId.ANALYSIS_START, CommandContext()).status is CommandStatus.BLOCKED,
                "Unselected engine unexpectedly available.")
        app._store_settings(engine_profile_id=config.registry_reference.split(":")[1])
        pos = app.db.save_position(PositionDraft.from_fen(START), title="Before")
        updated = app.db.save_position(pos.draft, title="Authoritative", existing=pos)
        stale = dispatch(CommandId.POSITION_OPEN_EDITOR, CommandContext(entity_id=pos.position_id,
                                                                        expected_revision=pos.revision))
        bad_import = dispatch(CommandId.STUDY_IMPORT, CommandContext(), {"pgn_text": "1. e9 *"})
        require(stale.status is CommandStatus.ERROR and bad_import.status is CommandStatus.BLOCKED
                and app.db.load_position(pos.position_id) == updated and not app.db.studies.summaries(),
                "CAS conflict or illegal PGN changed authoritative records.")
        checks.append("Missing engine, stale editor and malformed PGN are explicit and have no partial mutation")
        source_id = app.db.save_game(ChessGame(), mode="human-vs-human")
        allow = Event()
        search_started = Event()
        send = UCIEngine._send

        def late_search(engine, command):
            if command.startswith("go "):
                search_started.set()
                if not allow.wait(15):
                    raise RuntimeError("Cancel stimulus did not reach the active analysis.")
            return send(engine, command)

        wait_modal = modal_session.wait_modal
        jobs = []
        cancels = []

        def cancel_inside(root, window, *args, **kwargs):
            jobs.append(app._analysis_dialog_job)
            deadline = perf_counter() + 15

            def cancel_when_started():
                if not search_started.is_set() and perf_counter() < deadline:
                    app.scope.after(20, cancel_when_started)
                    return
                try:
                    cancels.append(dispatch(CommandId.ANALYSIS_CANCEL, CommandContext()))
                finally:
                    allow.set()
                    window.destroy()

            app.scope.after(20, cancel_when_started)
            return wait_modal(root, window, *args, **kwargs)

        with patch.object(UCIEngine, "_send", late_search), patch.object(modal_session, "wait_modal", cancel_inside):
            result = dispatch(CommandId.ANALYSIS_START, CommandContext(), {"source_game_id": source_id})
            require(result.status is CommandStatus.OK and search_started.is_set() and len(cancels) == 1
                    and cancels[0].status is CommandStatus.OK, "Native cancel missed the ongoing analysis.")
            require(jobs[0].wait(15) and jobs[0].progress().status is JobStatus.CANCELLED
                    and not app.db.analysis_reports(), "Cancelled late search attached results to the saved game.")
        checks.append("Cancel reaches the real worker, and its delayed result cannot create an analysis record")
    corrupt = directory / "broken.zip"
    corrupt.write_bytes(b"invalid archive")
    try:
        restore_backup(profile, corrupt)
    except StorageError:
        pass
    else:
        raise RuntimeError("Corrupt restore input was accepted.")
    with closing(Database.open(profile.database)) as db:
        require(db.load_position(pos.position_id) == updated and len(db.game_summaries()) == 1
                and not db.studies.summaries() and not db.analysis_reports(),
                "Restore failure modified the profile or failed to release its lock.")
    checks.append("Corrupt restore fails and the original persistent profile reopens unchanged")
    evidence["input"] = {"source_id": source_id, "position_id": pos.position_id, "stale_revision": pos.revision}
    evidence["output"] = {"preserved_revision": updated.revision, "archived_analysis_count": 0}
    evidence["executed"] = ["check unavailable engine, stale editor and invalid import",
                            "start real analysis, gate a UCI search, cancel and release late result",
                            "close app, reject malformed backup and reopen original profile"]


def connected_product_loop(directory, config, pack, evidence, searches):
    from chess_and_chains.application.commands import CommandContext, CommandId, CommandStatus
    from chess_and_chains.application.learning import adaptive_queue
    from chess_and_chains.application.viewmodels import build_dashboard_view
    from chess_and_chains.chess.studies import StudyGame

    evidence["layer"] = "native_tk_application_real_uci_and_headless_projection"
    evidence["data"] = "one natively played archive, real Stockfish, one validated exercise through review"
    profile = DataLayout(directory / "profile")
    copy_registry(directory.parent / "registry.sqlite", profile.engine_registry)
    checks = evidence["assertions"]
    with native_app(profile.root) as app:
        for move in moves("f2f3", "e7e5", "g2g4", "d8h4"):
            app._play_move(move)
        saved = app.command_bus.dispatch(CommandId.PLAY_SAVE, CommandContext())
        require(saved.status is CommandStatus.OK, "Native game save failed.")
        archive_id = saved.data
    analysis = {"assertions": []}
    archived_analysis(directory, config, pack, analysis, searches, database_path=profile.database, archive_id=archive_id)
    require(analysis["output"]["game_id"] == archive_id, "Analysis did not use the previously played archive.")
    checks.append("Native Play and real Analyze use the same archived ID and complete move history")
    key = PuzzleKey.personal(analysis["output"]["exercise_id"], analysis["output"]["revision"])
    with native_app(profile.root) as app:
        db = app.db
        entry = db.personal_exercise(key)
        require(entry.exercise.source_game_id == archive_id, "Understanding is unlinked from the archived game.")
        path = PositionPath(entry.exercise.initial_fen, entry.exercise.history)
        study, games = db.studies.create_from_import(
            "Understand the critical move", (StudyGame.from_path(path, (("Event", f"Archive #{archive_id}"),)),),
        )
        require(db.studies.load_game(games[0]).path(db.studies.load_game(games[0]).mainline()[-1].node_id) == path,
                "Study lost the exact critical path from the analysed exercise.")
        chain = TrainingChain("original-product-loop", "Product loop", "Train the critical move",
                              (key,), kind=ChainKind.PERSONAL)
        catalog = TrainingCatalog(db, app._pack_library)
        db.save_training_chain(chain, catalog.resolve(chain.tasks))
        started = app.command_bus.dispatch(CommandId.LEARNING_OPEN_CHAIN, CommandContext(entity_id=chain.chain_id))
        require(started.status is CommandStatus.OK, f"Product chain did not start: {started.error}.")
        while app.puzzle.expected_move is not None:
            app._puzzle_move(app.puzzle.expected_move)
        attempt, = db.training_attempts()
        cp = db.load_training_checkpoint(chain.chain_id)[0]
        require(attempt.key == key and cp.attempts == (attempt,) and cp.active is None,
                "Native training did not grade exactly the archive-derived personal task.")
        checks.append("Study retains the candidate path; native training grades the same exercise revision once")
    searches_before_review = len(searches)
    with native_app(profile.root) as app:
        db = app.db
        require(db.load_game(archive_id).moves == moves("f2f3", "e7e5", "g2g4", "d8h4")
                and db.personal_exercise(key).exercise == entry.exercise
                and db.load_training_checkpoint(chain.chain_id)[0].session_id == cp.session_id,
                "Close/reopen changed the archive, exercise or training identity.")
        when = attempt.recorded_at + timedelta(days=7)
        dashboard = build_dashboard_view(db, as_of=when, available_keys={key})
        queue = adaptive_queue(TrainingCatalog(db, app._pack_library), as_of=when, pack_ids=(),
                               review_only=True, limit=1)
        require(dashboard.learning.overall.solved == 1 and dashboard.due_review_count == 1
                and queue.items[0].key == key and queue.items[0].reason == "due",
                "Review and Apply recommendation lost the graded exercise identity.")
        practice = PuzzleSession(db.personal_exercise(queue.items[0].key).exercise)
        while practice.expected_move is not None:
            practice.submit(practice.expected_move)
        require(practice.solved and len(searches) == searches_before_review,
                "Reapplying the recommended exercise started an unexpected engine search.")
    checks.append("After reopen, Dashboard and adaptive recommendation point to the identical offline exercise")
    evidence["input"] = {"archive_id": archive_id}
    evidence["output"] = {"report_id": analysis["output"]["report_id"], "study_id": study.study_id,
                          "session_id": cp.session_id, "exercise": str(key), "attempt": attempt.attempt_id}
    evidence["searches_by_step"] = {"analysis_and_validation": searches_before_review, "review_and_apply": 0}
    evidence["executed"] = ["play and save one archive through the native app", "analyse and validate its critical position",
                            "persist study from that result path", "train the same revision via CommandBus and puzzle board",
                            "close/reopen and consume Dashboard and adaptive queue", "apply recommended exercise offline"]


SCENARIOS = {
    "E2E-VII01": dashboard_resources,
    "E2E-VII02": timed_bot_navigation,
    "E2E-VII03": archived_analysis,
    "E2E-VII04": position_intents,
    "E2E-VII05": study_roundtrip,
    "E2E-VII06": study_pv_identity,
    "E2E-VII07": repertoire_transposition,
    "E2E-VII08": endgame_evidence,
    "E2E-VII09": mixed_sources,
    "E2E-VII10": chain_prerequisite,
    "E2E-VII11": independent_chains,
    "E2E-VII12": historical_recommendation,
    "E2E-VII13": library_source_lifetime,
    "E2E-VII14": migrate_and_restore,
    "E2E-VII15": recovery_barriers,
    "E2E-VII16": connected_product_loop,
}


def verify(registry: Path, engine_id: str, pack_dir: Path, selected: tuple[str, ...]) -> dict:
    offline()
    report = {"scope": "original_f26_3", "network_denied": True, "acceptance_selection": list(selected), "scenarios": []}
    with TemporaryDirectory() as scratch:
        directory = Path(scratch)
        copy_registry(registry, directory / "registry.sqlite")
        config = EngineRegistry(directory / "registry.sqlite").verified_configuration(engine_id)
        require(not config.is_mock and config.provenance.binary_sha256 == ENGINE_HASH,
                "Stockfish 19 identity does not match the approved local artifact.")
        # Verify the original payload by digest without writing an index into the source profile.
        from verify_integration_gate import sha
        payload_sha = sha(pack_dir / PACK_ID / "puzzles.jsonl")
        require(payload_sha == PAYLOAD_SHA, "Lichess package identity does not match the approved local artifact.")
        report["artifacts"] = {"engine_sha256": ENGINE_HASH, "catalog_sha256": payload_sha}
        original_send = UCIEngine._send

        for scenario in selected:
            evidence = {"id": scenario, "expected": EXPECTED[scenario], "assertions": [], "executed": [],
                        "input": {}, "output": {}, "searches": 0, "result": "OPEN", "exit": 2, "seconds": 0}
            report["scenarios"].append(evidence)
            handler = SCENARIOS.get(scenario)
            if handler is None:
                evidence["reason"] = "Original workflow still lacks a continuous executable proof."
                continue
            started = perf_counter()
            location = directory / scenario
            location.mkdir()
            searches: list[str] = []

            def record(engine, command):
                if command.startswith("go "):
                    searches.append(command)
                return original_send(engine, command)

            try:
                with patch.object(UCIEngine, "_send", record):
                    handler(location, config, pack_dir, evidence, searches)
                evidence.update(result="PASS", exit=0)
            except Exception:
                evidence.update(result="FAIL", exit=1, error=traceback.format_exc())
            finally:
                evidence.update(searches=len(searches), seconds=round(perf_counter() - started, 3))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--engine-id", required=True)
    parser.add_argument("--pack-dir", type=Path, required=True)
    parser.add_argument("--scenario", choices=tuple(EXPECTED), action="append",
                        help="Run only the selected scenario for targeted verification")
    args = parser.parse_args()
    report = verify(args.registry, args.engine_id, args.pack_dir, tuple(dict.fromkeys(args.scenario or EXPECTED)))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return max(record["exit"] for record in report["scenarios"])


if __name__ == "__main__":
    raise SystemExit(main())
