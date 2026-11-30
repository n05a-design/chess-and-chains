"""Interactive Chess Knowledge Library dialog in the existing desktop shell.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from collections.abc import Callable
import threading
import tkinter as tk
from tkinter import ttk

from glide_shell import modal_session, window_lifetime

from ..ai.models import ValidatedExplanation
from ..chess import parse_fen
from ..chess.knowledge import (
    KnowledgeCategory,
    KnowledgeDifficulty,
    KnowledgeTopic,
    search_topics,
)
from .board import BoardCanvas
from .pieces import OwnerSvgPieces

_CATEGORIES: tuple[KnowledgeCategory, ...] = (
    KnowledgeCategory.BASICS,
    KnowledgeCategory.TACTICS,
    KnowledgeCategory.POSITIONAL,
    KnowledgeCategory.PAWN_STRUCTURES,
    KnowledgeCategory.OPENINGS,
    KnowledgeCategory.MIDDLEGAME,
    KnowledgeCategory.ENDGAMES,
    KnowledgeCategory.DECISION_MAKING,
)


class KnowledgeDialog:
    """Browse 8-category deterministic chess knowledge with live board preview and actions."""

    def __init__(
        self,
        app,
        *,
        on_load_fen: Callable[[str], None] | None = None,
        on_practice_themes: Callable[[tuple[str, ...]], None] | None = None,
        on_explain_topic: Callable[[KnowledgeTopic], ValidatedExplanation] | None = None,
    ) -> None:
        self.app = app
        self.t = app.t
        self._is_de = (getattr(app.t, "locale", "en") or "en").startswith("de")
        self._on_load_fen = on_load_fen
        self._on_practice_themes = on_practice_themes
        self._on_explain_topic = on_explain_topic
        self._topics: tuple[KnowledgeTopic, ...] = ()
        self._selected: KnowledgeTopic | None = None
        self._explain_cancel = threading.Event()
        self._explain_done = False
        self._explain_result: ValidatedExplanation | None = None
        self._explain_error: str | None = None

        w = self.window = modal_session.create_dialog(
            app.root, self.t("knowledge.title"), background=app.theme.acetate,
            transient=bool(app.root.winfo_viewable()),
        )
        self.scope = window_lifetime.scope_for(w)
        w.columnconfigure(0, weight=1)
        w.rowconfigure(1, weight=1)

        top = ttk.Frame(w, padding=(10, 10, 10, 4), style="Glide.TFrame")
        top.grid(row=0, column=0, sticky="ew")
        ttk.Label(top, text=self.t("knowledge.category"), style="Glide.TLabel").pack(side="left", padx=(0, 4))
        self.category_var = tk.StringVar(w, value="all")
        self.category_box = ttk.Combobox(
            top, state="readonly", width=18, textvariable=self.category_var,
            values=("all", *(c.value for c in _CATEGORIES)), style="Glide.TCombobox",
        )
        self.category_box.pack(side="left", padx=(0, 8))
        self.category_box.bind("<<ComboboxSelected>>", lambda _e: self._refresh())

        ttk.Label(top, text=self.t("knowledge.difficulty"), style="Glide.TLabel").pack(side="left", padx=(0, 4))
        self.difficulty_var = tk.StringVar(w, value="all")
        self.difficulty_box = ttk.Combobox(
            top, state="readonly", width=14, textvariable=self.difficulty_var,
            values=("all", *(d.value for d in KnowledgeDifficulty)), style="Glide.TCombobox",
        )
        self.difficulty_box.pack(side="left", padx=(0, 8))
        self.difficulty_box.bind("<<ComboboxSelected>>", lambda _e: self._refresh())

        ttk.Label(top, text=self.t("knowledge.search"), style="Glide.TLabel").pack(side="left", padx=(0, 4))
        self.search_var = tk.StringVar(w, value="")
        self.search_entry = ttk.Entry(top, width=20, textvariable=self.search_var)
        self.search_entry.pack(side="left")
        self.search_var.trace_add("write", lambda *_args: self._refresh())

        body = ttk.Frame(w, padding=10, style="Glide.TFrame")
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=2)
        body.columnconfigure(2, weight=2)
        body.rowconfigure(0, weight=1)

        self.listbox = tk.Listbox(body, width=32, height=18, exportselection=False)
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.listbox.bind("<<ListboxSelect>>", lambda _e: self._on_select())

        self.board = BoardCanvas(
            body, lambda _move: None, renderer=OwnerSvgPieces(piece_set=app.board.piece_set),
            artwork=app.board._artwork, translator=self.t, theme=app.theme,
        )
        self.board.configure(width=320, height=320)
        self.board.set_orientation(app.orientation)
        self.board.grid(row=0, column=1, sticky="nw", padx=(0, 8))

        right = ttk.Frame(body, style="Glide.TFrame")
        right.grid(row=0, column=2, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        self.detail = tk.Text(right, width=42, height=18, wrap="word", state="disabled", takefocus=True)
        self.detail.grid(row=0, column=0, sticky="nsew")

        actions = ttk.Frame(w, padding=(10, 4, 10, 10), style="Glide.TFrame")
        actions.grid(row=2, column=0, sticky="ew")
        self.status_var = tk.StringVar(w, value="")
        ttk.Label(actions, textvariable=self.status_var, style="Glide.TLabel").pack(side="left", expand=True, fill="x")

        self.load_btn = ttk.Button(actions, text=self.t("knowledge.load_board"), command=self._load_onto_board)
        self.load_btn.pack(side="right", padx=(4, 0))
        self.puzzle_btn = ttk.Button(actions, text=self.t("knowledge.practice_puzzles"), command=self._practice_puzzles)
        self.puzzle_btn.pack(side="right", padx=(4, 0))
        self.explain_btn = ttk.Button(actions, text=self.t("knowledge.explain_ai"), command=self._start_explain)
        if self._on_explain_topic is not None:
            self.explain_btn.pack(side="right", padx=(4, 0))

        w.bind("<Escape>", lambda _e: w.destroy())
        w.bind("<Destroy>", self._on_destroy, add="+")
        self._refresh()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.window:
            self._explain_cancel.set()

    def _refresh(self) -> None:
        cat_val = self.category_var.get()
        diff_val = self.difficulty_var.get()
        cat = None if cat_val == "all" else KnowledgeCategory(cat_val)
        diff = None if diff_val == "all" else KnowledgeDifficulty(diff_val)
        self._topics = search_topics(self.search_var.get(), category=cat, difficulty=diff)
        self.listbox.delete(0, "end")
        for topic in self._topics:
            title = topic.title_de if self._is_de else topic.title_en
            self.listbox.insert("end", f"[{topic.category.value}] {title}")
        if self._topics:
            self.listbox.selection_set(0)
            self._show_topic(self._topics[0])
        else:
            self._selected = None
            self._set_detail("")
            self.load_btn.state(["disabled"])
            self.puzzle_btn.state(["disabled"])

    def _on_select(self) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = int(sel[0])
        if 0 <= idx < len(self._topics):
            self._show_topic(self._topics[idx])

    def _show_topic(self, topic: KnowledgeTopic) -> None:
        self._selected = topic
        self.board.set_position(parse_fen(topic.example_fen), (), None, False)
        title = topic.title_de if self._is_de else topic.title_en
        summary = topic.summary_de if self._is_de else topic.summary_en
        facts = topic.facts_de if self._is_de else topic.facts_en
        mistakes = topic.typical_mistakes_de if self._is_de else topic.typical_mistakes_en
        lines = [title, f"({topic.category.value} · {topic.difficulty.value})", "", summary, ""]
        lines.append(self.t("knowledge.facts") + ":")
        for fact in facts:
            lines.append(f"• {fact}")
        if mistakes:
            lines.append("")
            lines.append(self.t("knowledge.mistakes") + ":")
            for m in mistakes:
                lines.append(f"• {m}")
        if topic.prerequisites:
            lines.append("")
            lines.append(f"{self.t('knowledge.prereqs')}: {', '.join(topic.prerequisites)}")
        self._set_detail("\n".join(lines))
        self.load_btn.state(["!disabled"] if self._on_load_fen is not None else ["disabled"])
        self.puzzle_btn.state(["!disabled"] if (self._on_practice_themes is not None and topic.puzzle_themes) else ["disabled"])

    def _set_detail(self, text: str) -> None:
        self.detail.configure(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", text)
        self.detail.configure(state="disabled")

    def _load_onto_board(self) -> None:
        if self._selected is None or self._on_load_fen is None:
            return
        self._on_load_fen(self._selected.example_fen)
        self.status_var.set(self.t("knowledge.loaded_status"))

    def _practice_puzzles(self) -> None:
        if self._selected is None or self._on_practice_themes is None or not self._selected.puzzle_themes:
            return
        themes = self._selected.puzzle_themes
        self.window.destroy()
        self._on_practice_themes(themes)

    def _start_explain(self) -> None:
        if self._selected is None or self._on_explain_topic is None:
            return
        self.explain_btn.state(["disabled"])
        self.status_var.set(self.t("analysis.explain_running"))
        self._explain_done = False
        self._explain_result = None
        self._explain_error = None
        topic = self._selected
        fn = self._on_explain_topic

        def worker() -> None:
            try:
                self._explain_result = fn(topic)
            except Exception as exc:
                self._explain_error = str(exc)
            finally:
                self._explain_done = True

        threading.Thread(target=worker, daemon=True, name="knowledge-ai").start()
        self.scope.after(100, self._poll_explain)

    def _poll_explain(self) -> None:
        if self._explain_cancel.is_set():
            return
        if not self._explain_done:
            self.scope.after(100, self._poll_explain)
            return
        self.explain_btn.state(["!disabled"])
        if self._explain_error is not None:
            self.status_var.set(self.t("analysis.explain_unavailable", error=self._explain_error))
            return
        res = self._explain_result
        if res is None or not res.ok:
            err = res.error if res is not None and res.error else "unavailable"
            self.status_var.set(self.t("analysis.explain_unavailable", error=err))
            return
        self.detail.configure(state="normal")
        self.detail.insert("end", f"\n\n--- {self.t('analysis.explain_header')} ---\n{res.summary}\n")
        if res.key_idea:
            self.detail.insert("end", f"{res.key_idea}\n")
        self.detail.see("end")
        self.detail.configure(state="disabled")
        self.status_var.set(self.t("analysis.explain_header"))
