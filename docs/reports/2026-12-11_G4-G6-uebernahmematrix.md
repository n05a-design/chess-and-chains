# G4/G6-Readiness: Chess-spezifische Übernahmematrix

**Stand 11.12.2026 · Chess & Chains `main` `b2dbf26` + Branch `fix/v05-windows-native-qualification`.**
Vorbereitung ohne Framework-Übernahme. Shell **0.14.0** und Bento **0.5.6** bleiben
gepinnt (`GLIDE_INTEGRATION_MANIFEST.json`, Quellcommit `834d6529`, Checkpoint
`e7d3c406f958be01`). Der Zwischencheckpoint `2a133b94` wird nicht übernommen.

## Externer Stand (nur lesend geprüft, 11.12.2026)

| Referenz | Befund |
|---|---|
| Glide `main` | `72ffe6dc` (PR #242 gemergt, Shell 0.15.1, D113 inklusive Seitenfeld) |
| G1 (Shell 0.16.0, Bento 0.6.0) | Glide-PR #239 offen |
| G2 (Bento 0.7.0, Über/Weitere Projekte) | Glide-PR #240 offen |
| G3 (Shell 0.17.0, Bento 0.8.0, Lizenzgrundlage) | Glide-PR #241 offen |
| Integrationsprobe | Glide-PR #244 offen, ausdrücklich „nicht mergen" |

**Checkpoint-Gate: nicht erfüllt.** Es gibt keinen kanonischen, in Glide-`main`
integrierten Checkpoint mit Shell 0.17.x / Bento 0.8.x. Chess übernimmt nichts.

## Betroffene Chess-Host-Schnittstellen (Ist)

| Bereich | Chess-Ort heute | Bemerkung |
|---|---|---|
| Seitenleiste (sichtbar / schmal) | `ui/app.py` `sidebar_visible`, `_sidebar_narrow`, Einstellungen `sidebar_visible`/`sidebar_narrow`, `_desktop.nav_buttons` | Zwei Zustände plus Ausblenden, lokal im Host gelöst. Glide D113 bringt die generische dreistufige Steuerung. |
| Arbeitsbereiche | `glide_shell.workspaces.WorkspaceHost` (`_desktop`) | Ansichten werden beim Verlassen zerstört; nur die aktuelle lebt. Neue Seitenfeld-API (0.15.1) betrifft `show`/`view`. |
| Scrollrouting | `ui/scroll_routing.py` (`ScrollRouter.for_widget`), registriert in `app.py:2282`, `glide_views.py:163` | Chess-eigener Router pro Toplevel. Glide liefert einen gemeinsamen ScrollRouter. |
| Einstellungen | `ui/appearance_dialog.py`, `ui/coach_setup_dialog.py` mit `SettingsRegistry` (`glide_shell.settings_registry`) | Dialogbasiert, kein eigener SettingsView. |
| Befehle | Menüleiste und `_register_theme`-Muster im Host; keine eigene Command-Registry außerhalb der Shell | |
| Kopfkarte | HeaderCard im Host (`app.py`, Brettkopf) | |
| Produktkatalog | `software_catalog` der Shell, Chess-Eintrag im Katalog | Weitere-Projekte-Kategorie speist sich daraus. |

## Übernahmematrix

| # | Neue gemeinsame Funktion | Chess-Aktion bei Übernahme | Konfliktrisiko | Nachweis nach Übernahme |
|---|---|---|---|---|
| 1 | Dreistufige Seitenleiste | Host-Zustände `sidebar_visible`/`sidebar_narrow` auf den gemeinsamen Dreizustandswert abbilden. Bestehende `settings.json`-Werte (`sidebar_visible`, `sidebar_narrow`) migrieren, nicht verwerfen (`schema_version`). Eigene Umschalt-Buttons im Seitenkopf entfallen. | mittel (Persistenz) | Migrationstest alter Profile, 480×560 / 860×700 / 1280×800 |
| 2 | Einstellungen-Footer | Footer-Eintrag ruft den bestehenden Einstellungen-/Erscheinungsdialog. Kein zweiter Dialog. | niedrig | Tastaturpfad, Fokusrückkehr |
| 3 | Symbolsprache | Chess-spezifische Glyphen (`Leiste ausblenden`, `Schmale Leiste`, `Design wechseln`) auf Glide-Symbole abbilden; Original-Figurensets unberührt. | niedrig | Symbolprüfung, Konformitätsskript |
| 4 | Textorientierung/Schreibrichtung | Host liefert Richtung aus Locale; Chess hat de/en. RTL nur vorbereiten, nicht ausliefern. Schachbrett bleibt immer LTR. | niedrig | i18n-Tests, Brettorientierung unverändert |
| 5 | Gemeinsamer ScrollRouter | **Genau ein Router pro Fenster.** `ui/scroll_routing.py` auf den Shell-Router umstellen und lokale Klasse entfernen; die Registrierungen (`app.py:2282`, `glide_views.py:163`) werden zu Shell-Aufrufen. Brett-Canvas bleibt ausgenommen (Eigenbindung). Vor Umstellung beide Router nie parallel installieren. | **hoch** | Mausrad-Matrix (Karten, Listen, Dropdowns, verschachtelt), Brettinteraktion |
| 6 | SettingsView / SettingsRegistry-Erweiterungen | Bestehende `SettingsRegistry`-Einträge der Dialoge in die Shell-Kategorien einsortieren. Persistenz bleibt `settings.json`. Keine zweite Einstellungsoberfläche. | mittel | Einstellungen-Ablauf (Sprache, Theme, Figurenset, Neustart) |
| 7 | Kategorie „Über" | Version V.0.4.1, Lizenz (MPL-2.0/GPL-Hinweise Stockfish), Datenschutz „offline, ohne Konto, ohne Telemetrie" aus vorhandenen Notices. | niedrig | Inhaltsprüfung gegen `THIRD_PARTY_NOTICES.md` |
| 8 | Kategorie „Weitere Projekte" | Glide/STEPS-Einträge aus dem gemeinsamen Katalog. Nur Anzeige, keine Netzwerkzugriffe (Offline-Vertrag). | niedrig | Netzwerk-Prüfung (0 Verbindungen) |
| 9 | Lizenz- und Premium-Kategorie | **Nur Integrationspunkt.** Standardzustand „vollständig freigeschaltet". Keine Schlüssel, Preise, Zahlungen. Alle heutigen Funktionen bleiben frei. | mittel (Produktentscheidung) | Test: ohne Lizenzdatei bleibt jede heutige Funktion nutzbar |
| 10 | Navigation und Arbeitskontext | WorkspaceHost-Ansichten werden beim Wechsel zerstört; Arbeitskontext (Brettfokus `_board_focus`, offene Partie, Studie) bleibt Host-Zustand. Seitenfeld darf Kontext nicht zurücksetzen. | mittel | Spielen→Analyse→Zurück behält Stellung |

## Chess-spezifische Premium-Integrationspunkte (vorbereitet, nicht aktiviert)

Mögliche spätere Zusatzfunktionen laut Auftrag: erweiterte Analyseberichte,
Trainingsstatistiken, zusätzliche Exportformate, Studien-Komfort,
zusätzliche Trainingsangebote, erweiterte Bot-Konfigurationen. Das ist **keine
Freigabe einer Bezahlschranke**. Gespeicherte Partien, Studien, Repertoires und
Trainingsfortschritt bleiben unbeschränkt les- und exportierbar. Integration nur
über den gemeinsamen, qualifizierten Lizenzvertrag aus Glide (G3), nie über eine
Chess-eigene Lizenzlogik.

## Reihenfolge der späteren Übernahme (eigenes Integrationspaket)

1. Kanonischen Checkpoint prüfen: Provenienz, Herkunftscommit in Glide-`main`, Pflicht-CI, Manifest, Kompatibilität, Owner-Freigabe.
2. Verwaltete Dateien nur über `shell_uebernehmen.py` / Checkpoint-Werkzeug aktualisieren, nie von Hand.
3. Zeilen 5 (Scroll) und 1 (Seitenleiste) zuerst, dann 2/3/6, zuletzt 7–9.
4. Volle native Windows-Wiederholung (Probe, Installer, UX, Performance) auf dem neuen Stand.
