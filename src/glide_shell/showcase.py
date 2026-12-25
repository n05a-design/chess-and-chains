# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 18: component showcase registry for hosts built on the shell (Shell 0.7.0).

Tk-free at import. Every framework describes its own reusable components as
`ShowcaseEntry` objects; a host collects them in a `ShowcaseRegistry` and shows
them in its gallery. A host therefore needs no copy of a component to show it:
each entry's `build(master, env)` creates the real component from its package.

`ShowcaseEnv` carries the host's colour dictionary `palette` (roles such as `bg`, `card`,
`text`, `muted`, `input`, `input_border`, `selection`, `ui_accent`), a font
callable `font(size, weight)` and free `extra` values (for example a Bento
context). Builders read colours only from `env.palette`, so a theme change is a
rebuild with a new env.

`ShowcaseRegistry.coverage(expected)` names the expected component ids that
have no entry, `problems()` names entries without a builder or productive
usage note. A host test uses both to prove that no component is left out.

All texts in entries are English developer descriptions (D96); a host may show
them as they are or translate them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable


@dataclass(frozen=True)
class ShowcaseEnv:
    palette: dict
    font: Callable[..., Any]
    extra: dict = field(default_factory=dict)

    def color(self, role, fallback="#808080"):
        return self.palette.get(role, fallback)


@dataclass(frozen=True)
class ShowcaseEntry:
    id: str
    name: str
    framework: str
    version: str
    module: str
    summary: str
    states: tuple = ()
    sizes: tuple = ()
    theming: str = ""
    limits: str = ""
    used_in: tuple = ()  # filled by the host: where the component works productively
    build: Callable[[Any, ShowcaseEnv], Any] | None = None
    # Since 0.11.0 (compatible additions): gallery metadata for filtering and documentation.
    category: str = ""
    components: tuple = ()  # base components a composition uses
    data_contract: str = ""
    interaction: str = ""
    scenarios: tuple = ()

    def __post_init__(self):
        for name in ("id", "name", "framework", "version", "module", "summary"):
            if not str(getattr(self, name) or "").strip():
                raise ValueError(f"ShowcaseEntry.{name} must not be empty")


class ShowcaseRegistry:
    def __init__(self, entries: Iterable[ShowcaseEntry] = ()):
        self._entries: dict[str, ShowcaseEntry] = {}
        for entry in entries:
            self.register(entry)

    def register(self, entry):
        if not isinstance(entry, ShowcaseEntry):
            raise TypeError("only ShowcaseEntry objects can be registered")
        if entry.id in self._entries:
            raise ValueError(f"duplicate showcase id {entry.id!r}")
        self._entries[entry.id] = entry
        return entry

    def extend(self, entries):
        for entry in entries:
            self.register(entry)
        return self

    def entries(self, framework=None):
        return [e for e in self._entries.values() if framework is None or e.framework == framework]

    def categories(self):
        return list(dict.fromkeys(e.category for e in self._entries.values() if e.category))

    def search(self, query="", category=None, framework=None):
        """Entries matching `query` in name, id, summary, category or scenarios (since 0.11.0)."""
        q = str(query).casefold().strip()
        ergebnis = []
        for e in self.entries(framework):
            if category and e.category != category:
                continue
            felder = (e.id, e.name, e.summary, e.category, " ".join(e.scenarios), " ".join(e.components))
            if not q or any(q in f.casefold() for f in felder):
                ergebnis.append(e)
        return ergebnis

    def frameworks(self):
        return list(dict.fromkeys(e.framework for e in self._entries.values()))

    def get(self, entry_id):
        return self._entries[entry_id]

    def coverage(self, expected):
        """Expected component ids without an entry, in the given order."""
        return [name for name in expected if name not in self._entries]

    def problems(self):
        """Entries that cannot be demonstrated or have no productive usage note."""
        result = []
        for entry in self._entries.values():
            if entry.build is None:
                result.append(f"{entry.id}: no builder")
            if not entry.used_in:
                result.append(f"{entry.id}: no productive usage noted (write 'gallery only' explicitly)")
        return result

    def __len__(self):
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries.values())


# Components of `custom_controls` and Tk-free helpers that a gallery can show.
SHELL_COMPONENTS = ("shell.canvas_label", "shell.checkbutton", "shell.radiobutton", "shell.listbox",
                    "shell.scale", "shell.auto_scrollbar", "shell.text_fit", "shell.spellcheck",
                    "shell.action_handle", "shell.drop_indicator",
                    "shell.button", "shell.search_field", "shell.tooltip", "shell.toolbar", "shell.workspaces",
                    "shell.header_card", "shell.sidebar_surface", "shell.theme_provider")


def _theme(env):
    """Complete role dictionary for the 0.10.0 controls from the host palette."""
    from glide_shell import color_roles
    basis = color_roles.neutral_theme("dark" if _is_dark(env.color("card", "#FFFFFF")) else "light")
    basis.update({k: v for k, v in env.palette.items() if isinstance(v, str) and v.startswith("#") and len(v) == 7})
    return color_roles.complete(basis)


def _is_dark(colour):
    from glide_shell import color_roles
    try:
        return color_roles.relative_luminance(colour) < 0.2
    except ValueError:
        return False


def _build_buttons(master, env):
    import tkinter as tk
    from glide_shell.controls import ShellButton
    roles = _theme(env)
    rahmen = tk.Frame(master, bg=roles["card"])
    for index, (text, variant) in enumerate((("Primary", "primary"), ("Secondary", "secondary"),
                                             ("Delete", "danger"), ("Quiet", "quiet"))):
        ShellButton(rahmen, text, lambda: None, roles, variant=variant).grid(row=0, column=index, padx=3, pady=3)
    for index, size in enumerate(("small", "medium", "large")):
        ShellButton(rahmen, "+", lambda: None, roles, size=size, icon=True).grid(row=1, column=index, padx=3, pady=3)
    gesperrt = ShellButton(rahmen, "Disabled", lambda: None, roles)
    gesperrt.set_enabled(False)
    gesperrt.grid(row=1, column=3, padx=3, pady=3)
    accent_roles = {**roles, "action_surface": roles["ui_accent"]}
    accent_strip = tk.Frame(rahmen, bg=roles["ui_accent"], padx=6, pady=4)
    accent_strip.grid(row=2, column=0, columnspan=4, sticky="we", pady=(6, 0))
    for col, (text, variant) in enumerate((("Card primary", "primary"), ("Card secondary", "secondary"))):
        ShellButton(accent_strip, text, lambda: None, accent_roles, variant=variant).grid(row=0, column=col, padx=3)
    return rahmen


def _build_search(master, env):
    import tkinter as tk
    from glide_shell.controls import SearchField
    roles = _theme(env)
    rahmen = tk.Frame(master, bg=roles["card"])
    ergebnis = tk.Label(rahmen, text="", bg=roles["card"], fg=roles["muted"], anchor="w")
    feld = SearchField(rahmen, roles, placeholder="Search sample items",
                       on_change=lambda text: ergebnis.configure(text="filter: " + repr(text)))
    feld.pack(fill="x")
    ergebnis.pack(fill="x", pady=(4, 0))
    return rahmen


def _build_tooltip(master, env):
    from glide_shell.controls import ShellButton, attach_tooltip
    roles = _theme(env)
    knopf = ShellButton(master, "Hover me", lambda: None, roles)
    knopf._showcase_tooltip = attach_tooltip(knopf, "Tooltip text from the host", roles, delay_ms=300)
    return knopf


def _build_toolbar(master, env):
    from glide_shell.controls import Toolbar
    bar = Toolbar(master, _theme(env))
    datei = bar.add_group("file")
    for text in ("New", "Open", "Save"):
        datei.add_button(text, lambda: None, size="small")
    bearbeiten = bar.add_group("edit")
    for text in ("Undo", "Redo"):
        bearbeiten.add_button(text, lambda: None, size="small")
    bar.add_group("view").add_button("Zoom", lambda: None, size="small")
    return bar


def _build_header_card(master, env):
    import tkinter as tk
    from glide_shell.controls import HeaderCard
    roles = _theme(env)
    card = HeaderCard(master, roles, radius=18, padding_x=10, padding_y=2)
    tk.Label(card.identity, text="Project overview", bg=roles["card"],
             fg=roles["text"], anchor="w").pack(side="left", fill="x", expand=True)
    tk.Label(card.compact, text="Project overview", bg=roles["card"],
             fg=roles["text"], anchor="w").pack(side="left", fill="x", expand=True)
    tk.Label(card.tools, text="Search and existing tools", bg=roles["card"],
             fg=roles["muted"], anchor="w").pack(fill="x")
    card.tools.pack(fill="x")
    return card


def _build_sidebar_surface(master, env):
    import tkinter as tk
    from glide_shell.controls import ShellButton, SidebarSurface
    roles = _theme(env)
    panel = SidebarSurface(master, background=roles["bg"], fill=roles["card"],
                           outline=roles["line"], radius=18, width=200,
                           shadow=roles.get("card_shadow"))
    panel.configure(height=156)
    panel.pack_propagate(False)
    tk.Label(panel, text="Navigation", anchor="w", bg=roles["card"],
             fg=roles["muted"]).pack(fill="x", padx=8, pady=(0, 4))
    for caption, radius in (("Flat · 0", 0), ("Standard · 12", 12), ("Large · 18", 18)):
        ShellButton(panel, caption, lambda value=radius: panel.set_radius(value), roles,
                    variant="quiet", size="small", text_anchor="w").pack(fill="x", padx=4, pady=1)
    return panel


def _build_workspaces(master, env):
    import tkinter as tk
    from glide_shell import workspaces
    roles = _theme(env)

    def ansicht(text):
        return lambda m, host: tk.Label(m, text=text, bg=roles["bg"], fg=roles["text"])
    registry = workspaces.WorkspaceRegistry([
        workspaces.Workspace("notes", "Notes", ansicht("Text and list workspace"), group="Work"),
        workspaces.Workspace("canvas", "Canvas", ansicht("Canvas workspace"), group="Work",
                             actions=(("Tool", lambda: None),)),
        workspaces.Workspace("cards", "Cards", ansicht("Data cards workspace"), group="Overview")])
    host = workspaces.WorkspaceHost(master, registry, roles)
    host.configure(height=220)
    host.show("notes")
    host.set_status("Sample status line")
    return host


def _build_theme_provider(master, env):
    import tkinter as tk
    from glide_shell import color_roles
    rahmen = tk.Frame(master, bg=env.color("card"))
    for zeile, mode in enumerate(("light", "dark")):
        thema = color_roles.with_accent(color_roles.neutral_theme(mode), "#7B2CBF")
        for spalte, rolle in enumerate(("bg", "card", "text", "muted", "ui_accent", "delete")):
            dunkel = rolle in ("text", "ui_accent", "delete")
            tk.Label(rahmen, text=rolle, width=9, bg=thema[rolle],
                     fg=thema["card"] if dunkel else thema["text"]).grid(row=zeile, column=spalte, padx=1, pady=1)
    return rahmen


def _build_label(master, env):
    from glide_shell.custom_controls import CanvasLabel
    return CanvasLabel(master, text="Canvas label · sample text", font=env.font(11),
                       fg=env.color("text"), bg=env.color("card"), anchor="w")


def _build_checks(master, env):
    import tkinter as tk
    from glide_shell.custom_controls import GlideCheckbutton
    rahmen = tk.Frame(master, bg=env.color("card"))
    for text, wert, zustand in (("Enabled, on", True, "normal"), ("Enabled, off", False, "normal"),
                                ("Disabled", True, "disabled")):
        variable = tk.BooleanVar(master=master, value=wert)
        knopf = GlideCheckbutton(rahmen, text=text, variable=variable, bg=env.color("card"), fg=env.color("text"),
                                 selectcolor=env.color("input"), font=env.font(10), anchor="w")
        knopf._showcase_variable = variable
        if zustand == "disabled":
            knopf.configure(state="disabled")
        knopf.pack(fill="x", pady=1)
    return rahmen


def _build_radios(master, env):
    import tkinter as tk
    from glide_shell.custom_controls import GlideRadiobutton
    rahmen = tk.Frame(master, bg=env.color("card"))
    variable = tk.StringVar(master=master, value="a")
    rahmen._showcase_variable = variable
    for text, wert in (("Option A", "a"), ("Option B", "b"), ("Option C", "c")):
        GlideRadiobutton(rahmen, text=text, variable=variable, value=wert, bg=env.color("card"),
                         fg=env.color("text"), selectcolor=env.color("input"), font=env.font(10),
                         anchor="w").pack(fill="x", pady=1)
    return rahmen


def _build_listbox(master, env):
    from glide_shell.custom_controls import GlideListbox
    liste = GlideListbox(master, height=4, width=28, bg=env.color("input"), fg=env.color("text"),
                         selectbackground=env.color("selection"), selectforeground=env.color("text"),
                         font=env.font(10))
    liste.insert("end", "Sample row 1", "Sample row 2", "Sample row 3", "Sample row 4", "Sample row 5")
    liste.selection_set(1)
    return liste


def _build_scale(master, env):
    import tkinter as tk
    from glide_shell.custom_controls import GlideScale
    variable = tk.IntVar(master=master, value=40)
    regler = GlideScale(master, from_=0, to=100, resolution=1, orient="horizontal", showvalue=False,
                        length=240, variable=variable, bg=env.color("selection"), fg=env.color("text"),
                        troughcolor=env.color("input_border"), width=12, sliderlength=22,
                        highlightthickness=0, bd=0, sliderrelief="flat", activebackground=env.color("selection"))
    regler._showcase_variable = variable
    return regler


def _build_scrollbar(master, env):
    import tkinter as tk
    from glide_shell.custom_controls import ThemedAutoScrollbar
    rahmen = tk.Frame(master, bg=env.color("card"))
    text = tk.Text(rahmen, height=4, width=32, bg=env.color("input"), fg=env.color("text"), relief="flat",
                   bd=0, highlightthickness=0, font=env.font(10))
    leiste = ThemedAutoScrollbar(rahmen, bg_color=env.color("card"), track_color=env.color("card"),
                                 thumb_color=env.color("input_border"), active_thumb_color=env.color("muted"),
                                 width=10, radius=5)
    text.configure(yscrollcommand=leiste.set)
    leiste.set_command(text.yview)
    text.insert("1.0", "\n".join(f"Sample line {n}" for n in range(1, 13)))
    text.pack(side="left", fill="both", expand=True)
    leiste.pack(side="right", fill="y")
    return rahmen


def _build_text_fit(master, env):
    import tkinter as tk
    import tkinter.font as tkfont
    from glide_shell.text_fit import fit
    rahmen = tk.Frame(master, bg=env.color("card"))
    schrift = env.font(10)
    messung = tkfont.Font(root=master, font=schrift) if not isinstance(schrift, tkfont.Font) else schrift
    satz = "A long sample title that does not fit into a narrow column"
    for breite in (320, 200, 120):
        tk.Label(rahmen, text=f"{breite:>3} px  {fit(satz, messung.measure, breite)}", bg=env.color("card"),
                 fg=env.color("text"), font=schrift, anchor="w").pack(fill="x")
    return rahmen


def _build_spellcheck(master, env):
    import tkinter as tk
    from glide_shell.spellcheck import LayeredChecker, WordListChecker, misspelled
    probe = LayeredChecker(WordListChecker({"en": ["this", "sample", "sentence", "has", "one", "error", "and", "a", "link"]}))
    satz = "This sample sentense has one error and a link https://example.invalid/sentense"
    feld = tk.Text(master, height=2, width=60, bg=env.color("input"), fg=env.color("text"), relief="flat", bd=0,
                   highlightthickness=0, font=env.font(10), wrap="word")
    feld.insert("1.0", satz)
    feld.tag_configure("misspelled", underline=True, foreground=env.color("delete", "#C0392B"))
    for a, b, _wort in misspelled(probe, satz, "en"):
        feld.tag_add("misspelled", f"1.0 + {a} chars", f"1.0 + {b} chars")
    feld._showcase_findings = misspelled(probe, satz, "en")
    feld.configure(state="disabled")
    return feld


def _build_action_handle(master, env):
    import tkinter as tk
    from glide_shell.custom_controls import ActionHandle

    frame = tk.Frame(master, bg=env.color("card"))
    status = tk.Label(frame, text="Open actions", bg=env.color("card"), fg=env.color("text"))
    ActionHandle(frame, glyph="\u283f", background=env.color("card"), foreground=env.color("muted"),
                 hover_background=env.color("hover"), hover_foreground=env.color("text"), font=env.font(12),
                 command=lambda: status.configure(text="Action invoked")).pack(side="left")
    status.pack(side="left", padx=6)
    return frame


def _build_drop_indicator(master, env):
    import tkinter as tk
    from glide_shell.custom_controls import DropIndicator

    frame = tk.Frame(master, bg=env.color("card"), height=108)
    marker = DropIndicator(frame)
    for y, zone in ((4, "before"), (38, "into"), (72, "after")):
        row = tk.Label(frame, bg=env.color("card"), fg=env.color("text"), text=zone, anchor="w", padx=10)
        row.place(x=0, y=y, relwidth=1, height=32)
        row.bind("<Enter>", lambda _event, top=y, z=zone:
                 marker.show((0, top, frame.winfo_width(), 32), z, color=env.color("ui_accent")))
        row.bind("<Leave>", lambda _event, top=y: marker.clear() if not top <= frame.winfo_pointery() - frame.winfo_rooty() < top + 32 else None)
    return frame


def shell_entries(version=None):
    """Showcase entries for the shell's own reusable components."""
    if version is None:
        from glide_shell import SHELL_VERSION as version
    gemeinsam = dict(framework="Glide Shell", version=version)
    return [
        ShowcaseEntry("shell.canvas_label", "CanvasLabel", module="glide_shell.custom_controls",
                      summary="Label drawn on a canvas: exact ink box, theme colours, optional fit to ink.",
                      states=("normal",), sizes=("any font size",), theming="fg/bg from host roles",
                      limits="no text selection", build=_build_label, **gemeinsam),
        ShowcaseEntry("shell.checkbutton", "GlideCheckbutton", module="glide_shell.custom_controls",
                      summary="Themed check box with hover, focus ring and keyboard toggle (space).",
                      states=("on", "off", "hover", "focus", "disabled"), sizes=("10–14 pt",),
                      theming="bg, text, input", limits="", build=_build_checks, **gemeinsam),
        ShowcaseEntry("shell.radiobutton", "GlideRadiobutton", module="glide_shell.custom_controls",
                      summary="Themed radio button sharing one variable; arrow keys move the choice.",
                      states=("selected", "unselected", "hover", "focus", "disabled"), sizes=("10–14 pt",),
                      theming="bg, text, input", limits="", build=_build_radios, **gemeinsam),
        ShowcaseEntry("shell.listbox", "GlideListbox", module="glide_shell.custom_controls",
                      summary="Listbox replacement with Tk-compatible API (insert, selection, see, yview).",
                      states=("selection", "focus", "scroll"), sizes=("rows × chars",),
                      theming="input, text, selection", limits="single selection mode only in gallery",
                      build=_build_listbox, **gemeinsam),
        ShowcaseEntry("shell.scale", "GlideScale", module="glide_shell.custom_controls",
                      summary="Horizontal or vertical slider bound to a Tk variable.",
                      states=("drag", "hover", "focus", "disabled"), sizes=("length, width",),
                      theming="selection, input_border", limits="", build=_build_scale, **gemeinsam),
        ShowcaseEntry("shell.auto_scrollbar", "ThemedAutoScrollbar", module="glide_shell.custom_controls",
                      summary="Rounded scrollbar that hides itself when everything is visible.",
                      states=("hidden", "visible", "hover", "drag"), sizes=("width, radius",),
                      theming="card, input_border, muted", limits="", build=_build_scrollbar, **gemeinsam),
        ShowcaseEntry("shell.text_fit", "text_fit.fit", module="glide_shell.text_fit",
                      summary="Shortens text to a pixel width with an ellipsis, using the host's measure.",
                      states=("fits", "shortened"), sizes=("any width",), theming="none (pure function)",
                      limits="", build=_build_text_fit, **gemeinsam),
        ShowcaseEntry("shell.action_handle", "ActionHandle", module="glide_shell.custom_controls",
                      summary="An action target with host-controlled menu and drag callbacks.",
                      states=("resting", "hover", "focus"), sizes=("font and padding",),
                      theming="card, muted, hover, text", build=_build_action_handle, **gemeinsam),
        ShowcaseEntry("shell.drop_indicator", "DropIndicator", module="glide_shell.custom_controls",
                      summary="Insertion and container feedback drawn over a target row.",
                      states=("before", "after", "inside", "invalid"), sizes=("host row bounds",),
                      theming="host accent or warning colour", build=_build_drop_indicator, **gemeinsam),
        ShowcaseEntry("shell.button", "ShellButton", module="glide_shell.controls",
                      summary="General button: primary, secondary, danger and quiet; fixed square icon sizes.",
                      states=("normal", "hover", "pressed", "focus", "disabled"), sizes=("28", "34", "42 px"),
                      theming="ui_accent, on_accent, card, hover, input_border, delete, focus",
                      build=_build_buttons, **gemeinsam),
        ShowcaseEntry("shell.search_field", "SearchField", module="glide_shell.controls",
                      summary="Search entry with placeholder, clear button, Escape and debounced change callback.",
                      states=("empty", "typing", "focus"), sizes=("fills width",),
                      theming="input, input_border, placeholder, focus", build=_build_search, **gemeinsam),
        ShowcaseEntry("shell.tooltip", "Tooltip", module="glide_shell.controls",
                      summary="Delayed tooltip owned by the widget's AfterScope; hides on leave, click and destroy.",
                      states=("hidden", "shown"), sizes=("wraps at 360 px",), theming="text, card",
                      build=_build_tooltip, **gemeinsam),
        ShowcaseEntry("shell.toolbar", "Toolbar", module="glide_shell.controls",
                      summary="Grouped tool buttons with separators that flow onto rows when narrow.",
                      states=("one row", "wrapped"), sizes=("narrow", "wide"), theming="card, line + button roles",
                      build=_build_toolbar, **gemeinsam),
        ShowcaseEntry("shell.header_card", "HeaderCard", module="glide_shell.controls",
                      summary="One semantic card surface for identity, compact identity and an existing tools row.",
                      states=("identity only", "identity + tools", "compact identity"),
                      sizes=("fills host width",), theming="card, bg, line",
                      build=_build_header_card, **gemeinsam),
        ShowcaseEntry("shell.sidebar_surface", "SidebarSurface", module="glide_shell.controls",
                      summary="Shared rounded carrier surface for navigation and settings.",
                      states=("flat", "rounded", "optional shadow"), sizes=("host width and radius",),
                      theming="bg, card, line, optional card_shadow", build=_build_sidebar_surface, **gemeinsam),
        ShowcaseEntry("shell.workspaces", "WorkspaceHost", module="glide_shell.workspaces",
                      summary="Product areas as workspaces: sidebar navigation, lazy views, actions, status, teardown.",
                      states=("selected", "keep_alive", "rebuilt"), sizes=("sidebar 200 px",),
                      theming="bg, card, muted + button roles", build=_build_workspaces, **gemeinsam),
        ShowcaseEntry("shell.theme_provider", "color_roles", module="glide_shell.color_roles",
                      summary="Colour-role contract: neutral light and dark themes, brand accent, WCAG check, provider.",
                      states=("light", "dark", "brand accent"), sizes=("-",), theming="defines the roles",
                      build=_build_theme_provider, **gemeinsam),
        ShowcaseEntry("shell.spellcheck", "spellcheck", module="glide_shell.spellcheck",
                      summary="Engine-neutral spell-checking contract: word tokens without URLs and code, "
                              "unknown words, suggestions, ignore list and personal dictionary.",
                      states=("unknown word marked", "URL skipped"), sizes=("any text",),
                      theming="host marks findings with its own tag colours",
                      limits="ships no engine or dictionary; gallery uses a tiny sample word list",
                      build=_build_spellcheck, **gemeinsam),
    ]
