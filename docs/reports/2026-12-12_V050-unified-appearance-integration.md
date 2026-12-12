# V.0.5.0 – Unified Appearance Experience & Transactional Settings

**Datum:** 12.12.2026 · **Branch:** `feat/v05-unified-appearance-settings` (Basis `main` `8d9a4bc3`, PR #88 gemergt, Post-Merge-CI `48952967920` grün) · **Produktversion:** unverändert V.0.4.1 (keine Versionsanhebung).

Dieser Bericht beschreibt die Überführung des bisherigen `AppearanceDialog` in die gemeinsame `SettingsView`. Framework (Shell 0.17.0, Bento 0.8.0, Checkpoint `240d2b60`) und alle verwalteten Dateien sind unverändert. Status-Stufen gemäß [STATUS_MODEL](../governance/STATUS_MODEL.md): IMPLEMENTED und TESTED (Linux/Tk 8.6 in CI, Windows/Tk 9.0 lokal); Owner-Abnahme und physische Prüfungen sind OFFEN.

## 1 Zustände und Persistenzvertrag

Vier Zustände werden strikt getrennt:

| Zustand | Ort | Wer ändert ihn |
|---|---|---|
| Gespeichert | `settings.json` | nur `ChessApp._store_settings` |
| Entwurf | `SettingsDraft` des Fensters | die Steuerelemente |
| Sichtbar (Vorschau) | `ChessApp.settings` (im Speicher), Board, Theme | `apply_appearance(..., persist=False)` |
| Gespeicherter Endzustand | `settings.json` nach `commit` | `save_values` → `apply_appearance(..., persist=True)` |

Vorbefund: `apply_appearance(persist=False)` schreibt in `self.settings`; jedes spätere `_store_settings` (Fenstergeometrie, Navigation, Bot-Preset …) schrieb dadurch ungespeicherte Vorschauwerte mit, und ein Speichern erkannte sichtbare Werte als „unverändert“. Der alte Dialog umging das nur zufällig (`_store_settings()` ohne Änderungen schrieb den ganzen Speicherstand).

Vertrag (`ui/app.py`):

- `_preview_baseline` merkt je Vorschau-Schlüssel den **gespeicherten** Wert. Er entsteht bei `persist=False` und verschwindet, sobald der sichtbare Wert wieder dem gespeicherten entspricht.
- `_store_settings(**changes)` schreibt immer *gespeicherter Zustand + changes*; Vorschauwerte anderer Schlüssel erreichen die Datei nie. Erst nach erfolgreichem Schreiben wird `self.settings` aktualisiert und der Basiszustand der gespeicherten Schlüssel gelöscht (Fehler = kein Teilzustand).
- `apply_appearance(persist=True)` schreibt jeden **ausdrücklich übergebenen** Schlüssel, auch wenn die Vorschau ihn schon zeigt; nicht übergebene Vorschauschlüssel bleiben ungespeichert. `piece_set` und `piece_view` werden gemeinsam behandelt.
- `revert_appearance_preview()` stellt alle Vorschauwerte ohne Plattenzugriff auf den gespeicherten Zustand zurück.

## 2 SettingsWindow

- **Ein Entwurfsmodell:** `SettingsDraft` bleibt führend. Jede Änderung eines Vorschauschlüssels plant einen einzigen, zusammengefassten Lauf (`after`, 60 ms, Tk-Hauptthread); `flush_preview()` zeigt den Entwurf sofort. „Verwerfen“, „Standardwerte“ und Kategorienwechsel nutzen denselben Weg (der Entwurf bleibt über Kategorien erhalten; die Vorschau folgt dem Entwurf).
- **Re-Theming:** nur bei Theme-, Akzent-, Hintergrund-, Radius-, Schrift- oder Sprachwechsel wird die View neu aufgebaut (Scrollposition und Fokus bleiben, ScrollRouter wird neu registriert). Figurenset, Brett und Verhalten ändern nur die betroffenen Steuerelemente.
- **Speichern:** `save_values` vergleicht den Entwurf mit dem *gespeicherten* Ausgangszustand (`SettingsWindow.before`), meldet Erfolg erst nach dem Schreiben und übernimmt danach den Endzustand als neue Basis (mehrfaches Speichern → Verwerfen kehrt zum letzten Speicherstand zurück). Scheitert das Speichern der Navigation nach dem Erscheinungsbild, wird das Erscheinungsbild auf den Ausgangszustand zurückgeschrieben; der Entwurf bleibt in jedem Fehlerfall erhalten, die Meldung ist lokalisiert.
- **Schließen / Escape / Fenster-Schließen:** verwerfen ungespeicherte Änderungen und stellen die Vorschau zurück; nichts wird versehentlich gespeichert.
- **Renderer:** `theme_id` (Dropdown + Themenfarben-Vorschau mit Signet), `piece_set` (Dropdown + Figurenvorschau mit `OwnerSvgPieces`, Quadratfarben des gewählten Themes), `board_perspective` (Dropdown, nur mit Marmorbrett aktiv), `board_design_choice` (Dropdown, folgt dem Entwurf), `engine_settings` (Aktionszeile, öffnet den Engine-Dialog); weitere Auswahllisten nutzen das beschriftete `GlideDropdown`. Listener werden beim Zerstören des Steuerelements abgemeldet; die Vorschau-Widgets geben Bildcache und Canvas-Objekte frei (`ui/appearance_preview.py`).
- **Abhängigkeiten:** Brettdesign ≠ Marmor erzwingt Perspektive 2D im Entwurf; fehlende Marmorgrafik (`OSError`) → sicherer Fallback, der Entwurf zeigt den tatsächlich wirksamen Zustand samt Hinweis; das Figurenset bestimmt `piece_view` (`top` ↔ Draufsicht), keine widersprüchlichen IDs.
- **Einstiege:** „Erscheinungsbild…“ (Menü) öffnet die Kategorie `appearance` desselben Fensters wie Kopfzeilen-Zahnrad, Navigationsfuß und `Strg/Cmd+,` (ein Fenster, kein zweiter Entwurf). Die Schnellmenüs für Akzent, Hintergrund, Radius und Schrift persistieren genau ihren Schlüssel und lassen eine offene Vorschau unberührt.

## 3 Paritätsmatrix

| Funktion | Alter Dialog | Neue SettingsView | Nachweis |
|---|---|---|---|
| Theme, Systemdarstellung | Dropdown | Kategorie Erscheinungsbild, `theme_id` inkl. `system` | `test_live_preview_*`, `test_every_appearance_function_is_reachable` |
| Themenfarbe, Hintergrund, Radius | Dropdowns | Kategorie Erscheinungsbild | dito, Screenshots `40-*` |
| Schriftgröße, -gewicht, Animationen | Dropdowns | Kategorie Barrierefreiheit | Screenshots `30-*`/`31-*` |
| Sprache | Dropdown | Kategorie Allgemein, Vorschau live (Re-Theming mit Sprache) | `test_theme_and_language_rebuilds_*` |
| Hinweise | Ein/Aus | Kategorie Interaktion | `test_every_*` |
| Seitenleiste ein/aus, schmal | zwei Dropdowns | `nav_sidebar_state` (ausgeklappt/kompakt/ausgeblendet, ADR-010); wird mit „Speichern“ angewendet | ADR-010-Tests |
| Brettdesign, Perspektive, Figurenset | Dropdowns | Kategorie Schachbrett; Perspektive nur mit Marmor | `test_spatial_view_*`, `test_piece_set_and_piece_view_*` |
| Themenfarben-Vorschau, Signet | Swatch | `ThemePreview` (Signet + sechs Farbrollen, DE/EN-Beschriftung) | Screenshots `10-*`, `20-*` |
| Figuren-/Brettvorschau | sechs Figuren | `PiecePreview`, Cache-Freigabe beim Zerstören | `test_open_and_close_repeatedly_*`, Screenshots `50-*` |
| Engine-Einstieg | Button | Aktionszeile in Interaktion | `test_menu_entry_opens_*` |
| Abbrechen-Rollback / Escape / Fenster-Schließen | Rollback auf Anfangszustand | Rollback auf *letzten gespeicherten* Zustand | `test_discard_*`, `test_close_and_escape_*` |
| Tastaturbedienung | Dropdown-Tasten | `GlideDropdown`, Kategorienliste, Suche (`SettingsView`) | `test_s02_*`; physische Prüfung OFFEN |
| Responsive Vorschau | 1/2 Spalten | `BentoGrid`-Karten, Dropdowns füllen die Karte | Screenshots 560/600/760/980/1800 px |
| Abhängige Auswahlfelder, Fehler, Ressourcen-Fallback | Perspektive gesperrt | zusätzlich Fallback bei fehlender Marmorgrafik, Speicherfehler | `test_spatial_*`, `test_save_error_*` |

**Entscheidung zum alten Dialog:** funktionale Parität ist erreicht, alle Bedienwege öffnen die SettingsView. Die Datei `ui/appearance_dialog.py` und `ChessApp.open_appearance_dialog` bleiben als nicht erreichbares Kompatibilitätsmodul (als veraltet markiert), weil das verwaltete `GLIDE_INTEGRATION_MANIFEST.json` sie noch als Host-Adapter führt (verwaltete Manifeste werden hier nicht geändert) und die Regressionssuiten sie noch prüfen. Entfernung: zusammen mit dem nächsten kanonischen Manifest-Update. Der alte Dialog zeigte außerdem unübersetzte Schlüssel (`theme.light`); die neue Oberfläche zeigt die beschrifteten Auswahlwerte.

## 4 Regressionstests (Gruppe `shell`, `tests/test_settings_window.py::AppearanceTransactionTest`)

| # | Szenario | Test |
|---|---|---|
| 1, 2 | Vorschau sichtbar, Datei (SHA-256) unverändert | `test_live_preview_changes_visible_state_and_not_the_file` |
| 3 | andere Speicheroperationen schreiben keine Vorschau | `test_other_save_operations_never_write_preview_values` |
| 4, 5 | Speichern persistiert sichtbare Werte; Neustart | `test_save_persists_already_visible_values_and_restart_restores_them` |
| 6 | Verwerfen | `test_discard_restores_the_last_stored_state` |
| 7 | Schließen, Escape, Fenster-Schließen | `test_close_and_escape_leave_no_preview` |
| 8 | mehrfach speichern, dann verwerfen | `test_repeated_save_then_discard_returns_to_the_last_saved_state` |
| 9 | Speicherfehler, Navigationsfehler | `test_save_error_keeps_the_draft_*`, `test_navigation_failure_after_appearance_*` |
| 10 | Kategorienwechsel | `test_category_switch_keeps_draft_and_preview` |
| 11 | Standardwerte | `test_defaults_are_a_draft_change_until_saved` |
| 12 | keine Callback-/Tcl-Lecks | `test_theme_and_language_rebuilds_leak_no_callbacks_or_after_jobs` |
| 13 | Marmor/3D, fehlende Ressource | `test_spatial_view_needs_marble_and_falls_back_safely` |
| 14 | Figurenset ↔ Figurensicht | `test_piece_set_and_piece_view_stay_consistent` |
| 15 | laufende Partie unverändert | `test_running_game_is_untouched_by_appearance_changes` |
| 16 | fremde Scrollbindings | `test_foreign_wheel_bindings_survive_preview_rebuilds` |
| 17 | Öffnen/Schließen ohne Ressourcenlecks | `test_open_and_close_repeatedly_leaves_no_resources` |
| 18 | alle Funktionen erreichbar | `test_every_appearance_function_is_reachable`, `test_menu_entry_opens_*` |
| + | Zusammenfassen schneller Änderungen | `test_preview_runs_are_coalesced` |

Keine neuen Skips; Testinventar, Watchdog, Coverage und `Checks gate` unverändert.

## 5 Bei der Arbeit gefundene und behobene Defekte

- **Menüleisten-Leck:** `_build_menubar` ersetzte bei jedem Theme-/Sprachwechsel den Menübaum, ohne den alten zu zerstören (≈100 Tcl-Befehle je Wechsel). Der alte Baum wird jetzt zerstört.
- **Level-Menü-Leck:** `_refresh_play_locale` konfigurierte bei jedem Sprachwechsel neue Lambdas (6 Tcl-Befehle je Wechsel); die Befehle werden jetzt einmal gesetzt.
- **Verbleibend (Framework):** `SettingsView._rebuild` hinterlässt einen Tcl-Befehl je Neuaufbau (Upstream-Befund, nicht in verwalteten Dateien behoben).

## 6 Framework-Grenzen (für die nächste kanonische Weiterentwicklung)

1. `SettingsView` kennt keine Aktivierungsbedingung (`enabled_when`) neben `visible_when`; die 3D-Sperre läuft über einen Host-Renderer.
2. Eingebaute Steuerelemente folgen dem Entwurf nicht, wenn der Host ihn programmatisch ändert; betroffene Werte brauchen Renderer.
3. Es gibt keinen Aktionszeilen-Typ ohne Wert (Engine-Einstieg als leere `str`-Einstellung mit Renderer).
4. Kein Vorschau-Hook (`on_change`) und kein „Schließen mit ungespeicherten Änderungen“-Dialog; beides ist im Host gelöst.
5. `SettingsView` hinterlässt je Neuaufbau einen Tcl-Befehl; die Beschreibungs-`wraplength` ist fest 320 px (längere Beschreibungen werden bei 560 px beschnitten, Chess-Texte sind kurz gehalten).

## 7 Native Qualifikation (Windows 11, TVT0325, Python 3.14.7, Tk 9.0.4)

- **Automatisiert/lokal:** vollständige GUI-Gruppen `shell` (112), `workflows` (97), `integration` (121, 1 vorhandener Skip) grün; ruff, mypy, Policy, Dokumentlinks, Provenienz (`verify_glide_integration`, 49/49 Dateien), Shell-Selbsttest 16/16, Testinventar.
- **Screenshots** (Zustand „Vorher“: alter Dialog; „Nachher“: neues Fenster; 560/600/760/980/1800 px, Light/Dark, DE/EN, drei Schriftgrößen, vier Akzentfarben, drei Figurensets, Standard/Marmor, 2D/3D): Ablage siehe OneDrive-Übergabe `V0.5.0-Unified-Appearance-2026-12-12`. Die Bildschirmfotos entstanden per `PrintWindow`, weil die Sitzung keinen aktiven Interaktivbildschirm hatte (Bildschirmgrab lieferte Schwarz). Es sind echte, native Tk-9-Renderings der Fensterinhalte; sie ersetzen keine Sichtprüfung am entsperrten Bildschirm.
- **Nicht durchgeführt (OFFEN):** physische Tastatur, Fokusindikatoren am echten Bildschirm, Mausrad/Trackpad, High-DPI 125/150/200 % (keine Systemeinstellung geändert), Narrator/NVDA/VoiceOver, tatsächlicher Systemsprachwechsel, macOS. Die D110-Qualifikation wurde nicht wiederholt (Lifecycle-/Worker-Vertrag unberührt).

## 8 Rollback

`git revert` des PR-Merges stellt Menüeintrag und Fenster auf den Stand `8d9a4bc3` zurück; die Persistenz bleibt dateikompatibel (kein Schemawechsel, `Settings` unverändert).
