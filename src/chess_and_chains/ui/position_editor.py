"""Native board editor backed by the headless position commands.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from glide_shell import desktop_adapter, modal_session
from glide_shell.controls import ShellButton
from glide_shell.symbol_picker import SymbolPicker
from glide_shell.symbols import Symbol, SymbolRegistry, SymbolState

from .dialogs import place_dialog
from ..chess import CastlingRights, Color, GameStatus, INITIAL_FEN, Piece, PieceType, parse_square, square_name
from ..chess.position_identity import PositionPath
from ..chess.positions import PositionDraft, PositionEditor, PositionIntent, PositionStatus
from ..storage import Database, StorageError
from ..storage.exchange import MAX_FEN_FILE_BYTES, write_fen_file
from ..storage.positions import SavedPosition
from .board import BoardCanvas
from .glide_views import shell_roles
from .pieces import OwnerSvgPieces
from .theme import StyledButton
from .tk_compat import combobox_index, combobox_selection


def position_outcome_label(translator, status: GameStatus, winner: Color) -> str:
    if status is GameStatus.CHECKMATE:
        return translator("status.checkmate", side=translator(f"side.{winner.name.lower()}"))
    key = {
        GameStatus.STALEMATE: "status.stalemate",
        GameStatus.DRAW_INSUFFICIENT_MATERIAL: "status.insufficient",
        GameStatus.DRAW_DEAD_POSITION: "status.dead_position",
        GameStatus.DRAW_FIVEFOLD_REPETITION: "status.fivefold",
        GameStatus.DRAW_SEVENTY_FIVE_MOVE: "status.seventyfive",
    }.get(status, "status.finished")
    return translator(key)


class EditorBoard(BoardCanvas):
    """Route board gestures to editor commands rather than chess moves."""

    def __init__(self, parent, on_square, on_drag, **options):
        super().__init__(parent, lambda _: None, **options)
        self._edit_square = on_square
        self._edit_drag = on_drag

    def _on_button_press(self, event):
        self.focus_set()
        self._press_square = self._square_at(event.x, event.y)
        if self._press_square is not None:
            self._set_focus_square(self._press_square)

    def _on_drag(self, _event):
        pass

    def _on_button_release(self, event):
        source = self._press_square
        self._press_square = None
        target = self._square_at(event.x, event.y)
        if target is not None:
            self._set_focus_square(target)
            if source is not None and target != source:
                self._edit_drag(source, target)
            else:
                self._edit_square(target)

    def _activate_focus(self):
        if self._focused_square is not None:
            self._edit_square(self._focused_square)
        else:
            self._move_focus("Right")


class PositionEditorDialog:
    def __init__(self, parent, translator, theme, draft: PositionDraft, db: Database | None, *,
                 piece_set="original", orientation="white", artwork=None, source_path: PositionPath | None = None,
                 source=None, intents=tuple(PositionIntent)[:4], saved_position: SavedPosition | None = None):
        self.t = translator
        self.roles = shell_roles(theme)
        self.symbol_state = SymbolState()
        if saved_position is not None:
            draft = saved_position.draft
            source = saved_position.source
            source_path = None
        self.editor = PositionEditor(draft)
        self.db = db
        self.source = source
        self.source_path = source_path
        self.entry: SavedPosition | None = saved_position
        self.result = None
        self._saved = (
            (saved_position.draft, saved_position.title, saved_position.note)
            if saved_position is not None else (draft, "", "")
        )
        self._selected = None
        w = self.window = modal_session.create_dialog(
            parent, self.t("editor.title"), background=theme.acetate,
            transient=bool(parent.winfo_viewable()), withdrawn=True,
        )
        w.columnconfigure(0, weight=1)
        w.rowconfigure(0, weight=1)
        frame = ttk.Frame(w, padding=12, style="Glide.TFrame")
        frame.grid(sticky="nsew")
        frame.columnconfigure(0, weight=3)
        frame.columnconfigure(1, weight=2)
        frame.rowconfigure(0, weight=1)
        self.focus_detail = tk.StringVar(w)
        self.piece_renderer = OwnerSvgPieces(piece_set=piece_set)
        self.board = EditorBoard(
            frame, self._square, self._drag, translator=translator, theme=theme, artwork=artwork,
            renderer=self.piece_renderer, on_selection_changed=self.focus_detail.set,
        )
        self.board.configure(width=380, height=380)
        self.board.set_orientation(orientation)
        self.board.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 12))
        ttk.Label(frame, textvariable=self.focus_detail, style="Glide.TLabel").grid(row=2, column=0, sticky="w")
        controls = ttk.Frame(frame, style="Glide.TFrame")
        controls.grid(row=0, column=1, sticky="new", pady=(0, 8))
        controls.columnconfigure(1, weight=1)
        self.pieces = tuple(Piece(color, kind) for color in Color for kind in PieceType)
        tools = ttk.Frame(controls, style="Glide.TFrame")
        tools.grid(row=0, column=0, columnspan=2, sticky="ew")
        # Keep the native textual selector for move/erase and assistive technology.
        self.palette = ttk.Combobox(
            tools, state="readonly", values=(self.t("editor.move"), self.t("editor.erase"), *(
                f"{self.t(f'side.{p.color.name.lower()}')} · {self.t(f'piece.{p.kind.name.lower()}')}"
                for p in self.pieces
            )), width=21, style="Glide.TCombobox",
        )
        self.palette.current(0)
        self.palette.pack(side="left", fill="x", expand=True)
        self.piece_picker = ShellButton(tools, self.t("editor.piece_picker"), self._pick_piece,
                                        self.roles, size="small")
        self.piece_picker.pack(side="right", padx=(6, 0))
        self.palette.bind("<<ComboboxSelected>>", self._clear_selection)
        self.turn = ttk.Combobox(controls, width=12, state="readonly",
                                 values=(self.t("side.white"), self.t("side.black")), style="Glide.TCombobox")
        self.turn.bind("<<ComboboxSelected>>", self._metadata)
        self.flags = [tk.BooleanVar(w) for _ in range(4)]
        rights = ttk.Frame(controls, style="Glide.TFrame")
        for flag, label in zip(self.flags, "KQkq", strict=True):
            ttk.Checkbutton(rights, text=label, variable=flag, command=self._metadata).pack(side="left")
        self.ep, self.halfmove, self.fullmove = (tk.StringVar(w) for _ in range(3))
        self.title, self.note, self.fen = (tk.StringVar(w) for _ in range(3))
        if saved_position is not None:
            self.title.set(saved_position.title)
            self.note.set(saved_position.note)
        for row, (key, entry) in enumerate((
            ("editor.turn", self.turn), ("editor.castling", rights),
            ("editor.ep", self._entry(controls, self.ep)), ("editor.halfmove", self._entry(controls, self.halfmove)),
            ("editor.fullmove", self._entry(controls, self.fullmove)), ("editor.name", self._entry(controls, self.title)),
            ("editor.note", self._entry(controls, self.note)), ("editor.fen", self._entry(controls, self.fen)),
        ), start=1):
            ttk.Label(controls, text=self.t(key), style="Glide.TLabel").grid(row=row, column=0, sticky="w", padx=(0, 6))
            entry.grid(row=row, column=1, sticky="ew", pady=2)
        for entry in controls.winfo_children():
            if isinstance(entry, ttk.Entry) and str(entry.cget("textvariable")) in (
                str(self.ep), str(self.halfmove), str(self.fullmove),
            ):
                entry.bind("<Return>", self._metadata)
        buttons = ttk.Frame(frame, style="Glide.TFrame")
        buttons.grid(row=1, column=1, sticky="new")
        for index, (key, command) in enumerate((
            ("editor.set_meta", self._metadata), ("editor.flip", self._flip),
            ("editor.clear", lambda: self._apply(PositionDraft.empty())),
            ("editor.reset", lambda: self._apply(PositionDraft.from_fen(INITIAL_FEN))),
            ("button.undo", self._undo), ("button.redo", self._redo),
            ("editor.apply_fen", self._take_fen), ("editor.open_fen", self._open_fen),
            ("position.copy", self._copy), ("position.save", self._export),
            ("editor.save", self._save), ("editor.open", self._open),
            ("editor.duplicate", lambda: self._save(as_copy=True)), ("editor.archive", self._archive),
            ("editor.delete", self._delete),
        )):
            self._button(buttons, key, command, index)
        actions = ttk.Frame(frame, style="Glide.TFrame")
        actions.grid(row=3, column=0, columnspan=2, sticky="ew")
        self._action_buttons = {
            intent: self._button(actions, f"editor.action.{intent.value}", lambda selected=intent: self._launch(selected), i)
            for i, intent in enumerate(intents)
        }
        self.feedback = ttk.Label(frame, style="Glide.TLabel", wraplength=560)
        self.feedback.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        w.protocol("WM_DELETE_WINDOW", self._close)
        w.bind("<Escape>", self._close)
        self._refresh()
        place_dialog(w, parent)
        w.deiconify()
        self.board.focus_set()

    @staticmethod
    def _entry(parent, value):
        return ttk.Entry(parent, textvariable=value, width=18, style="Glide.TEntry")

    def _button(self, frame, key, command, index):
        button = StyledButton(frame, text=self.t(key), command=command, style="Glide.TButton")
        button.grid(row=index // 3, column=index % 3, sticky="ew", padx=(0, 4), pady=(3, 0))
        return button

    def _refresh(self):
        view = self.editor.view()
        draft = view.draft
        self.board.set_position(draft.board_state(), (), None, False)
        self.turn.current(0 if draft.turn is Color.WHITE else 1)
        for index, flag in enumerate(self.flags):
            flag.set(bool(int(draft.castling_rights) & (1 << index)))
        self.ep.set(square_name(draft.en_passant) if draft.en_passant is not None else "-")
        self.halfmove.set(str(draft.halfmove_clock))
        self.fullmove.set(str(draft.fullmove_number))
        self.fen.set(draft.draft_fen())
        report = view.validation
        text = self.t(f"editor.status.{report.status.value}")
        if report.issues:
            messages = []
            for issue in report.issues:
                squares = ", ".join(map(square_name, issue.squares[:8]))
                messages.append(self.t(f"editor.issue.{issue.code}") + (f" ({squares})" if squares else ""))
            text += " · " + " · ".join(messages)
        if report.outcome is not None and report.status is PositionStatus.TERMINAL:
            text += " · " + position_outcome_label(self.t, report.outcome, draft.turn.opposite)
        self.feedback.configure(text=text)
        for intent, button in self._action_buttons.items():
            allowed = report.status is PositionStatus.ACTIVE or (
                report.status is PositionStatus.TERMINAL
                and intent in (PositionIntent.ADD_TO_STUDY, PositionIntent.ADD_TO_ENDGAME)
            )
            button.configure(state="normal" if allowed else "disabled")

    def _apply(self, draft):
        self._selected = None
        self.editor.apply(draft)
        self._refresh()

    def _pick_piece(self):
        symbols = []
        for index, piece in enumerate(self.pieces, start=2):
            colour = self.t(f"side.{piece.color.name.lower()}")
            label = self.t(f"piece.{piece.kind.name.lower()}")
            symbol_id = f"chess:{piece.color.value}-{piece.kind.name.lower()}"
            symbols.append(Symbol(symbol_id, f"{colour} · {label}", colour, "host", "svg",
                                  sizes=(24,), color="multicolor", license="MPL-2.0", resource=index))

        def render(symbol, size, _roles):
            return self.piece_renderer.photo_image(self.window, self.pieces[symbol.resource - 2], size)

        registry = SymbolRegistry({"chess": lambda: symbols})
        text_keys = ("all", "search", "choose", "cancel", "empty", "favorites", "recent",
                     "favorite", "unfavorite", "origin", "license", "category")
        picker = SymbolPicker(self.window, registry, self.roles, render, state=self.symbol_state,
                              title=self.t("editor.piece_picker"), columns=6,
                              texts={key: self.t(f"editor.symbol_{key}") for key in text_keys})
        choice = registry.get(picker.run())
        if choice is not None:
            self.palette.current(choice.resource)
            self._clear_selection()
            self.board.focus_set()

    def _square(self, square):
        choice = combobox_index(self.palette)
        draft = self.editor.draft
        if choice == 1:
            self._apply(draft.place(square, None))
        elif choice >= 2:
            self._apply(draft.place(square, self.pieces[choice - 2]))
        elif self._selected is not None:
            self._apply(draft.move_piece(self._selected, square))
        elif draft.board[square] is not None:
            self._selected = square
            self.board.set_hint(square)

    def _drag(self, source, target):
        if combobox_index(self.palette) == 0:
            self._apply(self.editor.draft.move_piece(source, target))
        else:
            self._square(target)

    def _clear_selection(self, _event=None):
        self._selected = None
        self.board.set_hint(None)

    def _metadata(self, _event=None):
        try:
            counters = (self.halfmove.get(), self.fullmove.get())
            if any(len(text) > 7 or not text.isascii() or not text.isdecimal() for text in counters):
                raise ValueError(self.t("editor.issue.counters"))
            draft = replace(
                self.editor.draft, turn=Color.WHITE if combobox_index(self.turn) == 0 else Color.BLACK,
                castling_rights=CastlingRights(sum((1 << i) for i, var in enumerate(self.flags) if var.get())),
                en_passant=None if self.ep.get().strip() in ("", "-") else parse_square(self.ep.get().strip()),
                halfmove_clock=int(counters[0]), fullmove_number=int(counters[1]),
            )
            self._apply(draft)
        except ValueError as error:
            self._error(error)

    def _flip(self):
        self.board.set_orientation("black" if self.board._orientation == "white" else "white")

    def _undo(self):
        self._selected = None
        self.editor.undo()
        self._refresh()

    def _redo(self):
        self._selected = None
        self.editor.redo()
        self._refresh()

    def _take_fen(self):
        self._import(self.fen.get())

    def _import(self, text):
        try:
            draft = PositionDraft.from_fen(text)
        except ValueError as error:
            self._error(error)
            return
        warning = draft.validate()
        if warning.valid or messagebox.askyesno(
            self.t("editor.title"), self.t("editor.import_draft"), parent=self.window, default=messagebox.NO,
        ):
            self._apply(draft)

    def _open_fen(self):
        filename = filedialog.askopenfilename(parent=self.window, filetypes=[("FEN", "*.fen")])
        if filename:
            try:
                source = Path(filename)
                if not source.is_file():
                    raise ValueError(self.t("position.files"))
                with source.open("rb") as stream:
                    data = stream.read(MAX_FEN_FILE_BYTES + 1)
                if len(data) > MAX_FEN_FILE_BYTES:
                    raise ValueError("FEN > 4 KiB")
                self._import(data.decode("utf-8-sig"))
            except (OSError, ValueError) as error:
                self._error(error)

    def _copy(self):
        try:
            desktop_adapter.copy_to_clipboard(self.window, self.editor.draft.export_fen())
        except (tk.TclError, ValueError) as error:
            self._error(error)

    def _export(self):
        try:
            self.editor.draft.export_fen()
            filename = filedialog.asksaveasfilename(parent=self.window, defaultextension=".fen",
                                                   filetypes=[("FEN", "*.fen")])
            if filename:
                write_fen_file(self.editor.draft.board_state(), Path(filename))
        except (OSError, ValueError) as error:
            self._error(error)

    def _save(self, *, as_copy=False, archived=None):
        if self.db is None:
            self._error(self.t("editor.profile"))
            return
        existing = None if as_copy else self.entry
        archived = bool(existing and existing.archived) if archived is None else archived
        try:
            self.entry = self.db.save_position(self.editor.draft, title=self.title.get(), note=self.note.get(),
                                               source=self.source, existing=existing, archived=archived)
        except (StorageError, sqlite3.Error, ValueError) as error:
            self._error(error)
            return
        self.title.set(self.entry.title)
        self._saved = (self.editor.draft, self.title.get(), self.note.get())
        self.feedback.configure(text=self.t("editor.saved"))

    def _open(self):
        if self.db is None or not self._confirm_discard():
            return
        try:
            entries = self.db.saved_positions(include_archived=True)
            if not entries:
                self._error(self.t("editor.no_saved"))
                return
            choice = modal_session.create_dialog(self.window, self.t("editor.open"))
            picker = ttk.Combobox(choice, state="readonly", width=46, values=[
                item.title + (" · " + self.t("learning.archived") if item.archived else "") for item in entries
            ])
            picker.current(0)
            picker.pack(padx=12, pady=12)
            selected = []

            def accept():
                index = combobox_selection(picker, len(entries))
                if index is not None:
                    selected.append(entries[index])
                choice.destroy()

            StyledButton(choice, text=self.t("editor.open"), command=accept).pack(pady=(0, 12))
            modal_session.wait_modal(self.window, choice)
            if selected:
                self.entry = selected[0]
                self.source = self.entry.source
                self.source_path = None
                self.editor = PositionEditor(self.entry.draft)
                self.title.set(self.entry.title)
                self.note.set(self.entry.note)
                self._saved = (self.entry.draft, self.entry.title, self.entry.note)
                self._refresh()
        except (StorageError, sqlite3.Error) as error:
            self._error(error)

    def _archive(self):
        if self.entry is not None:
            self._save(archived=not self.entry.archived)

    def _delete(self):
        if self.db is None or self.entry is None or not messagebox.askyesno(
            self.t("editor.delete"), self.t("editor.delete_confirm"), parent=self.window, default=messagebox.NO,
        ):
            return
        try:
            self.db.delete_position(self.entry)
            self.entry = None
            self.feedback.configure(text=self.t("editor.deleted"))
        except (StorageError, sqlite3.Error) as error:
            self._error(error)

    def _confirm_discard(self):
        current = (self.editor.draft, self.title.get(), self.note.get())
        return current == self._saved or messagebox.askyesno(
            self.t("editor.title"), self.t("editor.discard"), parent=self.window, default=messagebox.NO,
        )

    def _launch(self, intent):
        try:
            launch = self.editor.draft.launch(
                intent, source_id=self.entry.position_id if self.entry else self.source,
                source_revision=self.entry.revision if self.entry else None, source_path=self.source_path,
            )
        except ValueError as error:
            self._error(error)
            return
        if self._confirm_discard():
            self.result = launch
            self.window.destroy()

    def _close(self, _event=None):
        if self._confirm_discard():
            self.window.destroy()
        return "break"

    def _error(self, error):
        self.feedback.configure(text=str(error))
