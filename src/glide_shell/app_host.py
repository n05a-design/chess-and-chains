# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 16: App-Host – Hauptfenster, Startprüfungen, Menüleiste, Kürzel und Beenden für einen Controller (Phase 5).

Die Shell übernimmt den Lebenslauf des Hauptfensters; die Anwendung ist der
Controller, der darin seinen Inhalt aufbaut. Ablauf von `AppHost.run`:

1. `before_tk`: Schritte vor dem ersten Tk-Interpreter (etwa private
   Schriften registrieren – Aqua legt den Schriftbestand beim ersten `Tk()`
   fest – oder eine Windows-Anwendungskennung setzen).
2. Hauptfenster anlegen.
3. `preflight`: Startprüfungen. Jede erhält das Fenster und liefert `None`
   oder `(titel, meldung)`. Beim ersten Befund zeigt der Host die Meldung,
   schließt das Fenster und beendet mit Exitcode 1; der Controller entsteht
   dann nicht.
4. `splash`: optionaler Platzhalter, solange der Controller aufbaut.
5. `controller_factory(root)` baut den Inhalt; `on_ready(root)` meldet den
   fertigen Aufbau; danach läuft die Ereignisschleife.

Dazu kommen Bausteine, die der Controller aufruft: `attach_menubar`,
`bind_shortcuts` (Kürzeltabelle mit Plattformangabe), `primary_shortcuts`
(Strg und unter macOS zusätzlich Cmd) und `install_close` (Fenster schließen
und unter macOS das Beenden aus dem App-Menü über denselben Weg).
Texte, Prüfungen und Handler liefert der Host.

Seit 0.10.0 (kompatibel ergänzt): `on_callback_error(exc_type, exc, tb)`
fängt Ausnahmen aus Tk-Rückrufen des Hauptfensters (`report_callback_exception`)
ab; `add_shutdown(step)` registriert Aufräumschritte, die `shutdown()` in
umgekehrter Reihenfolge genau einmal ausführt – jeder Schritt auch dann, wenn
ein früherer scheitert; danach werden die Zeitgeber des Fensters beendet und
das Fenster zerstört. Fehlgeschlagene Schritte liefert `shutdown()` als Liste.
"""

import signal
import threading
import tkinter as tk
from tkinter import messagebox

from glide_shell import window_lifetime

ALL = None
MACOS = "macos"
WINDOWS = "windows"
LINUX = "linux"


def platform_of(windowing_system):
    """Plattformkennung aus `tk windowingsystem`: aqua, win32 oder x11."""
    return {"aqua": MACOS, "win32": WINDOWS}.get(windowing_system, LINUX)


def _show_error(title, message, parent=None):
    messagebox.showerror(title, message, parent=parent)


class AppHost:
    """Startet das Hauptfenster und bettet den Controller ein."""

    def __init__(self, *, before_tk=(), preflight=(), splash=None, on_ready=None,
                 show_error=None, tk_factory=None, on_callback_error=None):
        self.before_tk = tuple(before_tk)
        self.preflight = tuple(preflight)
        self.splash = splash
        self.on_ready = on_ready
        self.show_error = show_error or _show_error
        self.tk_factory = tk_factory or tk.Tk
        self.on_callback_error = on_callback_error
        self.root = None
        self.controller = None
        self._shutdown_steps = []
        self._shut_down = False

    def create_root(self):
        for step in self.before_tk:
            step()
        self.root = self.tk_factory()
        if self.on_callback_error is not None:
            self.root.report_callback_exception = self.on_callback_error
        return self.root

    def add_shutdown(self, step):
        """Aufräumschritt `step()` für `shutdown` registrieren; liefert `step`."""
        if not callable(step):
            raise TypeError("shutdown step must be callable")
        self._shutdown_steps.append(step)
        return step

    def shutdown(self):
        """Aufräumschritte rückwärts, Zeitgeber beenden, Fenster zerstören (einmalig)."""
        if self._shut_down:
            return []
        self._shut_down = True
        fehler = []
        for step in reversed(self._shutdown_steps):
            try:
                step()
            except Exception as exc:  # pylint: disable=broad-except
                fehler.append((step, exc))
        if self.root is not None:
            try:
                window_lifetime.scope_for(self.root).close()
                self.root.destroy()
            except tk.TclError:
                pass
        return fehler

    def check(self, root):
        """Startprüfungen; beim ersten Befund Meldung, Fenster schließen, Exitcode 1."""
        for check in self.preflight:
            problem = check(root)
            if problem:
                title, message = problem[0], problem[1]
                root.withdraw()
                self.show_error(title, message, parent=root)
                root.destroy()
                raise SystemExit(1)

    def build(self, controller_factory, root):
        placeholder = self.splash(root) if self.splash is not None else None
        try:
            self.controller = controller_factory(root)
        finally:
            if placeholder is not None:
                placeholder.destroy()
        if self.on_ready is not None:
            self.on_ready(root)
        return self.controller

    def run(self, controller_factory, mainloop=True):
        """Gesamter Start; `mainloop=False` baut nur auf (Tests, eingebettete Nutzung)."""
        root = self.create_root()
        self.check(root)
        controller = self.build(controller_factory, root)
        if mainloop:
            root.mainloop()
        return controller


def attach_menubar(root, menubar):
    """Menüleiste als Fenstermenü setzen; False, wenn Tk sie ablehnt."""
    try:
        root.config(menu=menubar)
    except tk.TclError:
        return False
    return True


def primary_shortcuts(key, handler, platform, shift=False):
    """Kürzel mit der Hauptmodifikatortaste: Strg überall, unter macOS zusätzlich Cmd."""
    middle = "Shift-" if shift else ""
    entries = [(f"<Control-{middle}{key}>", handler, ALL)]
    if platform == MACOS:
        entries.append((f"<Command-{middle}{key}>", handler, MACOS))
    return entries


def bind_shortcuts(widget, entries, platform):
    """Kürzeltabelle binden; Einträge sind (Sequenz, Handler, Plattform oder None).

    Liefert die gebundenen Sequenzen in Reihenfolge; Einträge anderer
    Plattformen bleiben ungebunden.
    """
    bound = []
    for sequence, handler, only in entries:
        if only is not ALL and only != platform:
            continue
        widget.bind(sequence, handler)
        bound.append(sequence)
    return bound


def install_close(root, on_close, platform, quit_command=True, scope=None):
    """Fenster schließen und – unter macOS – Beenden aus dem App-Menü auf `on_close` legen.

    macOS fängt Cmd+Q ab und würde sonst `WM_DELETE_WINDOW` und damit eine
    Rückfrage des Hosts überspringen. Das Beenden läuft im Leerlauf über den
    Zeitgeberbereich des Fensters, weil es innerhalb der Menüverfolgung von
    macOS eintrifft und eine Rückfrage dort hängen bliebe. Ein Host mit
    eigenem Zeitgeberbereich für das Hauptfenster reicht ihn als `scope` ein.
    """
    root.protocol("WM_DELETE_WINDOW", on_close)
    # Das Beenden aus dem App-Menü gehört zum Hauptfenster (`tk.Tk`). Ein
    # eingebettetes Fenster (`Toplevel`) setzt nur seinen Fensterknopf und
    # überschreibt nicht den Beenden-Weg der Anwendung.
    if platform != MACOS or not quit_command or not callable(getattr(root, "createcommand", None)):
        return False
    if scope is None:
        scope = window_lifetime.scope_for(root)
    try:
        root.createcommand("::tk::mac::Quit", lambda *_args: scope.after_idle(on_close))
    except tk.TclError:
        return False

    tk_interp = getattr(root, "tk", None)
    if tk_interp is not None and callable(getattr(root, "register", None)):
        owned = True
        trace_cmd = None
        cleaned = False

        def _lost_quit(*_args):
            nonlocal owned
            owned = False

        def _cleanup_quit(event=None):
            nonlocal owned, trace_cmd, cleaned
            if cleaned or (event is not None and getattr(event, "widget", None) is not root):
                return
            cleaned = True
            cmd_to_delete = trace_cmd
            trace_cmd = None
            if owned:
                owned = False
                try:
                    if tk_interp.call("info", "commands", "::tk::mac::Quit"):
                        tk_interp.deletecommand("::tk::mac::Quit")
                except tk.TclError:
                    pass
            if cmd_to_delete:
                try:
                    root.deletecommand(cmd_to_delete)
                except tk.TclError:
                    pass

        try:
            trace_cmd = root.register(_lost_quit)
            tk_interp.call("trace", "add", "command", "::tk::mac::Quit", "delete", trace_cmd)
        except tk.TclError:
            if trace_cmd:
                try:
                    root.deletecommand(trace_cmd)
                except tk.TclError:
                    pass
            trace_cmd = None
        if callable(getattr(root, "bind", None)):
            try:
                root.bind("<Destroy>", _cleanup_quit, add="+")
            except tk.TclError:
                pass
    return True


def _register_signal_handlers(signals, handler):
    previous = {}
    for sig in dict.fromkeys(signals):
        try:
            previous[sig] = signal.getsignal(sig)
            signal.signal(sig, handler)
        except (ValueError, OSError):
            previous.pop(sig, None)
    return previous


def _restore_signal_handlers(previous, handler, armed):
    for sig, old in previous.items():
        try:
            current = signal.getsignal(sig)
            if current is handler or (sig in armed and current == signal.SIG_DFL):
                signal.signal(sig, old if old is not None else signal.SIG_DFL)
        except (ValueError, OSError):
            pass


_signal_shutdown_uninstall = None


def install_signal_shutdown(root, on_close, *, scope=None, poll_ms=100, signals=None):
    """Route process signals onto Tk. A new installation replaces the previous one."""
    global _signal_shutdown_uninstall
    if threading.current_thread() is not threading.main_thread():
        return lambda: None
    if signals is None:
        sigterm = getattr(signal, "SIGTERM", None)
        signals = (sigterm,) if sigterm is not None else ()
    if not signals:
        return lambda: None
    if _signal_shutdown_uninstall is not None:
        _signal_shutdown_uninstall()
    scope = window_lifetime.scope_for(root) if scope is None else scope
    interval = max(20, int(poll_ms))
    armed = set()
    active, job, binding = True, None, None

    def on_signal(signum, _frame):
        # Python calls signal handlers on this same thread. No Tk or lock
        # acquisition here: another signal can interrupt the handler itself.
        armed.add(signum)
        signal.signal(signum, signal.SIG_DFL)

    previous = _register_signal_handlers(signals, on_signal)
    if not previous:
        return lambda: None

    def uninstall():
        global _signal_shutdown_uninstall
        nonlocal active, job
        if not active:
            return
        active = False
        _signal_shutdown_uninstall = None
        _restore_signal_handlers(previous, on_signal, armed)
        scope.cancel(job)
        job = None
        if binding:
            try:
                root.unbind("<Destroy>", binding)
            except tk.TclError:
                pass

    def on_destroy(event):
        if event.widget is root:
            uninstall()

    def schedule():
        nonlocal job
        job = scope.after(interval, poll)
        if job is None:
            uninstall()

    def poll():
        nonlocal armed, job
        job = None
        try:
            if armed:
                on_close()
        finally:
            if active:
                # A cancelled or failed close leaves the window alive.
                # A second signal during the callback still forces exit.
                rearm, armed = armed, set()
                for sig in rearm:
                    if signal.getsignal(sig) == signal.SIG_DFL:
                        signal.signal(sig, on_signal)
                schedule()

    _signal_shutdown_uninstall = uninstall
    try:
        binding = root.bind("<Destroy>", on_destroy, add="+")
        schedule()
    except (tk.TclError, RuntimeError):
        uninstall()
    return uninstall
