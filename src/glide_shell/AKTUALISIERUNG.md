# Aktualisierung einer vorhandenen Shell-Kopie

Shell 0.21.2 / Bento 0.10.2: lokale G6.2-Erweiterung und Review-Härtung (R01–R10) von `WorkspaceHost` (`navigation_factory`, `show_actionbar`, `show_status` inkl. flacherem Aufbau ohne leeren `rechts`-Container bei `show_actionbar=False`/`show_status=False` sowie Schutz direkt zurückgegebener `host.area`, `set_labels()`, zentrale temporäre Unterdrückung über `set_sidebar_suppressed()`, `_nav_state`-Wiederherstellung, `_restore_nav_map()` bei `<Map>` auf `sidebar_canvas`, transaktionales `on_sidebar_state`) und bindtag-konformem `ScrollRouter`-Routing mit Pre-Class-Grenzprüfung gegen Doppel-Scrollen nativer Widgets (inkl. horizontalem `<TouchpadScroll>`), voll rückwärtskompatibel seit `0.6.2`. Übernahme nur aus qualifiziertem, freigegebenem Git-Blob-Checkpoint. Historische Checkpoints unverändert.

Shell 0.19.1 / Bento 0.10.2: lokaler FW09/Ecosystem-Korrekturkandidat; Bento benötigt Shell 0.19.1. Übernahme nur aus qualifiziertem, freigegebenem Git-Blob-Checkpoint. Historische Checkpoints unverändert.

Stand 01.01.2027 · Glide 1.4.6 (Entwicklungsstand; veröffentlicht ist die Vorabversion 1.4.5) · Glide Shell 0.27.3 (Weg von 0.6.2) · Glide Bento 0.16.2 · Lizenz MPL-2.0 · [English version](UPDATING.md)

Dieser Vertrag gilt für Folgeprojekte, die `glide_shell` als verwaltete Kopie mit `SHELL_MANIFEST.json` führen (STEPS und Chess & Chains führen laut ihrem `SHELL_MANIFEST.json` Shell 0.6.2 aus Glide-Commit `7dcd8dc0`, geprüft am 28.11.2026). Er beschreibt, was sich ändert, wie aktualisiert wird und wie der vorherige Stand zurückkommt.

## 1. Kompatibilität

- `SHELL_COMPAT_SINCE` bleibt **0.6.2**. Zwischen 0.6.2 und 0.13.0 wurde keine öffentliche Funktion, Klasse oder Methode entfernt, und kein Parameter wurde umbenannt oder umgestellt. Geprüft wird das maschinell über den Schnittstellenvergleich im Framework-Checkpoint (`interface_changes`: `removed` und `changed` leer).
- Ein Host, der nur die öffentlichen Namen von 0.6.2 nutzt, läuft nach der Aktualisierung unverändert. Das belegt T376 mit einem künstlichen 0.6.2-Host. Für STEPS und Chess & Chains selbst ist das **nicht** nachgewiesen; das prüft der jeweilige E07-Auftrag mit den eigenen Regressionstests.
- Hinzugekommene Parameter haben Standardwerte (`AppHost(on_callback_error=None)`). Das Verhalten ohne diese Argumente ist unverändert.
- Datenformate der Folgeprojekte sind nicht betroffen; die Shell schreibt keine Anwendungsdaten.

## 2. Was neu ist

| Fassung | Neu | Für Folgeprojekte |
|---|---|---|
| 0.27.3 | `ScrollRouter` bindet nur Radsequenzen, die das laufende Tk kennt. Geschlossene Fenster werden unter Tk 8.6 vollständig freigegeben. | Keine Anpassung nötig. Verhalten unter Tk 9 und öffentliche Schnittstelle unverändert. |
| 0.27.1 | `widget_focus_inset`, `margin_scrollbar_geometry(..., right_inset=0)` und `ThemedAutoScrollbar.place_in_margin(..., inset=0, top_inset=None, bottom_inset=None, right_inset=None, min_width=8)` unter Erhalt von Canvas-Fokusrahmen (`highlightthickness=2`) und `extra_inset`-Vertrag; `design_contract` V2 (55 semantische Layoutrollen + `row_height()`); Checkpoints bündeln `tools/glide_layout_qa.py` (`QA_CONTRACT_VERSION = "1.1.0"`, 16 Fehlerklassen) revisionsgebunden. | Hosts können `ScrollPane`/`BentoViewport`-Workarounds auf `place_in_margin(..., inset=widget_focus_inset(canvas))` umstellen und direkt gegen `tools/glide_layout_qa.py` prüfen. |
| 0.25.0 | `margin_scrollbar_geometry` und `ThemedAutoScrollbar.place_in_margin` nutzen die äußere Abstandsspur als Scrollbar-Gutter ohne Inhaltsbreitenverlust; `WorkspaceHost._sync_actionbar` blendet leere `actionbar`-Leisten auf `0 px` aus. | Hosts können eigene `ScrollPane`/`BentoViewport`-Randkompensationen auf `place_in_margin` umstellen und vermeiden doppelte Ränder. |
| 0.24.2 | Konformitätsprüfung berücksichtigt relative Importe. Die Fensterverwaltung übernimmt nur aktive Timer des eigenen Widgets. | Keine Änderung der Host-Schnittstelle. |
| 0.24.1 | Die Standardnavigation zeigt die fokussierte Zeile vollständig, auch am Ende des Bildlaufs. | Keine Anpassung nötig. Externe Navigation bleibt unverändert. |
| 0.24.0 | `window_geometry.usable_area(parent)` liefert die nutzbare Bildschirmfläche ohne Taskleiste oder Dock samt Höhe der Titelleiste, `window_rectangle(window)` die Lage eines Fensters. `text_fit.follow_width(label)` bricht eine Beschriftung an ihrer eigenen Breite um. `Workspace(listed=False)` öffnet einen Bereich ohne Navigationseintrag. Gruppenüberschriften der Navigation beginnen auf der Textachse der Einträge (D115). `shell_uebernehmen.py --host-auslassen PFAD` überspringt Ordner ohne Anwendungscode; für Python unlesbare Dateien werden ein Befund statt eines Abbruchs. | Optional; eigene Rechnungen für Bildschirmfläche und Umbruch können entfallen. Navigation einmal ansehen: Gruppenüberschriften rücken um wenige Pixel. |
| 0.23.2 | `modal_session.bring_to_front` setzt den Fokus auf das gemerkte Eingabefeld des Dialogs statt auf das Fenster und wartet kurz, bis das Feld angezeigt ist. Nimmt inzwischen ein drittes Fenster den Fokus, behält es ihn. Neu: `window_geometry.place_over` hält einen Dialog samt Titelleiste auf der nutzbaren Bildschirmfläche. | Keine Anpassung nötig. |
| 0.23.1 | Ein Ergebnis der Einstellungen-Fabrik kann den Tooltip-Text über `tooltip_text()` liefern. Ein leerer Text blendet den Hinweis aus. | Optional. |
| 0.23.0 | Optionales `settings_button_factory(parent, host)` in `WorkspaceHost` für Gestaltung und Anordnung der Einstellungszeile. | Shell verwaltet Trennlinie, Tooltip und Lebensdauer. Ohne Fabrik gilt die Standarddarstellung. |
| 0.22.1 | Neues Modul `design_contract` (Shell-Paket 31, D115): Tk-freier semantischer Gestaltungsvertrag mit 26 Rollen (Abstände, Innenränder, Typografie, Komponentenmaße, Symbolgröße, Radien, Rahmen), Skalierungsregeln (`geometry`, `font`, `fixed`), `EXCLUDED`-Liste, `scaled_font_size`, `validate` | Rein additiv, rückwärtskompatibel. Hosts lesen Rollen über `design_contract.value(name)`; ohne Nutzung ändert sich nichts |
| 0.21.2 | `WorkspaceHost._restore_nav_map()` bindet `<Map>` auf `sidebar_canvas` und konfiguriert `_nav_window` sowie `scrollregion` beim erneuten Mappen ohne Größenänderung neu (X11/Xvfb-Fix für Tk-Canvas ohne `MapNotify`-Handler) | Kompatible Bugfix-Erweiterung, rückwärtskompatibel seit `0.6.2` |
| 0.21.1 | `WorkspaceHost._build_right_area()` verzichtet bei `show_actionbar=False`/`show_status=False` auf leeren `rechts`-Container; `show()`, `set_theme()`, `close()` schützen direkt zurückgegebenes `host.area` | Pure Optimierung & Lebenszyklusschutz, rückwärtskompatibel seit `0.6.2` |
| 0.21.0 | `WorkspaceHost.set_sidebar_suppressed(suppressed)` zentral in `sidebar_applies()`/`_apply_sidebar()`; `ScrollRouter`: Pre-Class-Grenzprüfung per `_probe_tag` verhindert Doppel-Scrollen am Rand nativer `Text`/`Listbox`/`Treeview`-Widgets | Rein additiv, rückwärtskompatibel seit `0.6.2`; Standardaufrufer unverändert |
| 0.20.1 | `WorkspaceHost`: `_nav_state`-Wiederherstellung nach `sidebar=False`/Kompaktmodus, transaktionales `on_sidebar_state` vor Zustandsmutation; `ScrollRouter`: tatsächliche `bindtags()`-Auswertung & horizontales `<TouchpadScroll>` | Bestehende Aufrufer (auch mit `None`-Rückgabe) bleiben voll rückwärtskompatibel |
| 0.20.0 | `WorkspaceHost(..., navigation_factory=None, show_actionbar=True, show_status=True)`, `WorkspaceHost.set_labels()`, `ScrollRouter`-Vorfahren-Schutz | Optionaler langlebiger Navigationsadapter ohne Zerstörung beim Zustands- oder Themewechsel; Standardaufrufe und Bento 0.10.2 unverändert |
| 0.7.0 | `compat`, `conformance`, `showcase` | Versionsprüfung, Architekturprüfung, Galerie-Register |
| 0.8.0 | `spellcheck` | Rechtschreibvertrag ohne Engine |
| 0.9.0 | `ActionHandle`, `DropIndicator`, `symbol_ink_offset` | Griffe, Ablageanzeige, optische Glyphenmitte |
| 0.9.1 | Vertragsregel Griffachse (D108) | Gestaltungsregel, kein Code |
| 0.10.0 | `color_roles`, `settings_registry`, `controls`, `workspaces`; `AppHost.add_shutdown`/`shutdown`/`on_callback_error`; Konformitätsregel `host-api` | Theme-Provider, Einstellungen, Knopf/Suchfeld/Tooltip/Werkzeugleiste, Arbeitsbereiche, geordnetes Beenden |
| 0.11.0 | `software_catalog` (mit `ECOSYSTEM_CATALOG.json`), `symbols`, `symbol_picker`, `resources`, `background`; `showcase` mit Kategorie und Suche | Softwarekatalog und Weitere Programme, gemeinsame Symbolauswahl, begrenzte Caches, Hintergrundaufträge |
| 0.12.0 | `brand_assets/*.{svg,png}`, `validate_asset_path`, `resolve_logo_path`, `Catalog.logo_path`, vollständiger `ECOSYSTEM_CATALOG.json` (`2026.11.29`) | Offizielle Produktlogos (Glide, STEPS, Chess & Chains) und vollständige GitHub-Beschreibungen DE/EN offline in allen Hosts |
| 0.13.2 | HeaderCard | HeaderCard folgt wachsendem und schrumpfendem Inhalt der Slots. Python-Quellkodierungen im Hostscan bleiben unterstützt. |
| 0.13.1 | Hostscan | Der Hostscan liest Python-Quellen gemäß BOM und Kodierungsdeklaration. Fehlende Shell-Namen und Syntaxfehler bleiben Befunde. |
| 0.17.0 | `licensing`: Offline-Lizenz- und Berechtigungsvertrag (`Entitlements`, `License`, Format `glide-license` v1, Stufen free/premium/ecosystem_premium/development, Uhrabweichung und zuletzt gesehene Zeit), ohne eigene Kryptografie; Signaturprüfer injiziert der Host (D114 G3); Bento 0.8.0 `license_view` | Optional: `Entitlements` anlegen, Prüfer mit öffentlichem Schlüssel injizieren, geschützte Aktionen mit `require` absichern. Ohne Prüfer bleibt alles kostenlos |
| 0.16.0 | `settings_registry`: Kategorien, Karten, Zielmodell `STANDARD_CATEGORIES` (`SETTINGS_TEXTS.json`), `SettingsDraft`, `SettingsNavigation`, Suche, Sichtbarkeit, Feature-IDs, Host-Validierung (D114); Bento 0.6.0 `settings_view.SettingsView` | Optional: eigene Einstellungsseite durch `SettingsView` ersetzen; Einstellungen mit `category` und Karten registrieren, Speichern als `on_save` übergeben. Alle neuen Felder haben Standardwerte; `normalize` prüft zusätzlich Host-Validatoren (ungültiger Akzent fällt auf leer zurück). |
| 0.15.1 | `Workspace.sidebar`, `WorkspaceHost.sidebar_applies()` | Ein Arbeitsbereich mit eigenem Seitenfeld setzt `sidebar=False`; die Shell-Leiste bleibt dort ausgeblendet, die gespeicherte Wahl und der Umschalter bleiben unverändert. Standard `True`, bestehende Hosts bleiben unberührt. |
| 0.16.0 | `workspaces`: Seitenleistenvertrag (D113) mit `sidebar_state`, `on_sidebar_state`, `on_settings`, `labels`, `compact_below`, `hide_below`, `make_sidebar_toggle`, `set_sidebar_state`, `set_available_width`, `Workspace.icon`; `ScrollRouter`; `controls.parent_surface` | Header-Knöpfe für Leiste, schmale Leiste, Theme und Einstellungen durch Shell-Umschalter und Fußzeile ersetzen; `sidebar_visible`/`sidebar_narrow` mit `migrate_sidebar_state` übernehmen; eigene Mausrad-Bindungen durch `ScrollRouter.register` ersetzen. Alle neuen Parameter haben Standardwerte. Der Umschalter steht als erstes Kind in `actionbar`; Hosts, die Aktionsknöpfe über die Kindreihenfolge suchen, nehmen `sidebar_toggle` aus (`toggle_in_actionbar=False` belässt die Aktionsleiste wie bisher). |
| 0.13.0 | `controls.HeaderCard` mit `identity`-, `compact`- und `tools`-Bereich | Gemeinsame neutrale Kopf-/Werkzeugfläche; Identität und Werkzeuge bleiben Inhalt und Verantwortung des Hosts |

Glide Bento 0.5.2 verlangt Shell ≥ 0.12.0. Eine Bento-Übernahme neben einer älteren Shell lehnt das Werkzeug ab; Shell und Bento werden deshalb gemeinsam aktualisiert. Für STEPS und Chess & Chains ist es die erste Bento-Übernahme.

## 3. Host-Anforderungen ab 0.10.0

- Farben: ein Rollenwörterbuch mit `color_roles.CORE_ROLES`. `color_roles.validate` meldet fehlende Rollen und Kontraste unter WCAG 2.2 AA. Eine eigene Markenfarbe kommt über `with_accent` oder `ThemeProvider(accent=...)`, nie über Konstanten in Komponenten.
- Schrift: wie bisher `custom_controls.set_font_provider`.
- Kopfbereich: `HeaderCard` (seit 0.13.0) stellt die Bereiche `identity`, `compact` und `tools` bereit. Der Host wählt Inhalt und Aktionen; die Shell bleibt produktneutral und Bento-unabhängig.
- Einstellungen: Der Host behält sein eigenes Speicherformat. `SettingsRegistry` beschreibt, prüft und gruppiert nur; unbekannte Schlüssel bleiben erhalten.
- Arbeitsbereiche: Fachansichten werden als `Workspace(id, title, factory)` registriert. Die Shell kennt kein Datenmodell.

## 4. Ablauf

1. Arbeitsstand des Folgeprojekts sichern (Git-Commit oder Kopie).
2. Prüfen, ohne zu schreiben:
   `python3 -B tools/shell_uebernehmen.py --pruefen --mit-bento <projekt>/src`
   Die Ausgabe nennt veraltete, fehlende und lokal veränderte Dateien. Unter „Host-Vertrag“ steht jeder Import eines Namens, den die neue Shell nicht hat (rekursiv über alle Host-Module unter `<projekt>/src`, ohne verwaltete Framework-Ordner).
3. Aktualisieren mit Sicherung:
   `python3 -B tools/shell_uebernehmen.py --mit-bento --sicherung <ordner-außerhalb> <projekt>/src`
   Das Werkzeug lehnt ab bei lokalen Änderungen an der Kopie, bei Herabstufung, bei Host-Importen fehlender Namen, bei einer inkompatiblen Shell/Bento-Kombination und bei fremden Dateien gleichen Namens. Fachdateien des Hosts werden nie überschrieben; schlägt ein Schritt – auch erst bei der anschließenden Bento-Übernahme – fehl, wird der gesamte Ausgangsstand von Shell und Bento automatisch zurückgerollt.
4. Prüfen: `python -m glide_shell.selftest` (16/16), `python -m glide_bento.selftest` (16/16), `python -m glide_shell.conformance <src>` (conform) und die eigenen Regressionstests.
5. Rückkehr bei Bedarf: `python3 -B tools/shell_uebernehmen.py --zurueck <sicherungsordner> <projekt>/src` stellt den gesicherten Stand bytegenau wieder her. Eine veränderte Sicherung wird abgewiesen. Bei einer Rückkehr zu einer Sicherung ohne Bento entfernt das Werkzeug die nachträglich installierte Bento-Kopie, wenn deren Manifest und Dateien unverändert sind. Lokale Änderungen oder fremde Dateien sperren diesen Rückweg. Verwende den bei der Übernahme ausgegebenen Sicherungsordner.

## 5. Grenzen

- Geprüft unter Windows 11 mit Tk 9 und künstlichen Daten. macOS und Linux nativ sowie die echten Folgeprojekte sind offen (E06, E07).
- `--commit` liest eine ältere Quelle; der Host-Vertrag wird dann nicht geprüft.
- Die Shell ist vor 1.0. Kompatible Erweiterungen sind bis zur Stabilisierung nach E07 möglich, Brüche nur mit angehobenem `SHELL_COMPAT_SINCE` und Eintrag hier.
