"""Chess & Chains settings window on the shared Glide SettingsView (Bento 0.8.0).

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
        self.assertEqual(router.areas(), [str(canvas)])
        # One wheel turn is routed once (no second handler scrolls the same canvas again).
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
            # Rebuild through a theme change re-adopts the router.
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
        window.view._wheel_on()
        window.view._wheel_off()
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
        window.view._wheel_on()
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

    def test_s01_script_shared_by_own_and_foreign_handlers_is_left_intact(self):
        # A framework-style own handler sits in the same Tk script as foreign ones.
        window = self.app.open_settings("appearance")
        self.pump()
        before = self._bind_foreign("_wheel", twice=True)
        for sequence in self.SEQUENCES:
            window.view.bind_all(sequence, window.view._wheel, add="+")
        shared = {sequence: self.root.bind_all(sequence) for sequence in self.SEQUENCES}
        self.assertTrue(all(shared[s] != before[s] for s in self.SEQUENCES))
        window._adopt_scroll_router()
        self._exercise_lifecycle(window)
        for sequence in self.SEQUENCES:
            self.assertIn(before[sequence].splitlines()[0], self.root.bind_all(sequence), sequence)
            self.assertEqual(self.root.bind_all(sequence), shared[sequence], sequence)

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
        self.assertEqual(router.areas(), [str(window.view.canvas)])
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
        window = self.app.open_settings("appearance")
        for width in (560, 600, 640, 760, 980):
            window.dialog.geometry(f"{width}x680")
            self.pump()
            view = window.view
            view.update_idletasks()
            title, hint, entry = view.title_label, view._search_placeholder, view.search_entry
            self.assertLessEqual(title.winfo_x() + title.winfo_width(), hint.winfo_x(), width)
            self.assertLessEqual(hint.winfo_x() + hint.winfo_width(), entry.winfo_x(), width)
            self.assertLessEqual(entry.winfo_x() + entry.winfo_width(), view.winfo_width(), width)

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
            self.assertEqual(router.areas(), [str(window.view.canvas)], round_)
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
        with patch.object(canvas, "yview_scroll") as scroll:
            if legacy_x11:
                window.view.content.event_generate("<Button-5>", x=2, y=2)
            else:  # Windows, macOS and every Tk 9 platform deliver 120 units per notch
                window.view.content.event_generate("<MouseWheel>", delta=-120, x=2, y=2)
            self.pump()
        self.assertEqual(scroll.call_count, 1)

    def test_long_choice_lists_use_labelled_dropdown(self):
        from chess_and_chains.ui.dropdown import GlideDropdown

        window = self.app.open_settings("appearance")
        self.pump()
        self.assertIsInstance(window.view.controls["theme_id"], GlideDropdown)
        self.assertIsInstance(window.view.controls["radius_choice"], GlideDropdown)


if __name__ == "__main__":
    unittest.main()
