"""Present an independent analysis job in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk

from glide_shell import background as glide_background, modal_session, window_lifetime

from ..ai.models import ValidatedExplanation
from ..engines.analysis import AnalysisJob, AnalysisProgress, AnalysisResult, CriticalMoment, EvaluationKind, JobStatus, ScoreBound, critical_moments
from ..i18n import Translator
from .tk_compat import combobox_selection


class AnalysisDialog:
    def __init__(
        self, root: tk.Tk, translate: Translator, analysis: AnalysisJob | AnalysisProgress, background: str,
        save_position: Callable[[AnalysisResult], str] | None = None,
        store_report: Callable[[AnalysisProgress], str] | None = None,
        explain_position: Callable[[AnalysisResult], ValidatedExplanation] | None = None,
    ) -> None:
        self.t = translate
        self.job = analysis if isinstance(analysis, AnalysisJob) else None
        self.store_report = store_report
        self.save_position = save_position
        self.explain_position = explain_position
        self._last_results: tuple[AnalysisResult, ...] = ()
        self._explain_job = None
        self._explain_generation = 0
        self._explain_done = False
        self._explain_result: ValidatedExplanation | None = None
        self._explain_error: str | None = None
        self.explain_button: ttk.Button | None = None
        self.window = modal_session.create_dialog(root, translate("analysis.title"), background=background)
        self._explain_queue = glide_background.TaskQueue(self.window, workers=1, max_pending=1, poll_ms=30)
        self.scope = window_lifetime.scope_for(self.window)
        content = ttk.Frame(self.window, padding=12, style="Glide.TFrame")
        content.pack(fill="both", expand=True)
        self.status = tk.StringVar(self.window)
        ttk.Label(content, textvariable=self.status, style="Glide.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w",
        )
        self.output = tk.Text(content, height=15, width=58, wrap="word", state="disabled", takefocus=True)
        scroll = ttk.Scrollbar(content, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        self.output.grid(row=1, column=0, sticky="nsew", pady=8)
        scroll.grid(row=1, column=1, sticky="ns", pady=8)
        self.cancel = ttk.Button(content, text=translate("button.cancel"), command=self._cancel)
        self.cancel.grid(row=3, column=0, sticky="e")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(1, weight=1)
        self.window.bind("<Escape>", lambda _event: self.window.destroy())
        self.window.bind("<Destroy>", self._on_destroy, add="+")
        self.cancel.focus_set()
        if isinstance(analysis, AnalysisProgress):
            self._show_results(analysis)
        else:
            self._poll()

    def _cancel(self) -> None:
        if self.job is not None and self.job.progress().status is JobStatus.RUNNING:
            self.job.cancel()
            self.cancel.state(["disabled"])
        else:
            self.window.destroy()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.window:
            self._explain_queue.close(wait=False)
            if self.job is not None:
                self.job.cancel()

    def _poll(self) -> None:
        if self.job is None:
            return
        progress = self.job.progress()
        if progress.status is JobStatus.RUNNING:
            self.status.set(self.t("analysis.progress", done=len(progress.results), total=progress.total))
            self.scope.after(100, self._poll)
            return
        self._show_results(progress)
        if progress.status is JobStatus.COMPLETED and self.store_report is not None:
            self.status.set(self.store_report(progress))

    def _show_results(self, progress: AnalysisProgress) -> None:
        self.status.set(self.t("analysis.failed", error=progress.error) if progress.status is JobStatus.FAILED
                        else self.t(f"analysis.{progress.status.value}"))
        lines = []
        for result in progress.results:
            lines.append(self.t("analysis.position_number", ply=len(result.history)))
            if result.outcome != "active":
                lines.append(self.t("analysis.terminal"))
            for variant in result.lines:
                score = variant.evaluation
                display = self.t("analysis.no_score")
                if score is not None:
                    bound = {ScoreBound.EXACT: "", ScoreBound.LOWER: "≥", ScoreBound.UPPER: "≤"}[score.bound]
                    value = f"{score.value / 100:+.2f}" if score.kind is EvaluationKind.CENTIPAWNS else f"M{score.value:+d}"
                    display = f"{bound}{value}"
                lines.append(f"{variant.rank}  {display}  {' '.join(move.to_uci() for move in variant.moves)}")
            if not result.lines and result.best_move is not None:
                lines.append(self.t("analysis.best_move", move=result.best_move.to_uci()))
            lines.append("")
        moments = critical_moments(progress.results)
        if moments:
            if self.save_position is not None:
                self._add_candidate_picker(moments, progress.results)
            lines.append(self.t("analysis.critical"))
            for item in moments:
                category = self.t(f"analysis.moment.{item.category}")
                if item.centipawn_loss is not None:
                    amount = self.t("analysis.moment.loss", loss=item.centipawn_loss)
                    if item.comparison != "same-position":
                        amount = self.t("analysis.moment.estimate", loss=amount)
                    category += f" · {amount}"
                lines.append(self.t("analysis.moment_summary", ply=item.ply, move=item.played_move.to_uci(),
                                    alternative=item.alternative.to_uci(), category=category))
        self.output.configure(state="normal")
        self.output.insert("1.0", "\n".join(lines))
        self.output.configure(state="disabled")
        self._last_results = progress.results
        if self.explain_position is not None and self._last_results and self.explain_button is None:
            content = self.output.master
            self.explain_button = ttk.Button(
                content, text=self.t("analysis.explain"), command=self._start_explain
            )
            self.explain_button.grid(row=3, column=0, sticky="w")
        self.cancel.configure(text=self.t("button.close"))
        self.cancel.state(["!disabled"])

    def _start_explain(self) -> None:
        if self.explain_position is None or not self._last_results or self.explain_button is None:
            return
        if self._explain_job is not None and self._explain_job.state in ("queued", "running"):
            return
        self.explain_button.state(["disabled"])
        self.status.set(self.t("analysis.explain_running"))
        self._explain_done = False
        self._explain_result = None
        self._explain_error = None
        target = self._last_results[-1]
        explain_fn = self.explain_position
        self._explain_generation += 1
        generation = self._explain_generation
        key = ("analysis-explanation", generation)

        def on_done(res: ValidatedExplanation) -> None:
            if generation != self._explain_generation:
                return
            self._explain_done = True
            self._explain_result = res
            self._finish_explain()

        def on_error(exc: BaseException) -> None:
            if generation != self._explain_generation:
                return
            self._explain_done = True
            self._explain_error = str(exc)
            self._finish_explain()

        self._explain_job = self._explain_queue.submit(
            explain_fn,
            target,
            on_done=on_done,
            on_error=on_error,
            priority=10,
            key=key,
        )
        if self._explain_job is None:
            self._explain_done = True
            self._explain_error = "task queue unavailable"
            self._finish_explain()

    def _finish_explain(self) -> None:
        if self.explain_button is not None:
            self.explain_button.state(["!disabled"])
        if self._explain_error is not None:
            self.status.set(self.t("analysis.explain_unavailable", error=self._explain_error))
            return
        res = self._explain_result
        if res is None or not res.ok:
            status = self.t(f"coach.status.{res.status.value}") if res is not None else self.t("coach.status.error")
            self.status.set(self.t("analysis.explain_unavailable", error=status))
            return
        source_key = "coach.inspector.source_model" if res.source == "model" else "coach.inspector.source_deterministic"
        block = [
            f"\n--- {self.t('analysis.explain_header')} ---",
            self.t(source_key),
            "",
            self.t("coach.inspector.summary"),
            res.summary,
        ]
        if res.key_idea:
            block.extend(("", self.t("coach.inspector.key_idea"), res.key_idea))
        if res.referenced_moves_san:
            block.append(self.t("coach.inspector.referenced_moves", moves=", ".join(res.referenced_moves_san)))
        if res.engine_facts:
            block.extend(("", self.t("coach.inspector.engine"), *res.engine_facts))
        if res.knowledge_facts:
            block.extend(("", self.t("coach.inspector.knowledge"), *res.knowledge_facts))
        if res.calculated_alternative:
            block.extend(("", self.t("coach.inspector.alternative"), " ".join(res.calculated_alternative)))
        if res.verified_solution_san:
            block.extend(("", self.t("puzzle.coach_verified_line"), " ".join(res.verified_solution_san)))
        if res.tactical_motifs:
            block.extend(("", self.t("coach.inspector.motifs"), ", ".join(res.tactical_motifs)))
        if res.learning_prompt:
            block.extend(("", self.t("coach.inspector.learning_prompt"), res.learning_prompt))
        if res.caveats:
            block.extend(("", self.t("coach.inspector.caveats"), *res.caveats))
        if res.illegal_moves_blocked:
            block.append(self.t("analysis.explain_blocked_moves", moves=", ".join(res.illegal_moves_blocked)))
        if res.factual_warnings:
            block.extend(("", self.t("coach.inspector.rejected_claims"), ", ".join(res.factual_warnings)))
        self.output.configure(state="normal")
        self.output.insert("end", "\n".join(block) + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")
        self.status.set(self.t(f"coach.status.{res.status.value}"))

    def _add_candidate_picker(
        self, moments: tuple[CriticalMoment, ...], results: tuple[AnalysisResult, ...],
    ) -> None:
        positions = {len(result.history): result for result in results}
        save_position = self.save_position
        if save_position is None:
            return
        content = self.output.master
        choices = ttk.Combobox(
            content, state="readonly",
            values=[self.t("analysis.position_number", ply=item.ply - 1) for item in moments],
        )
        choices.grid(row=2, column=0, sticky="w")
        choices.current(0)

        def save() -> None:
            index = combobox_selection(choices, len(moments))
            if index is not None:
                self.status.set(save_position(positions[moments[index].ply - 1]))

        ttk.Button(content, text=self.t("analysis.save_position"), command=save).grid(row=2, column=0, sticky="e")
