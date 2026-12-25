# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 31: neutral semantic design contract (D115, Shell 0.22.0).

Tk-free. Canonical source of the design roles that products share: spacing,
insets, type sizes, component heights, icon size, corner radii, border widths
and their scaling rules. The module imports neither Tkinter nor Bento nor any
Glide module, creates no widgets and reads no user data. Values are logical
pixels; converting them to screen pixels stays with the host (`tk scaling`).

Roles describe what exists, they do not invent a new look. Domain
coordinates, canvas geometry, zero spacings, native platform metrics and
computed widths are *not* part of the contract (`EXCLUDED`). Introducing the
contract changes no interface by itself: hosts and Bento adopt roles
explicitly, view by view, with measurement.
"""
from dataclasses import dataclass
from types import MappingProxyType

DESIGN_CONTRACT_VERSION = 1

# Level 0: scale (unchanged from the existing code)
SCALE = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 18, 22, 24, 28, 30)

# Scaling rules
GEOMETRY = "geometry"   # logical pixels, the host converts once with tk scaling
FONT = "font"           # nominal size plus user step, applied exactly once
FIXED = "fixed"         # independent of scaling (hairline, focus ring)

FONT_STEP_DEFAULT = 11  # middle user step (ui_design.UI_FONT_DEFAULT)
FONT_MINIMUM = 8

# Responsible layer
SHELL = "shell"
BENTO = "bento"
HOST = "host"


@dataclass(frozen=True, slots=True)
class Role:
    """One design role with every mandatory attribute of the contract."""
    name: str
    meaning: str
    value: object          # int or (horizontal, vertical)
    scope: str
    scaling: str
    owner: str
    examples: tuple
    exceptions: str = ""


def _r(name, meaning, value, scope, scaling, owner, examples, exceptions=""):
    return Role(name, meaning, value, scope, scaling, owner, tuple(examples), exceptions)


_ROLES = (
    # Level 1: spacing
    _r("space.inline", "Smallest gap between related elements on one line", 4,
       "icon and text, chip and chip, counter beside a field", GEOMETRY, SHELL,
       ("icon and label", "title counter beside the input field")),
    _r("space.tight", "Tight gap inside one group", 6,
       "label and field, rows of one group", GEOMETRY, SHELL,
       ("field label above its field", "hint line below a field")),
    _r("space.control", "Gap between controls of one bar", 8,
       "action bars, field groups", GEOMETRY, SHELL,
       ("button next to button", "header to body (gap_compact)")),
    _r("space.group", "Gap between functional groups", 12,
       "dialog and form groups, card to card (gap_default)", GEOMETRY, SHELL,
       ("input against list choice", "cards of the start page")),
    _r("space.section", "Gap between sections", 16,
       "section to section, grid margin (gap_relaxed, grid_margin)", GEOMETRY, SHELL,
       ("sections of a page", "outer margin of the grid")),
    _r("inset.dialog", "Outer margin of dialog content (horizontal, vertical)", (24, 18),
       "modal dialogs of the Glide surface", GEOMETRY, SHELL,
       ("quick capture", "settings dialog"), "dialogs with their own domain geometry"),
    _r("inset.card", "Card inner margin (D112)", (18, 15),
       "cards of the Bento start page", GEOMETRY, BENTO,
       ("home card",), "compact cards use inset.card_compact"),
    _r("inset.card_compact", "Inner margin of compact cards (D112)", (12, 10),
       "compact cards", GEOMETRY, BENTO, ("compact figure card",)),
    # Level 2: type (nominal sizes; the user step is added once)
    _r("type.caption", "Additional note, source line", 9, "counters, sources", FONT, SHELL, ("remaining-characters counter",)),
    _r("type.small", "Small helper text", 10, "hints, messages", FONT, SHELL, ("hint line",)),
    _r("type.body", "Running text and field content", 12, "fields, lists, descriptions", FONT, SHELL, ("input field",)),
    _r("type.subtitle", "Subtitle", 13, "card subtitles", FONT, SHELL, ("card subtitle",)),
    _r("type.section", "Section and dialog title", 16, "dialog titles, section heads", FONT, SHELL,
       ("title of the quick capture",)),
    _r("type.title", "Page title", 22, "page heads", FONT, SHELL, ("page title",)),
    # Level 3: component metrics
    _r("row.task", "Height of a task row", 36, "task lists", GEOMETRY, SHELL, ("task row",)),
    _r("row.compact", "Height of a compact row", 28, "compact lists", GEOMETRY, SHELL, ("sidebar row",),
       "the sidebar follows D113"),
    _r("control.action", "Height of an action surface on cards", 32, "card actions", GEOMETRY, BENTO, ("card button",)),
    _r("control.dialog", "Height of a dialog button", 40, "dialog buttons", GEOMETRY, SHELL, ("capture button",),
       "the D32 control edge stays the upper limit"),
    _r("icon.default", "Default icon size", 16, "icons beside text", GEOMETRY, SHELL, ("card icon",)),
    _r("radius.card", "Corner radius of cards", 18, "cards", GEOMETRY, SHELL, ("home card",)),
    _r("radius.field", "Corner radius of input fields", 16, "fields", GEOMETRY, SHELL, ("input field",)),
    _r("radius.button", "Corner radius of buttons", 10, "buttons", GEOMETRY, SHELL, ("dialog button",)),
    _r("radius.badge", "Corner radius of small badges", 8, "chips, badges", GEOMETRY, SHELL, ("chip",)),
    _r("border.none", "No border", 0, "surfaces without outline", FIXED, SHELL, ("flat field",)),
    _r("border.hairline", "Hairline", 1, "outlines", FIXED, SHELL, ("card outline",)),
    _r("border.focus", "Focus ring", 2, "keyboard focus", FIXED, SHELL, ("focused button",)),
)

ROLES = MappingProxyType({role.name: role for role in _ROLES})

# Explicitly not part of the contract (with reason, checked by a test)
EXCLUDED = MappingProxyType({
    "null_spacing": "zero spacings are technical geometry, not a design value",
    "canvas_coordinates": "drawing, board and calendar coordinates are domain data",
    "scroll_regions": "scroll regions are computed at run time",
    "native_geometry": "menus, file dialogs and DPI metrics belong to the platform",
    "computed_widths": "dynamic column widths (today_columns, metadata widths)",
    "one_off_domain": "one-off domain metrics (image preview, pixel workshop)",
    "sidebar_geometry": "the sidebar follows D113 in glide_shell.workspaces",
    "home_grid_limits": "column thresholds of the start page stay in Bento",
})


def role(name):
    """Role by name; ``KeyError`` for an unknown name."""
    return ROLES[name]


def value(name):
    """Value of a role (int or pair)."""
    return ROLES[name].value


def names(prefix=""):
    """All role names, optionally with a prefix (``space.``, ``type.`` ...)."""
    return tuple(n for n in ROLES if n.startswith(prefix))


def scaled_font_size(nominal, step):
    """Apply the user step to a nominal size exactly once (minimum 8)."""
    if nominal <= 0:
        return nominal
    return max(FONT_MINIMUM, nominal + step - FONT_STEP_DEFAULT)


def validate():
    """Check mandatory attributes and uniqueness; list of violations."""
    problems = []
    seen = set()
    for r in _ROLES:
        if r.name in seen:
            problems.append(f"duplicate: {r.name}")
        seen.add(r.name)
        if not (r.meaning and r.scope and r.examples):
            problems.append(f"incomplete: {r.name}")
        if r.scaling not in (GEOMETRY, FONT, FIXED) or r.owner not in (SHELL, BENTO, HOST):
            problems.append(f"invalid: {r.name}")
        vals = r.value if isinstance(r.value, tuple) else (r.value,)
        if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in vals):
            problems.append(f"value: {r.name}")
        if r.name.startswith(("space.", "inset.")) and not all(v in SCALE for v in vals):
            problems.append(f"not on scale: {r.name}")
    return problems
