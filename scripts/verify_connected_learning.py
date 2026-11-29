"""Exercise Connected Learning against locally approved offline artifacts.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from shutil import copytree
import json
import socket
import sqlite3
from contextlib import closing
from tempfile import TemporaryDirectory
from statistics import median
from time import perf_counter
from unittest.mock import patch

from chess_and_chains.application.learning import TrainingCatalog, adaptive_queue
from chess_and_chains.application.learning_analytics import learning_history, learning_statistics, review_summary, weakness_profile
from chess_and_chains.chess import ChessGame, Move, parse_fen, to_fen
from chess_and_chains.engines.analysis import AnalysisMode, AnalysisRequest, AnalysisService, JobStatus, critical_moments
from chess_and_chains.engines.registry import EngineRegistry
from chess_and_chains.engines.uci import UCIEngine
from chess_and_chains.puzzles import PackLibrary, PuzzleSession
from chess_and_chains.puzzles.personal import ExerciseGoal
from chess_and_chains.puzzles.training import AttemptStatus, ChainKind, PuzzleKey, TrainingAttempt, TrainingChain
from chess_and_chains.storage import Database, DataLayout, Settings, save_settings
from chess_and_chains.storage.backup_bundle import restore_backup, write_backup
from verify_integration_gate import PACK_ID, check_existing_assets

ENGINE_HASH = "8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5"


def require(condition: bool, problem: str) -> None:
    if not condition:
        raise RuntimeError(problem)


def offline() -> None:
    with socket.socket() as conn:
        try:
            conn.connect(("127.0.0.1", 9))
        except PermissionError:
            return
    raise RuntimeError("The network sandbox must deny connection attempts.")


def run_analysis(service, request):
    job = service.start(request)
    require(job.wait(30), "Analysis timed out.")
    report = job.progress()
    require(report.status is JobStatus.COMPLETED, str(report.error))
    return report


def measure(action, *, repeats: int = 3):
    samples = []
    value = None
    for _ in range(repeats):
        started = perf_counter()
        value = action()
        samples.append(round((perf_counter() - started) * 1000, 2))
    return value, {"first_ms": samples[0], "median_ms": round(median(samples), 2), "max_ms": max(samples)}


def synthetic_benchmark(path: Path, now: datetime) -> dict:
    results = {}
    with Database.open(path) as database:
        for count in (100, 1000, 10_000):
            old = 0 if count == 100 else count // 10
            database._conn.execute("BEGIN")
            for number in range(old, count):
                database.record_training_attempt(TrainingAttempt(
                    f"benchmark:{number}", PuzzleKey(PACK_ID, f"synthetic-{number % 500}"),
                    now - timedelta(minutes=count - number), AttemptStatus.SOLVED,
                    mistakes=number % 2, duration_ms=900 + number % 100, themes=("synthetic",),
                ))
            database._conn.execute("COMMIT")
            history, reading = measure(database.training_attempts)
            report, stats = measure(lambda: learning_statistics(history))
            _, reviews = measure(lambda: database.due_puzzle_ids(PACK_ID, now=now))
            _, weaknesses = measure(lambda: weakness_profile(report))
            _, month = measure(lambda: learning_history(history, start=now - timedelta(days=30), end=now))
            results[str(count)] = {"read": reading, "statistics": stats, "reviews": reviews,
                                   "weaknesses": weaknesses, "history_30d": month}
    return results


def verify(source: Path, registry: Path, engine_id: str, directory: Path) -> dict:
    offline()
    provenance = check_existing_assets(source)
    profile = DataLayout(directory / "profile")
    profile.root.mkdir(exist_ok=True)
    preparation = source / "test-profile"
    for name in ("puzzle_packs", "puzzle_packs-catalogs"):
        copytree(preparation / name, profile.root / name)
    with closing(sqlite3.connect(f"{registry.as_uri()}?mode=ro", uri=True)) as original:
        with closing(sqlite3.connect(profile.engine_registry)) as copied:
            original.backup(copied)

    config = EngineRegistry(profile.engine_registry).verified_configuration(engine_id)
    require(not config.is_mock and config.provenance.binary_sha256 == ENGINE_HASH, "Unexpected engine identity.")
    save_settings(profile.settings, Settings(last_pack_id=PACK_ID))
    search_commands = []
    original_send = UCIEngine._send

    def record(engine, command):
        if command.startswith("go "):
            search_commands.append(command)
        return original_send(engine, command)

    moment = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)
    results = {}
    durations = {}
    packs = PackLibrary(profile.packs)
    with patch.object(UCIEngine, "_send", record), Database.open(profile.database) as db:
        service = AnalysisService(config, engine_id=config.session_reference())
        game = ChessGame()
        for uci in ("f2f3", "e7e5", "g2g4"):
            game.play_uci(uci)
        with UCIEngine(config.command, before_launch=config.before_launch) as engine:
            engine.set_position(to_fen(game.initial_state), game.moves)
            move = engine.go_movetime(150, game.rules.legal_moves(game.state))
        require(move == Move.from_uci("d8h4"), "Expected Stockfish to finish Fool’s Mate.")
        game.play(move)
        game_id = db.save_game(game, mode="human-vs-bot-white")
        report = run_analysis(service, AnalysisRequest("real-game", to_fen(game.initial_state), tuple(game.moves),
                                                      AnalysisMode.GAME, movetime_ms=250, multipv=3))
        critical = next(item for item in critical_moments(report.results) if item.ply == 3)
        db.save_analysis_report(game_id, report)
        candidate = db.save_analysis_training_candidate(report.job_id, critical.ply - 1)
        validation = run_analysis(service, candidate.validation_request("real-validation", movetime_ms=500, multipv=3))
        exercise = db.save_personal_exercise(candidate.engine_exercise(validation, ExerciseGoal.CORRECT_MISTAKE))
        fen = "7k/8/6K1/8/5Q2/8/8/8 w - - 0 1"
        mate_game = ChessGame(parse_fen(fen))
        mate_game.play_uci("f4f7")  # Stalemate in a position with two mates in one.
        mate_game_id = db.save_game(mate_game, mode="human-vs-human")
        mate_report = run_analysis(service, AnalysisRequest(
            "rule-source", fen, tuple(mate_game.moves), AnalysisMode.GAME, movetime_ms=250, multipv=2,
        ))
        db.save_analysis_report(mate_game_id, mate_report)
        mate_candidate = db.save_analysis_training_candidate(mate_report.job_id, 0)
        key = PuzzleKey.personal(exercise.exercise_id, exercise.revision)
        pack, durations["catalog_open"] = measure(lambda: packs.open_catalog(PACK_ID))
        _, durations["personal_collection"] = measure(db.personal_exercises)
        _, durations["personal_revision"] = measure(lambda: db.personal_exercise(key))
        require(pack.manifest.count == 20_000, "Unexpected catalog size.")
        selection = pack.catalog.select(minimum=1000, maximum=1600)
        puzzle = selection[0]
        due_key = PuzzleKey(PACK_ID, puzzle.puzzle_id)
        _, durations["attempt_write"] = measure(lambda: db.record_training_attempt(TrainingAttempt(
            "seed-due", due_key, moment - timedelta(days=2), AttemptStatus.SOLVED,
            themes=puzzle.themes, rating=puzzle.rating,
        )), repeats=1)
        resolver = TrainingCatalog(db, packs)
        for limit in (10, 50):
            _, durations[f"queue_{limit}"] = measure(
                lambda: adaptive_queue(resolver, as_of=moment, pack_ids=(PACK_ID,), limit=limit)
            )
        started = perf_counter()
        plan = adaptive_queue(resolver, as_of=moment, pack_ids=(PACK_ID,), limit=3, minimum_rating=1000, maximum_rating=1600)
        durations["queue_ms"] = round((perf_counter() - started) * 1000, 2)
        require({due_key, key}.issubset({item.key for item in plan.items}), "A mixed queue must contain both sources.")
        chain = TrainingChain(
            "offline-mixed", "Offline", "Train", tuple(item.key for item in plan.items),
            kind=ChainKind.MIXED, selected_at=plan.as_of, seed=plan.seed, reasons=tuple(item.reason for item in plan.items),
        )
        tasks = resolver.resolve(chain.tasks)
        db.save_training_chain(chain, tasks)
        run, durations["chain_open"] = measure(lambda: chain.open(tasks))
        run.start_next(moment)[0].hint()
        db.save_training_checkpoint(run.checkpoint(), expected_revision=0, hint_stage=1, catalog=tasks)

    engine_searches = len(search_commands)
    # Subsequent phases do not even receive a registry configuration.
    with patch.object(UCIEngine, "_send", record), Database.open(profile.database) as db:
        saved = db.personal_exercise(key).exercise
        roots = tuple(dict.fromkeys(line[0] for line in saved.lines))
        for index, root in enumerate(roots):
            session = PuzzleSession(saved)
            session.submit(root)
            require(session.solved, "A saved accepted move did not solve the exercise.")
            db.record_training_attempt(TrainingAttempt(
                f"personal-{index}", key, moment + timedelta(days=index), AttemptStatus.SOLVED,
                duration_ms=1000, themes=saved.themes,
            ))
        results["V01"] = True
        results["V02"] = len(roots) >= 2 and db.puzzle_progress(key.pack_id, key.puzzle_id).clean_solves == len(roots)

        before_rule = len(search_commands)
        rule = db.save_personal_exercise(mate_candidate.mate_exercise(max_moves=1))
        rule_key = PuzzleKey.personal(rule.exercise_id, rule.revision)
        results["V03"] = len(rule.lines) == 2 and all(
            PuzzleSession(rule).submit(line[0]).alternative == (i > 0) for i, line in enumerate(rule.lines)
        ) and len(search_commands) == before_rule

        resolver = TrainingCatalog(db, packs)
        tasks = resolver.resolve(chain.tasks)
        checkpoint, revision, hint = db.load_training_checkpoint(chain.chain_id)
        run, durations["chain_resume"] = measure(lambda: chain.resume(tasks, checkpoint))
        require(run.current.hints_used == hint == 1, "Live puzzle hint did not survive reopen.")
        while not run.exhausted:
            session = run.current or run.start_next(moment)[0]
            while not session.finished:
                session.submit(session.expected_move)
            run.finish_current(moment)
            revision = db.save_training_checkpoint(run.checkpoint(), expected_revision=revision, hint_stage=0, catalog=tasks)
        results["V04"] = run.passed

        # Controlled, independent theme history spread over ten existing tasks.
        weak = tuple(pack.catalog.select(theme="fork", minimum=1000, maximum=1600)[:10])
        for index, item in enumerate(weak):
            db.record_training_attempt(TrainingAttempt(
                f"weak-{index}", PuzzleKey(PACK_ID, item.puzzle_id), moment - timedelta(days=4),
                AttemptStatus.REVEALED, mistakes=2, hints_used=1, themes=("fork",), rating=item.rating,
            ))
        history = db.training_attempts()
        stats = learning_statistics(history)
        weak_plan = adaptive_queue(resolver, as_of=moment, pack_ids=(PACK_ID,), include_personal=False,
                                   theme="fork", minimum_rating=1000, maximum_rating=1600, limit=8)
        results["V05"] = (any(item.theme == "fork" and item.priority == "high" for item in weakness_profile(stats))
                          and any(item.reason == "weak-theme" for item in weak_plan.items))

        timed = [TrainingAttempt("clock-one", rule_key, moment, AttemptStatus.SOLVED, themes=rule.themes),
                 TrainingAttempt("clock-two", rule_key, moment + timedelta(days=1), AttemptStatus.SOLVED, themes=rule.themes),
                 TrainingAttempt("clock-three", rule_key, moment + timedelta(days=4), AttemptStatus.SOLVED,
                                 hints_used=1, themes=rule.themes)]
        due_checks = []
        for attempt, due in zip(timed, (moment + timedelta(days=1), moment + timedelta(days=4),
                                       moment + timedelta(days=4, minutes=15)), strict=True):
            db.record_training_attempt(attempt)
            persisted = db.training_attempts(rule_key.pack_id)
            due_checks.append(rule_key in review_summary(persisted, now=due).now and
                              rule_key not in review_summary(persisted, now=due - timedelta(seconds=1)).now)
        results["V06"] = all(due_checks)

        require(len(saved.lines) > 1, "A real alternative is required for the revision check.")
        revised = db.save_personal_exercise(replace(saved, lines=saved.lines[:1]))
        revised_key = PuzzleKey.personal(revised.exercise_id, revised.revision)
        prior = db.puzzle_progress(key.pack_id, key.puzzle_id)
        untouched = db.puzzle_progress(revised_key.pack_id, revised_key.puzzle_id) is None
        revised_session = PuzzleSession(revised)
        revised_session.submit(revised.lines[0][0])
        require(revised_session.solved, "New revision was not playable.")
        db.record_training_attempt(TrainingAttempt("revision-two", revised_key, moment, AttemptStatus.SOLVED,
                                                   themes=revised.themes))
        results["V07"] = revised.revision == 2 and untouched and db.puzzle_progress(key.pack_id, key.puzzle_id) == prior
        db.delete_game(game_id)
        results["V08"] = (db.personal_exercise(key).exercise.report_id == report.job_id
                          and report.job_id not in {row.run_id for row in db.analysis_reports()}
                          and db.puzzle_progress(key.pack_id, key.puzzle_id).solved)
        before = db.training_attempts()

    archive = directory / "learning.zip"
    started = perf_counter()
    write_backup(profile, archive)
    durations["backup_ms"] = round((perf_counter() - started) * 1000, 2)
    target = DataLayout(directory / "restored")
    started = perf_counter()
    restore = restore_backup(target, archive)
    durations["restore_ms"] = round((perf_counter() - started) * 1000, 2)
    with Database.open(target.database) as db:
        restored = db.personal_exercise(key).exercise
        session = PuzzleSession(restored)
        session.submit(restored.lines[0][0])
        restored_history = db.training_attempts()
        review_at = moment + timedelta(days=4, minutes=15)
        results["V09"] = (restored_history == before and learning_statistics(before) == learning_statistics(restored_history)
                          and review_summary(before, now=review_at) == review_summary(restored_history, now=review_at)
                          and db.load_training_checkpoint(chain.chain_id) is not None and PACK_ID in restore.missing_packs
                          and db.personal_exercise(revised_key).exercise == revised
                          and session.solved and not target.engine_registry.exists())
    results["V10"] = all(results.values()) and len(search_commands) == engine_searches and engine_searches > 0
    require(check_existing_assets(source) == provenance, "The original catalog or test profile changed.")
    return {
        "scenarios": results, "catalog": PACK_ID, "catalog_sha256": provenance["jsonl_sha256"],
        "engine": config.provenance.name, "binary_sha256": config.provenance.binary_sha256,
        "comparison_moves": saved.comparisons, "accepted": [m.to_uci() for m in roots],
        "uci_searches": engine_searches, "offline_replay_searches": len(search_commands) - engine_searches,
        "selection": [(item.key.pack_id, item.key.puzzle_id, item.reason) for item in plan.items],
        "tasks": stats.overall.tasks, "attempts": len(before), "measurements": durations,
        "synthetic_history": synthetic_benchmark(directory / "synthetic.sqlite3", moment),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", type=Path, required=True, help="Existing IV-B artifact directory")
    parser.add_argument("--registry", type=Path, required=True, help="Existing approved IV-A registry")
    parser.add_argument("--engine-id", required=True)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="connected-learning-") as folder:
        result = verify(args.artifact_root.resolve(), args.registry.resolve(), args.engine_id, Path(folder))
    print(json.dumps(result, indent=2))
    return 0 if all(result["scenarios"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
