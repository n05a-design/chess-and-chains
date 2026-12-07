"""Contract tests for validated user preferences (storage/settings.py).

Every rejection branch of ``Settings.validate`` and the legacy migration in
``decode_settings`` is pinned here, so that a relaxed check cannot slip in
unnoticed. All files live in temporary directories.

SPDX-License-Identifier: MPL-2.0
"""
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.storage import settings as settings_module  # noqa: E402
from chess_and_chains.storage.settings import (  # noqa: E402
    MAX_SETTINGS_BYTES,
    Settings,
    SettingsError,
    decode_settings,
    load_settings,
    save_settings,
    update_settings,
)

ABSOLUTE = str(Path(ROOT).resolve() / "engine")
PROFILE_ID = "0f6f9c1e-6b6c-4f2a-9d55-0a1b2c3d4e5f"


class SettingsValidationTests(unittest.TestCase):
    def test_defaults_validate(self):
        self.assertEqual(Settings().validate(), Settings())

    def test_every_enumerated_choice_rejects_unknown_values(self):
        for field in (
            "locale", "board_orientation", "board_design_choice", "board_perspective",
            "piece_view", "piece_set", "play_mode", "coach_provider",
            "coach_explanation_level", "coach_timeout_profile", "background_choice",
            "accent_choice", "radius_choice", "font_scale_choice", "font_weight_choice",
        ):
            with self.subTest(field=field), self.assertRaises(SettingsError):
                replace(Settings(), **{field: "bogus"}).validate()

    def test_schema_version_must_match(self):
        with self.assertRaisesRegex(SettingsError, "schema"):
            replace(Settings(), schema_version=2).validate()

    def test_identifier_fields_require_short_non_empty_strings(self):
        for field in ("theme_id", "piece_set_id", "bot_preset_id"):
            for value in ("", "x" * 65, 7, None):
                with self.subTest(field=field, value=value), self.assertRaises(SettingsError):
                    replace(Settings(), **{field: value}).validate()
            replace(Settings(), **{field: "x" * 64}).validate()

    def test_boolean_fields_reject_truthy_non_booleans(self):
        for field in (
            "sidebar_visible", "sidebar_narrow", "animations_enabled", "hints_visible",
            "development_mock", "coach_enabled",
        ):
            for value in (1, 0, "true", None):
                with self.subTest(field=field, value=value), self.assertRaises(SettingsError):
                    replace(Settings(), **{field: value}).validate()

    def test_coach_text_fields_reject_control_characters_and_oversize(self):
        for field, maximum in (("coach_endpoint", 2048), ("coach_model", 256)):
            for value in ("a\nb", "a\rb", "a\0b", "x" * (maximum + 1), 5):
                with self.subTest(field=field, value=repr(value)[:20]), self.assertRaises(SettingsError):
                    replace(Settings(), **{field: value}).validate()
            replace(Settings(), **{field: "x" * maximum}).validate()

    def test_engine_path_rejects_newlines_and_non_strings(self):
        for value in ("/bin/engine\n--flag", 3):
            with self.subTest(value=value), self.assertRaisesRegex(SettingsError, "engine path"):
                replace(Settings(), engine_path=value).validate()
        replace(Settings(), engine_path=ABSOLUTE).validate()

    def test_engine_profile_id_must_be_canonical_uuid(self):
        replace(Settings(), engine_profile_id=PROFILE_ID).validate()
        for value in ("not-a-uuid", PROFILE_ID.upper(), PROFILE_ID.replace("-", ""), 42):
            with self.subTest(value=value), self.assertRaisesRegex(SettingsError, "profile ID"):
                replace(Settings(), engine_profile_id=value).validate()

    def test_registered_engine_paths_are_bounded_absolute_tuple(self):
        replace(Settings(), registered_engine_paths=(ABSOLUTE,) * 20).validate()
        for value in (
            [ABSOLUTE],                      # list instead of tuple
            (ABSOLUTE,) * 21,                # too many
            ("relative/engine",),            # not absolute
            ("",),                           # empty
            (ABSOLUTE + "\nx",),             # newline
            (ABSOLUTE + "\0",),              # NUL
            ("/" + "x" * 4096,),             # too long
            (5,),                            # not a string
        ):
            with self.subTest(value=repr(value)[:40]), self.assertRaisesRegex(SettingsError, "engine paths"):
                replace(Settings(), registered_engine_paths=value).validate()

    def test_window_geometries_must_parse(self):
        with self.assertRaisesRegex(SettingsError, "window geometry"):
            replace(Settings(), window_geometry="huge").validate()
        with self.assertRaisesRegex(SettingsError, "compact window"):
            replace(Settings(), compact_window="tiny").validate()


class SettingsDecodingTests(unittest.TestCase):
    def encoded(self, **changes):
        data = asdict(Settings())
        data.update(changes)
        return data

    def test_root_must_be_an_object(self):
        for text in ("[]", "1", '"x"', "null"):
            with self.subTest(text=text), self.assertRaisesRegex(SettingsError, "root"):
                decode_settings(text)

    def test_deeply_nested_json_is_reported_as_settings_error(self):
        # Whether the parser recurses depends on the Python version (3.14 parses this
        # depth iteratively), so the RecursionError branch is triggered explicitly.
        with self.assertRaises(SettingsError):
            decode_settings("[" * 100_000 + "]" * 100_000)
        with patch.object(settings_module.json, "loads", side_effect=RecursionError):
            with self.assertRaisesRegex(SettingsError, "nested"):
                decode_settings("{}")

    def test_unknown_keys_are_ignored_and_lists_become_tuples(self):
        data = self.encoded(future_option=True, registered_engine_paths=[ABSOLUTE])
        settings = decode_settings(json.dumps(data))
        self.assertEqual(settings.registered_engine_paths, (ABSOLUTE,))

    def test_legacy_piece_view_migrates_to_piece_set(self):
        for legacy_view, expected_set, expected_view in (
            ("top", "top", "top"), ("front", "original", "front"), (None, "original", "front"),
        ):
            data = self.encoded()
            del data["piece_set"]
            if legacy_view is None:
                del data["piece_view"]
            else:
                data["piece_view"] = legacy_view
            with self.subTest(legacy_view=legacy_view):
                settings = decode_settings(json.dumps(data))
                self.assertEqual((settings.piece_set, settings.piece_view), (expected_set, expected_view))

    def test_unknown_piece_set_falls_back_and_view_follows_set(self):
        settings = decode_settings(json.dumps(self.encoded(piece_set="wooden", piece_view="top")))
        self.assertEqual((settings.piece_set, settings.piece_view), ("original", "front"))
        settings = decode_settings(json.dumps(self.encoded(piece_set="classic", piece_view="top")))
        self.assertEqual((settings.piece_set, settings.piece_view), ("classic", "front"))

    def test_roundtrip_of_non_default_values(self):
        original = replace(
            Settings(), locale="de", play_mode="human-vs-bot-black", engine_profile_id=PROFILE_ID,
            registered_engine_paths=(ABSOLUTE,), piece_set="top", piece_view="top",
            coach_enabled=True, font_scale_choice="large",
        )
        self.assertEqual(decode_settings(json.dumps(asdict(original))), original)


class SettingsFileTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.directory / "profile" / "settings.json"

    def test_missing_file_yields_defaults_without_warning(self):
        self.assertEqual(load_settings(self.path), (Settings(), None))

    def test_save_creates_parent_and_leaves_no_temporary_files(self):
        save_settings(self.path, replace(Settings(), locale="en"))
        self.assertEqual(load_settings(self.path), (replace(Settings(), locale="en"), None))
        self.assertEqual(sorted(p.name for p in self.path.parent.iterdir()), ["settings.json"])

    def test_save_validates_before_touching_disk(self):
        with self.assertRaises(SettingsError):
            save_settings(self.path, replace(Settings(), locale="fr"))
        self.assertFalse(self.path.parent.exists())

    def test_oversized_file_is_quarantined_and_defaults_returned(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b" " * (MAX_SETTINGS_BYTES + 1))
        settings, warning = load_settings(self.path)
        self.assertEqual(settings, Settings())
        self.assertIn("size limit", warning)
        self.assertFalse(self.path.exists())
        quarantined = list(self.path.parent.glob("settings.json.invalid-*"))
        self.assertEqual(len(quarantined), 1)
        self.assertEqual(quarantined[0].stat().st_size, MAX_SETTINGS_BYTES + 1)

    def test_invalid_utf8_and_wrong_types_are_quarantined(self):
        # One folder per payload: quarantine names carry a timestamp whose resolution
        # is coarse on Windows, so two quarantines in a row could share a name.
        for index, payload in enumerate((b"\xff\xfe\x00", json.dumps({"locale": 5}).encode(),
                                         b'{"locale": "de", "sidebar_visible": "yes"}')):
            path = self.directory / str(index) / "settings.json"
            path.parent.mkdir(parents=True)
            path.write_bytes(payload)
            with self.subTest(payload=payload[:20]):
                settings, warning = load_settings(path)
                self.assertEqual(settings, Settings())
                self.assertIsNotNone(warning)
                self.assertFalse(path.exists())
                self.assertEqual(len(list(path.parent.glob("settings.json.invalid-*"))), 1)

    def test_quarantine_rename_failure_keeps_original_in_place(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{broken", encoding="utf-8")
        with patch.object(settings_module.os, "replace", side_effect=OSError("read-only")):
            settings, warning = load_settings(self.path)
        self.assertEqual(settings, Settings())
        self.assertIn("original kept at settings.json.", warning)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{broken")
        # The name reservation is withdrawn again; nothing else appears.
        self.assertEqual(sorted(p.name for p in self.path.parent.iterdir()), ["settings.json"])

    def test_failed_write_removes_temporary_file_and_keeps_previous_bytes(self):
        save_settings(self.path, replace(Settings(), locale="de"))
        before = self.path.read_bytes()
        with patch.object(settings_module.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                save_settings(self.path, replace(Settings(), locale="en"))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.path.parent.iterdir()), ["settings.json"])

    def test_oversized_serialization_is_rejected(self):
        with patch.object(settings_module, "MAX_SETTINGS_BYTES", 10):
            with self.assertRaisesRegex(SettingsError, "size limit"):
                save_settings(self.path, Settings())
        self.assertFalse(self.path.exists())

    def test_update_settings_merges_and_rejects_invalid_changes_without_writing(self):
        update_settings(self.path, locale="de")
        updated = update_settings(self.path, hints_visible=False)
        self.assertEqual((updated.locale, updated.hints_visible), ("de", False))
        before = self.path.read_bytes()
        with self.assertRaises(SettingsError):
            update_settings(self.path, play_mode="online")
        self.assertEqual(self.path.read_bytes(), before)

    def test_unreadable_directory_entry_is_reported_not_raised(self):
        self.path.mkdir(parents=True)  # a directory where the file should be
        settings, warning = load_settings(self.path)
        self.assertEqual(settings, Settings())
        self.assertIsNotNone(warning)



class _FixedClock:
    """Freeze ``datetime.now`` in the settings module (coarse Windows clock)."""

    STAMP = "20261206T120000000000Z"

    @staticmethod
    def now(tz=None):
        from datetime import datetime, timezone
        return datetime(2026, 12, 6, 12, 0, 0, tzinfo=timezone.utc)


class SettingsQuarantineCollisionTests(unittest.TestCase):
    """Quarantine never overwrites or loses an earlier copy (06.12.2026, Abschnitt B)."""

    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.directory / "settings.json"
        self.enterContext(patch.object(settings_module, "datetime", _FixedClock))
        self.base = f"settings.json.invalid-{_FixedClock.STAMP}"

    def quarantine(self, payload: bytes):
        self.path.write_bytes(payload)
        settings, warning = load_settings(self.path)
        self.assertEqual(settings, Settings())
        self.assertIsNotNone(warning)
        return warning

    def listing(self):
        return {p.name: p.read_bytes() for p in self.directory.iterdir() if p.is_file()}

    def test_identical_timestamps_get_distinct_names_and_keep_every_copy(self):
        payloads = (b"{one", b"{two", b"{three")
        warnings = [self.quarantine(payload) for payload in payloads]
        self.assertEqual(self.listing(), {
            self.base: b"{one", f"{self.base}-1": b"{two", f"{self.base}-2": b"{three",
        })
        self.assertIn(f"kept at {self.base}-2.", warnings[-1])
        self.assertEqual(len(list(self.directory.glob("settings.json.invalid-*"))), 3)

    def test_existing_backup_file_and_directory_are_never_touched(self):
        (self.directory / self.base).write_bytes(b"earlier backup")
        (self.directory / f"{self.base}-1").mkdir()
        warning = self.quarantine(b"{new")
        self.assertEqual((self.directory / self.base).read_bytes(), b"earlier backup")
        self.assertTrue((self.directory / f"{self.base}-1").is_dir())
        self.assertEqual((self.directory / f"{self.base}-2").read_bytes(), b"{new")
        self.assertIn(f"kept at {self.base}-2.", warning)
        self.assertFalse(self.path.exists())

    def test_failed_move_keeps_original_and_earlier_backups(self):
        (self.directory / self.base).write_bytes(b"earlier backup")
        with patch.object(settings_module.os, "replace", side_effect=PermissionError("locked")):
            warning = self.quarantine(b"{broken")
        self.assertIn("kept at settings.json.", warning)
        self.assertEqual(self.listing(), {"settings.json": b"{broken", self.base: b"earlier backup"})

    def test_failed_move_and_failed_cleanup_still_return_defaults(self):
        with patch.object(settings_module.os, "replace", side_effect=OSError("busy")), \
                patch.object(Path, "unlink", side_effect=OSError("denied")):
            warning = self.quarantine(b"{broken")
        self.assertIn("kept at settings.json.", warning)
        # Only an empty reservation may remain next to the untouched original.
        self.assertEqual(self.listing(), {"settings.json": b"{broken", self.base: b""})

    def test_windows_eacces_on_occupied_name_moves_on_to_next_suffix(self):
        # Windows reports O_EXCL on an existing directory as PermissionError.
        (self.directory / self.base).mkdir()
        real_open = settings_module.os.open

        def windows_open(path, flags, mode=0o777):
            if Path(path).is_dir():
                raise PermissionError(13, "Permission denied", str(path))
            return real_open(path, flags, mode)

        with patch.object(settings_module.os, "open", side_effect=windows_open):
            warning = self.quarantine(b"{new")
        self.assertIn(f"kept at {self.base}-1.", warning)
        self.assertEqual(self.listing(), {f"{self.base}-1": b"{new"})
        self.assertTrue((self.directory / self.base).is_dir())

    def test_reservation_failure_keeps_original_in_place(self):
        with patch.object(settings_module.os, "open", side_effect=PermissionError("read-only")):
            warning = self.quarantine(b"{broken")
        self.assertIn("kept at settings.json.", warning)
        self.assertEqual(self.listing(), {"settings.json": b"{broken"})

    def test_exhausted_suffixes_keep_original_and_all_backups(self):
        with patch.object(settings_module, "MAX_QUARANTINE_ATTEMPTS", 3):
            for payload in (b"{a", b"{b", b"{c"):
                self.quarantine(payload)
            warning = self.quarantine(b"{d")
        self.assertIn("kept at settings.json.", warning)
        self.assertEqual(self.listing(), {
            "settings.json": b"{d", self.base: b"{a", f"{self.base}-1": b"{b", f"{self.base}-2": b"{c",
        })

    def test_repeated_recovery_keeps_history_and_then_starts_clean(self):
        self.quarantine(b"{first")
        self.assertEqual(load_settings(self.path), (Settings(), None))  # file gone: clean defaults
        save_settings(self.path, replace(Settings(), locale="de"))
        self.assertEqual(load_settings(self.path)[0].locale, "de")
        self.quarantine(b"{second")
        self.assertEqual(self.listing(), {self.base: b"{first", f"{self.base}-1": b"{second"})

    def test_quarantine_uses_the_real_platform_rename_semantics(self):
        # No mocks for the file system: os.open(O_EXCL) and os.replace onto the
        # own reservation must behave the same on Linux, macOS and Windows CI.
        for index in range(5):
            self.quarantine(f"{{copy {index}".encode())
        names = sorted(self.listing())
        self.assertEqual(names, sorted([self.base, *(f"{self.base}-{i}" for i in range(1, 5))]))
        self.assertEqual({self.listing()[name] for name in names}, {f"{{copy {i}".encode() for i in range(5)})


if __name__ == "__main__":
    unittest.main()
