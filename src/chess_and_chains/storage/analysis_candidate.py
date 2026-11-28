"""Portable, self-contained training positions derived from archived analysis.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
import json

from ..chess import ChessGame, Move, parse_fen, to_fen
from ..engines.analysis import AnalysisMode, AnalysisProgress, AnalysisRequest, AnalysisResult, JobStatus, MAX_PLIES, ScoreBound, critical_moments
from ..engines.analysis_report import decode_position, encode_position
from ..puzzles.mate_proof import MateProof, prove_forced_mate
from ..puzzles.personal import ExerciseGoal, PersonalExercise, ProofMethod

CANDIDATE_SCHEMA = 1
MAX_CANDIDATE_BYTES = 256 * 1024
_CATEGORIES = {"mistake", "blunder", "missed-mate", "allowed-mate", "defended-mate", "mate-distance"}


class CandidateStatus(StrEnum):
    UNCHECKED = "unchecked"
    LEGAL_POSITION = "legal-position"
    FREE_PRACTICE = "free-practice"
    VALIDATED_EXERCISE = "validated-exercise"
    PERSONAL_PUZZLE = "personal-puzzle"


@dataclass(frozen=True, slots=True)
class AnalysisTrainingCandidate:
    candidate_id: str
    source_game_id: int
    report_id: str
    played_move: Move
    category: str
    result: AnalysisResult
    profile_id: str = "local"
    status: CandidateStatus = CandidateStatus.LEGAL_POSITION
    validation_note: str | None = None

    @property
    def ply(self) -> int:
        return len(self.result.history)

    @property
    def fen(self) -> str:
        return self.result.fen

    @property
    def content_id(self) -> str:
        variations = [[move.to_uci() for move in line.moves] for line in self.result.lines]
        best = self.result.best_move
        identity = [
            self.result.initial_fen, [move.to_uci() for move in self.result.history],
            self.played_move.to_uci(), best.to_uci() if best else None, sorted(variations),
        ]
        return hashlib.sha256(json.dumps(identity, separators=(",", ":")).encode("ascii")).hexdigest()

    def prove_mate(self, *, max_moves: int = 2, node_budget: int = 10_000) -> MateProof | None:
        """Verify the playable position using its saved rule history."""
        return prove_forced_mate(
            parse_fen(self.result.initial_fen), self.result.history,
            max_moves=max_moves, node_budget=node_budget,
        )

    def mate_exercise(self, *, max_moves: int = 2, node_budget: int = 10_000) -> PersonalExercise | None:
        proof = self.prove_mate(max_moves=max_moves, node_budget=node_budget)
        if proof is None:
            return None
        return PersonalExercise(
            self.candidate_id, self.source_game_id, self.report_id, self.result.initial_fen,
            self.result.history, self.played_move, ExerciseGoal.MATE, ProofMethod.RULES,
            proof.lines, (f"mateIn{proof.mate_in}", "mate"), mate_in=proof.mate_in,
            nodes=proof.positions_checked,
        )

    def validation_request(self, job_id: str, *, movetime_ms: int = 250, multipv: int = 4) -> AnalysisRequest:
        return AnalysisRequest(
            job_id, self.result.initial_fen, self.result.history, AnalysisMode.POSITION,
            movetime_ms=movetime_ms, multipv=multipv, validate_played=self.played_move,
        )

    def engine_exercise(self, progress: AnalysisProgress, goal: ExerciseGoal) -> PersonalExercise:
        if progress.status is not JobStatus.COMPLETED or len(progress.results) != 1:
            raise ValueError("Exercise validation search did not complete.")
        result, = progress.results
        provenance = result.validation_provenance
        if (result.initial_fen != self.result.initial_fen or result.history != self.result.history
                or result.configuration.is_mock or not result.configuration.engine_id.startswith("uci1:")
                or not result.validation_lines or result.cached or provenance is None
                or provenance.reference != result.configuration.engine_id):
            raise ValueError("No compatible approved validation search.")
        scores = {}
        for line in result.validation_lines:
            evaluation = line.evaluation
            if evaluation is None or evaluation.bound is not ScoreBound.EXACT:
                raise ValueError("Validation search lacks an exact comparison.")
            scores[line.moves[0]] = (evaluation.kind.value, evaluation.for_player(result.turn)[0])
        if self.played_move not in scores or len(scores) < 2:
            raise ValueError("The historical move was not compared with legal alternatives.")

        def quality(score: tuple[str, int]) -> tuple[int, int]:
            kind, value = score
            if kind == "mate":
                return (2 if value > 0 else 0, -value)
            return 1, value

        best = max(scores.values(), key=quality)
        historic = scores[self.played_move]
        if goal is ExerciseGoal.MATE:
            raise ValueError("Forced mate exercises require a rule proof.")
        if goal is ExerciseGoal.DEFEND and not (historic[0] == "mate" and historic[1] < 0 and quality(best)[0] > 0):
            raise ValueError("The search did not establish an avoidable mating threat.")
        if goal is ExerciseGoal.CORRECT_MISTAKE and (
            quality(best) <= quality(historic)
            or best[0] == historic[0] == "cp" and best[1] - historic[1] < 80
        ):
            raise ValueError("The correction is not sufficiently supported.")
        accepted = tuple(
            (move,) for move, score in sorted(scores.items(), key=lambda item: item[0].to_uci())
            if score == best or best[0] == score[0] == "cp" and best[1] - score[1] <= 25
        )
        return PersonalExercise(
            self.candidate_id, self.source_game_id, self.report_id, result.initial_fen, result.history,
            self.played_move, goal, ProofMethod.ENGINE, accepted,
            engine_ref=result.configuration.engine_id, movetime_ms=result.configuration.movetime_ms,
            comparisons=tuple((move.to_uci(), *score) for move, score in scores.items()),
            engine_binary=provenance.binary_sha256, engine_version=provenance.version or provenance.name,
            engine_options=provenance.effective_options or (),
        )

    def encode(self) -> str:
        data = {
            "schema": CANDIDATE_SCHEMA, "id": self.candidate_id, "profile": self.profile_id,
            "game_id": self.source_game_id, "report_id": self.report_id, "status": self.status,
            "kind": self.category, "played": self.played_move.to_uci(),
            "initial_fen": self.result.initial_fen, "history": [move.to_uci() for move in self.result.history],
            "position": encode_position(self.result),
            **({"validation_note": self.validation_note} if self.validation_note is not None else {}),
        }
        return json.dumps(data, ensure_ascii=True, separators=(",", ":"))

    @classmethod
    def from_report(cls, game_id: int, report: AnalysisProgress, ply: int) -> AnalysisTrainingCandidate:
        moment = next((item for item in critical_moments(report.results) if item.ply - 1 == ply), None)
        if moment is None:
            raise ValueError("The analysis has no verified critical moment at this position.")
        result = report.results[ply]
        candidate = cls("", game_id, report.job_id, moment.played_move, moment.category, result)
        return cls(candidate.content_id, game_id, report.job_id, moment.played_move, moment.category, result)

    @classmethod
    def decode(cls, data: str) -> AnalysisTrainingCandidate:
        try:
            if not isinstance(data, str) or len(data.encode("utf-8")) > MAX_CANDIDATE_BYTES:
                raise ValueError("Training candidate exceeds its size limit.")
            raw = json.loads(data)
            if type(raw["schema"]) is not int or raw["schema"] != CANDIDATE_SCHEMA or raw["profile"] != "local":
                raise ValueError("Unsupported training candidate.")
            if (type(raw["game_id"]) is not int or raw["game_id"] < 1 or not isinstance(raw["report_id"], str)
                    or not 1 <= len(raw["report_id"]) <= 128 or raw["kind"] not in _CATEGORIES):
                raise ValueError("Invalid training provenance.")
            if not isinstance(raw["history"], list) or len(raw["history"]) > MAX_PLIES:
                raise ValueError("Invalid training history.")
            game = ChessGame(parse_fen(raw["initial_fen"]))
            if to_fen(game.initial_state) != raw["initial_fen"]:
                raise ValueError("Invalid canonical training FEN.")
            with game.replay_record():
                for move in raw["history"]:
                    game.play_uci(move)
            result = decode_position(raw["position"], game)
            played = Move.from_uci(raw["played"])
            if (played not in game.rules.legal_moves(game.state) or result.best_move is None
                    or played == result.best_move or not result.lines
                    or result.lines[0].moves[0] != result.best_move
                    or (result.comparison is not None and result.comparison[1].moves[0] != played)):
                raise ValueError("Training candidate cannot be reproduced from its position.")
            status = CandidateStatus(raw["status"])
            if status is CandidateStatus.UNCHECKED:
                raise ValueError("Unsupported candidate validation status.")
            note = raw.get("validation_note")
            if note is not None and (not isinstance(note, str) or not 1 <= len(note) <= 1024):
                raise ValueError("Invalid candidate validation note.")
            candidate = cls(raw["id"], raw["game_id"], raw["report_id"], played, raw["kind"], result,
                            status=status, validation_note=note)
            if candidate.candidate_id != candidate.content_id:
                raise ValueError("Training candidate content identity differs.")
            return candidate
        except (TypeError, KeyError, AttributeError, RecursionError) as error:
            raise ValueError("Invalid training candidate data.") from error
