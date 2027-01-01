# Glide Shell – Anleitung für Folgeprojekte

Stand 01.01.2027 · Glide 1.4.6 · Glide Shell 0.27.3 (kompatibel seit 0.6.2) · Softwarekatalog 2026.12.25

**Pflegeprozess Softwarekatalog & Markenressourcen (seit 0.12.0):** `ECOSYSTEM_CATALOG.json` und die zugehörigen Markenressourcen unter `glide_shell/brand_assets/<id>.{svg,png}` werden versioniert und vollständig offline im Framework gepflegt (keine Laufzeitabfrage von GitHub). Änderungen an Produktbeschreibungen, Logos oder neuen Ökosystem-Produkten erfolgen zentral in Glide: (1) offizielle GitHub-Beschreibung mit Abrufdatum prüfen und EN + DE aktualisieren, (2) freigegebenes Original-SVG per SHA-256 verifizieren, ggf. externe `<!DOCTYPE>`-Deklarationen entfernen (`symbols.inspect_svg` muss bestehen) und 256-px-PNG-Fallback erzeugen (`symbols.inspect_png` muss bestehen), (3) `catalog_version` anheben, (4) `test_ecosystem_bausteine.py`, `test_framework_checkpoint.py` und `test_framework_aktualisierung.py` prüfen und über einen neuen Framework-Checkpoint an Folgeprojekte ausrollen.

<p align="right"><a href="README.md">English</a></p>

Die Glide Shell ist das wiederverwendbare Tk-Fundament aus [Glide](../../../README.md): Dialoge, Zeitgeberbesitz, Übergänge, Bedienelemente einschließlich der neutralen `HeaderCard` für Identitäts- und vorhandene Werkzeugzeilen, Menüleiste, Fenstergeometrie, Systemdesign, Wiederholen-Stapel, Textkürzung, durchsuchbare Aktionsauswahl und Auflösung des Datenordners. Sie kennt keine Glide-Inhalte. Texte, Farben, Schriften und Aktionskennungen liefert deine Anwendung.

Diese Anleitung beschreibt die Nutzung. Maßgeblich für Grenzen und Entscheidungen ist das [Shell-Konzept §7](../../../docs/GLIDE_SHELL_FRAMEWORK_KONZEPT.md#7-paket-glide_shell-und-übernahme-in-folgeprojekte-d95-20112026).


D115 führt Linksbündigkeit und gemeinsame Abstandsrollen für Folgeprojekte. [Portabler Designvertrag](DESIGN_RICHTLINIEN.md#d115--left-aligned-text-and-shared-spacing). Seit Shell 0.27.1 platzieren `ThemedAutoScrollbar.place_in_margin` und `margin_scrollbar_geometry` Scrollbars in der vorhandenen äußeren Abstandsspur (0 px Inhaltsversatz), und `WorkspaceHost` blendet leere `actionbar`-Leisten aus.

## Voraussetzungen

- Python 3 mit `tkinter`; geprüft mit Python 3.14.5 und Tk 9.1.0 auf macOS, Linux und Windows.
- Keine weitere Abhängigkeit. Jede Datei steht unter `MPL-2.0`.

## Übernehmen

Aus einem Glide-Checkout, mit dem Quellordner deines Projekts als Ziel:

```bash
python3 -B 01_Repository/Glide/scripts/pflege/shell_uebernehmen.py <dein-projekt>/src
```

Das Werkzeug kopiert `glide_shell/` samt dieser Anleitung und schreibt `glide_shell/SHELL_MANIFEST.json` (Paketversion, Quell-Commit, SHA-256 je Datei).

- `--pruefen` meldet je Datei `aktuell`, `veraltet` oder `verändert` und schreibt nichts.
- Hast du Dateien in der Kopie geändert, bricht ein Update ab; erst `--ersetzen` überschreibt sie.
- Eigene Dateien im Ordner bleiben stehen.
- `--mit-bento` übernimmt zusätzlich `glide_bento/` mit `BENTO_MANIFEST.json`; das Werkzeug legt Bento nur an, wenn die Shell zu `SHELL_MIN_VERSION` passt.
- Danach `python3 -m glide_shell.conformance <dein-projekt>/src`: prüft Schichten, öffentliche Module, Zyklen und Versionen.

Neues Projekt: [KI_ANLEITUNG_NEUE_PROJEKTE.md](KI_ANLEITUNG_NEUE_PROJEKTE.md). Bestehende Anwendung überführen: [KI_MIGRATION_BESTEHENDE_ANWENDUNG.md](KI_MIGRATION_BESTEHENDE_ANWENDUNG.md). Verbindlich für beide: [Shell-First-Vertrag](DESIGN_RICHTLINIEN.md#5-shell-first-vertrag-d105-d106).

## Auf dem Zielrechner prüfen

```bash
cd <dein-projekt>/src
python3 -m glide_shell.selftest
```

Der Selbsttest öffnet kurz ein unsichtbares Tk-Fenster und prüft jeden Baustein mit echtem Tk. Jede Zeile beginnt mit `ok` oder `FAIL`. Exitcode 0 heißt, alles ist bestanden; 2 heißt, Tk konnte kein Fenster öffnen (zum Beispiel ohne Anzeige).

## Beispiel ansehen

```bash
python3 -m glide_shell.demo
```

Der Demonstrationshost ist eine kleine App nur aus Shell-Bausteinen: `HeaderCard` bündelt Produktidentität und eine vorhandene Aktionszeile auf einer Kartenfläche; dazu kommen Menüleiste, Uhr im eigenen Zeitgeberbereich mit kurzem Übergang, Kontrollkästchen, modaler Dialog, Zähler mit Rückgängig und Wiederholen als Befehle (`command_history`), Start über `app_host`, Fensterlage auf dem Bildschirm und Hell/Dunkel nach System. Sein Quelltext [`demo.py`](demo.py) zeigt das Nutzungsmuster.

## Bausteine

Importiere die Bausteine einzeln, etwa `from glide_shell import modal_session, window_lifetime`. Das Paket lädt beim Import nichts nach.

| Modul | Wofür | Wichtigste Namen |
|---|---|---|
| `modal_session` | Dialoge erzeugen und modal warten, Fokus zurückgeben | `create_dialog`, `run_modal`, `wait_modal`, `modal_over` |
| `window_lifetime` | Zeitgeber gehören einem Widget und enden mit ihm | `scope_for`, `AfterScope` |
| `motion` | Kurze, unterbrechbare Übergänge (höchstens 150 ms) | `Transitions`, `progress` |
| `custom_controls` | Thementaugliche Canvas-Bedienelemente | `GlideCheckbutton`, `GlideRadiobutton`, `GlideListbox`, `GlideScale`, `ThemedAutoScrollbar` |
| `desktop_adapter` | Menüleiste, Tastaturkürzel, Plattform, Zwischenablage | `build_menu_tree`, `format_accelerator`, `platform_name`, `launch_path` |
| `window_geometry` | Geometrietexte, Fenster auf der Arbeitsfläche halten | `parse`, `format_geometry`, `clamp`, `keep_visible`, `place_over`, `usable_area`, `window_rectangle` (0.24.0) |
| `system_appearance` | Hell/Dunkel des Systems deuten | `tk_is_dark`, `windows_is_dark`, `linux_is_dark`, `resolve` |
| `redo_history` | Wiederholen-Stapel neben deinem Rückgängig-Stapel | `RedoHistory` |
| `text_fit` | Text auf Zeichengrenze oder Pixelbreite kürzen, Zeichen auf gleiche Breite bringen | `clip`, `fit`, `settled_wrap_width`, `follow_width` (0.24.0), `aligned_markers` |
| `action_picker` | Durchsuchbare Auswahl über die Einträge eines fertigen Menüs | `entries`, `search`, `grouped`, `first_enabled` |
| `runtime_paths` | Daten- und Cacheordner nach Plattformkonvention, Umgebungsvariable und Zeigerdatei | `platform_data_dir`, `platform_cache_dir`, `resolve_base` |
| `command_history` | Rückgängig und Wiederholen für Befehlsobjekte oder Zustandsabbilder, mit Rückweg bei Fehlern | `Command`, `CommandHistory` (`execute`, `record`, `undo`, `redo_step`) |
| `app_host` | Hauptfenster starten: Schritte vor Tk, Startprüfungen, Platzhalter, Controller, Menüleiste, Kürzel, Schließweg, `SIGTERM`-Abbau | `AppHost`, `bind_shortcuts`, `primary_shortcuts`, `attach_menubar`, `install_close`, `install_signal_shutdown` |

Seit Shell 0.14.3 ersetzt eine neue Installation den vorherigen Signalbesitzer des Prozesses. Nach abgebrochenem Schließen behandelt der Host das nächste Signal wieder geordnet. Ein zweites Signal während eines blockierten Aufräumcallbacks erzwingt weiterhin den Prozessabbruch.
| `compat` | Versionsprüfung für Verbraucher (seit 0.7.0) | `require_shell`, `compatible`, `ShellVersionError` |
| `conformance` | Architekturprüfung deines Projekts (Schichten, öffentliche Module, Zyklen, Versionen) | `check_project`, `python -m glide_shell.conformance <Ordner>` |
| `showcase` | Galerie-Register: jede allgemeine Komponente mit Builder, Zuständen und Einsatzort | `ShowcaseRegistry`, `ShowcaseEntry`, `shell_entries` |
| `custom_controls` (0.9.0) | Action target, drop feedback and optical glyph positioning | `ActionHandle`, `DropIndicator`, `symbol_ink_offset` |
| `spellcheck` | Rechtschreibvertrag ohne eigene Engine; der Host wählt die Engine (seit 0.8.0) | `SpellChecker`, `WordListChecker`, `LayeredChecker`, `words`, `misspelled`, `probe_backends` |
| `design_contract` (0.22.1) | Neutraler Tk-freier semantischer Gestaltungsvertrag (D115): kanonische Rollen für Abstände, Innenränder, Typografie, Komponentenmaße, Symbolgröße, Radien und Rahmen mit Skalierungsregeln und begründeter Ausschlussliste; Bento projiziert die Rollen, Hosts übernehmen sie ausdrücklich |
| `color_roles` (0.10.0) | Farbrollenvertrag und Theme-Provider: neutral hell/dunkel, Markenfarbe, WCAG-Prüfung | `CORE_ROLES`, `neutral_theme`, `with_accent`, `validate`, `ThemeProvider` |
| `settings_registry` (0.10.0, Kategorien 0.16.0) | Einstellungen beschreiben, prüfen und gruppieren; Kategorien, Karten, Entwurf, Navigation und Suche für die gemeinsame Einstellungsoberfläche (`glide_bento.settings_view`); das Speicherformat bleibt beim Host | `Setting`, `SettingsRegistry`, `shell_settings`, `framework_info` |
| `licensing` (0.17.0) | Offline-Lizenz- und Berechtigungsvertrag: Stufen, Dokument `glide-license`, `Entitlements` (`is_entitled`, `require`); keine eigene Kryptografie, den Signaturprüfer mit öffentlichem Schlüssel injiziert der Host |
| `controls` (0.10.0; `HeaderCard` 0.13.0) | Allgemeine Bedienelemente und gemeinsame Kopfkartenfläche mit Farbrollen | `ShellButton`, `SearchField`, `Tooltip`, `Toolbar`, `HeaderCard` |
| `workspaces` (0.10.0, Seitenleiste 0.16.0, Host-Adapter 0.20.0–0.21.2) | Produktbereiche als Arbeitsbereiche: Navigation, verzögerte Ansichten, Aktionen, Statuszeile, Abbau; gemeinsame Seitenleiste Erweitert → Kompakt → Ausgeblendet mit einem Umschalter, fester Einstellungs-Fußzeile, optionalem `navigation_factory`/`show_actionbar`/`show_status` (ohne leeren `rechts`-Container ab 0.21.2)/`set_labels()`, zentraler temporärer Unterdrückung (`set_sidebar_suppressed`), `_nav_state`-Wiederherstellung, transaktionalem `set_sidebar_state` und responsiver Verschmälerung getrennt von der gespeicherten Wahl; bindtag-konformes Mausrad-/Trackpad-Routing mit Pre-Class-Grenzprüfung nativer Widgets (inkl. horizontalem `<TouchpadScroll>`). Seit 0.23.0 optional `settings_button_factory(parent, host)` für die Gestaltung und Anordnung des Einstellungsbuttons im festen Fuß. | `Workspace`, `WorkspaceRegistry`, `WorkspaceHost`, `next_sidebar_state`, `effective_sidebar_state`, `migrate_sidebar_state`, `ScrollRouter` |
| `software_catalog` (0.11.0) | Softwarekatalog und Produktmanifeste (`ECOSYSTEM_CATALOG.json`), App- und Systeminformationen, ohne Netz | `load_ecosystem`, `Product`, `Catalog`, `AppInfo`, `system_info`, `open_link` |
| `symbols` (0.11.0) | Symbolvertrag, Anbieter, Favoriten, sichere SVG/PNG-Prüfung | `Symbol`, `SymbolRegistry`, `SymbolState`, `inspect_svg`, `inspect_png` |
| `symbol_picker` (0.11.0) | Symbolauswahl mit Kategorien, Suche, Favoriten, Vorschau und begrenztem Cache | `SymbolPicker` |
| `resources` (0.11.0) | Begrenzte Caches mit Schlüssel, Budget, Verdrängung und Statistik | `BoundedCache`, `cache_key` |
| `background` (0.11.0) | Begrenzte Hintergrundaufträge mit Zustellung im Tk-Thread | `TaskQueue`, `Job` |

Aktualisierung einer vorhandenen Kopie ab 0.6.2: [AKTUALISIERUNG.md](AKTUALISIERUNG.md).

Ein Start mit App-Host und Befehlsverlauf, wie im Demohost:

```python
from glide_shell import app_host, command_history

class App:
    def __init__(self, root):
        self.history = command_history.CommandHistory()
        platform = app_host.platform_of(root.tk.call("tk", "windowingsystem"))
        app_host.bind_shortcuts(root, app_host.primary_shortcuts("z", lambda _e: self.history.undo(), platform), platform)
        app_host.install_close(root, root.destroy, platform)
        app_host.install_signal_shutdown(root, root.destroy)

app_host.AppHost(preflight=(lambda root: None,)).run(App)
```

Für KI-Agenten, die mit der Shell ein neues Projekt bauen, steht der vollständige Ablauf mit Prozessen, Design-Richtlinien und Prüfungen in [`KI_ANLEITUNG_NEUE_PROJEKTE.md`](KI_ANLEITUNG_NEUE_PROJEKTE.md) (englisch: [`AI_GUIDE_NEW_PROJECTS.md`](AI_GUIDE_NEW_PROJECTS.md)); einen fertigen Startprompt für die erste Sitzung enthält [`STARTPROMPT_KI.md`](STARTPROMPT_KI.md).

Ein Muster aus dem Demohost: Zeitgeber und Übergänge eines Fensters über denselben Bereich planen, damit beim Schließen nichts weiterläuft.

```python
from glide_shell import motion, window_lifetime

scope = window_lifetime.scope_for(root)
transitions = motion.Transitions(scope.after, scope.cancel)
transitions.start("clock", lambda value: label.configure(fg=accent if value < 1 else text))
```

## Grenzen

- Kein eigenes Repository und keine eigene Veröffentlichung. Änderungen entstehen in Glide; du übernimmst neue Stände mit dem Werkzeug oben.
- Einige Namen tragen aus Kompatibilitätsgründen `glide` (`_glide_after_scope`, `GlideCheckbutton` …).
- Laufzeitmeldungen der Shell für Entwickler sind Englisch.
