"""Validated, atomically written JSON user preferences."""
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at http://mozilla.org/MPL/2.0/.

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, fields, replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from glide_shell import window_geometry

SETTINGS_SCHEMA = 1
MAX_SETTINGS_BYTES = 128 * 1024
LOCALES = (None, "en", "de")
ORIENTATIONS = ("white", "black", "auto")
PLAY_MODES = ("human-vs-human", "human-vs-bot-white", "human-vs-bot-black")
BACKGROUND_CHOICES = (
    "default", "surface", "accent", "clear", "due_action",
    "export", "flag", "delete", "import", "muted",
)
ACCENT_CHOICES = (
    "accent", "clear", "due_action", "export",
    "flag", "delete", "import", "muted",
)
RADIUS_CHOICES = ("large", "standard", "subtle", "flat")
FONT_SCALE_CHOICES = ("compact", "standard", "large")
FONT_WEIGHT_CHOICES = ("auto", "standard", "bold")
BOARD_DESIGN_CHOICES = ("standard", "marble")
BOARD_PERSPECTIVES = ("2d", "3d")
PIECE_VIEWS = ("front", "top")
PIECE_SET_CHOICES = ("original", "top", "classic")
DEFAULT_PIECE_SET = "original"
AI_PROVIDERS = ("lm_studio",)
AI_EXPLANATION_LEVELS = ("beginner", "intermediate", "advanced")
AI_TIMEOUT_PROFILES = ("fast", "standard", "deep", "benchmark")


class SettingsError(ValueError):
    """A settings value is invalid."""


@dataclass(frozen=True, slots=True)
class Settings:
    schema_version: int = SETTINGS_SCHEMA
    locale: str | None = None            # None = follow the operating system
    theme_id: str = "w06-provisional"
    piece_set_id: str = "geometric-test"
    board_orientation: str = "auto"
    board_design_choice: str = "standard"
    board_perspective: str = "2d"
    piece_view: str = "front"
    piece_set: str = "original"
    engine_path: str | None = None
    bot_preset_id: str = "level-3"
    play_mode: str = "human-vs-human"
    last_pack_id: str | None = None
    window_geometry: str | None = None
    compact_window: str | None = None
    sidebar_visible: bool = True
    sidebar_narrow: bool = False
    background_choice: str = "default"
    accent_choice: str = "accent"
    radius_choice: str = "standard"
    font_scale_choice: str = "standard"
    font_weight_choice: str = "standard"
    animations_enabled: bool = True
    hints_visible: bool = True
    registered_engine_paths: tuple[str, ...] = ()
    engine_profile_id: str | None = None
    development_mock: bool = False
    coach_enabled: bool = False
    coach_provider: str = "lm_studio"
    coach_endpoint: str = "http://127.0.0.1:1234"
    coach_model: str = ""
    coach_explanation_level: str = "intermediate"
    coach_timeout_profile: str = "standard"

    def validate(self) -> Settings:
        if self.schema_version != SETTINGS_SCHEMA:
            raise SettingsError("Unsupported settings schema.")
        if self.locale not in LOCALES:
            raise SettingsError(f"Unsupported locale {self.locale!r}.")
        if self.board_orientation not in ORIENTATIONS:
            raise SettingsError(f"Unsupported orientation {self.board_orientation!r}.")
        if self.board_design_choice not in BOARD_DESIGN_CHOICES:
            raise SettingsError(f"Unsupported board design {self.board_design_choice!r}.")
        if self.board_perspective not in BOARD_PERSPECTIVES:
            raise SettingsError(f"Unsupported board perspective {self.board_perspective!r}.")
        if self.piece_view not in PIECE_VIEWS:
            raise SettingsError(f"Unsupported piece view {self.piece_view!r}.")
        if self.piece_set not in PIECE_SET_CHOICES:
            raise SettingsError(f"Unsupported piece set {self.piece_set!r}.")
        if self.play_mode not in PLAY_MODES:
            raise SettingsError(f"Unsupported play mode {self.play_mode!r}.")
        for name in ("theme_id", "piece_set_id", "bot_preset_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 64:
                raise SettingsError(f"Invalid {name}.")
        for name in (
            "sidebar_visible", "sidebar_narrow", "animations_enabled", "hints_visible",
            "development_mock", "coach_enabled",
        ):
            if not isinstance(getattr(self, name), bool):
                raise SettingsError(f"Invalid {name}.")
        if self.coach_provider not in AI_PROVIDERS:
            raise SettingsError(f"Unsupported local AI provider {self.coach_provider!r}.")
        if self.coach_explanation_level not in AI_EXPLANATION_LEVELS:
            raise SettingsError(f"Unsupported AI explanation level {self.coach_explanation_level!r}.")
        if self.coach_timeout_profile not in AI_TIMEOUT_PROFILES:
            raise SettingsError(f"Unsupported AI timeout profile {self.coach_timeout_profile!r}.")
        for name, maximum in (("coach_endpoint", 2048), ("coach_model", 256)):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) > maximum or any(char in value for char in "\r\n\0"):
                raise SettingsError(f"Invalid {name}.")
        if self.background_choice not in BACKGROUND_CHOICES:
            raise SettingsError(f"Unsupported background choice {self.background_choice!r}.")
        if self.accent_choice not in ACCENT_CHOICES:
            raise SettingsError(f"Unsupported accent choice {self.accent_choice!r}.")
        if self.radius_choice not in RADIUS_CHOICES:
            raise SettingsError(f"Unsupported radius choice {self.radius_choice!r}.")
        if self.font_scale_choice not in FONT_SCALE_CHOICES:
            raise SettingsError(f"Unsupported font scale {self.font_scale_choice!r}.")
        if self.font_weight_choice not in FONT_WEIGHT_CHOICES:
            raise SettingsError(f"Unsupported font weight {self.font_weight_choice!r}.")
        if self.engine_path is not None and (not isinstance(self.engine_path, str) or "\n" in self.engine_path):
            raise SettingsError("Invalid engine path.")
        if self.engine_profile_id is not None:
            try:
                if not isinstance(self.engine_profile_id, str) or str(UUID(self.engine_profile_id)) != self.engine_profile_id:
                    raise ValueError("Invalid engine profile ID.")
            except ValueError as error:
                raise SettingsError("Invalid engine profile ID.") from error
        paths = self.registered_engine_paths
        if not isinstance(paths, tuple) or len(paths) > 20 or any(
            not isinstance(path, str) or not 0 < len(path) <= 4096
            or "\n" in path or "\0" in path or not Path(path).is_absolute()
            for path in paths
        ):
            raise SettingsError("Invalid registered engine paths.")
        if self.window_geometry is not None and window_geometry.parse(self.window_geometry) is None:
            raise SettingsError("Invalid window geometry.")
        if self.compact_window is not None and window_geometry.parse(self.compact_window) is None:
            raise SettingsError("Invalid compact window geometry.")
        return self


def decode_settings(text: str) -> Settings:
    try:
        raw = json.loads(text)
    except RecursionError as error:
        raise SettingsError("Settings JSON is nested too deeply.") from error
    if not isinstance(raw, dict):
        raise SettingsError("Settings root must be an object.")
    # Migration: populate piece_set from legacy piece_view if missing or invalid.
    if "piece_set" not in raw:
        raw["piece_set"] = "top" if raw.get("piece_view") == "top" else "original"
    elif raw["piece_set"] not in PIECE_SET_CHOICES:
        raw["piece_set"] = "original"
    raw["piece_view"] = "top" if raw["piece_set"] == "top" else "front"
    if isinstance(raw.get("registered_engine_paths"), list):
        raw["registered_engine_paths"] = tuple(raw["registered_engine_paths"])
    known = {f.name for f in fields(Settings)}
    return Settings(**{key: value for key, value in raw.items() if key in known}).validate()


def load_settings(path: Path) -> tuple[Settings, str | None]:
    """Return settings plus an optional warning. A broken file is quarantined, never deleted."""
    try:
        with path.open("rb") as stream:
            data = stream.read(MAX_SETTINGS_BYTES + 1)
        if len(data) > MAX_SETTINGS_BYTES:
            raise SettingsError("Settings exceed the size limit.")
        return decode_settings(data.decode("utf-8")), None
    except FileNotFoundError:
        return Settings(), None
    except (OSError, ValueError, TypeError) as error:
        quarantine = _quarantine(path)
        return Settings(), f"Settings were invalid ({error}); defaults loaded, original kept at {quarantine.name}."


# Upper bound for same-timestamp suffixes; reaching it keeps the file in place.
MAX_QUARANTINE_ATTEMPTS = 100


def _quarantine(path: Path) -> Path:
    """Move a broken settings file aside without ever overwriting an earlier copy.

    The name stays ``<name>.invalid-<UTC stamp>``; when that name is taken (same
    clock tick, coarse Windows clock, leftovers) ``-1``, ``-2`` … are appended.
    Each candidate is first reserved with ``O_CREAT | O_EXCL``, which is atomic
    on POSIX and Windows, so two processes cannot pick the same name. The file
    then replaces only its own empty reservation. If the move fails, the
    reservation is removed and the original stays where it was (returned path).
    """
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    for attempt in range(MAX_QUARANTINE_ATTEMPTS):
        suffix = "" if attempt == 0 else f"-{attempt}"
        candidate = path.with_name(f"{path.name}.invalid-{stamp}{suffix}")
        try:
            fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        except OSError:
            # Windows answers O_EXCL on an existing directory with EACCES, not
            # EEXIST: an occupied name is skipped, any other failure keeps the file.
            if os.path.lexists(candidate):
                continue
            return path
        os.close(fd)
        try:
            os.replace(path, candidate)
        except OSError:
            try:
                candidate.unlink(missing_ok=True)
            except OSError:
                pass  # An empty reservation is harmless; the original is untouched.
            return path
        return candidate
    return path


def save_settings(path: Path, settings: Settings) -> None:
    settings.validate()
    data = json.dumps(asdict(settings), indent=2, sort_keys=True).encode("utf-8")
    if len(data) > MAX_SETTINGS_BYTES:
        raise SettingsError("Settings exceed the size limit.")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def update_settings(path: Path, **changes) -> Settings:
    current, _ = load_settings(path)
    updated = replace(current, **changes).validate()
    save_settings(path, updated)
    return updated
