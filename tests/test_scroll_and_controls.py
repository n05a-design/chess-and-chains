"""P0 regressions: wheel routing, in-window dropdown, rounded buttons for ttk sites.

SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

import sys
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from chess_and_chains.ui.dropdown import GlideDropdown
from chess_and_chains.ui.scroll_routing import (
    ScrollRouter,
    WheelAccumulator,
    touchpad_vertical,
    wheel_units,
)
from chess_and_chains.ui.theme import StyledButton, install_ttk_theme, resolve_theme
from tests.tk_support import create_root


class WheelRulesTests(unittest.TestCase):
    def test_platform_wheel_units(self) -> None:
        self.assertEqual(wheel_units(4, 0, "x11", 8), -1.0)
        self.assertEqual(wheel_units(5, 0, "x11", 8), 1.0)
        self.assertEqual(wheel_units(None, 120, "win32", 8), -1.0)
        self.assertEqual(wheel_units(None, -240, "win32", 8), 2.0)
        self.assertEqual(wheel_units(None, 1, "aqua", 8), -1.0)  # Tk 8.6 trackpad line
        self.assertEqual(wheel_units(None, -3, "aqua", 8), 3.0)
        self.assertEqual(wheel_units(None, 60, "aqua", 9), -0.5)  # Tk 9: 120 per notch
        self.assertEqual(wheel_units(None, 0, "aqua", 9), 0.0)

    def test_touchpad_delta_unpacks_signed_vertical_pixels(self) -> None:
        self.assertEqual(touchpad_vertical((5 << 16) | 12), 12)
        self.assertEqual(touchpad_vertical(0xFFFF), -1)
        self.assertEqual(touchpad_vertical((3 << 16) | 0xFFF6), -10)

    def test_accumulator_keeps_fractions_and_resets_on_reverse(self) -> None:
        acc = WheelAccumulator()
        self.assertEqual([acc.take(0.4) for _ in range(5)], [0, 0, 1, 0, 1])
        self.assertEqual(acc.take(-0.5), 0)  # reverse drops the old remainder
        self.assertEqual(acc.take(-0.6), -1)


class ScrollRouterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = create_root(self)
        self.root.geometry("300x200")
        self.root.deiconify()
        self.canvas = tk.Canvas(self.root, width=300, height=200, yscrollincrement=10)
        self.canvas.pack(fill="both", expand=True)
        self.content = tk.Frame(self.canvas, height=2000, width=300)
        self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.canvas.configure(scrollregion=(0, 0, 300, 2000))
        self.router = ScrollRouter.for_widget(self.canvas)
        self.router.register(self.canvas)
        self.root.update()

    def wheel(self, widget: tk.Misc) -> None:
        widget.event_generate("<Button-5>")
        widget.event_generate("<MouseWheel>", delta=-120)
        self.root.update_idletasks()

    def test_child_created_after_registration_scrolls_the_area(self) -> None:
        late = tk.Button(self.content, text="later")
        late.place(x=10, y=10)
        label = tk.Label(late.master, text="card text")
        label.place(x=10, y=60)
        self.root.update()
        for widget in (late, label, self.content):
            self.canvas.yview_moveto(0)
            self.wheel(widget)
            self.assertGreater(self.canvas.yview()[0], 0.0, widget)

    def test_nested_text_consumes_until_its_end(self) -> None:
        text = tk.Text(self.content, height=3)
        text.insert("1.0", "\n".join(str(i) for i in range(200)))
        text.place(x=0, y=0, width=200, height=60)
        self.root.update()
        self.canvas.yview_moveto(0)
        # Tk 9 turns X11 buttons 4/5 into <MouseWheel> before the class bindings run,
        # so the Text class only answers the wheel event there.
        if tk.TkVersion >= 9:
            text.event_generate("<MouseWheel>", delta=-120)
        else:
            text.event_generate("<Button-5>")
        self.root.update_idletasks()
        self.assertGreater(text.yview()[0], 0.0)
        self.assertEqual(self.canvas.yview()[0], 0.0, "one turn must not move two containers")

    def test_widget_with_own_wheel_binding_keeps_the_event(self) -> None:
        chart = tk.Canvas(self.content, width=50, height=50)
        hits: list[int] = []
        chart.bind("<Button-5>", lambda _e: hits.append(1))
        chart.place(x=0, y=0)
        self.root.update()
        self.canvas.yview_moveto(0)
        chart.event_generate("<Button-5>")
        self.assertEqual(hits, [1])
        self.assertEqual(self.canvas.yview()[0], 0.0)

    def test_shift_wheel_is_left_alone_and_outside_area_does_nothing(self) -> None:
        outside = tk.Label(self.root, text="board")
        outside.pack()
        self.root.update()
        self.canvas.yview_moveto(0)
        self.content.event_generate("<MouseWheel>", delta=-120, state=0x0001)
        outside.event_generate("<Button-5>")
        self.root.update_idletasks()
        self.assertEqual(self.canvas.yview()[0], 0.0)

    def test_lifecycle_area_destroy_and_close_remove_everything(self) -> None:
        key = str(self.canvas)
        self.assertIn(key, self.router._areas)
        self.canvas.destroy()
        self.assertNotIn(key, self.router._areas)
        self.router.close()
        self.assertEqual(self.root.bind("<MouseWheel>").strip(), "")
        self.assertIsNot(ScrollRouter.for_widget(self.root), self.router)


class InWindowDropdownTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = create_root(self)
        self.root.geometry("500x400")
        self.root.deiconify()
        self.dialog = tk.Toplevel(self.root)
        self.dialog.geometry("400x360")
        self.var = tk.StringVar(self.dialog, value="a")
        self.dd = GlideDropdown(self.dialog, self.var, [("a", "Alpha"), ("b", "Beta"), ("c", "Gamma")],
                                resolve_theme("light"))
        self.dd.pack(padx=20, pady=20)
        self.root.update()

    def test_popup_lives_inside_the_modal_dialog(self) -> None:
        self.dialog.grab_set()
        try:
            self.dd._open_popup()
            self.root.update()
            self.assertIsInstance(self.dd._popup, tk.Frame)
            self.assertIs(self.dd._popup.winfo_toplevel(), self.dialog)
            canvas = self.dd._popup_canvas
            canvas.event_generate("<Button-1>", x=20, y=3 + 28 + 10)
            self.root.update()
            self.assertEqual(self.var.get(), "b")
            self.assertIsNone(self.dd._popup)
        finally:
            self.dialog.grab_release()

    def test_outside_press_closes_and_restores_bindtags(self) -> None:
        before = self.dd.bindtags()
        self.dd._open_popup()
        self.root.update()
        self.assertNotEqual(self.dd.bindtags(), before)
        self.dialog.event_generate("<ButtonPress-1>", x=390, y=350, rootx=self.dialog.winfo_rootx() + 390,
                                   rooty=self.dialog.winfo_rooty() + 350)
        self.root.update()
        self.assertIsNone(self.dd._popup)
        self.assertEqual(self.dd.bindtags(), before)
        self.assertEqual(self.var.get(), "a")


class StyledButtonTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = create_root(self)

    def test_rounded_button_takes_ttk_surface_and_follows_theme(self) -> None:
        light, dark = resolve_theme("light"), resolve_theme("dark")
        install_ttk_theme(self.root, light)
        frame = ttk.Frame(self.root, style="Glide.TFrame")
        button = StyledButton(frame, text="Go", command=lambda: None, style="Glide.TButton")
        self.assertEqual(button.cget("carrier_bg").lower(), light.acetate.lower())
        install_ttk_theme(self.root, dark)
        self.assertEqual(button.cget("carrier_bg").lower(), dark.acetate.lower())
        self.assertEqual(str(button.cget("background")).lower(),
                         str(ttk.Style(self.root).lookup("Glide.TButton", "background")).lower())
        button.state(("disabled",))
        self.assertEqual(button.state(), ("disabled",))

    def test_embedded_workspaces_use_no_ttk_buttons(self) -> None:
        ui = SRC / "chess_and_chains" / "ui"
        for name in ("opening_dialog.py", "endgame_dialog.py", "position_editor.py", "studio_views.py"):
            self.assertNotIn("ttk.Button(", (ui / name).read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()
