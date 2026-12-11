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

    def test_long_choice_lists_use_labelled_dropdown(self):
        from chess_and_chains.ui.dropdown import GlideDropdown

        window = self.app.open_settings("appearance")
        self.pump()
        self.assertIsInstance(window.view.controls["theme_id"], GlideDropdown)
        self.assertIsInstance(window.view.controls["radius_choice"], GlideDropdown)


if __name__ == "__main__":
    unittest.main()
