"""Opt-in settings and explicit local-provider checks for the chess coach."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from glide_shell import background, modal_session, window_lifetime
from glide_shell.settings_registry import Setting, SettingsRegistry

from ..ai import AIConfig, LMStudioProvider, TimeoutProfile


class CoachSetupDialog:
    def __init__(self, app) -> None:
        self.app = app
        self.t = app.t
        self._job = None
        self.window = modal_session.create_dialog(
            app.root,
            self.t("coach.setup.title"),
            background=app.theme.acetate,
            transient=bool(app.root.winfo_viewable()),
        )
        self.scope = window_lifetime.scope_for(self.window)
        self.queue = background.TaskQueue(self.window, workers=1, max_pending=1, poll_ms=30)
        self.registry = SettingsRegistry((
            Setting("coach_enabled", "bool", False, "coach", "Enabled"),
            Setting("coach_provider", "choice", "lm_studio", "coach", "Provider", choices=("lm_studio",)),
            Setting("coach_endpoint", "str", "http://127.0.0.1:1234", "coach", "Local endpoint"),
            Setting("coach_model", "str", "", "coach", "Installed model"),
            Setting(
                "coach_explanation_level", "choice", "intermediate", "coach", "Explanation level",
                choices=("beginner", "intermediate", "advanced"),
            ),
            Setting(
                "coach_timeout_profile", "choice", "standard", "coach", "Timeout profile",
                choices=("fast", "standard", "deep", "benchmark"),
            ),
        ))
        self.window.columnconfigure(0, weight=1)
        self.window.rowconfigure(0, weight=1)
        body = ttk.Frame(self.window, padding=16, style="Glide.TFrame")
        body.grid(row=0, column=0, sticky="nsew")
        body.columnconfigure(1, weight=1)

        self.enabled_var = tk.BooleanVar(self.window, value=app.settings.coach_enabled)
        self.provider_var = tk.StringVar(self.window, value=self.t("coach.setup.lm_studio"))
        self.endpoint_var = tk.StringVar(self.window, value=app.settings.coach_endpoint)
        self.model_var = tk.StringVar(self.window, value=app.settings.coach_model)
        self.level_var = tk.StringVar(self.window, value=app.settings.coach_explanation_level)
        self.timeout_var = tk.StringVar(self.window, value=app.settings.coach_timeout_profile)
        self.status_var = tk.StringVar(
            self.window,
            value=self.t("coach.setup.disabled") if not app.settings.coach_enabled else self.t("coach.setup.not_checked"),
        )

        ttk.Label(body, text=self.t("coach.setup.description"), style="Glide.TLabel", wraplength=560).grid(
            row=0, column=0, columnspan=3, sticky="ew", pady=(0, 12),
        )
        self.enabled_check = ttk.Checkbutton(
            body, text=self.t("coach.setup.enabled"), variable=self.enabled_var,
        )
        self.enabled_check.grid(row=1, column=0, columnspan=3, sticky="w", pady=4)
        self._label(body, 2, self.t("coach.setup.provider"))
        self.provider_box = ttk.Combobox(
            body, state="readonly", textvariable=self.provider_var,
            values=(self.t("coach.setup.lm_studio"),),
        )
        self.provider_box.grid(row=2, column=1, columnspan=2, sticky="ew", pady=4)
        self.provider_box.current(0)

        self._label(body, 3, self.t("coach.setup.endpoint"))
        self.endpoint_entry = ttk.Entry(body, textvariable=self.endpoint_var)
        self.endpoint_entry.grid(row=3, column=1, columnspan=2, sticky="ew", pady=4)
        self._label(body, 4, self.t("coach.setup.model"))
        self.model_box = ttk.Combobox(body, state="readonly", textvariable=self.model_var, values=())
        self.model_box.grid(row=4, column=1, sticky="ew", pady=4)
        self.refresh_models_button = ttk.Button(
            body, text=self.t("coach.setup.list_models"), command=self._list_models,
        )
        self.refresh_models_button.grid(row=4, column=2, sticky="ew", padx=(8, 0), pady=4)
        self._label(body, 5, self.t("coach.setup.level"))
        self.level_box = ttk.Combobox(
            body,
            state="readonly",
            textvariable=self.level_var,
            values=tuple(self.t(f"coach.level.{value}") for value in self.registry.get("coach_explanation_level").choices),
        )
        self.level_box.grid(row=5, column=1, columnspan=2, sticky="ew", pady=4)
        self._set_combo_choice(self.level_box, self.level_var, "coach_explanation_level", app.settings.coach_explanation_level)
        self._label(body, 6, self.t("coach.setup.timeout"))
        self.timeout_box = ttk.Combobox(
            body,
            state="readonly",
            textvariable=self.timeout_var,
            values=tuple(self.t(f"coach.timeout.{value}") for value in self.registry.get("coach_timeout_profile").choices),
        )
        self.timeout_box.grid(row=6, column=1, columnspan=2, sticky="ew", pady=4)
        self._set_combo_choice(self.timeout_box, self.timeout_var, "coach_timeout_profile", app.settings.coach_timeout_profile)

        self.status_label = ttk.Label(body, textvariable=self.status_var, style="Glide.TLabel", wraplength=560)
        self.status_label.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(12, 8))
        buttons = ttk.Frame(body, style="Glide.TFrame")
        buttons.grid(row=8, column=0, columnspan=3, sticky="ew")
        self.test_button = ttk.Button(
            buttons, text=self.t("coach.setup.test"), command=self._test_connection,
        )
        self.test_button.pack(side="left")
        self.save_button = ttk.Button(
            buttons, text=self.t("coach.setup.save"), command=self._save,
        )
        self.save_button.pack(side="right", padx=(8, 0))
        self.close_button = ttk.Button(
            buttons, text=self.t("button.cancel"), command=self.window.destroy,
        )
        self.close_button.pack(side="right")
        self.window.bind("<Escape>", lambda _event: self.window.destroy())
        self.window.bind("<Destroy>", self._on_destroy, add="+")
        self.endpoint_entry.focus_set()

    @staticmethod
    def _label(parent, row: int, text: str) -> None:
        ttk.Label(parent, text=text, style="Glide.TLabel").grid(
            row=row, column=0, sticky="w", padx=(0, 12), pady=4,
        )

    def _set_combo_choice(self, widget, variable, key: str, value: str) -> None:
        choices = self.registry.get(key).choices
        if key == "coach_explanation_level":
            labels = tuple(self.t(f"coach.level.{choice}") for choice in choices)
        else:
            labels = tuple(self.t(f"coach.timeout.{choice}") for choice in choices)
        widget.configure(values=labels)
        variable.set(self.t(f"coach.{('level' if key == 'coach_explanation_level' else 'timeout')}.{value}"))

    def _config(self, *, enabled: bool) -> AIConfig:
        return AIConfig(
            base_url=self.endpoint_var.get().strip(),
            model=self.model_var.get().strip(),
            enabled=enabled,
            timeout_profile=TimeoutProfile(self._selected_key(self.timeout_var.get(), "coach_timeout_profile")),
        )

    def _selected_key(self, display_value: str, setting_key: str) -> str:
        setting = self.registry.get(setting_key)
        if setting_key == "coach_explanation_level":
            prefix = "coach.level."
        else:
            prefix = "coach.timeout."
        for choice in setting.choices:
            if display_value in (choice, self.t(f"{prefix}{choice}")):
                return choice
        raise ValueError(f"{setting_key} is not a supported selection.")

    def _probe(self, *, list_models: bool) -> None:
        if self._job is not None and self._job.state in ("queued", "running"):
            return
        self.test_button.state(["disabled"])
        self.refresh_models_button.state(["disabled"])
        self.status_var.set(self.t("coach.setup.checking"))
        try:
            config = self._config(enabled=True)
        except ValueError:
            self.status_var.set(self.t("coach.setup.invalid"))
            self.test_button.state(["!disabled"])
            self.refresh_models_button.state(["!disabled"])
            return

        def work():
            provider = LMStudioProvider(config)
            models = provider.list_models() if list_models else ()
            return provider.health_check(), models

        def done(result) -> None:
            self._job = None
            status, models = result
            if list_models:
                self.model_box.configure(values=models)
                if self.model_var.get() not in models:
                    self.model_var.set("")
            self.status_var.set(self.t(f"coach.status.{status.value}"))
            self.test_button.state(["!disabled"])
            self.refresh_models_button.state(["!disabled"])

        def failed(_error: BaseException) -> None:
            self._job = None
            self.status_var.set(self.t("coach.status.error"))
            self.test_button.state(["!disabled"])
            self.refresh_models_button.state(["!disabled"])

        self._job = self.queue.submit(
            work,
            on_done=done,
            on_error=failed,
            priority=10,
            key="coach-setup-probe",
        )
        if self._job is None:
            self.status_var.set(self.t("coach.status.busy"))
            self.test_button.state(["!disabled"])
            self.refresh_models_button.state(["!disabled"])

    def _test_connection(self) -> None:
        self._probe(list_models=False)

    def _list_models(self) -> None:
        self._probe(list_models=True)

    def _save(self) -> None:
        raw = {
            "coach_enabled": self.enabled_var.get(),
            "coach_provider": "lm_studio",
            "coach_endpoint": self.endpoint_var.get().strip(),
            "coach_model": self.model_var.get().strip(),
            "coach_explanation_level": self._selected_key(self.level_var.get(), "coach_explanation_level"),
            "coach_timeout_profile": self._selected_key(self.timeout_var.get(), "coach_timeout_profile"),
        }
        try:
            LMStudioProvider(self._config(enabled=raw["coach_enabled"]))
        except ValueError:
            self.status_var.set(self.t("coach.setup.invalid"))
            return
        values, problems = self.registry.normalize(raw)
        if problems:
            self.status_var.set(self.t("coach.setup.invalid"))
            return
        try:
            self.app._store_settings(**values)
        except (OSError, ValueError):
            self.status_var.set(self.t("coach.setup.save_error"))
            return
        self.window.destroy()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.window:
            self.queue.close(wait=False)
