# SPDX-License-Identifier: MPL-2.0
"""Modale Dialoge für Tk ohne Glide-Bezug (Shell-Paket 3a, 14.11.2026).

Der eine Warteweg für modale Dialoge, herausgelöst aus `ListApp.run_modal`
und `ListApp.modal_over`. Das Modul kennt nur Tk: Theme-Farbe,
Bildschirmanteil und Fehlerprotokoll kommen als Argumente vom Host. Es
importiert ausschließlich die Standardbibliothek und `tkinter` und ist damit
der erste Baustein der Shell (Abhängigkeitsrichtung Host → Shell → Tk).

Vertrag (festgehalten in `tests/integration/test_modalvertrag.py`):
- Während des Wartens hält der Dialog den lokalen Griff und trägt
  `_glide_modal_active = True`; danach ist der Griff frei und die Marke
  `False`, auch wenn das Warten mit einer Ausnahme endet.
- Scheitert `grab_set`, wird das gemeldet und trotzdem gewartet: ein Dialog
  ohne Griff ist unschön, ein Dialog ohne Rückweg ein Stillstand.
- Ein Dialog mit `_glide_modal_finished` (Tk-Variable) endet, sobald sie
  gesetzt wird, und bleibt bestehen; sonst endet das Warten mit dem Fenster.
- Hielt ein anderes Fenster vorher den Griff, bekommt es ihn danach zurück –
  außer es ist inzwischen verschwunden. Das Hauptfenster bekommt keinen.
- Fokusrückgabe (D87, 3.65.0): Vor dem Warten merkt sich das Modul, welches
  Widget im aufrufenden Fenster zuletzt den Fokus hatte, und gibt ihn nach dem
  Schließen dorthin zurück. Ist das Widget verschwunden, erhält das Fenster
  selbst den Fokus. Liegt der Fokus danach in einem dritten, noch offenen
  Fenster, bleibt er dort. Aufrufer, die danach selbst einen Fokus setzen,
  behalten das letzte Wort.
- Anfangsfokus (HQA-018): Ein vor dem Warten im Dialog fokussiertes Feld hat
  nach dem Öffnen den Eingabefokus; ohne ein solches Feld hat ihn das Fenster.
  Nimmt vorher ein inzwischen geöffnetes drittes Fenster den Fokus, behält es ihn.

Die Attributnamen `_glide_modal_active` und `_glide_modal_finished` bleiben
aus Kompatibilität: Einstellungsdialog und Fensterwechsel der App lesen sie.

Dialogfabrik (R1, D94, 20.11.2026): `create_dialog` ist der gemeinsame
Erzeugungsweg für Dialogfenster. Sie legt das Fenster an, verbirgt es auf
Wunsch bis zur Platzierung, setzt Titel und Hintergrund, ordnet es dem
Besitzer zu und übernimmt Größenregeln. Farbe und Besitzer liefert der Host;
Platzieren, Themenrahmen und Warten bleiben eigene Schritte.
"""

import contextlib
import tkinter as tk

ACTIVE_ATTRIBUTE = "_glide_modal_active"
FINISHED_ATTRIBUTE = "_glide_modal_finished"
DEFAULT_MAX_SCREEN_SHARE = 0.88
MIN_WIDTH_FLOOR = 360
# Wartezeiten, bis verzögert angezeigte Inhalte (etwa in einem Bildlaufbereich)
# stehen; danach bekommt spätestens das Fenster selbst den Fokus.
FOCUS_WAITS_MS = (10, 20, 40, 80, 120)

_WINDOWS = (tk.Toplevel, tk.Tk)


@contextlib.contextmanager
def modal_over(root, parent=None):
    """Gibt den Tastatur- und Mausgriff nach einem Unterdialog zurück.

    Ein modaler Dialog nimmt den Griff an sich. Schließt er sich, fällt der
    Griff nicht von allein an das Fenster zurück, aus dem er geöffnet wurde –
    dieses nähme dann keine Eingabe mehr an und wirkte eingefroren.

    Ohne `parent` fragt Tk selbst, wer den Griff gerade hält. Das ist der
    zuverlässigere Weg, weil kein Aufrufer sein Fenster durchreichen muss –
    und weil er auch dann greift, wenn zwischen Maske und Unterdialog noch
    ein drittes Fenster liegt. Wird das aufrufende Fenster in der
    Zwischenzeit geschlossen, bleibt der Griff aus.
    """
    owner = parent if isinstance(parent, _WINDOWS) else None
    if owner is None:
        try:
            current = root.grab_current()
        except tk.TclError:
            current = None
        owner = current if isinstance(current, _WINDOWS) else None
    had_grab = False
    if owner is not None and owner is not root:
        try:
            had_grab = bool(owner.grab_status())
        except tk.TclError:
            had_grab = False
    try:
        yield
    finally:
        if had_grab:
            try:
                if owner.winfo_exists():
                    owner.grab_set()
            except tk.TclError:
                pass


def ensure_min_width(dialog, max_screen_share=DEFAULT_MAX_SCREEN_SHARE):
    """Die Mindestbreite eines Dialogs deckt seinen Inhalt – höchstens bis zum Bildschirmanteil.

    Ein Dialog mit `_glide_layout_measured` hat sein Layout schon gemessen;
    dann entfällt das erneute `update_idletasks`.
    """
    try:
        if not getattr(dialog, "_glide_layout_measured", False):
            dialog.update_idletasks()
        breite, hoehe = dialog.minsize()
        bedarf = dialog.winfo_reqwidth()
        grenze = int(dialog.winfo_screenwidth() * max_screen_share)
        if bedarf > breite:
            dialog.minsize(min(bedarf, max(MIN_WIDTH_FLOOR, grenze)), hoehe)
    except (tk.TclError, ValueError, TypeError):
        pass


def bring_to_front(dialog):
    """Zeigt einen Dialog sichtbar über dem Hauptfenster und gibt ihm den Fokus.

    Ein Dialog, der hinter dem Hauptfenster oder minimiert entsteht, wirkt
    wie ein Klick ohne Folge.

    Hat der Aufrufer schon ein Feld im Dialog fokussiert, bekommt dieses Feld
    den Fokus, nicht das Fenster (HQA-018). Ist das Feld noch nicht angezeigt,
    merkt Tk sich den Wunsch nur intern und erfüllt ihn mit der Anzeige; ein
    sofortiges `focus_force` auf das Fenster verwirft ihn. Der Fokus folgt
    deshalb erst, wenn der Inhalt des Dialogs angezeigt ist.
    """
    try:
        if dialog.state() in ("withdrawn", "iconic"):
            dialog.deiconify()
        dialog.lift()
        if _focus_field(dialog):
            return
        dialog._glide_focus_before = _toplevel_of(_focus_now(dialog))
        # Kein `update_idletasks`: Ein Leerlaufauftrag dürfte den Dialog hier schon schließen.
        _after_display(dialog, FOCUS_WAITS_MS)
    except tk.TclError:
        pass


def _after_display(dialog, waits):
    """Plant `_settle_focus` hinter die schon ausgelösten Anzeigeereignisse.

    Die Abfrage an das Fenstersystem stellt sicher, dass sie in der
    Warteschlange stehen. Der Auftrag gehört dem Hauptfenster, damit er
    einen früh geschlossenen Dialog übersteht.
    """
    dialog.winfo_pointerx()
    _settle_later(dialog, "idle", waits)


def _settle_later(dialog, delay, waits, settled=False):
    """Merkt den nächsten Versuch am Dialog; `_cancel_settle` nimmt ihn beim Schließen zurück."""
    root = dialog.nametowidget(".")
    dialog._glide_focus_job = (root, root.after(delay, _settle_focus, dialog, waits, settled))


def _cancel_settle(dialog):
    root, job = getattr(dialog, "_glide_focus_job", (None, None))
    if job is not None:
        dialog._glide_focus_job = (None, None)
        try:
            root.after_cancel(job)
        except tk.TclError:
            pass


def _settle_focus(dialog, waits, settled=False):
    """Fokussiert das gewünschte Feld; ohne Wunsch das Fenster, sobald alles angezeigt ist.

    `settled` heißt: Beim vorigen Versuch war schon alles angezeigt. Der Inhalt
    kann trotzdem noch folgen, deshalb bekommt das Fenster den Fokus erst eine
    Runde später.
    """
    try:
        if not dialog.winfo_exists() or dialog.grab_current() not in (None, dialog):
            return  # geschlossen, oder inzwischen wartet ein anderer Dialog
        if _focus_elsewhere(dialog):
            return  # ein inzwischen geöffnetes Fenster behält den Fokus
        if _focus_field(dialog):
            return
        pending = _display_pending(dialog)
        pending = pending or _window_pending(dialog)
        if waits and (pending or not settled):
            _settle_later(dialog, waits[0], waits[1:], not pending)
        else:
            dialog.focus_force()
    except (KeyError, tk.TclError):
        pass


def _focus_elsewhere(dialog):
    """Liegt der Fokus in einem Fenster, das weder der Dialog noch sein Ausgangspunkt ist?"""
    window = _toplevel_of(_focus_now(dialog))
    known = (None, dialog, getattr(dialog, "_glide_focus_before", None), dialog.nametowidget("."),
             _toplevel_of(dialog.master))
    return all(window is not other for other in known)


def _focus_field(dialog):
    """Gibt dem zuletzt gewünschten Feld im Dialog den Fokus; meldet, ob es eines gab."""
    try:
        field = dialog.focus_lastfor()
    except (KeyError, tk.TclError):
        return False
    if field is None or field is dialog or not _inside(field, dialog):
        return False
    field.focus_force()
    return True


def _display_pending(window):
    """Ist ein angeordneter Bestandteil des Fensters noch nicht angezeigt?"""
    if not window.winfo_ismapped():
        return bool(window.winfo_manager())
    return any(_display_pending(child) for child in window.winfo_children()
               if child.winfo_toplevel() is window.winfo_toplevel())


def _window_pending(dialog):
    """Steht ein weiteres geöffnetes Fenster noch vor seiner Anzeige?

    Seinen Fokuswunsch merkt Tk sich nur bis dahin; ein `focus_force` auf den
    Dialog verwürfe ihn.
    """
    windows = dialog.nametowidget(".").winfo_children() + dialog.winfo_children()
    return any(isinstance(window, tk.Toplevel) and window is not dialog and not window.winfo_ismapped()
               and window.state() == "normal" and not window.overrideredirect() for window in windows)


def _inside(widget, window):
    """True, wenn `widget` im Fenster `window` liegt (eigene Toplevels darin zählen mit).

    Für das Hauptfenster zählt nur, was nicht in einem eigenen Toplevel liegt;
    ein reiner Namensvergleich träfe dort jedes Widget der Anwendung.
    """
    if widget is None or window is None:
        return False
    name, prefix = str(widget), str(window)
    if prefix == ".":
        try:
            return widget.winfo_toplevel() is window
        except (KeyError, tk.TclError):
            return False
    return name == prefix or name.startswith(prefix + ".")


def _toplevel_of(widget):
    """Fenster des Widgets oder None, auch wenn es inzwischen verschwunden ist."""
    try:
        return widget.winfo_toplevel() if widget is not None else None
    except (KeyError, tk.TclError):
        return None


def _focus_now(root):
    """Fokus-Widget der Anwendung oder None – auch bei Tk-eigenen Fenstern."""
    try:
        return root.focus_get()
    except (KeyError, tk.TclError):
        return None


def _origin_window(root, dialog, parent):
    """Das Fenster, aus dem der Dialog kam: `parent`, sonst der Griffhalter, sonst der Master."""
    if isinstance(parent, _WINDOWS) and parent is not dialog:
        return parent
    try:
        current = root.grab_current()
    except tk.TclError:
        current = None
    if isinstance(current, _WINDOWS) and current is not dialog:
        return current
    try:
        master = dialog.master.winfo_toplevel() if dialog.master is not None else root
    except (AttributeError, tk.TclError):
        master = root
    return master if master is not dialog else root


def remember_focus(root, dialog, parent=None):
    """Merkt sich, wohin der Fokus nach dem Dialog zurückkehrt: (Fenster, Widget).

    Gefragt wird das aufrufende Fenster nach seinem zuletzt fokussierten Widget
    (`focus_lastfor`). Das gilt auch dann, wenn ein Aufrufer vor `run_modal`
    schon ein Feld im Dialog fokussiert hat oder `bring_to_front` den Fokus
    in den Dialog gezogen hat.
    """
    window = _origin_window(root, dialog, parent)
    widget = None
    try:
        widget = window.focus_lastfor()
    except (KeyError, tk.TclError):
        widget = None
    if _inside(widget, dialog):
        widget = None
    return window, widget


def return_focus(root, dialog, remembered):
    """Gibt den gemerkten Fokus zurück; True, wenn er gesetzt wurde.

    Ist das gemerkte Widget verschwunden, erhält sein Fenster den Fokus. Liegt
    der Fokus inzwischen in einem dritten, noch offenen Fenster – etwa einem,
    das der Dialog geöffnet hat –, bleibt er dort.
    """
    window, widget = remembered if remembered else (None, None)
    try:
        if window is None or not window.winfo_exists():
            return False
        current = _focus_now(root)
        if current is not None and current.winfo_exists() and not _inside(current, dialog) \
                and not _inside(current, window):
            return False  # ein drittes Fenster behält den Fokus
        target = widget if widget is not None and widget.winfo_exists() else window
        target.focus_set()
        return True
    except (KeyError, tk.TclError):
        return False


def wait_modal(root, dialog, parent=None, *, log_error=None):
    """Greift, wartet und gibt frei; der vorherige Griff und der Fokus kehren zurück.

    `log_error` erhält einen Text, wenn `grab_set` scheitert (etwa weil eine
    andere Anwendung den Griff hält oder das Fenster noch nicht sichtbar
    ist). Bis Glide 3.24 riss diese Ausnahme den Aufrufer mit: Der Dialog
    blieb offen, und die Anwendung wartete auf ein Fenster, das niemand
    mehr schließen konnte.
    """
    remembered = remember_focus(root, dialog, parent)
    try:
        with modal_over(root, parent):
            try:
                dialog.grab_set()
            except tk.TclError as fehler:
                if log_error is not None:
                    log_error(f"grab_set fehlgeschlagen: {fehler}\n")
            setattr(dialog, ACTIVE_ATTRIBUTE, True)
            try:
                finished = getattr(dialog, FINISHED_ATTRIBUTE, None)
                if finished is None:
                    root.wait_window(dialog)
                else:
                    root.wait_variable(finished)
            finally:
                setattr(dialog, ACTIVE_ATTRIBUTE, False)
                try:
                    if dialog.winfo_exists():
                        dialog.grab_release()
                except tk.TclError:
                    pass
    finally:
        _cancel_settle(dialog)
        return_focus(root, dialog, remembered)


def create_dialog(parent, title, *, background=None, transient=True, withdrawn=False,
                  resizable=None, minsize=None):
    """Legt ein Dialogfenster einheitlich an und gibt es zurück.

    `resizable` und `minsize` sind Paare (Breite, Höhe). `withdrawn` hält das
    Fenster bis zur Platzierung unsichtbar; der Host zeigt es selbst an.
    """
    dialog = tk.Toplevel(parent)
    if withdrawn:
        dialog.withdraw()
    dialog.title(title)
    if background is not None:
        dialog.configure(bg=background)
    if transient:
        dialog.transient(parent)
    if resizable is not None:
        dialog.resizable(*resizable)
    if minsize is not None:
        dialog.minsize(*minsize)
    return dialog


def run_modal(root, dialog, parent=None, *, background=None,
              max_screen_share=DEFAULT_MAX_SCREEN_SHARE, log_error=None):
    """Führt einen modalen Dialog vollständig aus: vorbereiten, nach vorn holen, warten."""
    if background is not None:
        dialog.configure(bg=background)
    ensure_min_width(dialog, max_screen_share)
    bring_to_front(dialog)
    wait_modal(root, dialog, parent, log_error=log_error)
