"""Local Resources & Diagnostics dialog in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk

from glide_shell import background, modal_session, window_lifetime

from ..ai import AIConfig, AIStatus, LMStudioProvider
from ..resources import ResourceManager


class ResourcesDialog:
    """Display local resource status with opt-in SHA-256 and LM Studio checks."""

    def __init__(self, app, *, manager: ResourceManager | None = None) -> None:
        self.app = app
        self.t = app.t
        self._manager = manager or ResourceManager()
        self._cancel = threading.Event()
        self._worker_done = False
        self._worker_text = ""
        self._ai_job = None
        self._ai_queue = background.TaskQueue(app.root, workers=1, max_pending=1, poll_ms=30)

        w = self.window = modal_session.create_dialog(
            app.root, self.t("resources.title"), background=app.theme.acetate,
            transient=bool(app.root.winfo_viewable()),
        )
        self.scope = window_lifetime.scope_for(w)
        w.columnconfigure(0, weight=1)
        w.rowconfigure(0, weight=1)

        self.output = tk.Text(w, width=68, height=16, wrap="word", state="disabled", takefocus=True)
        self.output.grid(row=0, column=0, padx=10, pady=(10, 6), sticky="nsew")

        bar = ttk.Frame(w, padding=(10, 4, 10, 10), style="Glide.TFrame")
        bar.grid(row=1, column=0, sticky="ew")
        self.status_var = tk.StringVar(w, value="")
        ttk.Label(bar, textvariable=self.status_var, style="Glide.TLabel").pack(side="left", expand=True, fill="x")

        self.verify_btn = ttk.Button(bar, text=self.t("resources.verify_sha"), command=self._verify_hashes)
        self.verify_btn.pack(side="right", padx=(4, 0))
        self.ai_btn = ttk.Button(bar, text=self.t("resources.check_ai"), command=self._check_ai)
        self.ai_btn.pack(side="right", padx=(4, 0))

        w.bind("<Escape>", lambda _e: w.destroy())
        w.bind("<Destroy>", self._on_destroy, add="+")
        self._render_diagnostics(verify_hashes=False)

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.window:
            self._cancel.set()
            self._ai_queue.close(wait=False)

    def _format_diagnostics(self, *, verify_hashes: bool, ai_live: str | None = None) -> str:
        diag = self._manager.diagnostics(verify_hashes=verify_hashes)
        lines = []
        labels = {
            "engine": self.t("resources.engine"),
            "puzzle_pack": self.t("resources.puzzles"),
            "ai_provider": self.t("resources.ai"),
        }
        for key in ("engine", "puzzle_pack", "ai_provider"):
            item = diag[key]
            lines.append(f"[{labels[key]}] {item.name} — {item.status.value.upper()}")
            if item.path is not None:
                lines.append(f"  Path: {item.path}")
            if item.endpoint is not None:
                lines.append(f"  Endpoint: {item.endpoint} (model: {item.model})")
            lines.append(f"  Source: {item.source}")
            if item.actual_sha256:
                lines.append(f"  SHA-256: {item.actual_sha256}")
            lines.append(f"  Info: {item.message}")
            if key == "ai_provider" and ai_live is not None:
                lines.append(f"  Live check: {ai_live}")
            lines.append("")
        return "\n".join(lines)

    def _set_output(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def _render_diagnostics(self, *, verify_hashes: bool) -> None:
        self._set_output(self._format_diagnostics(verify_hashes=verify_hashes))
        self.status_var.set(self.t("resources.status_ready"))

    def _verify_hashes(self) -> None:
        self.verify_btn.state(["disabled"])
        self.status_var.set(self.t("resources.verifying"))
        self._worker_done = False

        def worker() -> None:
            try:
                self._worker_text = self._format_diagnostics(verify_hashes=True)
            finally:
                self._worker_done = True

        threading.Thread(target=worker, daemon=True, name="res-sha256").start()
        self.scope.after(100, self._poll_worker)

    def _check_ai(self) -> None:
        if self._ai_job is not None and self._ai_job.state in ("queued", "running"):
            return
        self.ai_btn.state(["disabled"])
        self.status_var.set(self.t("coach.setup.checking"))
        config = AIConfig(
            base_url=self.app.settings.coach_endpoint,
            model=self.app.settings.coach_model,
            enabled=True,
        )

        def worker() -> None:
            return LMStudioProvider(config).health_check()

        def done(status: AIStatus) -> None:
            self._ai_job = None
            self.ai_btn.state(["!disabled"])
            self._set_output(self._format_diagnostics(
                verify_hashes=False,
                ai_live=self.t(f"coach.status.{status.value}"),
            ))
            self.status_var.set(self.t("resources.status_ready"))

        def failed(_error: BaseException) -> None:
            self._ai_job = None
            self.ai_btn.state(["!disabled"])
            self._set_output(self._format_diagnostics(
                verify_hashes=False,
                ai_live=self.t("coach.status.error"),
            ))
            self.status_var.set(self.t("resources.status_ready"))

        self._ai_job = self._ai_queue.submit(
            worker,
            on_done=done,
            on_error=failed,
            priority=10,
            key="resources-ai-check",
        )
        if self._ai_job is None:
            self.ai_btn.state(["!disabled"])
            self.status_var.set(self.t("coach.status.busy"))

    def _poll_worker(self) -> None:
        if self._cancel.is_set():
            return
        if not self._worker_done:
            self.scope.after(100, self._poll_worker)
            return
        self.verify_btn.state(["!disabled"])
        self.ai_btn.state(["!disabled"])
        self._set_output(self._worker_text)
        self.status_var.set(self.t("resources.status_ready"))
