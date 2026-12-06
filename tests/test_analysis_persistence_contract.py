"""Contract tests for saved analysis reports, training candidates and personal exercises.

Covers engines/analysis_report.py, storage/analysis_candidate.py and
puzzles/personal.py with hand-built analysis results. No engine process,
database or Tk is involved, so every rejection branch is reached directly.

SPDX-License-Identifier: MPL-2.0
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.chess import INITIAL_FEN, ChessGame, Color, Move, parse_fen  # noqa: E402
from chess_and_chains.engines.analysis import (  # noqa: E402
    AnalysisConfiguration,
    AnalysisLine,
    AnalysisMode,
    AnalysisProgress,
    AnalysisResult,
    Evaluation,
    EvaluationKind,
    JobStatus,
    ScoreBound,
)
from chess_and_chains.engines.analysis_report import (  # noqa: E402
    MAX_REPORT_BYTES,
    decode_position,
    decode_report,
    encode_position,
    encode_report,
)
from chess_and_chains.engines.bot import EngineProvenance  # noqa: E402
from chess_and_chains.puzzles.personal import (  # noqa: E402
    MAX_EXERCISE_BYTES,
    ExerciseGoal,
    ExerciseSource,
    PersonalExercise,
    ProofMethod,
)
from chess_and_chains.storage.analysis_candidate import (  # noqa: E402
    MAX_CANDIDATE_BYTES,
    AnalysisTrainingCandidate,
    CandidateStatus,
)

ENGINE_SHA = "e" * 64
ENGINE_REF = f"uci1:{uuid4()}:{ENGINE_SHA}"
MATE_FEN = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"


def m(text: str) -> Move:
    return Move.from_uci(text)


def cp(value: int, bound=ScoreBound.EXACT) -> Evaluation:
    return Evaluation(EvaluationKind.CENTIPAWNS, value, bound)


def mate(value: int) -> Evaluation:
    return Evaluation(EvaluationKind.MATE, value)


MOCK_CONFIG = AnalysisConfiguration("mock", "Mock", None, (("Threads", 1),), 100, 2, 2, "development", True)
REAL_CONFIG = AnalysisConfiguration(ENGINE_REF, "Engine", "1.0", (("Hash", 16),), 250, 4, 4, "user", False)


def result_for(game: ChessGame, lines, best, config=MOCK_CONFIG, **extra) -> AnalysisResult:
    from chess_and_chains.chess import to_fen

    return AnalysisResult(
        to_fen(game.initial_state), tuple(game.moves), to_fen(game.state), game.state.turn, config,
        tuple(lines), best, 12, **extra,
    )


def two_ply_report():
    """e2e4 was played where the mock preferred d2d4 by 230 centipawns."""
    game = ChessGame()
    first = result_for(game, [AnalysisLine(1, (m("d2d4"), m("d7d5")), cp(50), depth=10),
                              AnalysisLine(2, (m("e2e4"),), cp(-200))], m("d2d4"))
    game.play_uci("e2e4")
    second = result_for(game, [AnalysisLine(1, (m("e7e5"),), cp(-180))], m("e7e5"))
    return game, AnalysisProgress("report-1", JobStatus.COMPLETED, 2, (first, second))


class AnalysisReportTests(unittest.TestCase):
    def setUp(self):
        self.game, self.progress = two_ply_report()
        self.text = encode_report(self.progress, self.game)

    def rows(self):
        return json.loads(self.text)

    def rejected(self, data, pattern="."):
        with self.assertRaisesRegex(ValueError, pattern):
            decode_report(json.dumps(data), self.game)

    def test_roundtrip(self):
        decoded = decode_report(self.text, self.game)
        self.assertEqual(decoded.results, self.progress.results)

    def test_only_complete_matching_reports_are_encoded(self):
        with self.assertRaisesRegex(ValueError, "complete"):
            encode_report(replace(self.progress, status=JobStatus.CANCELLED), self.game)
        with self.assertRaisesRegex(ValueError, "complete"):
            encode_report(replace(self.progress, total=3), self.game)
        other = ChessGame()
        other.play_uci("d2d4")
        with self.assertRaisesRegex(ValueError, "differs"):
            encode_report(self.progress, other)

    def test_report_envelope(self):
        with self.assertRaisesRegex(ValueError, "size limit"):
            decode_report(" " * (MAX_REPORT_BYTES + 1), self.game)
        with self.assertRaisesRegex(ValueError, "size limit"):
            decode_report(None, self.game)
        data = self.rows()
        self.rejected(dict(data, schema=2), "schema")
        self.rejected(dict(data, job_id=""), "identifier")
        self.rejected(dict(data, job_id="x" * 129), "identifier")
        self.rejected(dict(data, positions=data["positions"][:1]), "cover")
        self.rejected(dict(data, positions="x"), "cover")
        self.rejected({k: v for k, v in data.items() if k != "positions"}, "Invalid saved analysis report")

    def mutate_position(self, index=0, **changes):
        data = self.rows()
        data["positions"][index].update(changes)
        return data

    def mutate_line(self, index=0, line=0, **changes):
        data = self.rows()
        data["positions"][index]["lines"][line].update(changes)
        return data

    def mutate_config(self, **changes):
        data = self.rows()
        data["positions"][0]["configuration"].update(changes)
        return data

    def test_position_level_rejections(self):
        self.rejected(self.mutate_position(fen=INITIAL_FEN.replace(" w ", " b ")), "differs")
        self.rejected(self.mutate_position(outcome="exploded"), "differs")
        self.rejected(self.mutate_position(lines="x"), "variations")
        self.rejected(self.mutate_position(outcome="checkmate"), "variations")
        self.rejected(self.mutate_position(best_move="e2e5"), "best move")
        self.rejected(self.mutate_position(cached="no"), "cache flag")
        self.rejected(self.mutate_position(elapsed_ms=-1), "number")
        data = self.rows()
        data["positions"][0]["lines"].reverse()
        self.rejected(data, "order")

    def test_configuration_rejections(self):
        for changes, pattern in (
            ({"engine_id": ""}, "metadata"),
            ({"engine_name": "x" * 1025}, "metadata"),
            ({"engine_version": 7}, "version"),
            ({"movetime_ms": 0}, "configuration"),
            ({"requested_multipv": 0}, "configuration"),
            ({"multipv": 3}, "configuration"),
            ({"multipv": -1}, "number"),
            ({"is_mock": 1}, "options"),
            ({"options": {}}, "options"),
            ({"options": [["", 1]]}, "option name"),
            ({"options": [["Hash", -1]]}, "number"),
        ):
            with self.subTest(changes=changes):
                self.rejected(self.mutate_config(**changes), pattern)

    def test_line_level_rejections(self):
        for changes, pattern in (
            ({"moves": []}, "variation length"),
            ({"moves": "d2d4"}, "variation length"),
            ({"moves": ["d2d5"]}, "Illegal"),
            ({"rank": 3}, "rank"),
            ({"rank": 0}, "rank"),
            ({"depth": -1}, "number"),
            ({"depth": True}, "number"),
        ):
            with self.subTest(changes=changes):
                self.rejected(self.mutate_line(**changes), pattern)
        data = self.rows()
        score = data["positions"][0]["lines"][0]["evaluation"]
        for change, pattern in (
            ({"value": 2**31}, "score"),
            ({"value": "1"}, "score"),
            ({"perspective": "b"}, "score"),
            ({"raw_value": 2**31}, "raw"),
        ):
            with self.subTest(change=change):
                broken = self.rows()
                broken["positions"][0]["lines"][0]["evaluation"] = dict(score, **change)
                self.rejected(broken, pattern)

    def test_score_without_evaluation_and_with_raw_bound(self):
        data = self.rows()
        data["positions"][0]["lines"][1]["evaluation"] = None
        data["positions"][0]["lines"][0]["evaluation"].update(raw_value=-50, raw_bound="lower")
        decoded = decode_report(json.dumps(data), self.game)
        first = decoded.results[0]
        self.assertIsNone(first.lines[1].evaluation)
        self.assertEqual((first.lines[0].evaluation.raw_value, first.lines[0].evaluation.raw_bound),
                         (-50, ScoreBound.LOWER))

    def test_same_position_comparison_roundtrip_and_rejections(self):
        start = ChessGame()
        comparison = (AnalysisLine(1, (m("d2d4"),), cp(50)), AnalysisLine(1, (m("e2e4"),), cp(-100)))
        result = result_for(start, [AnalysisLine(1, (m("d2d4"),), cp(50))], m("d2d4"), comparison=comparison)
        row = json.loads(json.dumps(encode_position(result)))
        self.assertEqual(decode_position(row, ChessGame()).comparison, comparison)
        for broken, pattern in (
            (dict(row, comparison=[row["comparison"][0]]), "same-position"),
            (dict(row, comparison=[row["comparison"][1], row["comparison"][0]]), "best move"),
            (dict(row, comparison=[row["comparison"][0], row["comparison"][0]]), "two moves"),
        ):
            with self.subTest(pattern=pattern), self.assertRaisesRegex(ValueError, pattern):
                decode_position(broken, ChessGame())


class TrainingCandidateTests(unittest.TestCase):
    def setUp(self):
        self.game, self.report = two_ply_report()
        self.candidate = AnalysisTrainingCandidate.from_report(7, self.report, 0)

    def test_from_report_uses_critical_moment_and_content_identity(self):
        c = self.candidate
        self.assertEqual((c.category, c.played_move, c.ply, c.fen), ("mistake", m("e2e4"), 0, INITIAL_FEN))
        self.assertEqual(c.candidate_id, c.content_id)
        self.assertEqual(len(c.candidate_id), 64)
        with self.assertRaisesRegex(ValueError, "critical moment"):
            AnalysisTrainingCandidate.from_report(7, self.report, 1)

    def test_encode_decode_roundtrip_with_note(self):
        noted = replace(self.candidate, status=CandidateStatus.FREE_PRACTICE, validation_note="checked")
        self.assertEqual(AnalysisTrainingCandidate.decode(noted.encode()), noted)
        self.assertEqual(AnalysisTrainingCandidate.decode(self.candidate.encode()), self.candidate)

    def rejected(self, pattern=".", **changes):
        data = json.loads(self.candidate.encode())
        for key, value in changes.items():
            if value is KeyError:
                data.pop(key)
            else:
                data[key] = value
        with self.assertRaisesRegex(ValueError, pattern):
            AnalysisTrainingCandidate.decode(json.dumps(data))

    def test_decode_rejections(self):
        with self.assertRaisesRegex(ValueError, "size limit"):
            AnalysisTrainingCandidate.decode(" " * (MAX_CANDIDATE_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "size limit"):
            AnalysisTrainingCandidate.decode(b"{}")
        self.rejected("Unsupported", schema=2)
        self.rejected("Unsupported", profile="cloud")
        self.rejected("provenance", game_id=0)
        self.rejected("provenance", game_id="7")
        self.rejected("provenance", report_id="")
        self.rejected("provenance", kind="brilliancy")
        self.rejected("history", history="e2e4")
        self.rejected("canonical", initial_fen=INITIAL_FEN.replace(" 0 1", " 00 1"))
        self.rejected("promotion", played="g1f3x")
        self.rejected("reproduced", played="e2e5")
        self.rejected("reproduced", played="d2d4")       # equals best move
        self.rejected("status", status="unchecked")
        self.rejected("note", validation_note="")
        self.rejected("note", validation_note="x" * 1025)
        self.rejected("content identity", id="0" * 64)
        self.rejected("Invalid training candidate data", played=KeyError)

    def test_validation_request_targets_the_played_move(self):
        request = self.candidate.validation_request("job", movetime_ms=300, multipv=3)
        self.assertEqual((request.mode, request.validate_played, request.movetime_ms, request.multipv),
                         (AnalysisMode.POSITION, m("e2e4"), 300, 3))
        self.assertEqual(request.initial_fen, INITIAL_FEN)

    def test_mate_exercise_requires_a_rule_proof(self):
        self.assertIsNone(self.candidate.mate_exercise(max_moves=1))
        board = ChessGame(parse_fen(MATE_FEN))
        result = result_for(board, [AnalysisLine(1, (m("a1a8"),), mate(1))], m("a1a8"))
        candidate = AnalysisTrainingCandidate("f" * 64, 3, "r", m("a1a2"), "missed-mate", result)
        exercise = candidate.mate_exercise(max_moves=1)
        exercise.validate()
        exercise.verify_rule_proof()
        self.assertEqual((exercise.goal, exercise.method, exercise.mate_in, exercise.solution),
                         (ExerciseGoal.MATE, ProofMethod.RULES, 1, (m("a1a8"),)))

    # -- engine-validated exercises --------------------------------------------------------

    def validation(self, lines, *, config=REAL_CONFIG, provenance=True, status=JobStatus.COMPLETED, **extra):
        result = result_for(
            ChessGame(), [], None, config=config,
            validation_lines=tuple(AnalysisLine(i + 1, (m(move),), score) for i, (move, score) in enumerate(lines)),
            validation_provenance=EngineProvenance(ENGINE_REF, ENGINE_SHA, name="Engine", version="1.0",
                                                   effective_options=(("Hash", 16),)) if provenance else None,
            **extra,
        )
        return AnalysisProgress("validation", status, 1, (result,))

    def test_engine_exercise_correct_mistake_accepts_near_best_moves(self):
        progress = self.validation([("d2d4", cp(50)), ("g1f3", cp(40)), ("e2e4", cp(-100))])
        exercise = self.candidate.engine_exercise(progress, ExerciseGoal.CORRECT_MISTAKE)
        exercise.validate()
        self.assertEqual(exercise.lines, ((m("d2d4"),), (m("g1f3"),)))
        self.assertEqual((exercise.engine_ref, exercise.engine_binary, exercise.engine_version),
                         (ENGINE_REF, ENGINE_SHA, "1.0"))
        self.assertEqual(PersonalExercise.decode(exercise.encode()), exercise)

    def test_engine_exercise_defend_requires_avoidable_mate(self):
        threatened = self.validation([("d2d4", cp(0)), ("e2e4", mate(-2))])
        self.assertEqual(self.candidate.engine_exercise(threatened, ExerciseGoal.DEFEND).lines, ((m("d2d4"),),))
        harmless = self.validation([("d2d4", cp(0)), ("e2e4", cp(-50))])
        with self.assertRaisesRegex(ValueError, "mating threat"):
            self.candidate.engine_exercise(harmless, ExerciseGoal.DEFEND)

    def test_engine_exercise_rejections(self):
        good = [("d2d4", cp(50)), ("e2e4", cp(-100))]
        cases = (
            (self.validation(good, status=JobStatus.FAILED), "did not complete"),
            (replace(self.validation(good), results=()), "did not complete"),
            (self.validation(good, config=MOCK_CONFIG), "compatible"),
            (self.validation(good, provenance=False), "compatible"),
            (self.validation(good, cached=True), "compatible"),
            (self.validation([]), "compatible"),
            (self.validation([("d2d4", cp(50, ScoreBound.LOWER)), ("e2e4", cp(-100))]), "exact"),
            (self.validation([("d2d4", None), ("e2e4", cp(-100))]), "exact"),
            (self.validation([("d2d4", cp(50))]), "historical move"),
            (self.validation([("e2e4", cp(-100))]), "historical move"),
            (self.validation([("d2d4", cp(0)), ("e2e4", cp(-50))]), "not sufficiently"),
            (self.validation([("d2d4", cp(-200)), ("e2e4", cp(-100))]), "not sufficiently"),
        )
        for progress, pattern in cases:
            with self.subTest(pattern=pattern), self.assertRaisesRegex(ValueError, pattern):
                self.candidate.engine_exercise(progress, ExerciseGoal.CORRECT_MISTAKE)
        with self.assertRaisesRegex(ValueError, "rule proof"):
            self.candidate.engine_exercise(self.validation(good), ExerciseGoal.MATE)
        other = replace(REAL_CONFIG, engine_id="local-engine")
        with self.assertRaisesRegex(ValueError, "compatible"):
            self.candidate.engine_exercise(self.validation(good, config=other), ExerciseGoal.BEST_MOVE)


class PersonalExerciseTests(unittest.TestCase):
    def engine_exercise(self, **overrides):
        values = dict(
            candidate_id="a" * 64, source_game_id=1, report_id="r", initial_fen=INITIAL_FEN, history=(),
            played_move=m("e2e4"), goal=ExerciseGoal.BEST_MOVE, method=ProofMethod.ENGINE,
            lines=((m("d2d4"),),), engine_ref=ENGINE_REF, movetime_ms=250,
            comparisons=(("d2d4", "cp", 50), ("e2e4", "cp", -100)),
        )
        values.update(overrides)
        return PersonalExercise(**values)

    def rule_exercise(self, **overrides):
        values = dict(
            candidate_id="b" * 64, source_game_id=1, report_id="r", initial_fen=MATE_FEN, history=(),
            played_move=m("a1a2"), goal=ExerciseGoal.MATE, method=ProofMethod.RULES,
            lines=((m("a1a8"),),), themes=("mateIn1",), mate_in=1, nodes=10,
        )
        values.update(overrides)
        return PersonalExercise(**values)

    def test_valid_exercises_roundtrip(self):
        for exercise in (self.engine_exercise(), self.rule_exercise()):
            exercise.validate()
            self.assertEqual(PersonalExercise.decode(exercise.encode()), exercise)
        self.assertIs(self.engine_exercise().player_color, Color.WHITE)
        self.assertNotEqual(self.engine_exercise().content_sha256, self.rule_exercise().content_sha256)

    def test_metadata_and_source_rejections(self):
        for overrides, pattern in (
            ({"candidate_id": "A" * 64}, "metadata"),
            ({"candidate_id": "a" * 63}, "metadata"),
            ({"revision": 0}, "metadata"),
            ({"lines": ()}, "metadata"),
            ({"lines": ((m("d2d4"),), (m("d2d4"),))}, "metadata"),
            ({"themes": ("",)}, "metadata"),
            ({"themes": ("t",) * 17}, "metadata"),
            ({"source_game_id": 0}, "archived"),
            ({"report_id": ""}, "archived"),
            ({"played_move": None}, "archived"),
            ({"source": ExerciseSource("position", "p", "root")}, "local exercise source"),
            ({"played_move": m("e2e5")}, "start"),
            ({"engine_binary": "xyz"}, "engine hash"),
            ({"engine_options": (("", 1),)}, "engine options"),
            ({"engine_options": (("Hash", 1.5),)}, "engine options"),
        ):
            with self.subTest(overrides=str(overrides)[:50]), self.assertRaisesRegex(ValueError, pattern):
                self.engine_exercise(**overrides).validate()

    def test_method_specific_rejections(self):
        for overrides, pattern in (
            ({"goal": ExerciseGoal.MATE}, "engine comparison"),
            ({"engine_ref": "local"}, "engine comparison"),
            ({"movetime_ms": 0}, "engine comparison"),
            ({"comparisons": ()}, "engine comparison"),
            ({"comparisons": (("d2d4", "cp", 50), ("d2d4", "cp", 40))}, "Invalid engine comparison"),
            ({"comparisons": (("d2d4", "wdl", 50),)}, "Invalid engine comparison"),
            ({"comparisons": (("d2d5", "cp", 50),)}, "Invalid engine comparison"),
            ({"lines": ((m("g1f3"),),)}, "absent"),
            ({"lines": ((m("d2d4"), m("d7d5")),)}, "player move"),
            ({"method": ProofMethod.REPERTOIRE}, "repertoire"),
            ({"method": ProofMethod.CURATED, "goal": ExerciseGoal.CORRECT_MISTAKE}, "curated"),
        ):
            with self.subTest(overrides=str(overrides)[:50]), self.assertRaisesRegex(ValueError, pattern):
                self.engine_exercise(**overrides).validate()
        self.engine_exercise(method=ProofMethod.CURATED).validate()

    def test_rule_proof_rejections(self):
        for overrides, pattern in (
            ({"mate_in": 4}, "rule proof"),
            ({"nodes": 0}, "rule proof"),
            ({"goal": ExerciseGoal.BEST_MOVE}, "rule proof"),
            ({"lines": ((m("a1a7"),),)}, "claimed mate"),
            ({"lines": ((m("a1a8"),), (m("a1a8"), m("g8h8"), m("a8b8")))}, "player move|further moves|claimed"),
        ):
            with self.subTest(overrides=str(overrides)[:50]), self.assertRaisesRegex(ValueError, pattern):
                self.rule_exercise(**overrides).validate()
        with self.assertRaisesRegex(ValueError, "reproduce"):
            self.rule_exercise(lines=((m("a1a8"),), (m("g1h1"),))).verify_rule_proof()
        self.engine_exercise().verify_rule_proof()   # no-op for engine proofs

    def test_decode_rejections(self):
        with self.assertRaisesRegex(ValueError, "size"):
            PersonalExercise.decode("x" * (MAX_EXERCISE_BYTES + 1))
        data = json.loads(self.engine_exercise().encode())
        for changes, pattern in (
            ({"schema": 3}, "Unsupported"),
            ({"schema": "1"}, "Unsupported"),
            ({"goal": "win"}, "."),
            ({"lines": 5}, "Invalid personal exercise data"),
        ):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, pattern):
                PersonalExercise.decode(json.dumps(dict(data, **changes)))
        without = dict(data)
        del without["fen"]
        with self.assertRaisesRegex(ValueError, "Invalid personal exercise data"):
            PersonalExercise.decode(json.dumps(without))

    def test_oversized_encoding_is_rejected(self):
        exercise = self.engine_exercise(engine_version="v" * (MAX_EXERCISE_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "size limit"):
            exercise.encode()

    def test_exercise_source_contract(self):
        source = ExerciseSource("study", "s1", "node", 2)
        self.assertEqual(ExerciseSource.decode(source.encode()), source)
        for raw in ("x", ["study", "s1", "node"], ["online", "s1", "node", None], ["study", "s1", "node", 0]):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                ExerciseSource.decode(raw)


if __name__ == "__main__":
    unittest.main()
