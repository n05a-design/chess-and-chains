# SPDX-License-Identifier: MPL-2.0
"""Glide Shell – wiederverwendbares Tk-Fundament ohne Glide-Bezug (D86, D95, D98).

Die Shell bündelt anwendungsneutrale Desktop-Bausteine für Tk-Anwendungen.
Jedes Modul importiert ausschließlich die Standardbibliothek, `tkinter` und
andere Module dieses Pakets; Werte, Texte und Farben liefert der Host als
Argumente oder Rückrufe (Abhängigkeitsrichtung Host → Shell → Tk).
Meldungen für Entwickler (Ausnahmen, Protokolltexte) sind Englisch (D96).

Bausteine:
- `modal_session`: Dialogfabrik `create_dialog`, modaler Warteweg mit Griff,
  Freigabe und Fokusrückgabe (`run_modal`, `wait_modal`, `modal_over`).
- `window_lifetime`: Zeitgeberbesitz je Widget (`AfterScope`, `scope_for`).
- `custom_controls`: thementaugliche Canvas-Bedienelemente.
- `desktop_adapter`: Menüleiste, Tastaturkürzel und Betriebssystemaktionen.
- `motion`: kurze, unterbrechbare Übergänge mit injizierter Zeitplanung.
- `window_geometry`: Geometrietexte lesen/schreiben, Fenster auf der Arbeitsfläche halten.
- `system_appearance`: Hell/Dunkel des Systems auf macOS, Windows und Linux deuten.
- `redo_history`: Wiederholen-Stapel neben dem Rückgängig-Stapel des Hosts.
- `text_fit`: Text auf Zeichen- oder Pixelbreite kürzen, Zeichen auf gleiche Breite bringen.
- `action_picker`: durchsuchbare Aktionsauswahl aus einem fertigen Menü (Ordnen, Suchen, Gruppieren).
- `runtime_paths`: Daten- und Cacheordner nach Plattformkonvention auflösen, ohne Dateisystemmutation.
- `command_history`: Rückgängig/Wiederholen für Zustandsabbilder und Befehlsobjekte (Phase 4).
- `app_host`: Hauptfenster, Startprüfungen, Menüleiste, Kürzel und Beenden für einen Controller (Phase 5).
- `compat`: Versionsprüfung für Verbraucher (`require_shell`, `compatible`, `ShellVersionError`; seit 0.7.0).
- `conformance`: Architekturprüfung eines Hosts (Schichten, öffentliche Module, Zyklen, Versionen; seit 0.7.0).
- `spellcheck`: Rechtschreibvertrag ohne eigene Engine (`SpellChecker`, `WordListChecker`, `LayeredChecker`, `misspelled`; seit 0.8.0).
- `showcase`: Tk-freies Galerie-Register (`ShowcaseEntry`, `ShowcaseRegistry`, `shell_entries`; seit 0.7.0).
- `color_roles`: Farbrollenvertrag, neutrale Hell-/Dunkelthemen, Markenfarbe, WCAG-Prüfung, `ThemeProvider` (seit 0.10.0).
- `settings_registry`: Einstellungen beschreiben, prüfen und gruppieren, ohne eigenes Speicherformat (seit 0.10.0).
- `licensing`: Offline-Lizenz- und Berechtigungsvertrag ohne eigene Kryptografie; Signaturprüfer injiziert der Host (seit 0.17.0).
- `controls`: `ShellButton`, `SearchField`, `Tooltip`, `Toolbar` (seit 0.10.0),
  `HeaderCard` als gemeinsame Identitäts- und Werkzeugfläche (seit 0.13.0).
- `workspaces`: Arbeitsbereiche mit Navigation, Ansichtsfläche, Statuszeile und Abbau (seit 0.10.0).
- `software_catalog`: Softwarekatalog und Produktmanifeste, App- und Systeminformationen ohne Netz (seit 0.11.0).
- `symbols`: Symbolvertrag, Anbieter, Favoriten, sichere SVG-/PNG-Prüfung (seit 0.11.0).
- `symbol_picker`: Symbolauswahl mit Kategorien, Suche, Favoriten, Vorschau und begrenztem Cache (seit 0.11.0).
- `resources`: begrenzte Caches mit Schlüssel, Budget, Verdrängung und Statistik (seit 0.11.0).
- `background`: begrenzte Hintergrundaufträge mit Zustellung im Tk-Thread (seit 0.11.0).
- `selftest`: Prüfung einer übernommenen Kopie auf dem Zielrechner (`python -m glide_shell.selftest`).

Das Paket lädt beim Import nichts nach; Hosts importieren die Bausteine
einzeln, etwa `from glide_shell import modal_session`. Ein lauffähiges
Beispiel ohne Glide ist `python -m glide_shell.demo`; die Anleitung für
Folgeprojekte steht in `README.md` (Englisch) und `README.de.md` (Deutsch).
"""

SHELL_VERSION = "0.24.1"
# Älteste Fassung mit unveränderter öffentlicher Schnittstelle; ein inkompatibler
# Schnitt hebt sie auf die neue Version (Prüfung in `compat.require_shell`).
SHELL_COMPAT_SINCE = "0.6.2"

__all__ = ["SHELL_VERSION", "SHELL_COMPAT_SINCE", "modal_session", "window_lifetime", "custom_controls", "desktop_adapter", "motion",
           "window_geometry", "system_appearance", "redo_history", "text_fit", "action_picker",
           "runtime_paths", "command_history", "app_host", "compat", "conformance", "showcase", "spellcheck",
           "color_roles", "design_contract", "settings_registry", "licensing", "controls", "workspaces", "software_catalog", "symbols",
           "symbol_picker", "resources", "background", "selftest", "demo"]
