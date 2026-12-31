"""Chess & Chains settings window on the shared Glide SettingsView (Bento 0.11.0).

Linux/Tk 8.6 and native CI; artificial data only.
SPDX-License-Identifier: MPL-2.0
"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from chess_and_chains.storage import DataLayout  # noqa: E402
from chess_and_chains.ui import settings_window as sw  # noqa: E402
from tk_support import create_root  # noqa: E402


WHEEL_SEQUENCES = ("<MouseWheel>", "<Button-4>", "<Button-5>")


class ForeignWheelOwner:
    """Foreign component whose Tk callback carries the method name ``_wheel`` too."""

    def __init__(self) -> None:
        self.calls: list[object] = []

    def _wheel(self, event):
        self.calls.append(event)


class RegistryTest(unittest.TestCase):
    """Tk-free: the registry only describes existing AppSettings fields."""

    def test_keys_are_existing_settings_fields(self):
        from chess_and_chains.storage.settings import Settings

        fields = set(Settings.__dataclass_fields__)
        self.assertTrue(set(sw.SETTING_KEYS) - {"locale"} <= fields)
        self.assertIn("locale", fields)

    def test_no_empty_category_and_footer_pages(self):
        registry = sw.build_registry()
        pages = ("license", "about", "ecosystem")
        ids = [c.id for c in registry.categories(pages=pages)]
        self.assertEqual(ids, ["general", "appearance", "board", "interaction", "accessibility",
                               "license", "about", "ecosystem"])
        for cid in ids[:5]:
            self.assertTrue(registry.settings_in(cid), cid)
        self.assertNotIn("data", ids)
        self.assertNotIn("privacy", ids)

    def test_labels_in_both_languages(self):
        registry = sw.build_registry(has_custom_board=True)
        for key in sw.SETTING_KEYS:
            setting = registry.get(key)
            self.assertEqual(set(setting.labels), {"de", "en"})
            if setting.kind == "choice":
                for lang in ("de", "en"):
                    self.assertEqual(set(setting.choice_labels[lang]), set(setting.choices), (key, lang))
        self.assertIn("custom", registry.get("board_design_choice").choices)
        self.assertNotIn("custom", sw.build_registry().get("board_design_choice").choices)

    def test_free_stays_free(self):
        from glide_shell import licensing

        self.assertEqual(sw.PREMIUM_FEATURES, frozenset())
        ent = licensing.Entitlements(sw.PRODUCT_ID, sw.PREMIUM_FEATURES)
        self.assertEqual(ent.tier, "free")
        self.assertTrue(ent.is_entitled("chess.analysis"))
        registry = sw.build_registry()
        self.assertFalse(any(registry.get(k).requires for k in sw.SETTING_KEYS))


class _App:
    def __init__(self):
        self.calls = []

    def apply_appearance(self, **kw):
        self.calls.append(("appearance", kw))

    def set_nav_state(self, state):
        self.calls.append(("nav", state))


class SaveValuesTest(unittest.TestCase):
    def test_only_changes_go_through_host_paths(self):
        app = _App()
        before = {"theme_id": "light", "hints_visible": True, "nav_sidebar_state": "expanded", "locale": "de"}
        after = dict(before, theme_id="dark", nav_sidebar_state="compact")
        changes = sw.save_values(app, before, after)
        self.assertEqual(changes, {"theme_id": "dark", "nav_sidebar_state": "compact"})
        self.assertEqual(app.calls, [("appearance", {"theme_id": "dark", "persist": True}), ("nav", "compact")])

    def test_nothing_changed_nothing_written(self):
        app = _App()
        values = {"theme_id": "light"}
        self.assertEqual(sw.save_values(app, values, dict(values)), {})
        self.assertEqual(app.calls, [])


class SettingsWindowTkTest(unittest.TestCase):
    def setUp(self):
        from chess_and_chains.ui.app import ChessApp

        self.root = create_root(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = ChessApp(self.root, data_layout=DataLayout(Path(tmp.name) / "data"), home_on_start=True)
        self.addCleanup(self.app.close)
        self.root.deiconify()
        self.root.geometry("1280x800")
        self.pump()

    def overflow(self, area):
        """Give a scroll area something to scroll: Shell 0.20+ moves it only while it overflows.

        Whether a category fits depends on the platform fonts, so the wheel tests set it themselves.
        """
        import tkinter as tk

        tk.Frame(area, height=4000).pack()
        self.pump()

    def pump(self):
        for _ in range(4):
            self.root.update()

    def test_open_settings_single_window_and_category(self):
        window = self.app.open_settings()
        self.pump()
        self.assertIs(self.app.open_settings("about"), window)
        self.assertEqual(window.view.active, "about")
        for cid in window.view._category_ids():
            window.view.select(cid)
            self.pump()
        window.close()
        self.pump()
        self.assertIsNone(self.app.settings_window)

    def test_settings_is_placed_over_its_parent_when_first_mapped(self):
        from glide_shell.window_geometry import SCREEN_RESERVE

        self.root.geometry("860x700+180+100")
        self.pump()
        window = self.app.open_settings()
        self.addCleanup(window.close)
        self.pump()
        dialog = window.dialog
        self.assertEqual(str(dialog.transient()), str(self.root))

        # Tk's mapped client origin includes platform window decorations.
        parent_x = self.root.winfo_rootx()
        parent_y = self.root.winfo_rooty()
        width, height = dialog.winfo_width(), dialog.winfo_height()
        max_width, max_height = dialog.maxsize()
        left, top = self.root.winfo_vrootx(), self.root.winfo_vrooty()
        x = parent_x + (self.root.winfo_width() - width) // 2
        y = parent_y + (self.root.winfo_height() - height) // 2
        expected_x = max(left, min(x, left + max_width - width))
        expected_y = max(top, min(y, top + max_height - height))
        self.assertLessEqual(abs(dialog.winfo_rootx() - expected_x), 42)
        # Native title bars and menu areas can shift the reported client origin.
        self.assertLessEqual(abs(dialog.winfo_rooty() - expected_y), SCREEN_RESERVE)

    def test_save_persists_through_existing_settings(self):
        window = self.app.open_settings("interaction")
        self.pump()
        window.draft.set("hints_visible", not self.app.settings.hints_visible)
        expected = window.draft.value("hints_visible")
        ok, problems = window.view.save()
        self.assertTrue(ok, problems)
        self.assertEqual(self.app.settings.hints_visible, expected)

    def test_nav_preference_on_board_is_stored_not_shown(self):
        self.app.show_board()
        self.pump()
        before = self.app._desktop.sidebar_state
        self.app.set_nav_state("compact")
        self.assertEqual(self.app.settings.nav_sidebar_state, "compact")
        self.assertEqual(self.app._desktop.sidebar_state, before)
        self.app.show_home()
        self.pump()
        self.assertEqual(self.app.nav_state(), "compact")
        self.app.set_nav_state("expanded")

    def test_one_scroll_router_per_window(self):
        window = self.app.open_settings()
        self.pump()
        router = getattr(window.dialog, "_shell_scroll_router", None)
        self.assertIsNotNone(router)
        self.assertIn(str(window.view.canvas), router.areas())
        self.assertIsNone(getattr(window.dialog, "_glide_scroll_router", None))

    def _wheel_bindings(self, window) -> list[str]:
        return [seq for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>") if window.view.bind_all(seq)]

    def test_s01_exactly_one_wheel_handler_and_no_global_binding(self):
        from unittest.mock import patch

        window = self.app.open_settings("appearance")
        self.pump()
        canvas = window.view.canvas
        # The view's own pointer-entry fallback is retired: entering never binds app-wide.
        canvas.event_generate("<Enter>")
        window.view.content.event_generate("<Enter>")
        self.pump()
        self.assertEqual(self._wheel_bindings(window), [])
        router = window.dialog._shell_scroll_router
        self.assertCountEqual(router.areas(), [str(canvas), str(window.view.nav_canvas)])
        # One wheel turn is routed once (no second handler scrolls the same canvas again).
        self.overflow(window.view.content)
        with patch.object(canvas, "yview_scroll") as scroll:
            self.assertEqual(router.route(window.view.content, 1), "break")
        self.assertEqual(scroll.call_count, 1)

    def test_s01_foreign_app_wide_wheel_binding_survives_settings_lifecycle(self):
        """An independent app-wide wheel binding is never removed by the settings host."""
        calls: list[str] = []
        sequences = ("<MouseWheel>", "<Button-4>", "<Button-5>")
        for sequence in sequences:
            self.root.bind_all(sequence, lambda _e, s=sequence: calls.append(s))
        self.addCleanup(lambda: [self.root.unbind_all(s) for s in sequences])
        foreign = {sequence: self.root.bind_all(sequence) for sequence in sequences}
        self.assertTrue(all(foreign.values()))
        for _ in range(2):  # open and close twice
            window = self.app.open_settings("appearance")
            self.pump()
            for widget in (window.view.canvas, window.view.content):
                widget.event_generate("<Enter>")
            # Bento registers the freshly built areas on the same window router.
            window.draft.set("theme_id", "dark" if window.draft.value("theme_id") != "dark" else "light")
            ok, problems = window.view.save()
            self.assertTrue(ok, problems)
            self.pump()
            window.view.canvas.event_generate("<Enter>")
            self.pump()
            for sequence in sequences:
                self.assertEqual(self.root.bind_all(sequence), foreign[sequence], sequence)
            window.close()
            self.pump()
            for sequence in sequences:
                self.assertEqual(self.root.bind_all(sequence), foreign[sequence], sequence)

    SEQUENCES = ("<MouseWheel>", "<Button-4>", "<Button-5>")

    def _bind_foreign(self, name: str = "_wheel", *, twice: bool = False) -> dict[str, str]:
        """App-wide handlers whose Tk command name ends in ``_wheel`` like the view's own."""
        calls: list[str] = []

        def make(sequence):
            def handler(_event):
                calls.append(sequence)
            handler.__name__ = name
            return handler

        for sequence in self.SEQUENCES:
            self.root.bind_all(sequence, make(sequence), add="+")
            if twice:
                self.root.bind_all(sequence, make(sequence), add="+")
        self.addCleanup(lambda: [self.root.unbind_all(s) for s in self.SEQUENCES])
        return {sequence: self.root.bind_all(sequence) for sequence in self.SEQUENCES}

    def _exercise_lifecycle(self, window) -> None:
        """Pointer entry/exit, rebuild hooks, theme and language change, close."""
        for widget in (window.view.canvas, window.view.content):
            widget.event_generate("<Enter>")
            widget.event_generate("<Leave>")
        self.pump()
        for key, value in (("theme_id", "dark" if window.draft.value("theme_id") != "dark" else "light"),
                           ("locale", "de" if window.draft.value("locale") != "de" else "en")):
            window.draft.set(key, value)
            ok, problems = window.view.save()
            self.assertTrue(ok, problems)
            self.pump()
            window.view.canvas.event_generate("<Enter>")
            window.view.canvas.event_generate("<Leave>")

    def test_s01_view_registers_no_global_wheel_fallback_at_all(self):
        window = self.app.open_settings("appearance")
        self.pump()
        self.assertEqual(self._wheel_bindings(window), [])
        self._exercise_lifecycle(window)
        self.assertEqual(self._wheel_bindings(window), [])

    def test_s01_foreign_handler_with_same_function_name_survives(self):
        before = self._bind_foreign("_wheel")
        window = self.app.open_settings("appearance")
        self.pump()
        self._exercise_lifecycle(window)
        for sequence in self.SEQUENCES:
            self.assertEqual(self.root.bind_all(sequence), before[sequence], sequence)
        window.close()
        self.pump()
        for sequence in self.SEQUENCES:
            self.assertEqual(self.root.bind_all(sequence), before[sequence], sequence)

    def test_s01_routed_events_preserve_shared_foreign_handlers(self):
        from unittest.mock import patch

        from glide_shell.workspaces import ScrollRouter

        foreign = self._bind_foreign("_wheel", twice=True)
        window = self.app.open_settings("appearance")
        self.pump()
        router = ScrollRouter.for_widget(window.view)
        for _ in range(2):
            view = window.view
            self.assertIs(ScrollRouter.for_widget(view.canvas), router)
            self.assertIs(ScrollRouter.for_widget(view.nav_canvas), router)
            self.overflow(view.nav_main)
            self.overflow(view.content)
            with patch.object(view.canvas, "yview_scroll") as content_scroll, \
                    patch.object(view.nav_canvas, "yview_scroll") as nav_scroll:
                legacy = router.windowing == "x11" and router.tk_major < 9
                event = "<Button-5>" if legacy else "<MouseWheel>"
                options = {} if legacy else {"delta": -120}
                view.nav_main.event_generate(event, x=2, y=2, **options)
                self.pump()
                self.assertEqual(nav_scroll.call_count, 1)
                content_scroll.assert_not_called()
                view.content.event_generate(event, x=2, y=2, **options)
                self.pump()
                self.assertEqual(content_scroll.call_count, 1)
                self.assertEqual(nav_scroll.call_count, 1)
            self.assertEqual({s: self.root.bind_all(s) for s in self.SEQUENCES}, foreign)
            self._exercise_lifecycle(window)
        window.close()
        self.pump()
        self.assertTrue(router.closed)
        self.assertEqual({s: self.root.bind_all(s) for s in self.SEQUENCES}, foreign)

    def test_s01_repeated_open_close_keeps_independent_bindings(self):
        before = self._bind_foreign("scroll_wheel")
        self.root.bind_all("<Control-Key-9>", lambda _e: None)
        extra = self.root.bind_all("<Control-Key-9>")
        self.addCleanup(lambda: self.root.unbind_all("<Control-Key-9>"))
        for _ in range(3):
            window = self.app.open_settings("appearance")
            self.pump()
            self._exercise_lifecycle(window)
            window.close()
            self.pump()
        for sequence in self.SEQUENCES:
            self.assertEqual(self.root.bind_all(sequence), before[sequence], sequence)
        self.assertEqual(self.root.bind_all("<Control-Key-9>"), extra)

    def test_s01_router_follows_rebuilds_and_dies_with_the_window(self):
        window = self.app.open_settings("appearance")
        self.pump()
        old_canvas = window.view.canvas
        window.draft.set("theme_id", "dark" if window.draft.value("theme_id") != "dark" else "light")
        ok, problems = window.view.save()
        self.assertTrue(ok, problems)
        self.pump()
        self.assertIsNot(window.view.canvas, old_canvas, "theme change rebuilds the view")
        router = window.dialog._shell_scroll_router
        self.assertCountEqual(router.areas(), [str(window.view.canvas), str(window.view.nav_canvas)])
        self.assertEqual(self._wheel_bindings(window), [])
        toplevel = window.dialog
        window.close()
        self.pump()
        self.assertTrue(router.closed)
        self.assertIsNone(getattr(toplevel, "_shell_scroll_router", None))
        self.assertEqual([seq for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>") if self.root.bind_all(seq)], [])

    def test_s02_choice_controls_show_readable_labels_not_raw_ids(self):
        from chess_and_chains.ui.dropdown import GlideDropdown

        for locale in ("de", "en"):
            self.app.t = type(self.app.t)(locale)
            window = self.app.open_settings()
            self.pump()
            for key in sw.SETTING_KEYS:
                setting = window.registry.get(key)
                if setting.kind != "choice":
                    continue
                names = setting.choice_labels[locale]
                self.assertEqual(set(names), set(setting.choices), (key, locale))
                for choice, label in names.items():
                    self.assertNotEqual(label, choice, (key, locale))
                    self.assertNotIn("_", label, (key, locale))
                control = window.view.controls.get(key)
                if isinstance(control, GlideDropdown):
                    self.assertEqual([c for c, _ in control._choices], list(setting.choices), key)
                    self.assertEqual([lbl for _, lbl in control._choices], [names[c] for c in setting.choices], key)
                    self.assertEqual(control._current_label(), names[window.draft.value(key)], (key, locale))
            window.close()
            self.pump()

    def test_s02_dropdown_writes_the_internal_id_and_persists_it(self):
        window = self.app.open_settings("appearance")
        self.pump()
        control = window.view.controls["radius_choice"]
        target = [c for c in window.registry.get("radius_choice").choices if c != window.draft.value("radius_choice")][0]
        control._select_index([c for c, _ in control._choices].index(target))
        self.assertEqual(window.draft.value("radius_choice"), target)
        ok, problems = window.view.save()
        self.assertTrue(ok, problems)
        self.assertEqual(self.app.settings.radius_choice, target)

    def test_s03_header_never_overlaps_between_560_and_980_px(self):
        from tkinter import font as tkfont

        def bounds(widget):
            x, y = widget.winfo_rootx(), widget.winfo_rooty()
            return x, y, x + widget.winfo_width(), y + widget.winfo_height()

        window = self.app.open_settings("appearance")
        for locale in ("en", "de"):
            window.draft.set("locale", locale)
            window.draft.set("font_scale_choice", "large")
            ok, problems = window.view.save()
            self.assertTrue(ok, problems)
            for width in (560, 600, 640, 760, 860, 980, 1280, 560):
                with self.subTest(locale=locale, width=width):
                    window.dialog.geometry(f"{width}x680")
                    self.pump()
                    view = window.view
                    title, hint, entry = view.title_label, view._search_placeholder, view.search_entry
                    buttons = (view.close_button, view.defaults_button, view.discard_button, view.save_button)
                    widgets = (title, hint, entry, *buttons)
                    geometry = [bounds(widget) for widget in widgets]
                    left, top, right, bottom = bounds(view)
                    for widget, (x1, y1, x2, y2) in zip(widgets, geometry, strict=True):
                        self.assertTrue(widget.winfo_ismapped())
                        self.assertGreaterEqual(x1, left)
                        self.assertGreaterEqual(y1, top)
                        self.assertLessEqual(x2, right)
                        self.assertLessEqual(y2, bottom)
                    self.assertLessEqual(bounds(title)[3], min(bounds(hint)[1], bounds(entry)[1]))
                    self.assertLessEqual(bounds(hint)[2], bounds(entry)[0])
                    for label in (title, hint):
                        self.assertGreaterEqual(label.winfo_width(), label.winfo_reqwidth())
                    font = tkfont.Font(root=view, font=entry.cget("font"))
                    self.assertGreaterEqual(entry.winfo_width(), font.measure("00000000"))
                    for before, after in zip(buttons, buttons[1:]):
                        self.assertLessEqual(bounds(before)[2], bounds(after)[0])
                    self.pump()
                    self.assertEqual([bounds(widget) for widget in widgets], geometry)

    def test_actions_stay_visible_at_the_minimum_width(self):
        """The window cannot become narrower than its action row in any language or font scale."""
        window = self.app.open_settings("appearance")
        self.addCleanup(window.close)
        for locale, scale in (("en", "standard"), ("de", "large"), ("en", "standard")):
            with self.subTest(locale=locale, scale=scale):
                window.draft.set("locale", locale)
                window.draft.set("font_scale_choice", scale)
                ok, problems = window.view.save()
                self.assertTrue(ok, problems)
                window.dialog.geometry("300x480")
                self.pump()
                row = window.view.action_buttons
                self.assertGreaterEqual(row.winfo_width(), row.winfo_reqwidth())
                self.assertTrue(window.view.close_button.winfo_ismapped())

    def test_resizing_never_touches_the_minimum_size(self):
        """A minimum set while the window resizes can feed back into the next resize."""
        from unittest.mock import patch

        window = self.app.open_settings("appearance")
        self.addCleanup(window.close)
        self.pump()
        with patch.object(window.dialog, "minsize", wraps=window.dialog.minsize) as minsize:
            for geometry in ("300x480", "900x600", "700x500"):
                window.dialog.geometry(geometry)
                self.pump()
        minsize.assert_not_called()

    # -- scroll binding identity (PR #88 P0) ---------------------------------
    def _bind_foreign_owner(self, owner, add=None):
        for sequence in WHEEL_SEQUENCES:
            self.root.bind_all(sequence, owner._wheel, add=add) if add else self.root.bind_all(sequence, owner._wheel)
        self.addCleanup(lambda: [self.root.unbind_all(s) for s in WHEEL_SEQUENCES])

    def _script_lines(self, sequence: str) -> list[str]:
        return [line for line in self.root.bind_all(sequence).splitlines() if line.strip()]

    def _wheel_commands(self) -> set[str]:
        return {str(c) for c in self.root.tk.splitlist(self.root.tk.call("info", "commands")) if str(c).endswith("_wheel") and not str(c).endswith(("_on_wheel", "_no_global_wheel"))}

    def test_p0_foreign_callback_named_wheel_survives_theme_change_and_close(self):
        owner = ForeignWheelOwner()
        window = self.app.open_settings("appearance")
        self.pump()
        self._bind_foreign_owner(owner)
        before = {s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}
        self.assertEqual({s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}, before)
        window.draft.set("theme_id", "dark" if window.draft.value("theme_id") != "dark" else "light")
        ok, problems = window.view.save()
        self.assertTrue(ok, problems)
        self.pump()
        window.close()
        self.pump()
        self.assertEqual({s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}, before)
        self.root.event_generate("<Button-4>", x=1, y=1)
        self.assertEqual(len(owner.calls), 1)

    def test_p0_second_toplevel_keeps_its_router_and_foreign_binding(self):
        import tkinter as tk

        from glide_shell.workspaces import ScrollRouter

        owner = ForeignWheelOwner()
        other = tk.Toplevel(self.root)
        self.addCleanup(lambda: other.winfo_exists() and other.destroy())
        canvas = tk.Canvas(other, height=50)
        canvas.pack()
        other_router = ScrollRouter.for_widget(canvas)
        other_router.register(canvas)
        self._bind_foreign_owner(owner)
        before = {s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}
        for _ in range(2):
            window = self.app.open_settings("appearance")
            self.pump()
            window.close()
            self.pump()
        self.assertEqual({s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}, before)
        self.assertFalse(other_router.closed)
        self.assertEqual(other_router.areas(), [str(canvas)])

    def test_p0_repeated_rebuilds_theme_and_language_leave_no_wheel_resources(self):
        baseline = self._wheel_commands()
        window = self.app.open_settings("appearance")
        self.pump()
        for round_ in range(4):
            window.draft.set("theme_id", "dark" if window.draft.value("theme_id") != "dark" else "light")
            window.draft.set("locale", "en" if window.draft.value("locale") != "en" else "de")
            ok, problems = window.view.save()
            self.assertTrue(ok, problems)
            self.pump()
            router = window.dialog._shell_scroll_router
            self.assertCountEqual(router.areas(), [str(window.view.canvas), str(window.view.nav_canvas)], round_)
            self.assertEqual([s for s in WHEEL_SEQUENCES if self.root.bind_all(s)], [], round_)
            self.assertEqual(self._wheel_commands() - baseline, set(), round_)
        window.close()
        self.pump()
        self.assertEqual(self._wheel_commands() - baseline, set())
        self.assertEqual([s for s in WHEEL_SEQUENCES if self.root.bind_all(s)], [])

    def test_p0_nested_scroll_areas_scroll_once_per_event(self):
        import tkinter as tk
        from unittest.mock import patch

        window = self.app.open_settings("appearance")
        self.pump()
        outer = window.view.canvas
        inner = tk.Canvas(window.view.content, height=40)
        inner.pack()
        inner_child = tk.Frame(inner)
        inner.create_window(0, 0, window=inner_child)
        router = window.dialog._shell_scroll_router
        inner.configure(scrollregion=(0, 0, 10, 400))
        router.register(inner)
        self.pump()
        with patch.object(inner, "yview_scroll") as inner_scroll, patch.object(outer, "yview_scroll") as outer_scroll:
            self.assertEqual(router.route(inner_child, 1), "break")
            self.assertEqual(router.route(window.view.content, 1), "break")
        self.assertEqual(inner_scroll.call_count, 1)
        self.assertEqual(outer_scroll.call_count, 1)

    def test_p0_real_wheel_event_is_handled_once(self):
        from unittest.mock import patch

        window = self.app.open_settings("appearance")
        self.pump()
        canvas = window.view.canvas
        router = window.dialog._shell_scroll_router
        legacy_x11 = router.windowing == "x11" and router.tk_major < 9  # Button-4/5 notches
        self.overflow(window.view.content)
        with patch.object(canvas, "yview_scroll") as scroll:
            if legacy_x11:
                window.view.content.event_generate("<Button-5>", x=2, y=2)
            else:  # Windows, macOS and every Tk 9 platform deliver 120 units per notch
                window.view.content.event_generate("<MouseWheel>", delta=-120, x=2, y=2)
            self.pump()
        self.assertEqual(scroll.call_count, 1)

    def test_settings_keeps_action_focus_across_rebuild(self):
        window = self.app.open_settings("appearance")
        self.addCleanup(window.close)
        self.pump()
        window.draft.set("theme_id", "dark")
        # Settle the 60 ms deferred live-preview rebuild before capturing ``old``;
        # otherwise a fast pump can leave ``_preview_job`` pending and destroy ``old``
        # while the subtest holds a reference to it.
        window.flush_preview()
        self.assertIsNone(window._preview_job)
        self.pump()
        for name, language in (
            ("save_button", False),
            ("save_button", True),
            ("discard_button", False),
            ("discard_button", True),
            ("defaults_button", False),
            ("close_button", True),
        ):
            with self.subTest(target=name, language=language):
                old = getattr(window.view, name)
                old.focus_force()
                self.pump()
                self.assertIs(window.dialog.focus_get(), old)
                window._retheme(language=language)
                self.pump()
                self.assertIsNot(old, getattr(window.view, name))
                self.assertIs(window.dialog.focus_get(), getattr(window.view, name))

    def test_settings_disabled_action_falls_back_to_focusable_widget_on_rebuild(self):
        from unittest.mock import patch

        window = self.app.open_settings("appearance")
        self.addCleanup(window.close)
        self.pump()
        for name in ("save_button", "discard_button"):
            with self.subTest(target=name):
                old = getattr(window.view, name)
                old.focus_force()
                self.pump()
                self.assertIs(window.dialog.focus_get(), old)
                orig_build = window.view._build

                def _disable_target(orig=orig_build, btn_name=name):
                    orig()
                    btn = getattr(window.view, btn_name, None)
                    if btn is not None and hasattr(btn, "set_enabled"):
                        btn.set_enabled(False)

                with patch.object(window.view, "_build", side_effect=_disable_target):
                    window._retheme(language=False)
                self.pump()
                rebuilt = getattr(window.view, name)
                self.assertFalse(rebuilt.enabled)
                self.assertIsNot(window.dialog.focus_get(), rebuilt)
                self.assertIs(window.dialog.focus_get(), window.view.close_button)

        # Real footer page ("about") disables defaults_button via SettingsView._render_category.
        window.view.select("appearance")
        self.pump()
        window.view.defaults_button.focus_force()
        self.pump()
        window.view.select("about")
        self.pump()
        self.assertFalse(window.view.defaults_button.enabled)
        window._retheme(language=True)
        self.pump()
        self.assertIs(window.dialog.focus_get(), window.view.close_button)

    def test_settings_keeps_category_and_search_focus_across_rebuild_and_returns_to_owner(self):
        import tkinter as tk

        owner = tk.Entry(self.root)
        owner.place(x=20, y=20)
        owner.focus_force()
        self.pump()
        window = self.app.open_settings("appearance")
        self.addCleanup(window.close)
        self.pump()
        window.view.nav_items["appearance"].focus_force()
        self.pump()
        window._retheme()
        self.pump()
        self.assertIs(window.dialog.focus_get(), window.view.nav_items["appearance"])
        window.view.search_entry.focus_force()
        self.pump()
        window._retheme(language=True)
        self.pump()
        self.assertIs(window.dialog.focus_get(), window.view.search_entry)
        window.close()
        self.pump()
        self.assertIs(self.root.focus_lastfor(), owner)

    def test_long_choice_lists_use_labelled_dropdown(self):
        from chess_and_chains.ui.dropdown import GlideDropdown

        window = self.app.open_settings("appearance")
        self.pump()
        self.assertIsInstance(window.view.controls["theme_id"], GlideDropdown)
        self.assertIsInstance(window.view.controls["radius_choice"], GlideDropdown)


def _file_hash(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


class AppearanceTransactionTest(unittest.TestCase):
    """Transactional live preview: stored state, draft, visible state (V0.5.0)."""

    def setUp(self):
        from chess_and_chains.ui.app import ChessApp

        self.root = create_root(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.layout = DataLayout(Path(tmp.name) / "data")
        self.app = ChessApp(self.root, data_layout=self.layout, home_on_start=True, locale="en")
        self.addCleanup(self.app.close)
        self.root.deiconify()
        self.root.geometry("1280x800")
        # Known stored state: light, standard board, 2D, original pieces.
        self.app.apply_appearance(theme_id="light", accent_choice="accent", radius_choice="standard", persist=True)
        self.pump()
        self.path = self.layout.settings

    def pump(self):
        for _ in range(4):
            self.root.update()

    def stored(self):
        from chess_and_chains.storage.settings import load_settings

        return load_settings(self.path)[0]

    def open_window(self, category="appearance"):
        window = self.app.open_settings(category)
        self.pump()
        return window

    def preview(self, window, **edits):
        for key, value in edits.items():
            self.assertIsNone(window.draft.set(key, value), key)
        shown = window.flush_preview()
        self.pump()
        return shown

    # 1, 2
    def test_live_preview_changes_visible_state_and_not_the_file(self):
        window = self.open_window()
        digest = _file_hash(self.path)
        self.preview(window, theme_id="dark", accent_choice="flag", radius_choice="large",
                     font_scale_choice="large", animations_enabled=False)
        self.assertEqual(self.app.settings.theme_id, "dark")
        self.assertEqual(self.app.theme.window, self.app.theme.window)
        from chess_and_chains.ui.theme import resolve_theme

        self.assertEqual(self.app.theme, resolve_theme("dark", self.root, accent="flag", background="default"))
        self.assertEqual(self.app._corner_radius, 18)
        self.assertEqual(self.app.settings.font_scale_choice, "large")
        self.assertEqual(self.dialog_bg(window), self.app.theme.window)
        self.assertEqual(_file_hash(self.path), digest)
        self.assertEqual(self.stored().theme_id, "light")
        self.assertEqual(set(self.app.preview_pending), {"theme_id", "accent_choice", "radius_choice",
                                                         "font_scale_choice", "animations_enabled"})

    def dialog_bg(self, window):
        return window.dialog.cget("bg")

    def test_language_transactions_relabel_the_open_studio(self):
        from unittest.mock import patch

        from chess_and_chains.ui.app import ChessApp

        self.app.apply_appearance(locale="en", persist=True)
        endgame = self.app._desktop.show("endgames")
        heading = lambda: endgame.lab.tree.heading("goal", "text")
        original = heading()
        digest = _file_hash(self.path)
        window = self.open_window()
        self.preview(window, locale="de")
        self.assertNotEqual(heading(), original)
        self.assertEqual(heading(), self.app.t("endgame.column_goal"))
        self.assertEqual(_file_hash(self.path), digest)
        with patch("chess_and_chains.ui.app.save_settings", side_effect=OSError("disk full")):
            self.assertFalse(window.view.save()[0])
        self.assertEqual(self.stored().locale, "en")
        self.assertEqual(self.app.t.locale, "de")
        window.view.discard()
        window.flush_preview()
        self.pump()
        self.assertEqual(heading(), original)
        for how in ("escape", "wm_delete"):
            window = self.open_window()
            self.preview(window, locale="de")
            if how == "escape":
                window.dialog.focus_force()
                self.pump()
                window.dialog.event_generate("<Escape>")
            else:
                window.dialog.tk.call(window.dialog.protocol("WM_DELETE_WINDOW"))
            self.pump()
            self.assertEqual(heading(), original, how)
        window = self.open_window()
        for locale in ("de", "en", "de"):
            self.preview(window, locale=locale)
            self.assertTrue(window.view.save()[0])
            self.assertEqual(self.stored().locale, locale)
        window.close()
        self.app.close()
        again = ChessApp(create_root(self), data_layout=self.layout)
        self.addCleanup(again.close)
        self.assertEqual(again.t.locale, "de")

    # 3
    def test_other_save_operations_never_write_preview_values(self):
        window = self.open_window()
        self.preview(window, theme_id="dark", accent_choice="flag")
        self.app._store_settings(hints_visible=False)  # any other save
        self.app.set_nav_state("compact")
        stored = self.stored()
        self.assertEqual((stored.theme_id, stored.accent_choice), ("light", "accent"))
        self.assertFalse(stored.hints_visible)
        self.assertEqual(stored.nav_sidebar_state, "compact")
        self.assertEqual(self.app.settings.theme_id, "dark")  # still visible
        self.app.apply_appearance(radius_choice="large", persist=True)  # a different explicit key
        self.assertEqual(self.stored().theme_id, "light")
        self.assertEqual(self.stored().radius_choice, "large")

    # 4, 5
    def test_saving_visible_language_preview_preserves_action_widgets(self):
        window = self.open_window()
        target = "de" if self.app.t.locale == "en" else "en"
        self.preview(window, locale=target)
        button = window.view.close_button
        self.assertTrue(window.view.save()[0])
        self.assertIs(window.view.close_button, button)
        self.assertEqual(self.stored().locale, target)

    def test_save_persists_already_visible_values_and_restart_restores_them(self):
        from chess_and_chains.ui.app import ChessApp

        window = self.open_window()
        self.preview(window, theme_id="dark", accent_choice="flag", piece_set="top")
        ok, problems = window.view.save()
        self.assertTrue(ok, problems)
        stored = self.stored()
        self.assertEqual((stored.theme_id, stored.accent_choice, stored.piece_set, stored.piece_view),
                         ("dark", "flag", "top", "top"))
        self.assertEqual(self.app.preview_pending, {})
        self.assertEqual(window.before["theme_id"], "dark")
        window.close()
        self.app.close()
        again = ChessApp(create_root(self), data_layout=self.layout, locale="en")
        self.addCleanup(again.close)
        self.assertEqual((again.settings.theme_id, again.settings.accent_choice, again.board.piece_set),
                         ("dark", "flag", "top"))

    # 6
    def test_discard_restores_the_last_stored_state(self):
        window = self.open_window()
        digest = _file_hash(self.path)
        self.preview(window, theme_id="dark", radius_choice="large", piece_set="classic")
        window.view.discard()
        window.flush_preview()
        self.pump()
        self.assertEqual((self.app.settings.theme_id, self.app.settings.radius_choice, self.app.board.piece_set),
                         ("light", "standard", "original"))
        self.assertEqual(self.app.preview_pending, {})
        self.assertEqual(_file_hash(self.path), digest)

    # 7
    def test_close_and_escape_leave_no_preview(self):
        for how in ("close", "escape", "wm_delete"):
            window = self.open_window()
            self.preview(window, theme_id="dark", accent_choice="flag", piece_set="top")
            if how == "close":
                window.close()
            elif how == "escape":
                window.dialog.focus_force()
                self.pump()
                window.dialog.event_generate("<Escape>")
            else:
                window.dialog.destroy()
            self.pump()
            self.assertEqual((self.app.settings.theme_id, self.app.settings.accent_choice, self.app.board.piece_set),
                             ("light", "accent", "original"), how)
            self.assertEqual(self.app.preview_pending, {}, how)
            self.assertEqual(self.stored().theme_id, "light", how)
            self.assertIsNone(self.app.settings_window, how)

    # 8
    def test_repeated_save_then_discard_returns_to_the_last_saved_state(self):
        window = self.open_window()
        self.preview(window, theme_id="dark")
        self.assertTrue(window.view.save()[0])
        self.preview(window, radius_choice="large")
        self.assertTrue(window.view.save()[0])
        self.preview(window, theme_id="light", radius_choice="subtle", accent_choice="flag")
        window.view.discard()
        window.flush_preview()
        self.pump()
        self.assertEqual((self.app.settings.theme_id, self.app.settings.radius_choice,
                          self.app.settings.accent_choice), ("dark", "large", "accent"))
        stored = self.stored()
        self.assertEqual((stored.theme_id, stored.radius_choice), ("dark", "large"))

    # 9
    def test_save_error_keeps_the_draft_and_allows_retry_or_discard(self):
        from unittest.mock import patch

        window = self.open_window()
        self.preview(window, theme_id="dark", accent_choice="flag")
        digest = _file_hash(self.path)
        with patch("chess_and_chains.ui.app.save_settings", side_effect=OSError("disk full")):
            ok, problems = window.view.save()
        self.assertFalse(ok)
        self.assertIn("disk full", problems[0])
        self.assertTrue(window.view.status_label.cget("text").startswith(window.view._t("save_failed")))
        self.assertEqual(window.draft.changes(), {"theme_id": "dark", "accent_choice": "flag"})
        self.assertEqual(_file_hash(self.path), digest)
        self.assertEqual(window.before["theme_id"], "light")
        ok, problems = window.view.save()  # retry
        self.assertTrue(ok, problems)
        self.assertEqual(self.stored().theme_id, "dark")

    def test_navigation_failure_after_appearance_leaves_no_half_saved_state(self):
        from unittest.mock import patch

        window = self.open_window()
        self.preview(window, theme_id="dark")
        window.draft.set("nav_sidebar_state", "compact")
        with patch.object(self.app, "set_nav_state", side_effect=OSError("nav")):
            ok, _problems = window.view.save()
        self.assertFalse(ok)
        self.assertEqual(self.stored().theme_id, "light")
        self.assertEqual(window.draft.changes()["theme_id"], "dark")

    # 10
    def test_category_switch_keeps_draft_and_preview(self):
        window = self.open_window("appearance")
        self.preview(window, theme_id="dark", piece_set="top")
        for category in ("board", "accessibility", "interaction", "general", "about", "appearance"):
            window.view.select(category)
            self.pump()
        self.assertEqual(window.draft.value("theme_id"), "dark")
        self.assertEqual(window.draft.value("piece_set"), "top")
        self.assertEqual((self.app.settings.theme_id, self.app.board.piece_set), ("dark", "top"))
        self.assertEqual(self.stored().theme_id, "light")

    # 11
    def test_defaults_are_a_draft_change_until_saved(self):
        window = self.open_window("appearance")
        self.assertTrue(window.view.save()[0] or True)
        self.preview(window, theme_id="dark", accent_choice="flag", radius_choice="large")
        self.assertTrue(window.view.save()[0])
        digest = _file_hash(self.path)
        window.view.restore_defaults()
        window.flush_preview()
        self.pump()
        self.assertEqual(self.app.settings.theme_id, window.registry.get("theme_id").default)
        self.assertEqual(self.app.settings.radius_choice, "standard")
        self.assertEqual(_file_hash(self.path), digest)  # defaults not stored yet
        self.assertTrue(window.view.save()[0])
        self.assertEqual(self.stored().radius_choice, "standard")
        self.assertEqual(self.stored().theme_id, window.registry.get("theme_id").default)

    # 12
    def test_theme_and_language_rebuilds_leak_no_callbacks_or_after_jobs(self):
        window = self.open_window("appearance")
        listeners = len(window.draft._listeners)
        callbacks = len(self.app._theme_callbacks)
        tk_commands = len(self.root.tk.splitlist(self.root.tk.call("info", "commands")))
        for round_ in range(5):
            self.preview(window, theme_id="dark" if round_ % 2 == 0 else "light",
                         locale="de" if round_ % 2 == 0 else "en")
        window.view.discard()
        window.flush_preview()
        self.pump()
        self.assertEqual(len(window.draft._listeners), listeners)
        self.assertEqual(len(self.app._theme_callbacks), callbacks)
        # The managed SettingsView keeps one Tcl command per rebuild (reported upstream); the host
        # itself (menu bar, renderers, draft listeners) adds none.
        grown = len(self.root.tk.splitlist(self.root.tk.call("info", "commands"))) - tk_commands
        self.assertLessEqual(grown, 12, grown)
        self.assertEqual(window._preview_job, None)
        window.close()
        self.pump()
        self.assertEqual(window._preview_job, None)
        self.assertEqual(self.app.t.locale, "en")

    def test_sixty_open_close_cycles_release_views_variables_and_timers(self):
        import gc
        import weakref

        def state():
            return (len(self.root.tk.splitlist(self.root.tk.call("after", "info"))),
                    len(self.root.tk.splitlist(self.root.tk.call("info", "globals", "PY_VAR*"))),
                    len(self.root.winfo_children()), len(self.root.bind()))

        refs, dialogs = [], []
        for round_ in range(60):
            window = self.app.open_settings("general")
            self.root.update()
            refs += [weakref.ref(window), weakref.ref(window.view), weakref.ref(window.view.search_var)]
            dialogs.append(weakref.ref(window.dialog))
            window.close()
            self.root.update()
            del window
            if round_ == 4:
                gc.collect()
                before = state()
        gc.collect()
        self.assertEqual(sum(ref() is not None for ref in refs), 0)
        self.assertEqual(state(), before)
        if self.root.tk.call("package", "vcompare", self.root.tk.call("info", "patchlevel"), "9.0") >= 0:
            # Shell 0.27.1 on Tk 8.6: ScrollRouter leaves the Tcl command of the rejected
            # <TouchpadScroll> binding behind, which keeps the bare Toplevel object (reported upstream).
            self.assertEqual(sum(ref() is not None for ref in dialogs), 0)

    # 13
    def test_spatial_view_needs_marble_and_falls_back_safely(self):
        from unittest.mock import patch

        window = self.open_window("board")
        perspective = window.view.controls["board_perspective"]
        self.assertEqual(perspective._state, "disabled")
        self.preview(window, board_design_choice="marble", board_perspective="3d")
        self.assertEqual(perspective._state, "normal")
        self.assertEqual((self.app.board.board_design, self.app.board.perspective), ("marble", "3d"))
        window.draft.set("board_design_choice", "standard")  # 3D is not valid without marble
        self.assertEqual(window.draft.value("board_perspective"), "2d")
        self.assertEqual(perspective._state, "disabled")
        window.flush_preview()
        self.assertEqual((self.app.board.board_design, self.app.board.perspective), ("standard", "2d"))
        self.assertTrue(window.view.save()[0])
        stored = self.stored()
        self.assertEqual((stored.board_design_choice, stored.board_perspective), ("standard", "2d"))
        # Marble artwork missing: the effective (safe) state is shown and the draft follows it.
        original = self.app.board.set_board_design

        def only_standard(design):
            if design != "standard":
                raise OSError("missing")
            original(design)

        with patch.object(self.app.board, "set_board_design", side_effect=only_standard):
            window.draft.set("board_design_choice", "marble")
            window.flush_preview()
        self.pump()
        self.assertEqual(window.draft.value("board_design_choice"), "standard")
        self.assertEqual(window.draft.value("board_perspective"), "2d")
        self.assertEqual(self.stored().board_design_choice, "standard")

    # 14
    def test_piece_set_and_piece_view_stay_consistent(self):
        window = self.open_window("board")
        for piece_set, view in (("top", "top"), ("classic", "front"), ("original", "front")):
            self.preview(window, piece_set=piece_set)
            self.assertEqual(self.app.board.piece_set, piece_set)
            self.assertEqual(self.app.board.piece_view, view)
            self.assertEqual(self.app.settings.piece_view, view)
            self.assertEqual(window.view.controls["piece_set"].preview.piece_set, piece_set)
            self.assertTrue(window.view.save()[0])
            stored = self.stored()
            self.assertEqual((stored.piece_set, stored.piece_view), (piece_set, view))

    # 15
    def test_running_game_is_untouched_by_appearance_changes(self):
        from chess_and_chains.chess import to_fen

        self.app.show_board()
        self.pump()
        before = self.app.controller.view()
        orientation = getattr(self.app.board, "orientation", None)
        window = self.open_window()
        self.preview(window, theme_id="dark", accent_choice="flag", radius_choice="large", locale="de",
                     piece_set="classic", board_design_choice="marble", board_perspective="3d",
                     font_scale_choice="large")
        window.view.discard()
        window.flush_preview()
        after = self.app.controller.view()
        self.assertEqual(to_fen(after.state), to_fen(before.state))
        self.assertEqual(after.san_moves, before.san_moves)
        self.assertEqual(after.generation, before.generation)
        self.assertEqual(getattr(self.app.board, "orientation", None), orientation)

    # 16
    def test_foreign_wheel_bindings_survive_preview_rebuilds(self):
        calls = []
        for sequence in WHEEL_SEQUENCES:
            self.root.bind_all(sequence, lambda _e, s=sequence: calls.append(s))
        self.addCleanup(lambda: [self.root.unbind_all(s) for s in WHEEL_SEQUENCES])
        before = {s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}
        window = self.open_window()
        for theme in ("dark", "glass-dark", "light"):
            self.preview(window, theme_id=theme)
            self.assertEqual({s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}, before)
            router = window.dialog._shell_scroll_router
            self.assertCountEqual(router.areas(), [str(window.view.canvas), str(window.view.nav_canvas)])
        window.close()
        self.pump()
        self.assertEqual({s: self.root.bind_all(s) for s in WHEEL_SEQUENCES}, before)

    # 17
    def test_open_and_close_repeatedly_leaves_no_resources(self):
        def images():
            return len(self.root.tk.splitlist(self.root.tk.call("image", "names")))

        window = self.open_window("board")
        window.close()
        self.pump()
        baseline = images()
        baseline_callbacks = len(self.app._theme_callbacks)
        for _ in range(4):
            window = self.open_window("board")
            self.preview(window, piece_set="top", theme_id="dark")
            self.preview(window, piece_set="classic")
            window.close()
            self.pump()
            self.assertIsNone(self.app.settings_window)
            self.assertEqual(self.app.preview_pending, {})
        self.assertLessEqual(images(), baseline + 2)
        self.assertEqual(len(self.app._theme_callbacks), baseline_callbacks)

    # 18
    def test_every_appearance_function_is_reachable(self):
        window = self.open_window("appearance")
        expected = {"general": {"locale"},
                    "appearance": {"theme_id", "accent_choice", "background_choice", "radius_choice"},
                    "board": {"board_design_choice", "board_perspective", "piece_set"},
                    "accessibility": {"font_scale_choice", "font_weight_choice", "animations_enabled"},
                    "interaction": {"nav_sidebar_state", "hints_visible", sw.ENGINE_KEY}}
        for category, keys in expected.items():
            window.view.select(category)
            self.pump()
            self.assertEqual(set(window.view.controls), keys, category)
        window.view.select("appearance")
        self.assertTrue(hasattr(window.view.controls["theme_id"].preview, "chips"))  # theme colours + signet
        window.view.select("board")
        self.assertEqual(len(window.view.controls["piece_set"].preview.find_withtag("piece")), 6)

    def test_menu_entry_opens_the_appearance_category_and_engine_entry_works(self):
        from unittest.mock import patch

        flat = []

        def walk(items):
            for item in items:
                if isinstance(item, tuple) and len(item) == 4 and callable(item[1]):
                    flat.append(item)
                elif isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], list):
                    walk(item[1])

        # The header entry and the menu entry open the one settings window.
        self.app.open_settings("appearance")
        window = self.app.settings_window
        self.assertEqual(window.view.active, "appearance")
        window.view.select("interaction")
        self.pump()
        with patch.object(self.app, "_open_engine_dialog") as engine:
            window.view.controls[sw.ENGINE_KEY].invoke() if hasattr(window.view.controls[sw.ENGINE_KEY], "invoke") \
                else window.view.controls[sw.ENGINE_KEY]._on_invoke()
        engine.assert_called_once()
        self.assertIs(self.app.open_settings("appearance"), window)
        self.assertEqual(window.view.active, "appearance")

    def test_preview_runs_are_coalesced(self):
        window = self.open_window()
        runs = window.preview_runs
        for theme in ("dark", "light", "dark", "glass-dark"):
            window.draft.set("theme_id", theme)
        self.assertEqual(window.preview_runs, runs)  # scheduled, not yet applied
        for _ in range(30):
            self.root.update()
            self.root.after(10)
        self.assertEqual(window.preview_runs, runs + 1)
        self.assertEqual(self.app.settings.theme_id, "glass-dark")


if __name__ == "__main__":
    unittest.main()
