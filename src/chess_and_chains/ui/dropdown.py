"""Themed Canvas-based dropdown control for Chess & Chains.

Avoids native macOS Aqua ``ttk.Combobox`` rendering issues in Dark Mode and
inherits all colors, corner radii, and font scaling from ``ThemePalette``.

SPDX-License-Identifier: MPL-2.0
"""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from typing import Callable, Sequence

from glide_shell.custom_controls import rounded_rect_points
from glide_shell.window_lifetime import AfterScope

from .theme import ThemePalette, font_spec


_ROW_H = 28
# Presses and wheel turns outside the open list close it (the content below
# would otherwise scroll away from the placed list).
_OUTSIDE_SEQUENCES = (
    "<ButtonPress-1>", "<ButtonPress-2>", "<ButtonPress-3>", "<MouseWheel>", "<Button-4>", "<Button-5>",
)


def _fit_text(text: str, max_px: int, font: tkfont.Font) -> str:
    """Return text fitted to max_px width, adding ellipsis only if truncated."""
    if font.measure(text) <= max_px:
        return text
    ellipsis = "…"
    el_w = font.measure(ellipsis)
    if el_w >= max_px:
        return ""
    cur = text
    while cur and font.measure(cur) + el_w > max_px:
        cur = cur[:-1]
    return cur + ellipsis


class GlideDropdown(tk.Canvas):
    """Compact, theme-aware dropdown selector with keyboard & mouse support."""

    def __init__(
        self,
        master: tk.Misc,
        variable: tk.StringVar,
        options: Sequence[tuple[str, str]],
        palette: ThemePalette,
        *,
        corner_radius: int = 8,
        scale_choice: str = "standard",
        weight_choice: str = "standard",
        width: int = 190,
        height: int = 32,
        on_change: Callable[[str], None] | None = None,
        state: str = "normal",
    ) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            background=palette.paper,
            takefocus=1 if state == "normal" else 0,
        )
        self._variable = variable
        self._choices: list[tuple[str, str]] = list(options)
        self._palette = palette
        self._corner_radius = corner_radius
        self._scale_choice = scale_choice
        self._weight_choice = weight_choice
        self._on_change = on_change
        self._state = state
        self._hovered = False
        self._focused = False
        self._popup: tk.Frame | None = None
        self._outside: tuple | None = None
        self._popup_canvas: tk.Canvas | None = None
        self._popup_hover_idx: int = -1
        self._after_scope = AfterScope(self)

        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Button-1>", self._on_click)
        self.bind("<space>", self._on_key_open)
        self.bind("<Return>", self._on_key_open)
        self.bind("<Down>", self._on_key_open)
        self.bind("<Destroy>", self._on_destroy)
        self._trace_id = self._variable.trace_add("write", lambda *_: self._redraw())
        self._redraw()

    def _on_destroy(self, event: tk.Event[tk.Misc]) -> None:
        if event.widget is self:
            self._close_popup()
            self._after_scope.close()
            try:
                self._variable.trace_remove("write", self._trace_id)
            except tk.TclError:
                pass

    def _on_enter(self, _event: tk.Event[tk.Misc]) -> None:
        if self._state == "normal":
            self._hovered = True
            self._redraw()

    def _on_leave(self, _event: tk.Event[tk.Misc]) -> None:
        self._hovered = False
        self._redraw()

    def _on_focus_in(self, _event: tk.Event[tk.Misc]) -> None:
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event: tk.Event[tk.Misc]) -> None:
        self._focused = False
        self._redraw()

    def _on_click(self, _event: tk.Event[tk.Misc]) -> None:
        if self._state != "normal":
            return
        self.focus_set()
        if self._popup is not None:
            self._close_popup()
        else:
            self._open_popup()

    def _on_key_open(self, _event: tk.Event[tk.Misc]) -> str:
        if self._state != "normal":
            return "break"
        if self._popup is None:
            self._open_popup()
        return "break"

    def set_options(self, options: Sequence[tuple[str, str]]) -> None:
        choices = list(options)
        if choices != self._choices and self._popup is not None:
            self._close_popup()
        self._choices = choices
        self._redraw()

    def set_state(self, state: str) -> None:
        self._state = state
        self.configure(takefocus=1 if state == "normal" else 0)
        if state != "normal":
            self._hovered = False
            self._close_popup()
        self._redraw()

    def apply_theme(
        self,
        palette: ThemePalette,
        *,
        corner_radius: int | None = None,
        scale_choice: str | None = None,
        weight_choice: str | None = None,
    ) -> None:
        self._palette = palette
        if corner_radius is not None:
            self._corner_radius = corner_radius
        if scale_choice is not None:
            self._scale_choice = scale_choice
        if weight_choice is not None:
            self._weight_choice = weight_choice
        try:
            parent_bg = self.master.cget("background")
        except tk.TclError:
            parent_bg = palette.paper
        self.configure(background=parent_bg)
        self._redraw()

    def _current_label(self) -> str:
        val = self._variable.get()
        for opt_val, opt_label in self._choices:
            if opt_val == val:
                return opt_label
        return self._choices[0][1] if self._choices else val

    def _redraw(self) -> None:
        if not self.winfo_exists():
            return
        w = max(self.winfo_width(), int(self.cget("width")))
        h = max(self.winfo_height(), int(self.cget("height")))
        self.delete("all")
        p = self._palette
        disabled = self._state != "normal"
        fill = p.acetate if (disabled or self._hovered) else p.paper
        if self._popup is not None or self._focused:
            outline = p.action_new_bg
            outline_w = 2
        elif self._hovered and not disabled:
            outline = p.action_new_bg
            outline_w = 1
        else:
            outline = p.input_border
            outline_w = 1

        radius = min(self._corner_radius, max(4, h // 3))
        pts = rounded_rect_points(1, 1, w - 1, h - 1, radius)
        self.create_polygon(pts, smooth=True, fill=fill, outline=outline, width=outline_w)

        fnt = font_spec(10, scale_choice=self._scale_choice, weight_choice=self._weight_choice)
        f = tkfont.Font(font=fnt)
        avail_w = max(20, w - 36)
        label = _fit_text(self._current_label(), avail_w, f)
        text_color = p.muted_ink if disabled else p.ink
        self.create_text(
            12,
            h // 2,
            text=label,
            anchor="w",
            fill=text_color,
            font=fnt,
        )
        chevron = "▴" if self._popup is not None else "▾"
        self.create_text(
            w - 12,
            h // 2,
            text=chevron,
            anchor="e",
            fill=p.muted_ink if disabled else p.ink,
            font=fnt,
        )

    def _open_popup(self) -> None:
        """Open the choice list as a surface inside the owning window.

        A separate ``overrideredirect`` Toplevel cannot become the key window on
        macOS. Inside a modal dialog (``grab_set``) the click on such a popup was
        lost, so no choice could be made by mouse. Like Glide's ``DropdownPopup``
        the list now lives in the dialog itself: no extra window, no own grab, and
        every temporary binding is removed again when it closes.
        """
        if not self._choices:
            return
        self._close_popup()
        p = self._palette
        owner = self.winfo_toplevel()
        owner.update_idletasks()

        fnt = font_spec(10, scale_choice=self._scale_choice, weight_choice=self._weight_choice)
        f = tkfont.Font(font=fnt)
        max_label_w = max((f.measure(lbl) for _, lbl in self._choices), default=80)
        margin = 8
        w = max(self.winfo_width(), int(self.cget("width")), max_label_w + 32)
        content_h = len(self._choices) * _ROW_H + 6
        # A window that is not shown (withdrawn, tests) reports 1x1 on X11 and a default
        # 200x200 on Windows: do not clamp the popup to such a size.
        shown = bool(owner.winfo_viewable()) and owner.winfo_width() > 1
        owner_w = owner.winfo_width() if shown else w + 2 * margin
        owner_h = owner.winfo_height() if shown else 10_000
        w = max(40, min(w, owner_w - 2 * margin))

        anchor_x = self.winfo_rootx() - owner.winfo_rootx()
        anchor_y = self.winfo_rooty() - owner.winfo_rooty()
        anchor_h = max(self.winfo_height(), int(self.cget("height")))
        below = anchor_y + anchor_h + 2
        space_below = owner_h - margin - below
        space_above = anchor_y - 2 - margin
        if content_h <= space_below or space_below >= space_above:
            h = max(_ROW_H + 6, min(content_h, space_below))
            y = below
        else:
            h = max(_ROW_H + 6, min(content_h, space_above))
            y = anchor_y - 2 - h
        x = max(margin, min(anchor_x, owner_w - w - margin))
        y = max(margin, min(y, owner_h - h - margin))

        popup = tk.Frame(owner, background=p.input_border, bd=0, highlightthickness=0, takefocus=1)
        canvas = tk.Canvas(
            popup, width=w - 2, height=h - 2, highlightthickness=0, bd=0,
            background=p.paper, takefocus=0,
            scrollregion=(0, 0, w - 2, content_h), yscrollincrement=_ROW_H,
        )
        canvas.pack(fill="both", expand=True, padx=1, pady=1)

        current_val = self._variable.get()
        self._popup_hover_idx = next(
            (i for i, (v, _) in enumerate(self._choices) if v == current_val),
            0,
        )
        self._popup = popup
        self._popup_canvas = canvas
        self._draw_popup()
        self._reveal_hover()

        canvas.bind("<Motion>", self._on_popup_motion)
        canvas.bind("<Button-1>", self._on_popup_click)
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            canvas.bind(sequence, self._on_popup_wheel)
        popup.bind("<Escape>", lambda _e: (self._close_popup(refocus=True), "break")[1])
        popup.bind("<Up>", self._on_popup_up)
        popup.bind("<Down>", self._on_popup_down)
        popup.bind("<Return>", self._on_popup_return)
        popup.bind("<space>", self._on_popup_return)
        popup.bind("<Tab>", lambda _e: (self._close_popup(refocus=True), "break")[1])
        popup.bind("<FocusOut>", lambda _e: self._after_scope.after(15, self._check_focus_out))

        popup.place(x=x, y=y, width=w, height=h)
        popup.lift()
        self._install_outside_close(owner)
        popup.focus_set()
        self._redraw()

    def _install_outside_close(self, owner: tk.Misc) -> None:
        """Close on a press outside the list; prepended bindtag, removed on close."""
        tag = f"GlideDropdownOutside{id(self)}"
        tagged: list[tk.Misc] = []

        def add(widget: tk.Misc) -> None:
            if widget is self._popup or isinstance(widget, (tk.Menu, tk.Toplevel)) and widget is not owner:
                return
            try:
                widget.bindtags((tag, *widget.bindtags()))
            except tk.TclError:
                return
            tagged.append(widget)
            for child in widget.winfo_children():
                add(child)

        add(owner)
        for sequence in _OUTSIDE_SEQUENCES:
            owner.bind_class(tag, sequence, self._on_outside_press)
        configure_id = owner.bind("<Configure>", self._on_owner_configure, add="+")
        self._outside = (owner, tag, tagged, configure_id, owner.geometry())

    def _remove_outside_close(self) -> None:
        outside, self._outside = self._outside, None
        if outside is None:
            return
        owner, tag, tagged, configure_id, _geometry = outside
        for widget in tagged:
            try:
                widget.bindtags(tuple(item for item in widget.bindtags() if item != tag))
            except tk.TclError:
                pass
        try:
            for sequence in _OUTSIDE_SEQUENCES:
                owner.unbind_class(tag, sequence)
            owner.unbind("<Configure>", configure_id)
        except tk.TclError:
            pass

    def _on_outside_press(self, event: tk.Event[tk.Misc]) -> str | None:
        popup = self._popup
        if popup is None:
            return None
        if str(event.type) in {"MouseWheel", "38"} or getattr(event, "num", None) in (4, 5):
            self._close_popup()
            return None
        inside_popup = (
            popup.winfo_rootx() <= event.x_root < popup.winfo_rootx() + popup.winfo_width()
            and popup.winfo_rooty() <= event.y_root < popup.winfo_rooty() + popup.winfo_height()
        )
        if inside_popup:
            return None
        on_self = event.widget is self
        self._close_popup(refocus=on_self)
        # A press on the trigger only closes; elsewhere the first press closes
        # without triggering the control underneath (Glide DropdownPopup rule).
        return "break"

    def _on_owner_configure(self, event: tk.Event[tk.Misc]) -> None:
        outside = self._outside
        if outside is None or event.widget is not outside[0]:
            return
        if outside[0].geometry() != outside[4]:
            self._close_popup()

    def _check_focus_out(self) -> None:
        if self._popup is None:
            return
        try:
            focused = self.focus_get()
        except (tk.TclError, KeyError):
            focused = None
        if focused not in (self._popup, self._popup_canvas, self):
            self._close_popup()

    def _draw_popup(self) -> None:
        canvas = self._popup_canvas
        if canvas is None or not canvas.winfo_exists():
            return
        canvas.delete("all")
        p = self._palette
        w = int(canvas.cget("width"))
        row_h = _ROW_H
        fnt = font_spec(10, scale_choice=self._scale_choice, weight_choice=self._weight_choice)
        f = tkfont.Font(font=fnt)
        current_val = self._variable.get()

        for idx, (val, label) in enumerate(self._choices):
            y0 = 3 + idx * row_h
            y1 = y0 + row_h
            is_selected = val == current_val
            is_hovered = idx == self._popup_hover_idx
            if is_hovered:
                canvas.create_rectangle(3, y0, w - 3, y1, fill=p.hover, outline="")
            elif is_selected:
                canvas.create_rectangle(3, y0, w - 3, y1, fill=p.acetate, outline="")
            text_color = p.action_new_bg if is_selected else p.ink
            display_label = _fit_text(label, max(20, w - 24), f)
            canvas.create_text(
                12,
                (y0 + y1) // 2,
                text=display_label,
                anchor="w",
                fill=text_color,
                font=fnt,
            )

    def _row_at(self, y: int) -> int:
        canvas = self._popup_canvas
        offset = int(canvas.canvasy(y)) if canvas is not None else y
        return (offset - 3) // _ROW_H

    def _reveal_hover(self) -> None:
        canvas = self._popup_canvas
        if canvas is None or self._popup_hover_idx < 0:
            return
        top = canvas.canvasy(0)
        height = max(1, canvas.winfo_height() if canvas.winfo_height() > 1 else int(canvas.cget("height")))
        y0 = 3 + self._popup_hover_idx * _ROW_H
        if y0 < top or y0 + _ROW_H > top + height:
            total = len(self._choices) * _ROW_H + 6
            canvas.yview_moveto(max(0.0, min(y0, total - height)) / max(1, total))

    def _on_popup_wheel(self, event: tk.Event[tk.Misc]) -> str:
        canvas = self._popup_canvas
        if canvas is not None:
            up = getattr(event, "num", None) == 4 or int(getattr(event, "delta", 0) or 0) > 0
            canvas.yview_scroll(-1 if up else 1, "units")
        return "break"

    def _on_popup_motion(self, event: tk.Event[tk.Misc]) -> None:
        idx = self._row_at(event.y)
        if 0 <= idx < len(self._choices) and idx != self._popup_hover_idx:
            self._popup_hover_idx = idx
            self._draw_popup()

    def _on_popup_click(self, event: tk.Event[tk.Misc]) -> str:
        idx = self._row_at(event.y)
        if 0 <= idx < len(self._choices):
            self._select_index(idx)
        return "break"

    def _on_popup_up(self, _event: tk.Event[tk.Misc]) -> str:
        if self._choices:
            self._popup_hover_idx = (self._popup_hover_idx - 1) % len(self._choices)
            self._draw_popup()
            self._reveal_hover()
        return "break"

    def _on_popup_down(self, _event: tk.Event[tk.Misc]) -> str:
        if self._choices:
            self._popup_hover_idx = (self._popup_hover_idx + 1) % len(self._choices)
            self._draw_popup()
            self._reveal_hover()
        return "break"

    def _on_popup_return(self, _event: tk.Event[tk.Misc]) -> str:
        if 0 <= self._popup_hover_idx < len(self._choices):
            self._select_index(self._popup_hover_idx)
        return "break"

    def _select_index(self, idx: int) -> None:
        val, _label = self._choices[idx]
        self._close_popup(refocus=True)
        if self._variable.get() != val:
            self._variable.set(val)
        if self._on_change is not None:
            self._on_change(val)

    def _close_popup(self, *, refocus: bool = False) -> None:
        self._after_scope.cancel_all()
        self._remove_outside_close()
        popup = self._popup
        self._popup = None
        self._popup_canvas = None
        if popup is not None:
            try:
                if popup.winfo_exists():
                    popup.destroy()
            except tk.TclError:
                pass
        if refocus and self.winfo_exists():
            try:
                self.focus_set()
            except tk.TclError:
                pass
        self._redraw()
