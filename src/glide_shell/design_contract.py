# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 31: neutral semantic design contract (D115, D125, Shell 0.26.0).

Tk-free. Canonical source of the design roles that products share: spacing,
insets, type sizes, component heights, widths, breakpoints, icon size, corner
radii, border widths and their scaling rules. The module imports neither
Tkinter nor Bento nor any Glide module, creates no widgets and reads no user
data. Values are logical pixels; converting them to screen pixels stays with
the host (`tk scaling`).

Roles describe what exists; they do not invent a new look. Domain
coordinates, canvas geometry, zero spacings, native platform metrics and
computed column widths are *not* part of the contract (`EXCLUDED`).
"""
from dataclasses import dataclass
from types import MappingProxyType

DESIGN_CONTRACT_VERSION = 2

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
    # Level 1: spacing & insets
    _r("space.hair", "Minimal vertical row breathing gap", 2,
       "dense list row separation, tight inner trim", GEOMETRY, SHELL,
       ("overview row pady", "compact row breathing room")),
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
    _r("inset.workspace", "Outer margin of regular workspace (horizontal, vertical)", (22, 10),
       "main workspace frame", GEOMETRY, HOST,
       ("ListApp WINDOW_PAD_X / WINDOW_PAD_Y",)),
    _r("inset.workspace_compact", "Outer margin of compact workspace (horizontal, vertical)", (10, 10),
       "narrow/compact main workspace", GEOMETRY, HOST,
       ("ListApp COMPACT_WINDOW_PAD_X",)),
    _r("inset.dialog", "Outer margin of dialog content (horizontal, vertical)", (24, 18),
       "modal dialogs of the Glide surface", GEOMETRY, SHELL,
       ("quick capture", "settings dialog"), "dialogs with their own domain geometry"),
    _r("inset.card", "Card inner margin (D112)", (18, 15),
       "cards of the Bento start page", GEOMETRY, BENTO,
       ("home card",), "compact cards use inset.card_compact"),
    _r("inset.card_compact", "Inner margin of compact cards (D112)", (12, 10),
       "compact cards", GEOMETRY, BENTO, ("compact figure card",)),
    _r("inset.card_relaxed", "Relaxed inner margin of spacious cards", (24, 18),
       "spacious feature/about cards", GEOMETRY, BENTO, ("relaxed card",)),
    _r("inset.field", "Inner text padding of single-line input fields", (12, 6),
       "standard entry and search fields", GEOMETRY, SHELL,
       ("SearchField", "padded_entry")),
    # Level 2: type (nominal sizes; the user step is added once)
    _r("type.caption", "Additional note, source line", 9, "counters, sources", FONT, SHELL,
       ("remaining-characters counter",)),
    _r("type.small", "Small helper text", 10, "hints, messages", FONT, SHELL, ("hint line",)),
    _r("type.body", "Running text and field content", 12, "fields, lists, descriptions", FONT, SHELL,
       ("input field",)),
    _r("type.subtitle", "Subtitle", 13, "card subtitles", FONT, SHELL, ("card subtitle",)),
    _r("type.section", "Section and dialog title", 16, "dialog titles, section heads", FONT, SHELL,
       ("title of the quick capture",)),
    _r("type.title", "Page title", 22, "page heads", FONT, SHELL, ("page title",)),
    # Level 3: rows, controls, chrome, widths & breakpoints
    _r("row.compact", "Minimum height of a compact list or system row", 28,
       "compact overview lists (e.g. pages list), system navigation rows", GEOMETRY, SHELL,
       ("pages list row", "system sidebar row")),
    _r("row.navigation", "Minimum height of a regular navigation tree row", 30,
       "sidebar navigation lists and folders", GEOMETRY, SHELL,
       ("sidebar tree row",)),
    _r("row.standard", "Minimum height of a standard overview/list row", 34,
       "notes, drawings and standard overview rows", GEOMETRY, SHELL,
       ("notes list row", "drawings list row")),
    _r("row.task", "Minimum height of a task row", 36, "task lists", GEOMETRY, SHELL, ("task row",)),
    _r("row.table", "Minimum height of a dialog table row", 38, "dialog tables", GEOMETRY, SHELL,
       ("Dialog.Treeview row",)),
    _r("row.expanded", "Minimum height of a multi-line or expanded row", 48,
       "two-line cards/rows with subtitle or secondary controls", GEOMETRY, SHELL,
       ("two-line list row",)),
    _r("control.min_target", "Minimum interactive hit target height", 28,
       "compact icon buttons, checkboxes, clickable rows", GEOMETRY, SHELL,
       ("small ShellButton", "compact favorite star")),
    _r("control.action", "Height of an action surface on cards", 32, "card actions", GEOMETRY, BENTO,
       ("card button",)),
    _r("control.button", "Standard height of a secondary/medium button", 34,
       "medium ShellButton, overview action buttons", GEOMETRY, SHELL,
       ("ShellButton medium",)),
    _r("control.toolbar_button", "Height of an outer toolbar button", 38,
       "main window toolbar controls", GEOMETRY, HOST,
       ("content_toolbar button",)),
    _r("control.dialog", "Height of a dialog button", 40, "dialog buttons", GEOMETRY, SHELL,
       ("capture button",), "the D32 control edge stays the upper limit"),
    _r("control.field", "Minimum height of a single-line input field", 42,
       "form entries, comboboxes, search fields", GEOMETRY, SHELL,
       ("padded_entry", "large ShellButton")),
    _r("chrome.toolbar", "Standard height of a toolbar row", 38,
       "main toolbar / action bar", GEOMETRY, SHELL, ("WorkspaceHost actionbar",)),
    _r("chrome.header_max", "Maximum D32 header control edge at reference scaling", 128,
       "HeaderCard vertical limit (capped at 1/5 of window height)", GEOMETRY, HOST,
       ("D32_REFERENCE_EDGE",)),
    _r("chrome.footer", "Minimum height of footer status/settings bar", 32,
       "window footer and sidebar settings footer", GEOMETRY, SHELL, ("footer bar",)),
    _r("surface.card_min_height", "Minimum height of a content/board card", 80,
       "pinboard and bento content cards", GEOMETRY, BENTO, ("minimum card height",)),
    _r("width.control_min", "Minimum width of an interactive square control", 28,
       "square icon buttons, hit targets", GEOMETRY, SHELL, ("square icon button",)),
    _r("width.button_min", "Minimum width of a labelled button", 88,
       "standard labelled action buttons", GEOMETRY, SHELL, ("dialog button min width",)),
    _r("width.field_standard", "Standard width of a regular input field", 240,
       "form fields and search inputs", GEOMETRY, SHELL, ("standard form entry",)),
    _r("width.nav_compact", "Width of compact icon-only sidebar", 56,
       "compact navigation rail", GEOMETRY, SHELL, ("WorkspaceHost compact_width",)),
    _r("width.nav_regular", "Default width of regular expanded sidebar", 200,
       "expanded navigation sidebar", GEOMETRY, SHELL, ("WorkspaceHost sidebar_width",)),
    _r("width.card_min", "Minimum width of a Bento grid card", 300,
       "responsive BentoGrid cards", GEOMETRY, BENTO, ("BentoTokens.card_min_width",)),
    _r("width.dialog_min", "Minimum width/side of modal dialogs", 360,
       "modal form dialogs", GEOMETRY, SHELL, ("MIN_DIALOG_SIDE",)),
    _r("width.content_min", "Minimum width of primary list/overview content", 420,
       "overview sections and main content column", GEOMETRY, HOST, ("overview row button",)),
    _r("width.scrollbar_gutter", "Outer margin lane reserved for overlay scrollbar", 14,
       "ThemedAutoScrollbar margin lane", GEOMETRY, SHELL, ("scrollbar margin gutter",)),
    _r("width.scrollbar_min", "Minimum visible scrollbar thumb/lane width", 8,
       "margin_scrollbar_geometry minimum width", GEOMETRY, SHELL, ("scrollbar min width",)),
    _r("breakpoint.two_column", "Minimum grid width for two Bento columns", 616,
       "300 * 2 + 16", GEOMETRY, BENTO, ("BentoTokens.two_column_min_width",)),
    _r("breakpoint.three_column", "Minimum grid width for three Bento columns", 932,
       "300 * 3 + 16 * 2", GEOMETRY, BENTO, ("BentoTokens.three_column_min_width",)),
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


def row_height(role_name, *, linespace=0, icon_height=0, padding_y=None, focus_width=None):
    """Compute canonical row height from a row role and actual content metrics.

    Formula: max(role minimum, max(linespace, icon_height) + 2*padding_y + 2*focus_width).
    Ensures rows never clip text, icons, or focus rings when font size or DPI grows.
    """
    if role_name not in ROLES:
        raise KeyError(role_name)
    if not role_name.startswith("row."):
        raise ValueError(f"row_height requires a 'row.*' role, got {role_name!r}")
    pad_y = value("space.hair") if padding_y is None else padding_y
    focus = value("border.focus") if focus_width is None else focus_width
    for label, num in (("linespace", linespace), ("icon_height", icon_height),
                       ("padding_y", pad_y), ("focus_width", focus)):
        if isinstance(num, bool) or not isinstance(num, int) or num < 0:
            raise ValueError(f"{label} must be a non-negative int, got {num!r}")
    content = max(linespace, icon_height) + 2 * pad_y + 2 * focus
    return max(value(role_name), content)


def validate():
    """Check mandatory attributes, uniqueness, and dimensional invariants; list of violations."""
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
    min_target = ROLES.get("control.min_target")
    if min_target is not None:
        for r in _ROLES:
            if r.name.startswith("row.") and r.value < min_target.value:
                problems.append(f"row below min target: {r.name}")
    w_min = ROLES.get("width.control_min")
    if w_min is not None and w_min.value < 24:
        problems.append("width.control_min below 24")
    bp2 = ROLES.get("breakpoint.two_column")
    bp3 = ROLES.get("breakpoint.three_column")
    if bp2 is not None and bp3 is not None and bp3.value <= bp2.value:
        problems.append("breakpoint.three_column must exceed breakpoint.two_column")
    return problems
