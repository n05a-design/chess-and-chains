# SPDX-License-Identifier: MPL-2.0
"""Bento Inhaltskomponenten (Metric, Actions, EmptyState, Divider).

Wiederverwendbare generische UI-Bausteine für Bento-Karteninhalte (D100, D102).
"""
import tkinter as tk
from typing import Any, Callable, Sequence
from glide_shell.color_roles import card_action_colors
from glide_shell.controls import card_action_surface
from .context import BentoContext
from .data import button_rows


class BentoMetric(tk.Frame):
    """Hervorgehobene Kennzahl mit Beschriftung und optionalem Status-/Trendindikator."""

    def __init__(
        self,
        master: tk.Widget,
        context: BentoContext,
        value: str | int,
        label: str,
        trend: str | None = None,
        trend_color: str | None = None,
        trend_direction: str | None = None,
        **kwargs,
    ):
        bg = context.resolve_color("card_bg")
        super().__init__(master, bg=bg, bd=0, highlightthickness=0, **kwargs)
        self.context = context
        self.value_str = str(value)
        self.label_str = label
        self.trend_str = trend
        self.trend_color_role = trend_color
        self.trend_direction = trend_direction

        self._value_label: tk.Label | None = None
        self._text_label: tk.Label | None = None
        self._trend_label: tk.Label | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        bg = self.context.resolve_color("card_bg")
        fg = self.context.resolve_color("text_primary")
        fg_muted = self.context.resolve_color("text_muted")
        tokens = self.context.tokens

        top_row = tk.Frame(self, bg=bg, bd=0, highlightthickness=0)
        top_row.pack(side="top", fill="x")

        # Große Zahl
        self._value_label = tk.Label(
            top_row,
            text=self.value_str,
            bg=bg,
            fg=fg,
            font=self.context.resolve_font(tokens.font_size_headline, "bold"),
            anchor="w",
        )
        self._value_label.pack(side="left")

        # Optionaler Status-/Trendmarker
        if self.trend_str:
            t_color = self.context.resolve_color(self.trend_color_role or "accent")
            self._trend_label = tk.Label(
                top_row,
                text=self.trend_str,
                bg=bg,
                fg=t_color,
                font=self.context.resolve_font(tokens.font_size_caption, "bold"),
            )
            self._trend_label.pack(side="left", padx=(tokens.gap_compact, 0), pady=(4, 0))

        # Beschriftung darunter
        self._text_label = tk.Label(
            self,
            text=self.label_str,
            bg=bg,
            fg=fg_muted,
            font=self.context.resolve_font(tokens.font_size_small),
            anchor="w",
        )
        self._text_label.pack(side="top", fill="x", pady=(2, 0))

    @property
    def value(self) -> str:
        return self.value_str

    @value.setter
    def value(self, new_val: str | int) -> None:
        self.update_value(new_val)

    @property
    def label(self) -> str:
        return self.label_str

    @property
    def trend(self) -> str | None:
        return self.trend_str

    def update_value(self, value: str | int, trend: str | None = None) -> None:
        """Aktualisiert den Wert der Kennzahl."""
        self.value_str = str(value)
        if self._value_label:
            self._value_label.configure(text=self.value_str)
        if trend is not None and self._trend_label:
            self.trend_str = trend
            self._trend_label.configure(text=trend)


class ButtonRow:
    """Places the buttons of `area` in one row, or in several where the width is short.

    `buttons` run from the right edge inwards, main action first. `leading`
    keeps the left edge of its row. All of them stay fully visible as long as
    the widest one fits.
    """

    def __init__(self, area, buttons, leading=None, gap=8):
        self.area, self.leading, self.gap = area, leading, gap
        self.buttons = list(buttons) + ([leading] if leading is not None else [])
        self._shown = None
        area.bind("<Configure>", self.arrange, add="+")
        for button in self.buttons:
            button.bind("<Configure>", self.arrange, add="+")
        self.arrange()

    def arrange(self, _event=None):
        sizes = [(button.winfo_reqwidth(), button.winfo_reqheight()) for button in self.buttons]
        if not sizes:
            return
        natural = sum(width for width, _height in sizes) + self.gap * (len(sizes) - 1)
        available = self.area.winfo_width() if self.area.winfo_width() > 1 else natural
        if self._shown == (sizes, available):
            return
        self._shown = sizes, available
        top = 0
        for row in button_rows([width for width, _height in sizes], available, self.gap):
            height, right = max(sizes[index][1] for index in row), available
            for index in row:
                button, width = self.buttons[index], sizes[index][0]
                x = 0 if button is self.leading else right - width
                button.place(x=max(0, x), y=top + (height - sizes[index][1]) // 2)
                right -= width + self.gap
            top += height + self.gap
        self.area.configure(width=natural, height=top - self.gap)


class BentoActions(tk.Frame):
    """Adaptive Aktionsleiste für Bento-Karten (Schaltflächen-Fluss)."""

    def __init__(
        self,
        master: tk.Widget,
        context: BentoContext,
        align: str = "left",  # "left", "right", "fill"
        actions: Sequence[tuple[str, Callable[[], None], str]] | None = None,
        **kwargs,
    ):
        bg = card_action_surface(master) or context.resolve_color("card_bg")
        super().__init__(master, bg=bg, bd=0, highlightthickness=0, **kwargs)
        self.context = context
        self.align = align
        self.buttons: list[tk.Button] = []

        if actions:
            for item in actions:
                text = item[0]
                cmd = item[1]
                role = item[2] if len(item) > 2 else "accent"
                self.add_action(text, cmd, color_role=role)

    def add_action(
        self,
        text: str,
        command: Callable[[], None],
        color_role: str = "accent",
        tooltip: str | None = None,
        width: int | None = None,
    ) -> tk.Button:
        """Fügt einen Aktionsknopf zur Leiste hinzu."""
        surface = card_action_surface(self.master)
        btn_bg = self.context.resolve_color(color_role, self.context.resolve_color("accent"))
        is_highlight = color_role in ("accent", "confirm", "danger", "primary")
        btn_fg = "#FFFFFF" if is_highlight else self.context.resolve_color("text_primary")
        if surface:
            palette = card_action_colors(surface, primary=is_highlight)
            btn_bg, btn_fg = palette.fill, palette.text
        tokens = self.context.tokens

        if self.context.button_factory is not None:
            btn = self.context.make_button(self, text, command, color_role)
        else:
            btn = tk.Button(
                self,
                text=text,
                command=command,
                bg=btn_bg,
                fg=btn_fg,
                font=self.context.resolve_font(tokens.font_size_small, "bold" if is_highlight else "normal"),
                relief="flat",
                bd=0,
                padx=tokens.gap_default,
                pady=4,
                cursor="hand2",
                takefocus=True,
            )
        if width and self.context.button_factory is None:
            btn.configure(width=width)

        if self.align == "fill":
            btn.pack(side="top", fill="x", pady=(0, tokens.gap_compact))
        else:
            side = "left" if self.align == "left" else "right"
            btn.pack(side=side, padx=(0 if side == "left" else tokens.gap_compact, tokens.gap_compact if side == "left" else 0))

        if tooltip:
            self.context.attach_tooltip(btn, tooltip)

        self.buttons.append(btn)
        return btn


class BentoEmptyState(tk.Frame):
    """Ruhiger, kompakter Leerzustand für Karten und Flächen ohne Einträge (P4 / P5).

    Bento 0.2.0: Titel, kurze Erklärung, eine Hauptaktion und optional eine
    zweite, zurückhaltende Aktion. Die Knöpfe kommen über
    ``context.make_button`` aus dem Host (Glide: abgerundete Dialogknöpfe);
    ohne Host entstehen neutrale Tk-Knöpfe. Die Erklärung bricht an der
    tatsächlichen Breite um.
    """

    def __init__(
        self,
        master: tk.Widget,
        context: BentoContext,
        message: str | None = None,
        title: str | None = None,
        description: str | None = None,
        icon: Any | None = None,
        action: tuple[str, Callable[[], None], str] | None = None,
        action_caption: str | None = None,
        action_command: Callable[[], None] | None = None,
        action_color: str = "accent",
        secondary_action: tuple[str, Callable[[], None], str] | None = None,
        background_role: str = "card_bg",
        **kwargs,
    ):
        bg = context.resolve_color(background_role)
        super().__init__(master, bg=bg, bd=0, highlightthickness=0, **kwargs)
        self.context = context
        self.background_role = background_role
        self.title_str = title or message or ""
        self.desc_str = description or (message if title else "")
        self.icon_data = icon
        if action:
            self.action = action
        elif action_caption and action_command:
            self.action = (action_caption, action_command, action_color)
        else:
            self.action = None
        self.secondary_action = secondary_action

        self.action_button: tk.Widget | None = None
        self.secondary_button: tk.Widget | None = None
        self.title_label: tk.Label | None = None
        self.description_label: tk.Label | None = None
        self._wrap_width = 0
        self._build_ui()

    def _build_ui(self) -> None:
        bg = (
            card_action_surface(self.master)
            if self.background_role in ("card", "card_bg")
            else None
        ) or self.context.resolve_color(self.background_role)
        fg = self.context.resolve_color("text_primary")
        fg_muted = self.context.resolve_color("text_muted")
        tokens = self.context.tokens

        # Optionales Icon
        if self.icon_data:
            icon_lbl = tk.Label(
                self,
                text=str(self.icon_data),
                bg=bg,
                fg=fg_muted,
                font=self.context.resolve_font(tokens.font_size_headline),
                anchor="w",
            )
            icon_lbl.pack(side="top", anchor="w", pady=(0, tokens.gap_compact))

        # Titel / Hauptnachricht
        if self.title_str:
            self.title_label = tk.Label(
                self,
                text=self.title_str,
                bg=bg,
                fg=fg,
                font=self.context.resolve_font(tokens.font_size_subtitle, "bold"),
                anchor="w",
                justify="left",
                wraplength=260,
            )
            self.title_label.pack(side="top", fill="x", pady=(0, 2))

        # Beschreibung darunter
        if self.desc_str and self.desc_str != self.title_str:
            self.description_label = tk.Label(
                self,
                text=self.desc_str,
                bg=bg,
                fg=fg_muted,
                font=self.context.resolve_font(tokens.font_size_body),
                anchor="w",
                justify="left",
                wraplength=260,
            )
            self.description_label.pack(side="top", fill="x", pady=(0, tokens.gap_default))

        # Haupt- und Zweitaktion in einer Zeile
        if self.action or self.secondary_action:
            row = tk.Frame(self, bg=bg, bd=0, highlightthickness=0)
            row.pack(side="top", anchor="w")
            self.action_row = row
            if self.action:
                caption, command, color_role = self.action
                self.action_button = self.context.make_button(row, caption, command, color_role)
                self.action_button.pack(side="left")
            if self.secondary_action:
                caption, command, color_role = self.secondary_action
                self.secondary_button = self.context.make_button(row, caption, command, color_role or "muted")
                self.secondary_button.pack(side="left", padx=(tokens.gap_compact if self.action else 0, 0))
        # Umbruch an der echten Breite; nur bei spürbarer Änderung (keine Configure-Kaskade)
        self.bind("<Configure>", self._on_configure, add="+")

    def _on_configure(self, event=None) -> None:
        width = max(120, int(getattr(event, "width", 0) or self.winfo_width()))
        if abs(width - self._wrap_width) < 8:
            return
        self._wrap_width = width
        for label in (self.title_label, self.description_label):
            if label is not None:
                label.configure(wraplength=width)
        # Reichen die Knöpfe nebeneinander nicht, steht die Zweitaktion darunter
        # (kein abgeschnittener Text in schmalen Karten, B15).
        if self.action_button is not None and self.secondary_button is not None:
            gap = self.context.tokens.gap_compact
            needed = self.action_button.winfo_reqwidth() + gap + self.secondary_button.winfo_reqwidth()
            stacked = needed > width
            if stacked != getattr(self, "_actions_stacked", False):
                self._actions_stacked = stacked
                self.secondary_button.pack_forget()
                if stacked:
                    self.secondary_button.pack(side="top", anchor="w", pady=(gap, 0))
                    self.action_button.pack_configure(side="top", anchor="w")
                else:
                    self.action_button.pack_configure(side="left")
                    self.secondary_button.pack(side="left", padx=(gap, 0))


class BentoDivider(tk.Frame):
    """Subtile 1-px-Trennlinie zwischen Kartenabschnitten."""

    def __init__(self, master: tk.Widget, context: BentoContext, pady: int | tuple[int, int] = 6, height: int = 1, **kwargs):
        border_color = context.resolve_color("card_border")
        super().__init__(master, bg=border_color, height=height, bd=0, highlightthickness=0, **kwargs)
        if isinstance(pady, int):
            self.pack(fill="x", pady=pady)
        else:
            self.pack(fill="x", pady=pady)
