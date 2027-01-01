# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 11: Selbsttest einer übernommenen Glide Shell auf dem Zielrechner.

Start: `python -m glide_shell.selftest` mit dem Ordner über `glide_shell` im
Suchpfad. Der Test öffnet ein kleines, sofort wieder geschlossenes Tk-Fenster
und prüft jeden Baustein mit echtem Tk: Paketversion, Geometrie, Systemmodus,
Wiederholen-Stapel, Zeitgeberbereich, Übergang, Menüleiste, Bedienelement,
Textkürzung mit echter Schrift, Aktionsauswahl, Pfadauflösung ohne
Seiteneffekt, Befehlsverlauf mit Befehl und Zustandsabbild, App-Host mit
Startprüfung, Kürzeln und Schließweg, modalen Dialog mit Griff und Freigabe
sowie die Unversehrtheit der Kopie gegenüber ihrem `SHELL_MANIFEST.json`
(Version, SHA-256 je Datei, keine zusätzlichen Module; im Glide-Quellbaum ohne
Manifest nur vermerkt). Seit 0.10.0 zusätzlich Farbrollen und Einstellungen,
allgemeine Bedienelemente (Knopf, Suchfeld, Tooltip, Werkzeugleiste) und
Arbeitsbereiche mit Wechsel und Abbau. Ausgabe je Prüfung `ok` oder `FAIL`.
Die Prüfungen greifen auch unter
`python -O`. Exitcode 0 nur, wenn alles bestanden ist; 2, wenn kein Tk-Fenster möglich ist
(etwa ohne Anzeige). Meldungen sind Englisch (D96). Vertrag:
`tests/integration/test_shell_selbsttest.py`.
"""

import hashlib
import json
import os
import pathlib
import sys
import tempfile
import time
import tkinter as tk
import tkinter.font as tkfont

from glide_shell import SHELL_VERSION
from glide_shell import (action_picker, app_host, command_history, custom_controls, desktop_adapter, modal_session,
                         motion, redo_history, runtime_paths, system_appearance, text_fit, window_geometry,
                         window_lifetime)
from glide_shell import controls, settings_registry, color_roles, software_catalog, symbols, workspaces


def _valid_manifest_name(name):
    if not isinstance(name, str) or not name or "\\" in name or ".." in name:
        return False
    parts = name.split("/")
    if len(parts) == 1:
        part = parts[0]
        return part not in ("", ".", "..", "SHELL_MANIFEST.json") and not part.startswith(".")
    if len(parts) == 2 and parts[0] == "brand_assets":
        part = parts[1]
        return bool(part) and not part.startswith(".") and part not in (".", "..")
    return False


def expect(condition, detail):
    """Prüft auch unter `python -O`, wo `assert` entfällt."""
    if not condition:
        raise AssertionError(detail)


def check_version(_root):
    parts = SHELL_VERSION.split(".")
    expect(len(parts) == 3 and all(p.isdigit() for p in parts), SHELL_VERSION)
    catalog = software_catalog.load_ecosystem()
    expect(not catalog.problems and len(catalog) >= 3, f"ecosystem catalog problems: {catalog.problems}")
    for pid in ("glide", "steps", "chess-and-chains"):
        prod = catalog.get(pid)
        expect(prod is not None and prod.logo, f"catalog product/logo missing: {pid}")
        svg_path = catalog.logo_path(prod, prefer_png=False)
        png_path = catalog.logo_path(prod, prefer_png=True)
        expect(svg_path is not None and svg_path.is_file(), f"logo svg missing: {pid}")
        expect(png_path is not None and png_path.is_file(), f"logo png missing: {pid}")
        expect(symbols.inspect_svg(svg_path.read_bytes())[0], f"logo svg unsafe: {pid}")
        expect(symbols.inspect_png(png_path.read_bytes())[0], f"logo png invalid: {pid}")
    return SHELL_VERSION


def check_geometry(root):
    text = window_geometry.format_geometry(420, 240, -40, 40)
    expect(window_geometry.parse(text) == (420, 240, -40, 40), text)
    width, height = root.winfo_screenwidth(), root.winfo_screenheight()
    placed = window_geometry.clamp(9000, 9000, 99999, 99999, width, height, (200, 120))
    expect(placed[0] <= max(200, width) and placed[2] < width, placed)
    return f"screen {width}x{height}"


def check_appearance(root):
    answer = None
    if root.tk.call("tk", "windowingsystem") == "aqua":
        try:
            answer = root.tk.call("tk::unsupported::MacWindowStyle", "isdark", root)
        except tk.TclError:
            answer = None
    dark = system_appearance.tk_is_dark(answer) if answer is not None else None
    expect(system_appearance.resolve({"light": "a", "dark": "b"}, dark, "a") in ("a", "b"), "resolve returned no pair value")
    return {True: "system dark", False: "system light", None: "system mode not reported"}[dark]


def check_redo(_root):
    history, undo = redo_history.RedoHistory(2), ["step"]
    history.push("redo", undo)
    expect(history.validate(undo) and history.peek() == "redo", "redo entry not available")
    history.note_write()
    expect(not history.validate(undo), "a write must invalidate redo")
    return "valid until the next write"


def pump(root, done, timeout=2.0):
    end = time.monotonic() + timeout
    while not done() and time.monotonic() < end:
        root.update()
        time.sleep(0.005)
    return done()


def check_scope_and_motion(root):
    frame = tk.Frame(root)
    scope = window_lifetime.scope_for(frame)
    fired = []
    scope.after(1, lambda: fired.append("timer"))
    transitions = motion.Transitions(scope.after, scope.cancel)
    values = []
    transitions.start("probe", values.append, duration_ms=40)
    finished = pump(root, lambda: fired and not transitions.active)
    expect(finished, (fired, transitions.active))
    expect(values[-1] == 1.0, values)
    scope.after(10000, lambda: None)
    frame.destroy()
    expect(scope.closed and not scope.jobs, scope.jobs)
    return f"{len(values)} transition steps, scope closed with widget"


def settle(root, rounds=5):
    """Lets layout chains (Configure -> after_idle -> Configure) settle."""
    for _ in range(rounds):
        root.update()


def check_controls(root):
    actions = []
    menus = []
    bar = desktop_adapter.build_menu_tree(root, [("File", [("Run", lambda: actions.append("run"), "", "run")])],
                                          menus_out=menus)
    ids = {action for menu in menus for action in menu._glide_action_ids.values()}
    expect("run" in ids, ids)
    value = tk.BooleanVar(root, value=False)
    box = custom_controls.GlideCheckbutton(root, text="Probe", variable=value, command=lambda: actions.append("box"))
    box.invoke()
    expect(value.get() and "box" in actions, (value.get(), actions))
    box.destroy()
    bar.destroy()
    return f"platform {desktop_adapter.platform_name()}"


def check_modal(root):
    dialog = modal_session.create_dialog(root, "Self-test", withdrawn=True, resizable=(False, False))
    seen = {}

    def inside():
        seen["grab"] = root.grab_current() is dialog
        dialog.destroy()

    dialog.deiconify()
    root.after(100, inside)
    modal_session.run_modal(root, dialog)
    expect(seen.get("grab") is True, seen)
    expect(root.grab_current() is None, "grab not released")
    return "grab held and released"


def check_text_fit(root):
    font = tkfont.nametofont("TkDefaultFont", root=root)
    text = "Self-test with a label that is far too long for its column"
    width = font.measure(text) // 2
    short = text_fit.fit(text, font.measure, width)
    expect(short.endswith("…") and font.measure(short) <= width, (short, width))
    expect(text_fit.clip(text, 10) == "Self-te...", text_fit.clip(text, 10))
    marks = text_fit.aligned_markers(("✓", "□"), font.measure)
    gap = abs(font.measure(marks["✓"]) - font.measure(marks["□"]))
    expect(gap <= font.measure(text_fit.HAIR_SPACE) + 1, marks)
    return f"fitted to {width} px, markers within {gap} px"


def check_action_picker(_root):
    rows = [((0,), "Open", (), True, 0, "command"), ((1,), "✓ Wrap lines", (), True, 0, "command"),
            ((2, 0), "Rename", ("Edit",), False, 1, "command"), ((3,), "None", (), False, 1, "command")]
    found = action_picker.entries(rows, ("File",), placeholders=("None",), reason=lambda label, path: "busy")
    expect([e.label for e in found] == ["Open", "Wrap lines", "Rename"], found)
    expect(found[1].checked and found[2].reason == "busy" and found[2].section == "Edit", found)
    expect([e.label for e in action_picker.search(found, "wr")] == ["Wrap lines"], "search")
    expect(action_picker.counts(found) == (2, 3), action_picker.counts(found))
    return f"{len(found)} entries in {len(action_picker.grouped(found))} sections"


def check_runtime_paths(_root):
    with tempfile.TemporaryDirectory(prefix="glide-shell-selftest-") as folder:
        default = os.path.join(folder, "default")
        pointer = os.path.join(folder, "pointer.json")
        with open(pointer, "w", encoding="utf-8-sig") as handle:
            handle.write('{"path": "%s"}' % os.path.join(folder, "chosen").replace("\\", "/"))
        chosen, overridden = runtime_paths.resolve_base(None, {}, "APP_DATA_DIR_PROBE", default, pointer)
        expect(os.path.basename(chosen) == "chosen" and not overridden, chosen)
        forced = runtime_paths.resolve_base(None, {"APP_DATA_DIR_PROBE": folder}, "APP_DATA_DIR_PROBE", default, pointer)
        expect(forced == (os.path.abspath(folder), True), forced)
        expect(not os.path.exists(default) and not os.path.exists(chosen), "resolution must not create folders")
    data = runtime_paths.platform_data_dir("Probe")
    expect(os.path.isabs(data) and os.path.basename(data) == "Probe", data)
    return "pointer, override and platform folder resolved without side effects"


class _Counter(command_history.Command):
    def __init__(self, box):
        self.box = box

    def execute(self):
        self.box[0] += 1

    def undo(self):
        self.box[0] -= 1


def check_command_history(_root):
    box = [0]
    history = command_history.CommandHistory(limit=2)
    history.execute(_Counter(box))
    expect(box == [1] and history.undo() == command_history.DONE and box == [0], "command undo failed")
    expect(history.redo_step() == command_history.DONE and box == [1], "command redo failed")
    state = {"value": 1}
    memento = command_history.CommandHistory(lambda: dict(state), lambda saved: state.update(saved) or True)
    memento.record()
    state["value"] = 2
    expect(memento.undo() == command_history.DONE and state["value"] == 1, "memento undo failed")
    failing = command_history.CommandHistory(lambda: dict(state), lambda _saved: False, lambda saved: state.update(saved))
    failing.record()
    expect(failing.undo() == command_history.FAILED and len(failing) == 1, "a failed apply must keep the step")
    return "commands and mementos, failure keeps both stacks"


def check_app_host(root):
    shown = []
    host = app_host.AppHost(preflight=(lambda _w: ("Title", "Message"),),
                            show_error=lambda *args, **_kw: shown.append(args), tk_factory=lambda: tk.Toplevel(root))
    try:
        host.run(lambda window: window, mainloop=False)
    except SystemExit as stop:
        expect(stop.code == 1 and shown == [("Title", "Message")], "preflight must report and exit with 1")
    else:
        raise AssertionError("preflight finding did not stop the start")
    built = app_host.AppHost(tk_factory=lambda: tk.Toplevel(root)).run(lambda window: window, mainloop=False)
    platform = app_host.platform_of(root.tk.call("tk", "windowingsystem"))
    bound = app_host.bind_shortcuts(built, app_host.primary_shortcuts("z", lambda _e: None, platform), platform)
    expect(bound[0] == "<Control-z>" and len(bound) == (2 if platform == app_host.MACOS else 1), bound)
    app_host.install_close(built, built.destroy, platform, quit_command=False)
    expect(app_host.attach_menubar(built, tk.Menu(built)), "menubar was rejected")
    built.destroy()
    order = []
    later = app_host.AppHost(tk_factory=lambda: tk.Toplevel(root))
    later.run(lambda window: window, mainloop=False)
    later.add_shutdown(lambda: order.append("first"))
    later.add_shutdown(lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    later.add_shutdown(lambda: order.append("last"))
    failed = later.shutdown()
    expect(order == ["last", "first"] and len(failed) == 1 and later.shutdown() == [], f"shutdown order {order}")
    return f"preflight, shortcuts, close path and ordered shutdown on {platform}"


def check_theme_and_settings(_root):
    for mode in (color_roles.LIGHT, color_roles.DARK):
        problems = color_roles.validate(color_roles.neutral_theme(mode))
        expect(not problems, f"neutral {mode} theme: {problems}")
    brand = color_roles.with_accent(color_roles.neutral_theme("light"), "#7B2CBF")
    expect(brand["focus"] == "#7B2CBF" and brand["on_accent"] == "#FFFFFF", "accent not applied")
    seen = []
    provider = color_roles.ThemeProvider(mode="light")
    stop = provider.subscribe(seen.append)
    provider.set_mode("dark")
    stop()
    provider.set_mode("light")
    expect(len(seen) == 1 and seen[0]["bg"] == color_roles.neutral_theme("dark")["bg"], "provider notification")
    registry = settings_registry.SettingsRegistry(settings_registry.shell_settings())
    values, problems = registry.normalize({"shell.font_scale": 9, "host.own": 1})
    expect(values["shell.font_scale"] == 1.0 and values["host.own"] == 1 and len(problems) == 1, problems)
    categorised = settings_registry.SettingsRegistry(settings_registry.shell_settings(),
                                                     categories=settings_registry.standard_categories())
    draft = settings_registry.SettingsDraft(categorised, {})
    draft.set("shell.font_scale", 1.2)
    expect(draft.is_dirty("appearance") and not draft.is_dirty("general"), "settings draft per category")
    expect([c.id for c in categorised.categories(pages=("about",))][-1] == "about", "footer category order")
    return f"{len(color_roles.CORE_ROLES)} roles AA in light and dark, accent, provider, {len(registry)} settings"


def check_general_controls(root):
    roles = color_roles.neutral_theme("light")
    win = tk.Toplevel(root)
    win.geometry("320x180")
    try:
        clicks, changes = [], []
        button = controls.ShellButton(win, "Save", lambda: clicks.append(1), roles, variant="primary")
        button.pack()
        button.invoke()
        button.set_enabled(False)
        button.invoke()
        expect(clicks == [1], "disabled button must not invoke")
        field = controls.SearchField(win, roles, placeholder="Search", on_change=changes.append, delay_ms=1)
        field.pack()
        field.set("abc")
        field.flush()
        expect(changes == ["abc"], f"search change {changes}")
        field.set("pending")
        field.destroy()
        expect(not field.variable.trace_info(), "destroyed SearchField retains trace")
        field.flush()
        expect(changes == ["abc"], "destroyed SearchField fired pending callback")
        tip = controls.Tooltip(button, "Saves", roles, delay_ms=1)
        expect(tip.show() is not None, "tooltip did not open")
        tip.detach()
        bar = controls.Toolbar(win, roles)
        bar.pack(fill="x")
        bar.add_group("file").add_button("Open", lambda: None)
        bar.add_group("edit").add_button("Undo", lambda: None)
        bar.set_theme(color_roles.neutral_theme("dark"))
        expect(len(bar.groups) == 2, "toolbar groups")
        card = controls.HeaderCard(win, roles, radius=16, padding_x=8, padding_y=2)
        card.pack(fill="x")
        tk.Label(card.identity, text="Identity", bg=roles["card"], fg=roles["text"]).pack(side="left")
        tk.Label(card.tools, text="Existing tools", bg=roles["card"], fg=roles["text"]).pack(fill="x")
        card.tools.pack(fill="x")
        root.update()
        with_tools = card.winfo_reqheight()
        card.tools.pack_forget()
        root.update()
        without_tools = card.winfo_reqheight()
        expect(with_tools > without_tools, f"hidden tools row leaves space: {with_tools}, {without_tools}")
        slot = tk.Frame(card.identity, bg=roles["card"])
        slot.pack(side="left")
        settle(root)
        before_growth = int(card.cget("height"))
        grown = [tk.Label(slot, text=f"Line {index}", bg=roles["card"], fg=roles["text"])
                 for index in range(4)]
        for label in grown:
            label.pack()
        settle(root)
        needed = card.body.winfo_reqheight() + 2 * card.padding_y + 2
        expect(int(card.cget("height")) == needed > before_growth,
               f"header card did not follow growing slot: {card.cget('height')} != {needed}")
        grown_height = int(card.cget("height"))
        for label in grown[1:]:
            label.destroy()
        settle(root)
        needed = card.body.winfo_reqheight() + 2 * card.padding_y + 2
        expect(int(card.cget("height")) == needed < grown_height,
               f"header card did not shrink with slot: {card.cget('height')} != {needed}")
        slot.destroy()
        dark_roles = color_roles.neutral_theme("dark")
        card.set_theme(dark_roles)
        expect(card.itemcget(card._surface, "fill") == dark_roles["card"], "header card did not update theme")
    finally:
        win.destroy()
    return "button states, debounced search, tooltip, toolbar and header card with theme switch"


def check_workspaces(root):
    events = []

    class View(tk.Frame):
        def on_close(self):
            events.append("close")

    registry = workspaces.WorkspaceRegistry([
        workspaces.Workspace("a", "A", lambda m, _h: View(m), shortcut="1"),
        workspaces.Workspace("b", "B", lambda m, _h: View(m), keep_alive=False)])
    win = tk.Toplevel(root)
    host = workspaces.WorkspaceHost(win, registry, color_roles.neutral_theme("light"))
    host.pack(fill="both", expand=True)
    host.show("a")
    host.show("b")
    host.show("a")
    expect(events == ["close"] and host.view("b") is None, f"keep_alive handling {events}")
    win.destroy()
    expect(events == ["close", "close"], "views not closed with the host")
    stored, opened = [], []
    win = tk.Toplevel(root)
    host = workspaces.WorkspaceHost(win, registry, color_roles.neutral_theme("light"),
                                    on_sidebar_state=stored.append, on_settings=lambda: opened.append(1),
                                    compact_below=500)
    host.pack(fill="both", expand=True)
    host.show("a")
    seen = []
    for _ in range(3):
        host.toggle_sidebar()
        seen.append(host.sidebar_state)
    expect(seen == ["compact", "hidden", "expanded"] and stored == seen, f"sidebar cycle {seen} {stored}")
    host.set_available_width(400)
    expect(host.sidebar_state == "compact" and host.sidebar_user_state == "expanded" and stored == seen,
           "responsive narrowing changed the stored choice")
    expect(host.current == "a", "sidebar change lost the active workspace")
    expect(workspaces.migrate_sidebar_state(visible=True, narrow=True) == "compact", "sidebar migration")
    win.destroy()
    return "lazy views, keep_alive, teardown on destroy, sidebar cycle and responsive separation"


def check_manifest(_root=None, folder=None):
    """Prüft eine übernommene Kopie gegen ihr eigenes Manifest, ohne Glide-Checkout (shell_uebernehmen.py)."""
    folder = pathlib.Path(folder or os.path.dirname(os.path.abspath(__file__)))
    path = folder / "SHELL_MANIFEST.json"
    if not path.is_file():
        # Ein fehlendes Manifest ist AUSSCHLIESSLICH im verifizierten Glide-Quellbaum zulässig.
        # Mehrstufige Prüfung schließt versehentliches oder manipuliertes Spoofing in Consumer-Kopien aus:
        parent = folder.parent
        repo = folder.parents[2] if len(folder.parents) >= 3 else None
        is_glide_tree = (
            folder.name == "glide_shell"
            and (parent / "app.pyw").is_file()
            and (parent / "glide_start.py").is_file()
            and (parent / "data_lock.py").is_file()
            and repo is not None
            and (repo / "VERSION").is_file()
            and (repo / "GLIDE_SYSTEM_VERSION").is_file()
        )
        expect(is_glide_tree, "manifest: SHELL_MANIFEST.json is missing in consumer copy")
        return "source tree without manifest"
    expect(not path.is_symlink(), "manifest: SHELL_MANIFEST.json must not be a symlink")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        expect(False, f"manifest: SHELL_MANIFEST.json is not valid JSON ({exc})")
    expect(isinstance(data, dict), "manifest: SHELL_MANIFEST.json is not a JSON object")
    files = data.get("dateien")
    expect(data.get("paket") == "glide_shell" and isinstance(files, dict) and "__init__.py" in files,
           "manifest: package name or file list invalid")
    expect(data.get("shell_version") == SHELL_VERSION, f"manifest version {data.get('shell_version')} != {SHELL_VERSION}")
    expect(data.get("lizenz") == "MPL-2.0", "manifest: license is not MPL-2.0")
    for name, digest in sorted(files.items()):
        expect(_valid_manifest_name(name), f"manifest: bad file name {name!r}")
        expect(isinstance(digest, str) and len(digest) == 64 and all(c in "0123456789abcdef" for c in digest.lower()),
               f"{name}: invalid sha256 digest")
        target = folder / pathlib.PurePosixPath(name)
        expect(target.is_file(), f"{name}: missing")
        expect(not target.is_symlink(), f"{name}: symlinks are forbidden")
        expect(hashlib.sha256(target.read_bytes()).hexdigest() == digest, f"{name}: modified")
    extra = sorted(
        p.name for p in folder.iterdir()
        if p.name not in files and p.name != "__pycache__"
        and (p.suffix == ".py" or (p.is_dir() and (p / "__init__.py").is_file()))
    )
    expect(not extra, f"modules without manifest entry: {extra}")
    return f"{len(files)} files match manifest ({str(data.get('quell_commit') or 'no commit')[:12]})"


_check_manifest = check_manifest

CHECKS = (("version", check_version), ("window_geometry", check_geometry),
          ("system_appearance", check_appearance), ("redo_history", check_redo),
          ("window_lifetime+motion", check_scope_and_motion), ("desktop_adapter+custom_controls", check_controls),
          ("text_fit", check_text_fit), ("action_picker", check_action_picker),
          ("runtime_paths", check_runtime_paths), ("command_history", check_command_history),
          ("app_host", check_app_host), ("modal_session", check_modal),
          ("color_roles+settings_registry", check_theme_and_settings), ("controls", check_general_controls),
          ("workspaces", check_workspaces), ("manifest", check_manifest))


def run(out=sys.stdout):
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"FAIL tk: no Tk window possible ({error})", file=out)
        return 2
    root.withdraw()
    failed = 0
    try:
        for name, check in CHECKS:
            try:
                print(f"ok   {name}: {check(root)}", file=out)
            except Exception as error:  # pylint: disable=broad-except
                failed += 1
                print(f"FAIL {name}: {type(error).__name__}: {error}", file=out)
    finally:
        root.destroy()
    print(f"Glide Shell {SHELL_VERSION}: {len(CHECKS) - failed}/{len(CHECKS)} checks passed", file=out)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run())
