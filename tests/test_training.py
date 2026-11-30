"""Headless training regressions using the existing Chess & Chains demo pack.

SPDX-License-Identifier: MPL-2.0
"""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import unittest

from chess_and_chains.chess import Color, GameStatus, INITIAL_FEN, ChessGame, Move, parse_fen
from chess_and_chains.chess.position_identity import PositionPath
from chess_and_chains.puzzles import PuzzleSession, Verdict
from chess_and_chains.puzzles.mate_proof import prove_forced_mate
from chess_and_chains.puzzles.pack import load_demo_pack
from chess_and_chains.puzzles.personal import ExerciseSource, PersonalExercise, position_mate_exercise
from chess_and_chains.puzzles.training import (
    AttemptStatus,
    ChainCompletion,
    DEMO_MATE_CHAIN,
    MAX_TRAINING_CHECKPOINT_BYTES,
    PuzzleKey,
    PuzzleSource,
    QueueMode,
    ReviewSchedule,
    TrainingAttempt,
    TrainingCandidate,
    TrainingCheckpoint,
    TrainingSelection,
    TrainingSession,
    TrainingTask,
    build_training_queue,
    demo_chain_catalog,
    summarize_attempts,
)

NOW = datetime(2026, 11, 27, 15, tzinfo=timezone.utc)
BACK_RANK = PuzzleKey("demo", "ccBR01")
SCHOLAR = PuzzleKey("demo", "ccSC01")
SMOTHERED = PuzzleKey("demo", "ccSM02")


def attempt(
    index: int, *, key: PuzzleKey = BACK_RANK, offset: int = 0,
    status: AttemptStatus = AttemptStatus.SOLVED, mistakes: int = 0, hints: int = 0,
    milliseconds: int | None = None,
) -> TrainingAttempt:
    return TrainingAttempt(
        str(index), key, NOW + timedelta(days=offset), status, mistakes, hints, milliseconds,
    )


class PuzzleIdentityTests(unittest.TestCase):
    def test_personal_revisions_and_catalog_keys_keep_independent_progress(self):
        candidate_id = "a" * 64
        first = PuzzleKey.personal(candidate_id, 1)
        second = PuzzleKey.personal(candidate_id, 2)
        catalog = PuzzleKey("study", first.puzzle_id)

        self.assertIs(first.source, PuzzleSource.PERSONAL)
        self.assertIs(catalog.source, PuzzleSource.CATALOG)
        self.assertEqual(first.personal_revision, (candidate_id, 1))
        self.assertIsNone(catalog.personal_revision)
        self.assertEqual(PuzzleKey(first.pack_id, first.puzzle_id), first)
        progress = summarize_attempts((
            attempt(1, key=first),
            attempt(2, key=second, hints=1),
            attempt(3, key=catalog, status=AttemptStatus.REVEALED),
        ))
        self.assertEqual([progress[key].clean_solves for key in (first, second, catalog)], [1, 0, 0])
        self.assertEqual([progress[key].solved for key in (first, second, catalog)], [1, 1, 0])

    def test_invalid_personal_identities_cannot_be_loaded(self):
        for candidate_id, revision in (("unknown", 1), ("a" * 64, 0), ("a" * 64, True)):
            with self.subTest(candidate_id=candidate_id, revision=revision), self.assertRaises(ValueError):
                PuzzleKey.personal(candidate_id, revision)


class PersonalMateProofTests(unittest.TestCase):
    def test_rule_proven_mate_in_two_accepts_alternative_root_and_final_mate(self):
        path = PositionPath("k7/3Q4/8/K7/8/8/8/8 w - - 0 1")
        exercise = position_mate_exercise(path, ExerciseSource("position", "mate-in-two", "draft"))
        self.assertIsNotNone(exercise)
        exercise = PersonalExercise.decode(exercise.encode())
        exercise.verify_rule_proof()
        self.assertEqual(exercise.mate_in, 2)

        alternative_root = PuzzleSession(exercise)
        line = exercise.lines[1]
        self.assertEqual(alternative_root.submit(line[0]).reply, line[1])
        self.assertIs(alternative_root.submit(line[2]).verdict, Verdict.SOLVED)

        session = PuzzleSession(exercise)
        self.assertEqual(session.submit(Move.from_uci("a5a6")).reply, Move.from_uci("a8b8"))
        self.assertEqual(session.expected_move, Move.from_uci("d7b7"))
        feedback = session.submit(Move.from_uci("d7d8"))
        self.assertIs(feedback.verdict, Verdict.SOLVED)
        self.assertTrue(feedback.alternative)
        self.assertTrue(session.clean_solve)

    def test_finds_all_mates_in_one_for_the_correct_side(self):
        start = parse_fen("7k/8/6K1/8/5Q2/8/8/8 w - - 0 1")
        proof = prove_forced_mate(start, max_moves=1)
        self.assertIs(proof.attacker, Color.WHITE)
        self.assertEqual(proof.mate_in, 1)
        self.assertEqual({line[0].to_uci() for line in proof.lines}, {"f4b8", "f4f8"})
        initial = parse_fen(INITIAL_FEN)
        fools_mate = prove_forced_mate(
            initial, tuple(Move.from_uci(move) for move in ("f2f3", "e7e5", "g2g4")), max_moves=1,
        )
        self.assertIs(fools_mate.attacker, Color.BLACK)
        self.assertEqual(fools_mate.lines, ((Move.from_uci("d8h4"),),))

    def test_forced_mates_require_a_completed_search(self):
        start = parse_fen("7k/8/5K2/8/8/Q7/8/8 w - - 0 1")
        self.assertIsNone(prove_forced_mate(start, max_moves=1))
        self.assertIsNone(prove_forced_mate(start, node_budget=100))
        proof = prove_forced_mate(start)
        self.assertEqual(proof.mate_in, 2)
        self.assertEqual(len(proof.lines), 6)
        self.assertLessEqual(proof.positions_checked, 10_000)
        for line in proof.lines:
            game = ChessGame(start)
            for move in line:
                game.play(move)
            self.assertIs(game.outcome().status, GameStatus.CHECKMATE)

    def test_defenders_can_prevent_a_proof_by_claiming_draw(self):
        start = parse_fen("7k/8/5K2/8/8/Q7/8/8 w - - 98 70")
        self.assertIsNone(prove_forced_mate(start))


class AttemptProjectionTests(unittest.TestCase):
    def test_clean_intervals_grow_and_use_final_interval_for_later_solves(self):
        history = []
        for offset, interval in enumerate((1, 3, 7, 14, 30, 30), start=1):
            history.append(attempt(offset, offset=offset))
            item = summarize_attempts(reversed(history))[BACK_RANK]
            self.assertEqual(item.clean_streak, offset)
            self.assertEqual(item.due_at, NOW + timedelta(days=offset + interval))
            self.assertEqual(item.secure, offset >= 2)

    def test_mistakes_and_hints_reduce_next_interval_without_losing_best_times(self):
        history = (
            attempt(1, milliseconds=900),
            attempt(2, offset=1, milliseconds=600),
            attempt(3, offset=4, mistakes=1, hints=2, milliseconds=500),
            attempt(4, offset=5, status=AttemptStatus.REVEALED, milliseconds=300),
        )
        progress = summarize_attempts(history, ReviewSchedule((2, 6), timedelta(minutes=5)))
        item = progress[BACK_RANK]
        self.assertEqual((item.attempts, item.solved, item.clean_solves, item.hints_used), (4, 3, 2, 2))
        self.assertEqual(item.solve_rate, 0.75)
        self.assertEqual(item.best_solve_ms, 500)
        self.assertEqual(item.clean_streak, 0)
        self.assertEqual(item.due_at, NOW + timedelta(days=5, minutes=5))

    def test_retries_deduplicate_and_ungraded_dispositions_do_not_change_review(self):
        solved = attempt(1)
        ungraded = [
            attempt(index, status=status) for index, status in enumerate(
                (AttemptStatus.STARTED, AttemptStatus.SKIPPED, AttemptStatus.ABANDONED, AttemptStatus.INTERRUPTED),
                start=2,
            )
        ]
        self.assertEqual(
            summarize_attempts((solved, solved, *ungraded)), summarize_attempts((solved,)),
        )
        with self.assertRaisesRegex(ValueError, "Conflicting graded"):
            summarize_attempts((solved, replace(solved, hints_used=1)))

    def test_legacy_rows_remain_counted_and_same_puzzle_id_isolated_by_pack(self):
        archived = PuzzleKey("study", BACK_RANK.puzzle_id)
        legacy = TrainingAttempt.from_legacy(42, archived.pack_id, archived.puzzle_id, "2026-11-26", False, 2, 0, 500)
        self.assertEqual(legacy.status, AttemptStatus.UNSOLVED)
        self.assertEqual(legacy.recorded_at, datetime(2026, 11, 26, tzinfo=timezone.utc))
        items = summarize_attempts((legacy, attempt(1)))
        self.assertEqual(items[archived].solve_rate, 0.0)
        self.assertIsNone(items[archived].best_solve_ms)
        self.assertEqual(items[BACK_RANK].solve_rate, 1.0)

    def test_order_respects_insertion_for_equal_timestamps(self):
        clean = attempt(1)
        shaky = attempt(2, hints=1)
        self.assertEqual(summarize_attempts((clean, shaky))[BACK_RANK].clean_streak, 0)
        self.assertEqual(summarize_attempts((shaky, clean))[BACK_RANK].clean_streak, 1)


class LearningStatisticsTests(unittest.TestCase):
    def test_first_repeat_and_multitheme_history_keep_distinct_denominators(self):
        from chess_and_chains.application.learning_analytics import learning_history, learning_statistics, weakness_profile

        first = replace(attempt(1, mistakes=1, hints=1), themes=("fork", "fork", "mate"))
        repeat = replace(attempt(2, offset=1, milliseconds=100), themes=("fork",))
        skipped = replace(attempt(3, status=AttemptStatus.SKIPPED), themes=("mate",))
        report = learning_statistics((first, repeat, skipped, first))
        self.assertEqual((report.overall.graded, report.overall.tasks, report.overall.skipped), (2, 1, 1))
        self.assertEqual((report.overall.first_clean_rate, report.overall.repeat_clean_rate), (0, 1))
        self.assertEqual([theme.performance.graded for theme in report.themes], [2, 1])
        self.assertIsNone(report.overall.median_solve_ms)
        self.assertTrue(all(item.priority == "insufficient-data" for item in weakness_profile(report)))
        points = learning_history((first, repeat), start=NOW - timedelta(days=1), end=NOW + timedelta(days=2))
        self.assertIsNone(points[0].performance.solve_rate)
        self.assertEqual(points[2].performance.repeat_clean_rate, 1)

    def test_difficulty_advice_uses_curated_first_attempts_in_the_rating_window(self):
        from chess_and_chains.application.learning_analytics import difficulty_advice

        rows = tuple(replace(attempt(n, key=PuzzleKey("study", str(n))), rating=1400) for n in range(10))
        repetitions = tuple(replace(item, attempt_id=f"repeat-{item.attempt_id}", hints_used=2) for item in rows)
        self.assertEqual(difficulty_advice((*rows, *repetitions), minimum_rating=1300).direction, "higher")
        self.assertEqual(difficulty_advice(rows, minimum_rating=1500).direction, "insufficient-data")
        struggling = tuple(replace(item, hints_used=1) for item in rows)
        self.assertEqual(difficulty_advice(struggling).direction, "lower")

    def test_period_comparison_uses_complete_utc_days_and_keeps_prior_first_attempts(self):
        from chess_and_chains.application.learning_analytics import compare_learning_periods

        history = (
            attempt(1, offset=-20),
            attempt(2, offset=-10, key=SCHOLAR, hints=1),
            attempt(3, offset=-1),
            attempt(4, status=AttemptStatus.SOLVED),
        )
        comparison = compare_learning_periods(history, as_of=NOW, days=7)
        self.assertEqual((comparison.previous.activity, comparison.current.activity), (1, 1))
        self.assertEqual(comparison.previous.performance.first_clean_rate, 0)
        self.assertIsNone(comparison.current.performance.first_clean_rate)
        self.assertEqual(comparison.current.performance.repeat_clean_rate, 1)
        self.assertEqual(sum(point.performance.graded for point in comparison.daily), 1)
        self.assertEqual(len(comparison.daily), 7)
        self.assertIsNone(comparison.daily[0].performance.clean_rate)

    def test_weakness_does_not_use_tasks_with_only_a_repetition_in_the_theme(self):
        from chess_and_chains.application.learning_analytics import learning_statistics, weakness_profile

        others = [PuzzleKey("study", str(n)) for n in range(10)]
        history = [replace(attempt(1, mistakes=1), themes=("fork",))]
        for n, key in enumerate(others):
            history.append(attempt(f"first-{n}", key=key))
            history.append(replace(attempt(f"repeat-{n}", key=key, offset=1), themes=("fork",)))
        entries = weakness_profile(learning_statistics(history))
        self.assertEqual((entries[0].tasks, entries[0].priority), (1, "insufficient-data"))

    def test_review_at_exact_boundary_and_absent_sources(self):
        from chess_and_chains.application.learning_analytics import review_summary

        history = (attempt(1, offset=-1), attempt(2, key=SCHOLAR, offset=-2), attempt(3, offset=1))
        summary = review_summary(history, now=NOW, available={BACK_RANK})
        self.assertEqual(summary.now, (BACK_RANK,))
        self.assertEqual(summary.overdue, ())
        self.assertEqual(summary.unavailable, (SCHOLAR,))


class TrainingQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pack = load_demo_pack()
        tasks = (TrainingTask(PuzzleKey(pack.manifest.pack_id, puzzle.puzzle_id), puzzle) for puzzle in pack.puzzles)
        cls.catalog = {task.key: task for task in tasks}

    def queue(self, mode: QueueMode, **options) -> tuple[PuzzleKey, ...]:
        progress = summarize_attempts((
            attempt(1, key=BACK_RANK, offset=-1),
            attempt(2, key=SCHOLAR, hints=1, mistakes=1),
        ))
        tasks = (*reversed(tuple(self.catalog.values())), self.catalog[BACK_RANK])
        return tuple(task.key for task in build_training_queue(
            tasks, progress, as_of=NOW, selection=TrainingSelection(mode, **options),
        ))

    def test_due_boundary_mixed_priority_and_repeat_prevention(self):
        self.assertEqual(self.queue(QueueMode.DUE), (BACK_RANK,))
        self.assertEqual(self.queue(QueueMode.MIXED, limit=1), (BACK_RANK,))
        self.assertEqual(len(self.queue(QueueMode.MIXED)), 4)

    def test_filter_rating_theme_mistakes_and_uncertain(self):
        self.assertEqual(self.queue(QueueMode.NEW, theme="mate", minimum_rating=1200), (SMOTHERED,))
        self.assertEqual(self.queue(QueueMode.NEW, theme="fork"), ())
        self.assertEqual(self.queue(QueueMode.MISTAKES), (SCHOLAR,))
        self.assertEqual(self.queue(QueueMode.UNCERTAIN), (BACK_RANK, SCHOLAR))

    def test_curated_chain_runs_real_puzzle_sessions_and_grades_once(self):
        chain = replace(DEMO_MATE_CHAIN, prerequisites=("warmup",), completion=ChainCompletion.CLEAN)
        with self.assertRaisesRegex(ValueError, "Prerequisites"):
            chain.open(self.catalog)
        with self.assertRaisesRegex(ValueError, "Missing catalog task"):
            chain.open({}, completed_chains=("warmup",))
        training = chain.open(self.catalog, completed_chains=("warmup",))
        for key in chain.tasks:
            session, started = training.start_next(NOW)
            self.assertEqual(started.key, key)
            self.assertEqual(started.status, AttemptStatus.STARTED)
            while not session.finished:
                session.submit(session.expected_move)
            finished = training.finish_current(NOW)
            self.assertEqual(finished.attempt_id, started.attempt_id)
            self.assertTrue(finished.clean)
            with self.assertRaisesRegex(ValueError, "No active"):
                training.finish_current(NOW)
        self.assertTrue(training.exhausted)
        self.assertTrue(training.passed)
        with self.assertRaisesRegex(ValueError, "no unstarted"):
            training.start_next(NOW)

    def test_review_session_can_skip_without_counting_as_solve(self):
        training = TrainingSession((self.catalog[BACK_RANK],))
        training.start_next(NOW)
        with self.assertRaises(ValueError):
            training.finish_current(NOW)
        with self.assertRaises(ValueError):
            training.finish_current(NOW - timedelta(seconds=1), unfinished=AttemptStatus.SKIPPED)
        finished = training.finish_current(NOW, unfinished=AttemptStatus.SKIPPED)
        self.assertTrue(training.exhausted)
        self.assertFalse(training.passed)
        self.assertEqual(summarize_attempts((finished,)), {})

    def test_position_candidate_stays_separate_from_catalog_tasks(self):
        candidate = TrainingCandidate(42, 0, f" {INITIAL_FEN} ")
        self.assertEqual(candidate.fen, INITIAL_FEN)
        self.assertFalse(hasattr(candidate, "rating"))
        with self.assertRaises(ValueError):
            TrainingCandidate(42, 0, "not a FEN")


class ChainCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = demo_chain_catalog(load_demo_pack())
        cls.chain = replace(DEMO_MATE_CHAIN, tasks=(BACK_RANK, SMOTHERED))

    def test_resume_preserves_active_puzzle_and_excludes_time_offline(self):
        tick = 100.0
        training = self.chain.open(self.catalog, clock=lambda: tick)
        first, _started = training.start_next(NOW)
        first.submit(first.expected_move)
        first_attempt = training.finish_current(NOW)
        current, started = training.start_next(NOW)
        wrong = next(move for move in current.legal_moves() if move != current.expected_move)
        current.submit(wrong)
        current.hint()
        current.submit(current.expected_move)
        tick += 1.25
        original = training.checkpoint()
        saved = TrainingCheckpoint.decode(original.encode())
        self.assertEqual(saved, original)

        tick += 300
        resumed = self.chain.resume(self.catalog, saved, clock=lambda: tick)
        self.assertEqual(resumed.attempts, (first_attempt,))
        self.assertEqual(resumed.checkpoint(), saved)
        self.assertEqual(resumed.current.state, current.state)
        self.assertEqual(resumed.current.expected_move, current.expected_move)
        tick += 0.125
        resumed.current.submit(resumed.current.expected_move)
        finished = resumed.finish_current(NOW + timedelta(minutes=5))
        self.assertEqual((finished.attempt_id, finished.mistakes, finished.hints_used), (started.attempt_id, 1, 1))
        self.assertEqual(finished.duration_ms, 1375)
        self.assertTrue(resumed.passed)

        final_state = TrainingCheckpoint.decode(resumed.checkpoint().encode())
        completed = self.chain.resume(self.catalog, final_state)
        self.assertTrue(completed.passed)
        self.assertIsNone(completed.current)
        self.assertEqual(completed.attempts, (first_attempt, finished))
        with self.assertRaisesRegex(ValueError, "No active training task"):
            completed.finish_current(NOW)

    def test_restores_a_completed_board_once_before_finishing(self):
        for reveal in (False, True):
            with self.subTest(reveal=reveal):
                training = self.chain.open(self.catalog)
                current, started = training.start_next(NOW)
                if reveal:
                    current.reveal()
                else:
                    current.submit(current.expected_move)
                payload = training.checkpoint().encode()
                resumed = self.chain.resume(self.catalog, TrainingCheckpoint.decode(payload))
                self.assertTrue(resumed.current.finished)
                self.assertEqual(resumed.current.duration_ms, current.duration_ms)
                attempt = resumed.finish_current(NOW)
                self.assertEqual(attempt.attempt_id, started.attempt_id)
                self.assertIs(attempt.status, AttemptStatus.REVEALED if reveal else AttemptStatus.SOLVED)
                with self.assertRaisesRegex(ValueError, "No active training task"):
                    resumed.finish_current(NOW)

    def test_rejects_changed_catalog_and_tampered_moves(self):
        training = self.chain.open(self.catalog)
        training.start_next(NOW)
        saved = training.checkpoint()
        original = self.catalog[BACK_RANK]
        changed = replace(original.puzzle, solution=(Move.from_uci("d1d7"),))
        catalog = dict(self.catalog)
        catalog[BACK_RANK] = replace(original, puzzle=changed)
        with self.assertRaisesRegex(ValueError, "differs"):
            self.chain.resume(catalog, saved)
        with self.assertRaisesRegex(ValueError, "saved moves"):
            self.chain.resume(self.catalog, replace(saved, active=replace(
                saved.active, moves=(Move.from_uci("a7a5"),),
            )))
        with self.assertRaisesRegex(ValueError, "chain order"):
            self.chain.resume(self.catalog, replace(saved, active=replace(
                saved.active, started=replace(saved.active.started, key=SMOTHERED),
            )))

    def test_defensive_decode_rejects_unsupported_version_and_invalid_counters(self):
        training = self.chain.open(self.catalog)
        training.start_next(NOW)
        payload = json.loads(training.checkpoint().encode())
        for version in (0, 2, True):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "version"):
                TrainingCheckpoint.decode(json.dumps(dict(payload, version=version)))
        payload["active"]["hints_used"] = True
        with self.assertRaisesRegex(ValueError, "counter"):
            TrainingCheckpoint.decode(json.dumps(payload))
        with self.assertRaisesRegex(ValueError, "size limit"):
            TrainingCheckpoint.decode(" " * (MAX_TRAINING_CHECKPOINT_BYTES + 1))


    def test_demo_catalog_requires_the_demo_pack(self):
        pack = load_demo_pack()
        self.assertEqual(set(demo_chain_catalog(pack)), self.catalog.keys())
        other_pack = replace(pack, manifest=replace(pack.manifest, pack_id="other"))
        with self.assertRaisesRegex(ValueError, "demo puzzle pack"):
            demo_chain_catalog(other_pack)
