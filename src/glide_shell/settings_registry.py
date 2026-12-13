# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 22: settings registry for hosts (Shell 0.10.0).

Tk-free and storage-free. The shell does not own a settings file: the host
keeps its own persistent format (Glide: settings format 2) and uses this
registry to *describe* settings, fill defaults, validate values loaded from
anywhere and group them for a settings view. Shell-wide preferences that every
host has are offered as `shell_settings()`; product settings are registered by
the host with its own keys.

Public interface:

- `Setting(key, kind, default, group, label, choices=(), minimum=None,
  maximum=None, description="")` – `kind` is one of `bool`, `int`, `float`,
  `str`, `choice`. Invalid definitions raise `ValueError`.
- `SettingsRegistry(settings=())`: `register`, `extend`, `get`, `keys`,
  `groups`, `defaults()`, `coerce(key, value)` (returns a valid value or
  raises `ValueError`), `normalize(mapping)` -> `(values, problems)`:
  unknown keys are kept untouched (they belong to the host or a newer
  version), invalid values fall back to the default and are reported.
- `shell_settings()`: theme mode, accent, font scale, UI scale, reduced
  motion, language – all in group `"appearance"` or `"general"`;
  `shell_cards()` gives their card titles (0.16.0).
- `framework_info()`: versions of the installed shell (and Bento when
  already loaded by the host) for a diagnostics or about view.

Categorised settings (Shell 0.16.0, G1 settings architecture). All additions
are optional keyword fields; 0.10.0 callers keep working unchanged.

- `Setting(..., category="", order=0, labels=None, descriptions=None,
  visible_when=None, requires="", validator=None, accessible_label="")` –
  `category` names a `SettingsCategory` (empty: the group if it is a category
  id, else `"app"`); `group` names the card the setting sits on;
  `labels`/`descriptions` carry language variants (`{"de": ..., "en": ...}`);
  `visible_when(values)` hides a setting; `requires` names an entitlement
  feature id (shown, but the host must check it again in the action);
  `validator(value)` adds a host rule after type coercion and raises
  `ValueError`.
- `SettingsCategory(id, label, symbol, order, section="main", labels=None,
  description="", descriptions=None, visible_when=None, requires="",
  accessible_label="", product="")` – one navigation entry. `section` is
  `"main"` or `"footer"` (the lower block: licence, about, more projects).
- `SettingsCard(id, category, label, order=0, labels=None, description="",
  descriptions=None)` – optional title/order for a group (card).
- `STANDARD_CATEGORIES` / `standard_categories()` – the shared target model:
  general, appearance, interaction, accessibility, app, data, privacy,
  license, about, ecosystem. Hosts register only the categories they fill;
  empty categories are not shown (`categories(include_empty=False)`).
- `SettingsRegistry.register_category`, `register_card`, `category`,
  `categories(values=None, *, include_empty=False, pages=())`,
  `category_of(key)`, `cards(category_id, values=None)` ->
  `[(SettingsCard, [Setting, ...]), ...]`, `settings_in(category_id)`,
  `search(query, language="en", values=None)` -> `[SearchHit, ...]`,
  `label(item, language)` / `description(item, language)`.
- `SettingsDraft(registry, saved)` – unsaved edits that survive category
  switches: `value`, `set` (returns the error text or `None`), `errors`,
  `dirty_keys`, `is_dirty(category=None)`, `revert(key=None)`,
  `restore_defaults(category=None)`, `values()`, `changes()`,
  `commit(save)` (calls the host's `save(values)` only when valid; keeps the
  draft when `save` raises). Persistence stays with the host.
- `SettingsNavigation(registry, ids)` – active category with fallback and
  wrap-around stepping (`select`, `step`, `active`).
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import re
import sys
from dataclasses import dataclass, field
from typing import Callable, Mapping

KINDS = ("bool", "int", "float", "str", "choice", "dict", "list")


@dataclass(frozen=True)
class Setting:
    key: str
    kind: str
    default: object
    group: str
    label: str
    choices: tuple = ()
    minimum: float | None = None
    maximum: float | None = None
    description: str = ""
    category: str = ""
    order: int = 0
    labels: Mapping | None = field(default=None, compare=False)
    descriptions: Mapping | None = field(default=None, compare=False)
    visible_when: Callable | None = field(default=None, compare=False)
    requires: str = ""
    validator: Callable | None = field(default=None, compare=False)
    accessible_label: str = ""
    choice_labels: Mapping | None = field(default=None, compare=False)

    def __post_init__(self):
        if not self.key or not self.group or not self.label:
            raise ValueError("Setting needs key, group and label")
        if self.kind not in KINDS:
            raise ValueError(f"Setting {self.key!r}: kind must be one of {KINDS}")
        if self.kind == "choice" and self.default not in self.choices:
            raise ValueError(f"Setting {self.key!r}: default must be one of its choices")
        if self.category and not _ID.match(self.category):
            raise ValueError(f"Setting {self.key!r}: invalid category id {self.category!r}")
        if self.requires and not _FEATURE.match(self.requires):
            raise ValueError(f"Setting {self.key!r}: invalid feature id {self.requires!r}")
        object.__setattr__(self, "choices", tuple(self.choices))
        for name in ("labels", "descriptions", "choice_labels"):
            if getattr(self, name) is not None:
                object.__setattr__(self, name, dict(getattr(self, name)))
        self.coerce(self.default)

    def __hash__(self):
        return hash(self.key)

    def coerce(self, value):
        """Valid value for this setting or `ValueError`."""
        if self.kind == "bool":
            if isinstance(value, bool):
                return value
            raise ValueError(f"{self.key}: expected true/false, got {value!r}")
        if self.kind in ("int", "float"):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{self.key}: expected a number, got {value!r}")
            if self.kind == "int":
                if isinstance(value, float) and (not value.is_integer()):
                    raise ValueError(f"{self.key}: expected a whole number, got {value!r}")
                value = int(value)
            else:
                value = float(value)
            if self.minimum is not None and value < self.minimum or self.maximum is not None and value > self.maximum:
                raise ValueError(f"{self.key}: {value} outside {self.minimum}–{self.maximum}")
            return value
        if self.kind == "choice":
            if value in self.choices:
                return value
            raise ValueError(f"{self.key}: {value!r} is not one of {self.choices}")
        if self.kind in ("dict", "list"):
            expected = dict if self.kind == "dict" else list
            if not isinstance(value, expected):
                raise ValueError(f"{self.key}: expected {self.kind}")
            return deepcopy(value)
        if not isinstance(value, str):
            raise ValueError(f"{self.key}: expected text, got {value!r}")
        return value

    def validate(self, value):
        """`coerce` plus the host's own `validator`; valid value or `ValueError`."""
        value = self.coerce(value)
        if self.validator is not None:
            result = self.validator(value)
            if result is not None and result is not True:
                raise ValueError(f"{self.key}: {result}" if isinstance(result, str) else f"{self.key}: invalid value")
        return value

    def is_visible(self, values=None):
        if self.visible_when is None:
            return True
        try:
            return bool(self.visible_when(dict(values or {})))
        except Exception:
            # A faulty condition must not hide settings for good.
            return True


_ID = re.compile(r"^[a-z][a-z0-9_.-]{0,47}$")
_FEATURE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
SECTIONS = ("main", "footer")


def localized(value, labels, language):
    """Text in `language` from `labels`, falling back to English, German, then `value`."""
    if labels:
        for code in (language, (language or "").split("-")[0], "en", "de"):
            if code and labels.get(code):
                return labels[code]
    return value


@dataclass(frozen=True)
class SettingsCategory:
    id: str
    label: str
    symbol: str = ""
    order: int = 0
    section: str = "main"
    labels: Mapping | None = field(default=None, compare=False)
    description: str = ""
    descriptions: Mapping | None = field(default=None, compare=False)
    visible_when: Callable | None = field(default=None, compare=False)
    requires: str = ""
    accessible_label: str = ""
    product: str = ""

    def __post_init__(self):
        if not _ID.match(self.id or ""):
            raise ValueError(f"invalid category id {self.id!r}")
        if not self.label:
            raise ValueError(f"category {self.id!r} needs a label")
        if self.section not in SECTIONS:
            raise ValueError(f"category {self.id!r}: section must be one of {SECTIONS}")
        if self.requires and not _FEATURE.match(self.requires):
            raise ValueError(f"category {self.id!r}: invalid feature id {self.requires!r}")
        for name in ("labels", "descriptions"):
            if getattr(self, name) is not None:
                object.__setattr__(self, name, dict(getattr(self, name)))

    def __hash__(self):
        return hash(self.id)

    def is_visible(self, values=None):
        if self.visible_when is None:
            return True
        try:
            return bool(self.visible_when(dict(values or {})))
        except Exception:
            return True


@dataclass(frozen=True)
class SettingsCard:
    id: str
    category: str
    label: str
    order: int = 0
    labels: Mapping | None = field(default=None, compare=False)
    description: str = ""
    descriptions: Mapping | None = field(default=None, compare=False)

    def __post_init__(self):
        if not self.id or not self.label or not _ID.match(self.category or ""):
            raise ValueError(f"SettingsCard needs id, label and a valid category: {self.id!r}")
        for name in ("labels", "descriptions"):
            if getattr(self, name) is not None:
                object.__setattr__(self, name, dict(getattr(self, name)))

    def __hash__(self):
        return hash((self.category, self.id))


@dataclass(frozen=True)
class SearchHit:
    category: str
    card: str
    key: str
    label: str


SETTINGS_TEXTS = Path(__file__).with_name("SETTINGS_TEXTS.json")


def _load_texts():
    """German/English texts of the standard model (`SETTINGS_TEXTS.json`, format glide-settings-texts 1)."""
    data = json.loads(SETTINGS_TEXTS.read_text(encoding="utf-8"))
    if data.get("format") != "glide-settings-texts" or data.get("version") != 1:
        raise ValueError(f"{SETTINGS_TEXTS.name}: unsupported format")
    return data


_TEXTS = _load_texts()

# Shared target model (G1). Symbols are role names for the host's symbol
# provider (`glide_shell.symbols`), not glyphs.
STANDARD_CATEGORIES = tuple(
    SettingsCategory(entry["id"], entry["labels"]["en"], symbol=entry["symbol"], order=entry["order"],
                     section=entry["section"], labels=entry["labels"],
                     description=entry["descriptions"]["en"], descriptions=entry["descriptions"])
    for entry in _TEXTS["categories"])
STANDARD_CATEGORY_IDS = tuple(category.id for category in STANDARD_CATEGORIES)


def standard_categories(*ids):
    """Standard categories, all or only `ids` (in model order)."""
    if not ids:
        return list(STANDARD_CATEGORIES)
    unknown = set(ids) - set(STANDARD_CATEGORY_IDS)
    if unknown:
        raise ValueError(f"unknown standard categories {sorted(unknown)}")
    return [category for category in STANDARD_CATEGORIES if category.id in ids]


class SettingsRegistry:
    def __init__(self, settings=(), categories=()):
        self._settings = {}
        self._categories = {}
        self._cards = {}
        for category in categories:
            self.register_category(category)
        self.extend(settings)

    def register(self, setting):
        if not isinstance(setting, Setting):
            raise TypeError("only Setting objects can be registered")
        if setting.key in self._settings:
            raise ValueError(f"duplicate setting key {setting.key!r}")
        self._settings[setting.key] = setting
        return setting

    def extend(self, settings):
        for setting in settings:
            self.register(setting)
        return self

    def get(self, key):
        return self._settings[key]

    def keys(self):
        return list(self._settings)

    def groups(self):
        """{group: [Setting, ...]} in registration order."""
        gruppen = {}
        for setting in self._settings.values():
            gruppen.setdefault(setting.group, []).append(setting)
        return gruppen

    def defaults(self):
        return {key: deepcopy(setting.default) for key, setting in self._settings.items()}

    def coerce(self, key, value):
        return self._settings[key].coerce(value)

    def normalize(self, mapping):
        """(values, problems): defaults filled, invalid values replaced, unknown keys kept."""
        werte = deepcopy(dict(mapping or {}))
        probleme = []
        for key, setting in self._settings.items():
            if key not in werte:
                werte[key] = deepcopy(setting.default)
                continue
            try:
                werte[key] = setting.validate(werte[key])
            except ValueError as fehler:
                probleme.append(str(fehler))
                werte[key] = deepcopy(setting.default)
        return werte, probleme

    def __len__(self):
        return len(self._settings)

    # -- categories and cards (0.16.0) -------------------------------------

    def register_category(self, category):
        if not isinstance(category, SettingsCategory):
            raise TypeError("only SettingsCategory objects can be registered")
        if category.id in self._categories:
            raise ValueError(f"duplicate category id {category.id!r}")
        self._categories[category.id] = category
        return category

    def register_card(self, card):
        if not isinstance(card, SettingsCard):
            raise TypeError("only SettingsCard objects can be registered")
        key = (card.category, card.id)
        if key in self._cards:
            raise ValueError(f"duplicate card {card.category}/{card.id}")
        self._cards[key] = card
        return card

    def category(self, category_id):
        return self._categories[category_id]

    def category_of(self, key):
        """Category id of a setting: explicit, else its group when that is a category, else `"app"`."""
        setting = self._settings[key]
        if setting.category:
            return setting.category
        if setting.group in self._categories or setting.group in STANDARD_CATEGORY_IDS:
            return setting.group
        return "app"

    def settings_in(self, category_id, values=None):
        """Visible settings of a category, ordered by (order, registration)."""
        treffer = [(s.order, index, s) for index, s in enumerate(self._settings.values())
                   if self.category_of(s.key) == category_id and s.is_visible(values)]
        return [s for _o, _i, s in sorted(treffer, key=lambda t: (t[0], t[1]))]

    def cards(self, category_id, values=None):
        """[(SettingsCard, [Setting, ...]), ...] of a category; unregistered groups get a plain card."""
        gruppen = {}
        erste = {}
        for index, setting in enumerate(self._settings.values()):
            erste.setdefault(setting.group, index)
        for setting in self.settings_in(category_id, values):
            gruppen.setdefault(setting.group, []).append(setting)
        ergebnis = []
        # Unregistered cards follow the registration order of their first setting.
        for gruppe, settings in sorted(gruppen.items(), key=lambda item: erste[item[0]]):
            index = erste[gruppe]
            card = self._cards.get((category_id, gruppe)) or SettingsCard(gruppe, category_id, gruppe, order=index * 10)
            ergebnis.append((card, settings))
        ergebnis.sort(key=lambda item: item[0].order)
        return ergebnis

    def categories(self, values=None, *, include_empty=False, pages=()):
        """Visible registered categories ordered by section and order.

        A category without settings is left out unless `include_empty` is set
        or its id is in `pages` (categories the host fills with its own page,
        such as about or ecosystem).
        """
        pages = set(pages)
        sichtbar = []
        for category in self._categories.values():
            if not category.is_visible(values):
                continue
            if not include_empty and category.id not in pages and not self.settings_in(category.id, values):
                continue
            sichtbar.append(category)
        return sorted(sichtbar, key=lambda c: (SECTIONS.index(c.section), c.order, c.id))

    def unplaced(self):
        """Keys whose category is not registered (a host mistake the view would hide)."""
        return [key for key in self._settings if self.category_of(key) not in self._categories]

    @staticmethod
    def label(item, language="en"):
        return localized(item.label, item.labels, language)

    @staticmethod
    def description(item, language="en"):
        return localized(item.description, item.descriptions, language)

    def search(self, query, language="en", values=None):
        """Settings whose label, description, card or category matches all words of `query`."""
        woerter = [w for w in (query or "").casefold().split() if w]
        if not woerter:
            return []
        treffer = []
        for category in self.categories(values):
            for card, settings in self.cards(category.id, values):
                for setting in settings:
                    texte = " ".join((self.label(setting, language), self.description(setting, language),
                                      self.label(card, language), self.label(category, language),
                                      setting.label, setting.key)).casefold()
                    if all(w in texte for w in woerter):
                        treffer.append(SearchHit(category.id, card.id, setting.key, self.label(setting, language)))
        return treffer


class SettingsDraft:
    """Unsaved edits on top of the saved values (Tk-free).

    The view writes into the draft; switching categories never loses an edit.
    Only `commit` hands the values to the host's own `save(values)`.
    """

    def __init__(self, registry, saved=None):
        self.registry = registry
        self._saved, self.load_problems = registry.normalize(saved or {})
        self._pending = {}
        self._errors = {}
        self._raw = {}
        self._listeners = []

    def subscribe(self, callback):
        self._listeners.append(callback)

        def stop():
            if callback in self._listeners:
                self._listeners.remove(callback)
        return stop

    def _notify(self, key):
        for callback in tuple(self._listeners):
            callback(key)

    def saved(self, key):
        return deepcopy(self._saved[key])

    def value(self, key):
        return deepcopy(self._pending.get(key, self._saved.get(key)))

    def values(self):
        werte = dict(self._saved)
        werte.update(self._pending)
        return deepcopy(werte)

    def set(self, key, value, *, raw=None):
        """Store an edit. Returns `None` or the validation message (the edit is then not stored)."""
        self._raw.pop(key, None)
        setting = self.registry.get(key)
        try:
            value = setting.validate(value)
        except ValueError as fehler:
            self.mark_invalid(key, str(fehler), raw=raw)
            return str(fehler)
        self._errors.pop(key, None)
        if value == self._saved.get(key):
            self._pending.pop(key, None)
        else:
            self._pending[key] = value
        self._notify(key)
        return None

    def mark_invalid(self, key, message, *, raw=None):
        """Record raw input that could not even be parsed (e.g. text in a number field)."""
        self._errors[key] = message
        if raw is not None:
            self._raw[key] = deepcopy(raw)
        else:
            self._raw.pop(key, None)
        self._notify(key)

    def raw(self, key):
        """Unparsed or invalid input retained across renderer recreation."""
        return deepcopy(self._raw.get(key))

    def accept_saved(self, key, value):
        """Rebase a field confirmed independently of this draft."""
        self._saved[key] = self.registry.get(key).validate(value)
        self.revert(key)

    @property
    def errors(self):
        return dict(self._errors)

    @property
    def dirty_keys(self):
        return list(self._pending)

    def changes(self):
        return deepcopy(self._pending)

    def is_dirty(self, category=None):
        keys = list(self._pending) + list(self._errors)
        if category is None:
            return bool(keys)
        return any(self.registry.category_of(key) == category for key in keys)

    def revert(self, key=None):
        """Drop the edit of one key or of all keys."""
        keys = [key] if key is not None else list(set(self._pending) | set(self._errors))
        for k in keys:
            self._pending.pop(k, None)
            self._errors.pop(k, None)
            self._raw.pop(k, None)
            self._notify(k)

    def restore_defaults(self, category=None):
        """Put defaults into the draft (not yet saved); returns the changed keys."""
        geaendert = []
        for key in self.registry.keys():
            if category is not None and self.registry.category_of(key) != category:
                continue
            default = self.registry.get(key).default
            if self.value(key) != default or key in self._errors:
                self.set(key, default)
                geaendert.append(key)
        return geaendert

    def commit(self, save):
        """Hand all values to `save(values)` when the draft is valid.

        Returns `(True, [])` or `(False, problems)`. If `save` raises, the
        draft keeps every edit so nothing typed is lost.
        """
        if self._errors:
            return False, list(self._errors.values())
        werte = self.values()
        try:
            save(werte)
        except Exception as fehler:  # the host's storage failed
            return False, [str(fehler) or type(fehler).__name__]
        self._saved = werte
        geaendert = list(self._pending)
        self._pending.clear()
        for key in geaendert:
            self._notify(key)
        return True, []


class SettingsNavigation:
    """Active category with fallback and wrap-around stepping (Tk-free)."""

    def __init__(self, ids, active=None):
        self.ids = list(ids)
        if not self.ids:
            raise ValueError("SettingsNavigation needs at least one category")
        self._active = self.ids[0]
        self.select(active)

    @property
    def active(self):
        return self._active

    def select(self, category_id):
        """Select `category_id`; unknown or None keeps the current one. Returns the active id."""
        if category_id in self.ids:
            self._active = category_id
        return self._active

    def update(self, ids):
        """New visible list (e.g. after a language or licence change); keeps the active id when possible."""
        self.ids = list(ids) or self.ids
        if self._active not in self.ids:
            self._active = self.ids[0]
        return self._active

    def step(self, delta):
        index = self.ids.index(self._active)
        self._active = self.ids[(index + delta) % len(self.ids)]
        return self._active


def shell_settings():
    """Shell-wide preferences; the host registers them next to its own.

    Keys and groups are unchanged since 0.10.0; 0.16.0 adds categories and
    German/English labels from `SETTINGS_TEXTS.json`.
    """
    def t(key, **extra):
        entry = _TEXTS["settings"][key]
        return dict(labels=entry.get("labels"), descriptions=entry.get("descriptions"),
                    choice_labels=entry.get("choices"), **extra)
    return [
        Setting("shell.theme_mode", "choice", "system", "appearance", "Theme", choices=("system", "light", "dark"),
                **t("shell.theme_mode", category="appearance", order=10)),
        Setting("shell.accent", "str", "", "appearance", "Accent colour", description="#RRGGBB or empty for the host default",
                validator=_hex_or_empty, **t("shell.accent", category="appearance", order=20)),
        Setting("shell.font_scale", "float", 1.0, "appearance", "Text size", minimum=0.8, maximum=2.0,
                **t("shell.font_scale", category="appearance", order=30)),
        Setting("shell.ui_scale", "float", 1.0, "appearance", "Interface scale", minimum=0.75, maximum=3.0,
                **t("shell.ui_scale", category="accessibility", order=10)),
        Setting("shell.reduced_motion", "bool", False, "appearance", "Reduce motion",
                **t("shell.reduced_motion", category="accessibility", order=20)),
        Setting("shell.language", "str", "", "general", "Language", description="host language code or empty for system",
                **t("shell.language", category="general", order=10)),
    ]


def _hex_or_empty(value):
    if value and not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        return "expected #RRGGBB or empty"
    return None


def shell_cards():
    """Card titles for the groups of `shell_settings()` in their categories."""
    karten = []
    for index, (key, labels) in enumerate(_TEXTS["cards"].items()):
        category, group = key.split("/")
        karten.append(SettingsCard(group, category, labels["en"], order=10 + index, labels=labels))
    return karten


def framework_info():
    """{"glide_shell": version, "glide_shell_compat_since": ..., "glide_bento": version or None}."""
    from glide_shell import SHELL_COMPAT_SINCE, SHELL_VERSION
    # The shell never imports Bento (layer rule 1); it reports Bento only when
    # the host has already loaded it.
    bento = sys.modules.get("glide_bento")
    return {"glide_shell": SHELL_VERSION, "glide_shell_compat_since": SHELL_COMPAT_SINCE,
            "glide_bento": getattr(bento, "BENTO_VERSION", None)}
