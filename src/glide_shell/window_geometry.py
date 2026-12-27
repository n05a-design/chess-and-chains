# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 8: Fenstergeometrie ohne Tk – Geometrietexte lesen, schreiben und sichtbar halten.

Rechnet mit Tk-Geometrietexten („BxH+X+Y“) und Arbeitsflächen, auch mit
negativen Koordinaten links oder über dem Hauptbildschirm. Mindestmaße und
gemerkte Lagen liefert der Host. `usable_area` fragt ein vorhandenes Fenster
nach seinem Bildschirm; das Modul selbst importiert `tkinter` erst dort.
"""

import re
import sys

MAX_SIDE = 10000
VISIBLE_MARGIN = 120
SCREEN_RESERVE = 80
TASKBAR_RESERVE = 40      # untere Systemleiste, wo das System die nutzbare Fläche nicht nennt
MENU_BAR_RESERVE = 40     # Menüleiste von macOS: Höher gelegene Fenster schiebt das System darunter
MENU_BAR_MIN = 24         # niedrigste Menüleiste von macOS
MAX_TITLE_HEIGHT = 60     # größerer Abstand zwischen Rahmen und Inhalt ist keine Titelleiste
MAX_SIDE_FRAME = 20       # ebenso für den seitlichen Fensterrahmen

_GEOMETRY = re.compile(r"^(\d{2,5})x(\d{2,5})(?:([+-])(-?\d{1,5})([+-])(-?\d{1,5}))?$")


def parse(geometry):
    """(Breite, Höhe, x, y) aus einem Tk-Geometrietext; x/y None ohne Lage. None bei Unsinn.

    Tk schreibt eine Lage links oder über dem Hauptbildschirm als „+-1700“.
    Ein einfaches „-1700“ meint dagegen den Abstand vom rechten bzw. unteren
    Rand; ohne Bildschirmmaß ist das keine Lage, sie entfällt.
    """
    match = _GEOMETRY.match(str(geometry or "").strip())
    if not match:
        return None
    width, height = int(match.group(1)), int(match.group(2))
    if not (0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE):
        return None
    if match.group(3) is None or "-" in (match.group(3), match.group(5)):
        return width, height, None, None
    return width, height, int(match.group(4)), int(match.group(6))


def format_geometry(width, height, x=None, y=None):
    """Tk-Geometrietext; negative Koordinaten als „+-x“ (nicht „-x“: das wäre vom rechten Rand)."""
    if x is None or y is None:
        return f"{int(width)}x{int(height)}"
    return f"{int(width)}x{int(height)}+{int(x)}+{int(y)}"


def clamp(width, height, x, y, screen_width, screen_height, minimum, origin=(0, 0)):
    """Mindestgröße einhalten und einen sichtbaren Streifen auf der Arbeitsfläche lassen.

    Die Arbeitsfläche ist das Rechteck aus `origin` und Breite/Höhe – unter
    Windows die virtuelle Fläche über alle Bildschirme. Ein Bildschirm links
    oder über dem Hauptbildschirm hat negative Koordinaten. `minimum` ist
    (Breite, Höhe) des Hosts; die Höhe hält `SCREEN_RESERVE` für Menü- und
    Taskleisten frei.
    """
    left, top = (int(origin[0]), int(origin[1])) if origin else (0, 0)
    width = max(minimum[0], int(width))
    height = max(minimum[1], int(height))
    if screen_width and screen_width > 0:
        width = min(width, max(minimum[0], int(screen_width)))
    if screen_height and screen_height > 0:
        height = min(height, max(minimum[1], int(screen_height) - SCREEN_RESERVE))
    if x is None or y is None:
        return width, height, None, None
    if screen_width and screen_width > 0:
        x = max(left - (width - VISIBLE_MARGIN), min(int(x), left + int(screen_width) - VISIBLE_MARGIN))
    if screen_height and screen_height > 0:
        y = max(top, min(int(y), top + int(screen_height) - VISIBLE_MARGIN))
    return width, height, x, y


def keep_visible(x, y, width, bounds, margin=VISIBLE_MARGIN):
    """Lage der Normalansicht: ein sichtbarer Streifen bleibt auf der Arbeitsfläche.

    `bounds` ist (links, oben, Breite, Höhe) der Arbeitsfläche. Die Maße des
    Fensters bleiben unberührt, seine Höhe geht in die Regel nicht ein: Die
    Oberkante bleibt auf der Fläche, seitlich genügt der Streifen. Anders als
    `clamp` gilt die Regel für jede gemeldete Fläche, auch für 0 × 0 – so
    rechnete die Fensterlage beim Start schon vor dieser Auslagerung.
    """
    left, top, screen_width, screen_height = bounds
    x = max(left - (width - margin), min(x, left + screen_width - margin))
    y = max(top, min(y, top + screen_height - margin))
    return x, y


def place_over(width, height, parent, area, title=0, anchor=None):
    """(Breite, Höhe, x, y) eines Dialogs, der samt Titelleiste vollständig in `area` liegt.

    `parent` ist das Fenster darunter, `area` die nutzbare Bildschirmfläche,
    jeweils (links, oben, Breite, Höhe). Maßgeblich ist allein die Fläche: Ein
    Hauptfenster, das größer ist als der Bildschirm oder über seinen Rand ragt,
    zog den Dialog sonst samt Schaltflächen unter den sichtbaren Rand. Ohne
    `anchor` (Punkt für die obere linke Ecke) steht der Dialog waagerecht
    mittig und im oberen Drittel über `parent`.
    """
    left, top, area_width, area_height = area
    width, height = min(width, area_width), min(height, area_height - title)
    if anchor is None:
        x = parent[0] + max((parent[2] - width) // 2, 0)
        y = parent[1] + max((parent[3] - height) // 3, 0)
    else:
        x, y = anchor
    x = max(left, min(x, left + area_width - width))
    y = max(top, min(y, top + area_height - title - height))
    return width, height, x, y


def _windows_monitor(window, rectangle=None):
    """(nutzbare Fläche des Bildschirms unter `window` oder `rectangle`, Höhe einer Titelleiste) laut Windows."""
    import ctypes
    from ctypes import wintypes

    class MonitorInfo(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("monitor", wintypes.RECT), ("work", wintypes.RECT),
                    ("flags", wintypes.DWORD)]

    user32 = ctypes.WinDLL("user32")
    user32.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = (wintypes.HMONITOR, ctypes.POINTER(MonitorInfo))
    user32.MonitorFromRect.argtypes = (ctypes.POINTER(wintypes.RECT), wintypes.DWORD)
    user32.MonitorFromRect.restype = wintypes.HMONITOR
    info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
    nearest = 2
    if rectangle is None:
        monitor = user32.MonitorFromWindow(window.winfo_id(), nearest)
    else:
        x, y, width, height = rectangle
        monitor = user32.MonitorFromRect(ctypes.byref(wintypes.RECT(x, y, x + width, y + height)), nearest)
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return None
    work = info.work
    # SM_CYCAPTION, SM_CYSIZEFRAME und SM_CXPADDEDBORDER ergeben den Rahmen über dem Inhalt,
    # SM_CXSIZEFRAME und SM_CXPADDEDBORDER den Rahmen an jeder Seite.
    title = sum(user32.GetSystemMetrics(index) for index in (4, 33, 92))
    side = sum(user32.GetSystemMetrics(index) for index in (32, 92))
    return (work.left, work.top, work.right - work.left - 2 * side, work.bottom - work.top), title


def _mac_area(parent, title):
    """Nutzbare Fläche unter macOS samt Dock oder None (mehrere Bildschirme, unbekannt).

    Ohne eigene Vorgabe nennt Tk Aqua als größte Fenstergröße die sichtbare
    Fläche ohne Menüleiste und Dock, vereinigt über alle Bildschirme und
    abzüglich der Titelleiste. Auf welcher Seite ein seitliches Dock steht,
    sagt sie nicht; dann bleiben beide Seiten frei.
    """
    import tkinter as tk

    probe = tk.Toplevel(parent)
    try:
        probe.withdraw()
        width, height = probe.maxsize()
    finally:
        probe.destroy()
    screen_width, screen_height = parent.winfo_screenwidth(), parent.winfo_screenheight()
    side = screen_width - width
    height = min(height + title, screen_height - MENU_BAR_MIN) + MENU_BAR_MIN - MENU_BAR_RESERVE
    if not (0 <= side < screen_width // 4 and screen_height // 2 < height < screen_height):
        return None
    return side, MENU_BAR_RESERVE, screen_width - 2 * side, height


def usable_area(parent, rectangle=None):
    """((links, oben, Breite, Höhe), Titelhöhe): Platz für einen Dialog über `parent`.

    `rectangle` (links, oben, Breite, Höhe) fragt statt nach der jetzigen nach einer künftigen Lage.

    Windows nennt die Fläche ohne Taskleiste für den Bildschirm, auf dem
    `parent` steht. Sonst gilt Tks Bildschirm abzüglich der Systemleisten.
    Steht `parent` mit der Mitte daneben, also auf einem weiteren Bildschirm,
    den Tk nicht meldet, reicht die Fläche bis an dessen Ränder; der Dialog
    spränge sonst auf den Hauptbildschirm.

    Tk legt mit `geometry` die Außenkante fest, die Breite zählt aber nur den
    Inhalt. Die Fläche ist deshalb um beide seitlichen Fensterrahmen schmaler.
    """
    if sys.platform == "win32":
        try:
            monitor = _windows_monitor(parent, rectangle)
            if monitor is not None:
                return monitor
        except (AttributeError, OSError, ValueError):
            pass
    title = max(0, min(parent.winfo_rooty() - parent.winfo_y(), MAX_TITLE_HEIGHT))
    side = max(0, min(parent.winfo_rootx() - parent.winfo_x(), MAX_SIDE_FRAME))
    x, y, width, height = rectangle or window_rectangle(parent)
    screen_width, screen_height = parent.winfo_screenwidth(), parent.winfo_screenheight()
    if 0 <= x + width // 2 < screen_width and 0 <= y + height // 2 < screen_height:
        if sys.platform == "darwin":
            area = _mac_area(parent, title)
            if area is not None:
                return area, title
        top = MENU_BAR_RESERVE if sys.platform == "darwin" else 0
        return (0, top, screen_width - 2 * side, screen_height - TASKBAR_RESERVE - top), title
    left, top = min(0, x), min(0, y - title)
    return (left, top, max(screen_width, x + width) - left - 2 * side, max(screen_height, y + height) - top), title


def window_rectangle(window):
    """(links, oben, Breite, Höhe) des Fensterinhalts auf dem Bildschirm."""
    return window.winfo_rootx(), window.winfo_rooty(), window.winfo_width(), window.winfo_height()
