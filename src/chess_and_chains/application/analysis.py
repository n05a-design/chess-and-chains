"""Tk-free readmodels for the Analysis Studio."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from dataclasses import dataclass

from ..engines.analysis import AnalysisProgress, CriticalMoment, EvaluationKind, ScoreBound, critical_moments


@dataclass(frozen=True, slots=True)
class EvaluationPoint:
    ply: int
    centipawns: int | None
    mate: int | None
    bound: ScoreBound | None
    has_data: bool


@dataclass(frozen=True, slots=True)
class AnalysisStudioView:
    points: tuple[EvaluationPoint, ...]
    critical_moments: tuple[CriticalMoment, ...]
    engine_name: str
    engine_version: str | None
    cached_positions: int


def build_analysis_studio_view(progress: AnalysisProgress) -> AnalysisStudioView:
    points = []
    cached_positions = 0
    engine_name = ""
    engine_version = None
    for result in progress.results:
        if result.cached:
            cached_positions += 1
        engine_name = engine_name or result.configuration.engine_name
        engine_version = engine_version or result.configuration.engine_version
        line = result.lines[0] if result.lines else None
        evaluation = line.evaluation if line is not None else None
        if evaluation is None:
            points.append(EvaluationPoint(len(result.history), None, None, None, False))
        elif evaluation.kind is EvaluationKind.CENTIPAWNS:
            points.append(EvaluationPoint(
                len(result.history), evaluation.value, None, evaluation.bound, True,
            ))
        else:
            points.append(EvaluationPoint(
                len(result.history), None, evaluation.value, evaluation.bound, True,
            ))
    return AnalysisStudioView(
        points=tuple(points),
        critical_moments=critical_moments(progress.results),
        engine_name=engine_name,
        engine_version=engine_version,
        cached_positions=cached_positions,
    )
