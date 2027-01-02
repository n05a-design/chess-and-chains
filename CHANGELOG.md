# Changelog

## Unveröffentlicht – Regeln, Studien und Glide-System V1.141.56 (02.01.2027, PR #116, #117, #119, #122 und #124 bis #126)

- Tote Stellungen in blockierten Bauernstrukturen und in verzweigten Zugfolgen beenden die Partie sofort remis, sobald das bewiesen ist. Ohne Beweis bleibt die Partie offen. [W05](docs/reports/2026-12-31_W05-tote-stellungen-allgemein.md)
- Nach Zeitablauf bestimmt der Regelkern das Ergebnis selbst. Nur unbewiesene Stellungen entscheiden die Spielenden weiter von Hand. Gegen einen einzelnen Läufer oder Springer kann auch eine Aufgabe remis ergeben. [F03](docs/reports/2027-01-01_F03-mattmoeglichkeit-zeitablauf.md)
- Remis nach Aufgabe nennt den tatsächlichen Grund. Deutsche Uhrhinweise verweisen auf das Menü „Partie“.
- Der PGN-Import von Studien liest Zugbewertungen auch mit Leerzeichen davor, in Hauptlinien und Varianten.
- Framework aus Checkpoint `9d4ee02be0caa9b8` übernommen: Glide Shell `0.27.3`, Glide Bento `0.16.2`, Consumer-QA `1.2.0`. Geschlossene Fenster mit Bildlauf oder Suchfeld werden freigegeben. Die persönliche Abnahme ist offen.
- Die Bildlaufleiste der Arbeitsbereiche und des Softwaredialogs liegt über `place_in_margin` der Shell im Außenrand. Sie ist breiter und verändert die Inhaltsbreite nicht.
- Den macOS-Beenden-Befehl registriert und löst nur noch die Shell. Der eigene Aufräumweg aus CC42 entfällt.
- Der Navigationsknopf steht jetzt in allen Bereichen ganz rechts in der Kopfzeile. Auf dem Brett führt er zur Startseite und zeigt dort die Navigation, eine kompakte Auswahl bleibt erhalten. Design- und Einstellungsknopf entfallen in der Kopfzeile. Beides steht weiter im Menü „Ansicht“, die Einstellungen zusätzlich unten in der Navigation und über `Strg+,` oder `Cmd+,`.
- „Feld ausblenden“ und „Schmales Feld“ entfallen in Kopfzeile und Überlaufmenü. Der Pfeil im Seitenfeld stellt die Breite um, das Menü „Ansicht“ blendet das Feld aus und wieder ein. Alle Kopfknöpfe haben jetzt dieselbe Höhe und Kontur, die Kopfkarte sitzt auf derselben Höhe wie in Glide.
- Das Integrationswerkzeug prüft zusätzlich das unveränderte Consumer-QA-Modul. [Bericht](docs/reports/2026-12-31_E07B-checkpoint-0c663925.md)

## V.0.4.1 · Korrekturphase für V.0.5.0 (28.12.2026)

PR #111 führte zum Dokumentationsstand `b8ba5cb1`. Beide internen Pakete stammen
aus `16dc0375`. Die persönliche Abnahme ist nach den visuellen Befunden unterbrochen.
[CC31–CC40](docs/reports/2026-12-28_CC31-40.md) bündelt Außenfluchten, Fachkarten, Engine-Bestätigung und
Regressionstests. Nächste Schritte sind die native Gegenprüfung auf beiden Plattformen
und die gesonderte Integrationsentscheidung. Erst danach die gemeinsame neue Baubasis festlegen.
Frühere Bauaufträge und CI-Zwischenstände gelten für den jeweils datierten Stand.

## Unveröffentlicht – V.0.4.1 · Konsolidierter Main (`16dc0375`) & macOS-Paketqualifikation (27.12.2026)

- Integration von PR #109 (`e33fe393`, CC09–CC12) und PR #110 (`5f278e33`, E07B Etappe B auf Glide `1.4.4`, Shell `0.24.1`, Bento `0.12.0`, Checkpoint `93c5cccf56c69cf0a`) in `main` `16dc03750d82465a297503ef8081986f79dbceb4`.
- Vollständige native macOS-arm64-Qualifikation auf `16dc0375` (`1.125/1.125` Tests, `3/3` Shutdown-Probe, offizielles internes macOS-arm64-Offline-DMG inkl. Mount/Install/Erststart/Neustart/Deinstallationscheck) im [konsolidierten Qualifikationsbericht](docs/reports/2026-12-27_V050-consolidated-main-16dc0375-qualification.md).

## Unveröffentlicht – V.0.4.1 · Packaging Hardening & macOS-Qualifikation (27.12.2026)

- Laufzeit-Lizenzermittlung (`packaging/license_notices.py`, `packaging/build_native.py`): versionsunabhängige Suche über `sysconfig.get_path("stdlib")`, `base_prefix/lib/pythonX.Y`, macOS-Framework-Doku, Homebrew-Formelwurzel und Linux-Doku; Fail-Closed-Inhaltsprüfung; Behebung des Tcl-überschreibt-Tk-Fehlers auf macOS (`Tk-license.terms` wieder eigenständig); Herkunft und SHA-256 als `license_notices_provenance` im Build-Receipt. 25/25 Tests in `tests/test_native_packaging.py`.
- D110-Shutdown-Harness (`scripts/probe_native_shutdown.py`): `cancel`- und `restart`-Phasen laufen in isolierten OS-Kindprozessen (behebt Aqua-Tk-`9.0.3`-`SIGTRAP` bei zweitem `tk.Tk()` im selben Prozess); 3/3 macOS-Läufe Exit `0`.
- Nachweise, III/IV-B-Gate-PASS, Q-025-Mac-Inventar und D2B-Reconciliation-Sicherung im [Packaging-Hardening-Bericht](docs/reports/2026-12-27_V050-macos-packaging-hardening-and-qualification.md).

## Unveröffentlicht – V.0.4.1 · Produktfinalisierung & Qualifikation für V0.5.0 (27.12.2026)

- Einstellungsfokus (`ui/settings_window.py`): Fokuswiederherstellung beim Neuaufbau prüft jetzt auf aktivierte, fokussierbare Aktionsknöpfe und fällt bei deaktivierten Aktionen deterministisch auf einen gültigen Fokuszieleintrag zurück.
- Eröffnungswerkstatt (`ui/opening_dialog.py`, `ui/studio_views.py`): Spaltenbreiten („Gespielt“ etc.) werden beim Live-Wechsel von Sprache und Schriftgröße neu berechnet und mit `minwidth` abgesichert (behebt PQ08-P2-Befund); `EndgameLabDialog.fit_columns()` analog gehärtet.
- SSOT-Dokumentation, Berichtsindex und [V.0.5.0-Qualifikationsbericht](docs/reports/2026-12-27_V050-product-finalization-qualification.md) konsolidiert.

## Unveröffentlicht – E07B Fokuswiederherstellung (26.12.2026, integriert in PR #107)

- Fokuswiederherstellung für Aktionsknöpfe (`defaults_button`, `close_button`, `save_button`, `discard_button`) nach Design- oder Sprachwechsel in `ui/settings_window.py`. [Fokusbericht](docs/reports/2026-12-26_E07B-fokus.md).

## Unveröffentlicht – E07B Etappe A (25.12.2026, integriert in PR #106)

- Freigegebener Checkpoint `c4f322ae26da1d21` aus Glide 1.4.1 übernommen: Glide Shell 0.23.2, Glide Bento 0.11.0, Glide-System V1.141.21.
- Sichtbar durch das Framework: linksbündige Navigation, abgerundete Seitenleiste, Einstellungen als Bento-Karten, nach innen gesetzter Fokusrahmen.
- Dialoge bleiben auf kleinen Bildschirmen samt Aktionszeile oberhalb der Taskleiste. Das gilt auch für die Komponentengalerie, die bisher eine feste Größe setzte.
- Das Einstellungsfenster bleibt mindestens so breit wie seine Aktionszeile, „Schließen“ ist damit in jeder Sprache und Schriftgröße sichtbar.
- Einstellungen, Partien, Studien, Rätsel und Datenformate unverändert. [Integrationsbericht](docs/reports/2026-12-25_E07B-etappe-a-checkpoint-c4f322ae.md).

## Unveröffentlicht – UI01/UI02 (14.12.2026, integriert in PR #104)

- Brettansicht: redundante Designleiste entfernt; Design, Perspektive und Figurenset zentral im bestehenden Einstellungsbereich Schachbrett. Das Brett nutzt die freigewordene Höhe; native Messwerte im [UI02-Prüfbericht](docs/reports/2026-12-14_UI02-board-focus.md).
- Rubik-Headline und originaler Springer innerhalb der Hero-Kachel; keine Hero-Brettvorschau, Spielaktionen erhalten.
- Dashboard-Springer: Kontur folgt der Themenfarbe (`view_title`); Füllung und Schatten wechseln live mit dem Hell-/Dunkeldesign. Responsive Größen 208/312 px (+30 %), Anker unten rechts; Original-SVG unverändert. Native Abnahme separat.
- Responsive Kartenbänder in Dashboard, Lerntraining und Analyse; Tagesrätsel mit dynamischem Text-Reflow.
- 78 gezielte Windows-GUI-Tests, 47 Geometriemessungen und sechs ausgerichtete Bänder vor dem Dokumentationsschnitt. [Lokaler Prüfbericht](docs/reports/2026-12-14_UI01-UI02-local-design-candidate.md). Keine Integration oder Release-Freigabe.

## Unveröffentlicht – E07B-Recovery (14.12.2026)

- Freigegebener Checkpoint `6fbd4ecdba38d265` mit Bento 0.9.1 und Glide-System V1.133.2 korrigiert native Tk-Abstandswerte.
- LF-Schutz für das bytegeprüfte Checkpoint-Manifest bei Windows-Klonen.
- Lokale Windows-Produktmatrix: 1095 bestanden, ein erwarteter Aqua-Skip. Native macOS-Produkt-CI ausstehend.

## Unveröffentlicht – E07B (13.12.2026)

- Freigegebener M2-Checkpoint `d10a92005e2e2c50…` mit Shell 0.18.0
  und Bento 0.9.0. Das Einstellungsfenster nutzt das integrierte
  Scrollrouting und die gestapelte Kopfzeile von Bento.
  [Integrationsbericht](docs/reports/2026-12-13_E07B-glide-m2-integration.md).

## Unveröffentlicht – V.0.4.1 · PQ06/PQ07 (2026-12-13)

- Sprachwechsel übersetzt die geöffneten Studios, Puzzle-Filter und den Zugatlas sofort. Repertoire, Endspiel, Studienknoten, Analysezug, Rätselauswahl und Lernfortschritt bleiben im Arbeitskontext. Speichern und Verwerfen laufen über die gemeinsame SettingsView.

## Unveröffentlicht – PQ04 und PQ05 (2026-12-12, integriert in PR #94)

- Opening und Endgame Studio brechen Aktionen bei schmalen Fenstern um. Fokus folgt in den sichtbaren Bereich. Beschreibungstexte nutzen die verfügbare Breite und Tabellen behalten horizontalen Zugriff auf ihre Spalten.
- Position Studio verwendet den gemeinsamen Arbeitsbereichsabstand von 12 px.
- Die Höhe des Fortschrittsbalkens auf Home folgt der Beschriftungsschrift.
- Privater macOS-arm64-Offline-Kandidat und Nachweise zum globalen UX-Audit. [Qualifikationsbericht](docs/reports/2026-12-12_V05-global-ux-native-continuation.md).

## Unveröffentlicht – Produktqualifikation V.0.4.1 für V.0.5.0 (2026-12-12)

- Nach Wiederherstellung eines Profils in ein frisches Verzeichnis lädt Puzzle Lab den zuvor gewählten Offline-Katalog direkt nach dessen automatischer Bereitstellung.
- Die Figuren in den Brettvorschauen bleiben bei Arbeitsbereichswechseln sichtbar, auch wenn der Renderer ältere Einträge aus dem Cache verdrängt.
- Die Seitennavigation verwendet oben und unten den regulären Arbeitsbereichsabstand. Die Trainingsseite verteilt ihre Karten auch in schmaleren Fenstern ohne einseitig leere Zeile.
- Interner Windows-x64-Offline-Kandidat V.0.4.1 mit Stockfish 19, NNUE und 20.000 Rätseln. Der [Qualifikationsbericht](docs/reports/2026-12-12_V05-product-qualification.md) verknüpft Installer, Quellstand und technische Abnahme.

## Unveröffentlicht – Performance E4 (2026-12-12, integriert in PR #92)

- Tk 8.6 dekodiert bei Bedarf ein einziges PNG-Größenband pro Figurensatz. Brett, Materialleisten und Vorschau können den begrenzten Interpreter-Cache gemeinsam nutzen. Alle 756 PNG-Kacheln entsprechen den bisherigen Pixeln. Tk 9 rendert Figuren weiter bevorzugt als SVG. [Mess- und Prüfbericht](docs/reports/2026-12-12_V05-E4-rendering-performance.md)

## Unveröffentlicht – Performance E3 (2026-12-12)

- Der Erststart hält die Navigation während der Offline-Validierung bedienbar. Die Zugprüfung erzeugt weniger Kandidaten und gibt Tk zwischen Prüfabschnitten Zeit.
- Die Startseite zeigt laufende Ressourcenprüfungen, nutzbare Ressourcen und Bereitstellungsfehler. Bei Ressourcenwechsel lädt die Startseite gezielt die betroffenen Anzeigen und Aktionen. [Mess- und Prüfbericht](docs/reports/2026-12-12_V05-E3-startup-resource-performance.md)

## Unveröffentlicht – Performance E2 (2026-12-12)

- Studienpartien werden in Glide TaskQueue geladen und validiert. Der Editor zeigt den Ladezustand mit Abbruch und baut den Variantenbaum in kurzen Tk-Schritten auf. Ein Wechsel der Auswahl verwirft den bisherigen Auftrag.
- Studienrevision, gespeicherter Knoten und Navigationsanker werden geprüft. Die Profilsperre wird erst nach Ende des Workers freigegeben. Bericht: `docs/reports/2026-12-12_V05-E2-asynchronous-study-loading.md`.

## Unveröffentlicht – Unified Appearance (2026-12-12, integriert in PR #89)

- Einstellungen: Der bisherige `AppearanceDialog` ist in die gemeinsame `SettingsView` überführt. „Erscheinungsbild…“ öffnet deren Kategorie; das Fenster zeigt Änderungen live (Theme, Akzent, Hintergrund, Radius, Schrift, Sprache, Brett, Figurenset, Animationen, Hinweise), speichert erst mit „Speichern“ und stellt bei Verwerfen, Schließen und Escape den gespeicherten Zustand wieder her. Neu: Themenfarben-Vorschau mit Signet, Figurenvorschau, Engine-Einstieg, 3D nur mit Marmorbrett (sicherer Fallback bei fehlender Marmorgrafik).
- Persistenz: gespeicherter Zustand und sichtbare Vorschau sind getrennt. Andere Speichervorgänge schreiben keine Vorschauwerte mehr, „Speichern“ persistiert auch bereits sichtbare Werte, Speicherfehler erhalten den Entwurf.
- Behoben: die Menüleiste und das Bot-Level-Menü hinterließen bei jedem Theme- bzw. Sprachwechsel Tcl-Befehle.
- `AppearanceDialog` ist nicht mehr erreichbar und bleibt als veraltetes Kompatibilitätsmodul (verwaltetes Manifest). Keine Framework-Änderung, keine Versionsanhebung. Bericht: `docs/reports/2026-12-12_V050-unified-appearance-integration.md`.

## Unveröffentlicht – Post-Merge-Integration (2026-12-12, integriert in PR #88)

- Nachträgliche Übernahme der drei nach dem Merge von PR #87 offenen Korrekturen
  (CI-F01, Testisolation/S01/S03, Dokumentation) per regulärem Merge von `main`.
- CI: Soll-Testumfang wird vor dem Lauf ermittelt und mit der Zahl gestarteter
  Tests verglichen; nie gestartete Tests ergeben Exitcode 1 (Skips unverändert über
  die Allowlist).
- Einstellungsfenster (S01): kein pauschales `unbind_all()` mehr, fremde Bindings bleiben.
- Einstellungsfenster (S01, Nachschärfung): Die Erkennung per Regulärausdruck `\d+_wheel`
  belegte keine eindeutige Eigentümerschaft. Die View registriert und entfernt jetzt
  kein globales Mausrad-Binding mehr (No-op-Hooks, nur der ScrollRouter behandelt das
  Rad); fremde Bindings, auch mit dem Methodennamen `_wheel`, bleiben unberührt.
  Zusätzliche Regressionstests (`test_p0_*`).

## Final Integration Gate PR #87 (2026-12-12, gemergt; Korrekturen erst über PR #88 in `main`)

- CI-F01: Eine Überschreitung des GUI-Gruppenbudgets (auch im letzten Test oder
  Cleanup) führt jetzt zu Exitcode 1; der Stillstands-Watchdog gilt ab der ersten
  Fixture und wird zuverlässig beendet. Regressionstests prüfen den echten Exitcode.
- Testisolation: GUI-Tests blenden lokale Offline-Bundles und Ressourcen-Variablen
  aus (`tests/tk_support.py`), damit ein gestagtes Bundle kein asynchrones
  Provisioning mehr in jede Test-App startet.
- Einstellungsfenster: ScrollRouter wird nach jedem Neuaufbau der `SettingsView`
  neu registriert, die globale Mausradbindung der View entfällt (S01); die
  Suchfeldbreite folgt der Fensterbreite (S03).

## Unveröffentlicht – Glide-Checkpoint 240d2b60, Navigation und Einstellungen (2026-12-11)

- Glide Shell 0.17.0 / Bento 0.8.0 / Glide-System V1.131.0 aus dem kanonischen
  Checkpoint 240d2b60 (Glide-Commit 3c43321b) übernommen.
- Globale Navigation über die Shell-Seitenleiste mit drei Zuständen und
  Einstellungsknopf unten; das Brett behält sein eigenes Seitenfeld
  (`Workspace.sidebar=False`), der gespeicherte Navigationszustand bleibt dabei
  unverändert ([ADR-010](docs/decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md)).
- Ein ScrollRouter je Fenster: `ui/scroll_routing.py` re-exportiert den Shell-Router.
- Neues Einstellungsfenster auf der gemeinsamen `SettingsView` mit Über, Weitere
  Projekte und Lizenzstatus (alles kostenlos, keine Sperren). „Erscheinungsbild…“
  mit Live-Vorschau bleibt im Menü.
- Bestehende Präferenzen bleiben; `nav_sidebar_state` wird einmalig aus
  `sidebar_visible`/`sidebar_narrow` abgeleitet.
- Neue GUI-Module `test_navigation_architecture` und `test_settings_window` laufen in der Gruppe `shell` der CI-GUI-Testarchitektur (Pflichtjobs unverändert 34).

## Unveröffentlicht – CI-Stabilisierung und skalierbare GUI-Gruppen (2026-12-11)

- Linux-Xvfb: gemeinsames `scripts/ci_setup_xvfb.sh` (vorhandene Pakete, signiertes Ubuntu-Archiv), GUI- und Coverage-Jobs auf `ubuntu-24.04`; Ursache war `403` der Microsoft-Paketquelle auf Ubuntu 26.04 (Lauf 48800118844).
- Native GUI-Prüfung: drei serielle Gruppen `shell`, `workflows`, `integration` statt `core`/`integration`; Pflichtjobs 34 statt 26.
- Watchdog nach Fortschritt statt pauschal 270 s: 120 s Stillstand, 600 s Gruppenbudget, 12 min Schritt-Timeout; Fortschritts- und Laufzeitdiagnose wird geflusht. Skip-Allowlist, Coverage-Floor und `Checks gate` unverändert. Siehe [Architektur](docs/development/CI_GUI_TEST_ARCHITECTURE.md).

## Unveröffentlicht – Windows Native Qualification (2026-12-11)

- Behoben: `TclError` beim Schließen durch Neuanordnung der Brett-Selektoren während des Fensterabbaus (Tk 9, Windows).
- Behoben: Startseite zeigte nach Provisionierung weiter „Engine fehlt" und „Nur Demo".
- Nativ belegt auf Windows 11: D110-Probe 3/3, interner Offline-Installer (Inno Setup 6.7.3), GUI-Suite 275/275, Performance-Phasenmessung. Siehe [Bericht](docs/reports/2026-12-11_V05-windows-native-qualification.md).

## Unveröffentlicht – Dashboard E1–E5 Folgepunkte (2026-12-10)

- „Zuletzt“ öffnet Partien, Studien, Stellungen und neu auch Repertoires über
  den gemeinsamen `LIBRARY_OPEN`-Handler mit Revisionsprüfung (ADR-008 E4).
- Hinweis bei aktiver Trainingskette bleibt nach dem Öffnen des Tagesrätsels
  lesbar (E3); Karte „Weitere Programme“ liest Namen und Logos aus dem lokalen
  Produktkatalog (E5).
- Kopfuntertitel nennt außerhalb des Bretts den Workspace (C1-7); die
  Workspace-Leiste wird unter 760 px schmal, ohne Labels abzuschneiden (C1-8).
  [Bericht](docs/reports/2026-12-10_P32-dashboard-e1-e5-folgepunkte.md).

## Unveröffentlicht – Paket E: Phasengetrennte Performance-Messung (2026-12-10)

- Neues Messwerkzeug `scripts/perf_phases.py`: Hashes, UCI-Probe, Paket-Parsen,
  Revalidierung, Indexierung, Engine-Prozesskosten, Speicher, Fenster-Sichtbarkeit,
  Dashboard-Bedienbarkeit, Tk-Latenz während der Erstbereitstellung, Wiederstart,
  Dashboard-Abfragen, große Studienbäume und Figurendarstellung, je in eigenem Prozess.
- Zuggenerierung nutzt vorab geprüfte, unveränderliche `Move`-Instanzen:
  Revalidierung von 20.000 Rätseln unter Linux 13,4 s → 9,1 s, ohne Prüfung zu entfernen.
- `StudyGame.notation()` verwendet das Ergebnis für dasselbe Spiel wieder; eine Studie mit
  9.323 Knoten öffnet unter Linux in 2,1 s statt 5,3 s. Version bleibt V.0.4.1.

## Unveröffentlicht – D110-Framework-Übernahme (2026-12-09)

- Glide Shell 0.14.0 und Bento 0.5.6 aus dem qualifizierten Glide-Main-Checkpoint übernommen.
- Der Host wartet über die Tk-Ereignisschleife auf die Rückmeldung aller Queue-Worker. SQLite und Profil-Lease bleiben bis zur tatsächlichen Beendigung offen.
- Wiederholte App-Starts räumen unerreichbare Tk-Widget-Zyklen auf dem Tk-Thread auf. Die native Offline-Probe prüft Cancellation, Wiederanlauf und SQLite-Integrität.

## Unveröffentlicht – Shutdown-Stabilität, Caching, i18n-Korrektur & Design-Reaudit (2026-12-07)

- Erststart-Shutdown-Regression (`PyEval_RestoreThread`) behoben: kooperative
  `cancel_event`-Prüfung (`PackCancelled`) beim Entpacken, Validieren und
  SQLite-Indizieren von Rätselpaketen (`pack.py`, `catalog.py`, `provisioning.py`),
  geordnetes `close(wait=True)` in `ChessApp._release_resources()` sowie saubere
  `SIGTERM`/`SIGINT`-Behandlung in `launch()`.
- `_settle_header_card()` nach Übernahme von Glide Shell `0.13.3` (`height=0`
  auf `HeaderCard._body_window`) ohne synchrones `update_idletasks()` optimiert.
- Begrenztes Caching (`@lru_cache`) für SVG-Parsing (`maxsize=16`) und
  Subsampling-Coverage (`maxsize=64`) in `brand_raster.py` ergänzt.
- DE/EN-Vertauschung von `learning.workspace.title` und `learning.puzzle_lab`
  in `i18n/catalog.py` korrigiert sowie app-weites Design-Reaudit unter
  Glide `0.13.3` / Bento `0.5.6` durchgeführt. Version bleibt V.0.4.1.

## Unveröffentlicht – P1.4-C Brett-Erfahrung und native Zugänglichkeit (2026-12-10)

- Letzter Zug plattformgleich ohne Canvas-Stipple markiert: deckende Mischfläche
  und innerer Rahmen mit mindestens 3:1 Kontrast zu hellen und dunklen Feldern in
  allen Themes und Akzenten (`theme.last_move_marker`). Vorher war die Markierung
  im Dunkelthema auf dunklen Feldern unsichtbar (1,02:1).
- Brettleiste umbricht statt abzuschneiden (B15, `flow_cells`), Tab-Reihenfolge
  bleibt erhalten; Koordinatenrand nur noch auf der Beschriftungsseite
  (`board_layout`), dadurch größere Felder bei 860 × 700, 1280 × 800, maximiert
  und im Kompaktmodus.
- Brett-Titel nennt das klassische Figurenset korrekt (`board_title_key`, neue
  DE/EN-Schlüssel). Native AX-Gegenprobe mit Tk 9.0.3 und Tk 9.1 als
  Aqua-Tk-Grenze eingeordnet; VoiceOver- und Skalierungsabnahme im Abnahmeplan
  vorbereitet. Version bleibt V.0.4.1.

## Unveröffentlicht – D2 Fachkern-Typisierung und `mypy`-CI-Gate (2026-12-07)

- Alle 48 `mypy`-Befunde in den vier Tk-freien Kernpaketen `chess/`, `game/`,
  `engines/` und `puzzles/` (38 Quelldateien) behoben, darunter
  `RulesPort`-Protokollkonformität in `to_san`/`parse_san`/`export_pgn`.
- Exakt gepinntes `mypy==2.4.1`-Gate für `python_version = "3.11"` im
  `dev`-Extra (`pyproject.toml`), im CI-Job `static-security`
  (`.github/workflows/checks.yml`) und als Pin-/Scope-Vertragstest in
  `tests/test_dev_environment.py` verankert. Version bleibt V.0.4.1.

## Unveröffentlicht – E12 Durchgängige Nutzerabläufe (F04, F07, F11, F12) (2026-12-07)

- Fehlende Übersetzungsschlüssel `learning.proof.repertoire` und
  `learning.proof.curated` (DE/EN) ergänzt, die beim Start von Repertoire-
  und kuratiertem Endspieltraining in `_refresh_puzzle()` bisher zu einem
  `KeyError` führten.
- `_start_editor_game()` schaltet beim Start einer Partie aus Endspielwerkstatt
  oder Stellungseditor jetzt auf die Brettansicht (`show_board()`) um;
  `EndgameLabDialog._add_to_study()` zerstört eingebettete Workspace-Rahmen
  nicht mehr vorzeitig (`if not self.embedded`).
- Dauerhafte End-to-End-Regressionstests für F04, F07, F11 und F12 über die
  produktive `ChessApp` und App-Neustarts hinweg in
  `tests/test_e12_workflows.py` ergänzt (`GUI_GROUPS["integration"]`).
  Version bleibt V.0.4.1.

## Unveröffentlicht – Global Spacing, Alignment & Bento Design Compliance (2026-12-07)

- D112 `HeaderCard`-Doppelpadding beseitigt (`HeaderCard` trägt durchgängig
  das kanonische Karten-Padding `card_padding_x=18` × `card_padding_y=15`
  aus `BentoTokens` einmalig, auch im Kompaktmodus; `header_frame` auf
  `padx=0, pady=0`).
- `bento_context()` übergibt den aktiven Host-Eckenradius (`card_radius`) an
  `BentoTokens`, sodass `HeaderCard`, `BentoCard`, `RoundedSurfaceCard` und
  `PortfolioView` über alle vier Radiusstufen synchron bleiben.
- Einheitliche Außenflucht (`WORKSPACE_MARGIN = BentoTokens().gap_default = 12`)
  für `ChessHome` (Headline bündig 0 px zu Bento-Karten),
  `ConnectedLearningWorkspace` und `AnalysisStudio`.
- Dauerhafte automatisierte Geometrie-Regressionstests in
  `tests/test_spacing_design_compliance.py` (in CI-GUI-Gruppe `core`
  registriert). Version bleibt V.0.4.1.

## Unveröffentlicht – Paket E: Performance-Baseline und Erststart-Optimierung (2026-12-07)

- Reproduzierbare Performance-Baseline mit realem Stockfish 19, NNUE und
  20.000 Lichess-Rätseln erstellt (`scripts/perf_baseline.py`).
- Erststart-Validierung des 20.000er-Rätselkatalogs durch allokationsfreie
  Königssicherheitsprüfung (`_leaves_king_in_check`), strahlenbasiertes
  `is_square_attacked` und `has_legal_move` von 38,9 s auf 10,5–11,0 s
  (3,55–3,71× schneller) verkürzt — ohne jede Abschwächung von Hash-, Regel-
  oder Integritätsprüfungen. Version bleibt V.0.4.1.

## Unveröffentlicht – Dashboard-Finalisierung E1–E5 (2026-12-07)

- Dashboard-Headline nutzt *Manufacturing Consent Regular* als reine
  SVG-Pfad-Outlines (`home-headline-de.svg`, `home-headline-en.svg`, OFL-1.1,
  kein Font-Binary in der App) in der jeweiligen Theme-Farbe `text_primary`
  für Light/Dark, DE/EN und 100–200 % Skalierung ohne Abschneiden (E1).
- Fehlende Regressionstests für E2 (keine Katalogwertung auf „Rätsel des
  Tages“), E3 (Neustart, Katalog-Update, unveränderte aktive Trainingskette)
  und E5 (kompakte Katalogkarte offline ohne Netzwerk) ergänzt.
- Separater `DashboardDialog` nach dokumentierter Funktionsparitätsmatrix
  entfernt und in `retired_duplicates` des Integrationsmanifests erfasst
  (E4). Version bleibt V.0.4.1.

## Unveröffentlicht – Kollisionssichere Datenbank-Recovery (2026-12-07)

- Eine beschädigte Datenbank überschreibt bei gleichem Zeitstempel keine
  frühere Quarantäne samt WAL mehr. Hauptdatei, `-journal`, `-wal` und
  `-shm` werden als Gruppe mit exklusiv reservierten Namen gesichert, wie
  vor der Prüfung vorgefunden. Verwaiste Begleitdateien einer
  unterbrochenen Recovery werden vor dem nächsten Start gesichert statt
  von SQLite gelöscht. Migrations- und Restore-Sicherungen sind ebenfalls
  kollisionsfrei. Datenformat unverändert, Version bleibt V.0.4.1.

## Unveröffentlicht – Owner-Entscheidungen E1–E5 und Q-025 (2026-12-07)

- ADR-008 hält die Dashboard-Entscheidungen E1–E5 fest (Manufacturing-
  Consent-Headline, keine Katalogwertung auf dem Tagesrätsel, Auswahl nach
  lokalem Datum, `DashboardDialog` erst nach Funktionsparität entfernen,
  kompakte Katalogkarte) und führt Freigabe, Umsetzung, Prüfung, Integration
  und Abnahmen getrennt.
- ADR-009 entscheidet Q-025: ein Git-Klon je Rechner, GitHub kanonisch,
  gemeinsames OneDrive-`.git` erst nach geprüfter Sicherung stilllegen,
  OneDrive bleibt vollständiger Projektbestand. Migration noch nicht erfolgt.
- Statusmodell, Register, Designverträge, Agentenanweisungen, Abnahmeplan,
  Roadmap und Skills verweisen auf die ADRs. Keine Codeänderung; Version
  bleibt 0.4.1.

## Unveröffentlicht – P3.2 Startseite: Product Experience (2026-12-06, PROPOSED)

- Startseite in `ui/home.py`, Tk-freie Projektionen in
  `application/home_dashboard.py`. Reihenfolge Weitermachen → Heute neu →
  Dranbleiben → Wiederfinden → Entdecken.
- Neu: Wiederaufnahme-Zeile der laufenden Partie, Atlas-Route der aktiven
  Kette mit „Kette fortsetzen“ und „Wiederholen (n)“, Aktivitätskalender über
  12 Wochen, Zuletzt-Liste (Partien, Analysen, Studien, Stellungen),
  letzte Analyse, Karte Endspielwerkstatt. Nur lokale Daten, keine
  Wertungszahl, keine Serien.
- Gerätestatus: Engine nur nach erfolgreichem UCI-Probe „Bereit“, sonst
  „Ungeprüft“, „Prüfung …“, „Fehler“ oder „Fehlt“; Demo-Paket als „Nur Demo“.
- Kopfband bricht in schmalen Fenstern um; Kurzlabel „Eröffnungswerkstatt“
  in der Leiste, alle Navigationslabels folgen dem Sprachwechsel.
  Version bleibt 0.4.1.

## Unveröffentlicht – V0.5.0-A: Installer-Pflicht und Bundle-Recovery (2026-12-06, IMPLEMENTED)

- `packaging/build_native.py --require-installer`: Fehlt Inno Setup (ISCC),
  bricht der Windows-Build vor dem PyInstaller-Lauf ab, statt still ein ZIP
  zu liefern. Der Windows-Job der nativen CI setzt die Option; lokale Builds
  behalten den ZIP-Rückfall, `--no-installer` bleibt unverändert.
- `scripts/stage_offline_bundle.py`: Scheitert der abschließende
  Verzeichniswechsel, wird das bisherige Bundle wiederhergestellt; ein
  fehlgeschlagenes Aufräumen der Sicherung macht einen gelungenen Austausch
  nicht mehr zum Fehler. Ein nach gescheiterter Wiederherstellung allein
  verbliebenes `.previous` wird von keinem Folgelauf gelöscht.
- Beide Codex-Folgekorrekturen waren auf dem Mac und in OneDrive nicht als
  Datei auffindbar und wurden daher mit Regressionstests neu umgesetzt.

## Unveröffentlicht – Kollisionssichere Settings-Quarantäne (2026-12-06)

- Eine defekte `settings.json` überschreibt bei gleichem Zeitstempel keine
  frühere Quarantänekopie mehr (POSIX) und bleibt nicht mehr liegen
  (Windows). Namen werden exklusiv reserviert, bei Belegung folgen `-1`,
  `-2` …; Datenformat und Warnungsvertrag bleiben. Version bleibt V.0.4.1.

## Unveröffentlicht – Tk-9-Kompatibilität der Combobox-Auswahl (2026-12-06)

- Python 3.11/3.12 mit Tk 9 warf `TclError`, sobald eine `ttk.Combobox`
  keine Auswahl hatte (Rätselfilter, Bibliotheksauswahl, Analysevarianten).
  Alle Lesestellen nutzen jetzt `ui/tk_compat.py`; drei Stellen, die bei
  fehlender Auswahl still das letzte Element gewählt hätten, sind abgesichert.
- Neuer CI-Job `gui-linux-tk9` prüft Python 3.11/3.12 mit Tk 9. Vertrag:
  `docs/development/TK9_COMPATIBILITY.md`. Version bleibt V.0.4.1.

## Unveröffentlicht – D1 Ruff-Lint-Gate (2026-12-06, PROPOSED)

- CI-Pflichtschritt `ruff check .` mit engem Regelumfang `F` + `E9`;
  Konfiguration in `pyproject.toml`, verwaltete Glide-Kopien ausgenommen.
- `ruff==0.17.6` im `dev`-Extra, exakt gleich dem CI-Pin (Vertragstest).
- 98 Befunde behoben: ungenutzte Importe und Variablen, doppelte Importe
  (Audit A05), fragile `del`-/Lambda-Bindung in zwei Skripten; eine
  dokumentierte Ausnahme (Tk-Rückruf in `pump_until`). Kein
  Formatierungslauf, keine Verhaltensänderung. Version bleibt 0.4.1.
- Upstream-Befund an Glide: toter Umfärbe-Code in `glide_bento/card.py`.

## Unveröffentlicht – Startseiten-Prototyp nach Dashboard-Konzept (2026-12-05, PROPOSED)

- Neue Karten „Rätsel des Tages“ (`daily_puzzle`) und „Auf diesem Gerät“
  (`device`). Das Tagesrätsel wird Tk-frei in
  `application/daily_puzzle.py` deterministisch aus Datum und Pack-ID gewählt
  (SHA-256, ohne Netz und ohne neues Speicherformat); gelöst/Wiederholung
  kommt aus den vorhandenen Trainings-IDs.
- Kartentitel bleiben nach Sprach- oder Themenwechsel über dem Inhalt
  (Bento 0.5.2 packt einen ersetzten Kopf ans Ende; hostseitig korrigiert).
- Kartentexte umbrechen an der tatsächlichen Spaltenbreite statt fester 560 px.
- Hero-Copy nennt die mitgelieferte Engine; „Engine prüfen“ nur noch als
  Fehlerzustand. Vertrauenszeile „Offline · Ohne Konto · Ohne Telemetrie“,
  Engine-Hinweis nur bei geprüfter Engine. Version bleibt V.0.4.1.

## Unveröffentlicht – P1.3 Glide-Angleichung Shell 0.13.0 / Bento 0.5.2 (2026-12-05)

- Shell 0.13.0 und Bento 0.5.2 aus dem eingefrorenen Framework-Checkpoint
  `b5474990c630` (Glide-Commit `287a3a14afa7`, Glide-System V1.116) mit dem
  Checkpoint-Übernahmewerkzeug und externer Sicherung übernommen; kein
  manueller Patch in den verwalteten Paketen. Schnittstellenvergleich gegen
  den alten Pin: nur hinzugefügte Namen (`HeaderCard`, `SpellCheckController`).
- Kopfbereich nutzt `glide_shell.controls.HeaderCard`; Logo, Titel und
  Kopfaktionen bleiben Chess-&-Chains-Inhalt. Hostseitiger Ausgleich für die
  feste Body-Höhe der HeaderCard, als D110-Rückmeldung an Glide erfasst.
- Integrationsmanifest, Prüfer, SBOM, Designvertrag, Skills (`.agents`/
  `.claude` gespiegelt), Architektur-, Produkt- und Handover-Dokumente auf
  den neuen Pin und die Glide-Quellen von `287a3a14afa7` gezogen.
- Linkprüfung behandelt die verwaltete Bento-Kopie wie die Shell-Kopie.
  Version bleibt V.0.4.1.

## Unveröffentlicht – Agentenunabhängige Entwicklungsumgebung (2026-12-05)

- `docs/development/DEVELOPMENT_SETUP.md`: kanonische Einrichtung für macOS
  und Windows (Klon außerhalb von Sync-Ordnern, `.venv`, Tests, Offline-
  Ressourcen, native Builds, Fehlerbilder).
- `scripts/dev_environment.py check|setup`: Diagnose und reproduzierbare
  `.venv` mit `pip install -e .[dev]`; verweigert Klone in OneDrive, iCloud,
  Dropbox und Google Drive.
- `pyproject.toml`: Extra `dev` mit `pytest>=8.4,<10`, gleich dem CI-Pin;
  ein Test hält beide Angaben synchron. Die Laufzeit bleibt ohne
  Drittabhängigkeiten.
- Einstieg, Agentenregeln, Copilot-Anweisungen, Handover und Roadmap auf den
  Stand nach PR #48 und #51–#54 gebracht.

## Unveröffentlicht – Paket 3.4 Offline-Erststart (2026-12-05)

- Neues Tk-freies Modul `resources/bundled.py`: findet das mitgelieferte
  Offline-Bundle (`OFFLINE_RESOURCES_MANIFEST.json`) programmrelativ im
  PyInstaller-Paket, im macOS-App-Bundle (`Contents/Resources/offline`), in
  der Windows-Installation oder im Quellstart unter
  `build/offline-bundle/<plattform>`; Override über
  `CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR`. Nie arbeitsverzeichnis-, Cloud- oder
  privatpfadabhängig.
- Neue CLI-Option `--offline-check`: prüft das gefundene Bundle ohne Fenster
  und ohne Profilzugriff (Hashes, UCI-Bereitschaft, 20.000er-Katalog; JSON,
  Exitcode 0/2). `--headless-check` meldet den Bundle-Status statt fest
  „no engine bundled“.
- Neues Modul `resources/provisioning.py`: registriert beim Start Stockfish 19
  mit NNUE (`EvalFile`), akzeptiert es nur bei passendem Binary- und
  NNUE-SHA-256, installiert `lichess-core-20k` ins Profil bzw. veröffentlicht
  eine kompatible neue Revision. Idempotent, behält explizit gewählte
  Fremd-Engines und eigene Pakete, ersetzt veraltete Registrierungen nach
  Verschieben oder Upgrade. Keine Mock-Ersatz-Engine, keine Downloads.
- Die App provisioniert im Hintergrund und meldet fehlende oder beschädigte
  Ressourcen; im Produktpaket entfällt die Mock-Schaltfläche.
- Der OneDrive-Laufzeitzeiger `external_onedrive_path` im `ResourceManager`
  wurde entfernt; der Manager kennt stattdessen das Bundle.
- Neues Werkzeug `scripts/stage_offline_bundle.py` erzeugt das
  Plattform-Bundle aus den geprüften, gepinnten Build-Eingaben.
- 19 neue Tests (`tests/test_offline_bundle.py`, `OfflineBundleUiTests`).
  Version bleibt V.0.4.1.

## Unveröffentlicht – Paket 4.1 Native Builds (2026-12-05)

- `packaging/build_native.py`: PyInstaller-Einordner für macOS (App, ad-hoc
  signiert, DMG), Windows x64 (Inno Setup, sonst ZIP) und Linux (nur
  Entwicklung). Bettet das Offline-Bundle aus Paket 3.4 programmrelativ ein,
  prüft Paketdaten per SHA-256, startet die eingefrorene App mit isoliertem
  Profil und schreibt eine Quittung. Keine Cross-Builds, keine Uploads.
- `packaging/windows/chess-and-chains.iss`: stabiler AppId, per Benutzer ohne
  Adminrechte oder per Maschine, Upgrade ersetzt `offline/`, Profil bleibt.
- `packaging/license_notices.py` (aus STEPS portiert) sammelt Python-, Tcl/Tk-,
  PyInstaller- und Projektlizenzen; `native-build-requirements.txt` pinnt die
  Toolchain (PyInstaller 6.22.3 wie STEPS).
- Workflow `native-builds.yml` baut macOS arm64 und Windows x64 ohne
  Offline-Bundle und lädt nur Quittungen hoch.

## V.0.4.1 – Unveröffentlichte konsolidierte Patchfassung (2026-12-04)

- The offline-resource verifier keeps all six manifest-pinned build inputs
  strict and explicitly validates the checksum entries for the local manifest
  and historical app-source archive without promoting them to distribution
  resources.
- Added checksum-path, digest, duplicate, missing-entry, unexpected-entry,
  environment-path and local-only archive regressions.
- Consolidated the agent handover and the owner-led human acceptance checklist.
  Central OneDrive availability and synchronization remain unverified from
  this isolated worktree.
- PRs #44 and #45 are integrated. Main commit
  `8b4ae29932b7aa07111d099b99225ae1d2f3d700` passed all 20 CI jobs. This
  patch aligns the runtime/package and canonical documentation versions; it
  does not add product behavior, change data formats or authorize a release.

## Unveröffentlicht – Offline-Komplettpaket (2026-12-02)

- Die Owner-Entscheidung zum vollständigen Offline-Installer mit Stockfish 19,
  NNUE, 20.000 Lichess-Rätseln und Originalassets in ADRs und Produktverträgen
  verankert.
- Gepinnte Build-Ressourcen mit SHA-256 und lokalem Integritätsprüfer erfasst.
  GitHub Release Assets sind als Ressourcenablage vorgesehen.
- Die sechs lokalen Build-Eingaben und alle 20.000 Rätsel erneut geprüft.
  Stockfish 19 lädt auf macOS arm64 die separate NNUE-Datei.
  [Lokaler Prüfnachweis](docs/reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md)

## Unveröffentlicht – E12 Opening, Endgame & Position Studios (2026-12-02)

- Added first-class WorkspaceHost views for Opening Lab, Endgame Lab and saved
  positions, reusing the existing Explorer, repertoire, endgame-evidence and
  PositionEditor contracts.
- Opening and endgame handoffs now retain WorkspaceHost context; endgame
  positions from the editor are inspected without changing the source position.
- Added a saved-position workspace list that opens the existing editor for
  create, import, validation, save, play, analysis, study and exercise actions.
- Added local Opening source filtering and study/game opening, visible repertoire
  priorities with reorder controls, and a direct route from saved repertoire
  exercises into the existing Connected Learning checkpoint.
- Added Endgame topic filters and explicit rule-proof, curated-goal and
  unproven-practice labels; no tablebase or theoretical result is inferred from
  an engine estimate.
- Added focused regressions for study-source handoff, repertoire priority and
  training checkpoint creation, endgame themes/evidence and DE/EN labels.
- Native visual/accessibility and cross-platform acceptance remain open; see
  the [E12 final studio integration report](docs/reports/2026-12-02_E12-final-studio-integration.md).

## Unveröffentlicht – E12-B Integrated Study Editor (2026-12-02)

- Embedded the existing study editor in the Study Workspace with a synchronized
  board, interactive variation tree, legal branch editing, comments and board
  annotations; retained the existing CAS-backed study storage.
- Added selected-position handoff to Analysis Studio with study/game/node and
  revision provenance, plus a validated study-position exercise flow into
  Connected Learning.
- Added integration coverage for the embedded editor, variant/board
  synchronization, analysis return navigation, live-game isolation and the
  study-to-learning journey.
- Final local regression: 625 tests passed. Native visual/accessibility review
  and cross-platform validation remain open; see the
  [E12-B report](docs/reports/2026-12-02_E12B-integrated-study-editor.md).

## Unveröffentlicht – E12-A Study Workspace (2026-12-02)

- Added a dedicated Study Workspace route with a searchable local study list,
  favorite/archive filters, selection details, and keyboard/double-click opening.
- Connected the workspace to the existing study/variation editor, opening and
  repertoire lab, Analysis Studio, Connected Learning, Endgame Lab and Position
  Editor without duplicating domain logic or changing stored data.
- Added German and English interface copy and focused GUI/navigation coverage.
- Local regression: 622 tests passed; the Glide self-tests and foundation
  checks passed. Native visual acceptance and cross-platform validation remain
  open.

## Unveröffentlicht – E11 Local Chess Coach (2026-12-01)

- Optionaler Loopback-only-Provider für LM Studio mit expliziter Aktivierung, Modellabruf und lokalem Setup.
- Strikte JSON-/Zug-/Engine-/Schema-Validierung; ungültige Antworten werden verworfen und deterministische Fakten bleiben nutzbar.
- Coach-Inspector im Analysis Studio mit Stellungsbindung, TaskQueue, Stale-Result-Verwerfung und deutscher/englischer Ausgabe.
- Sicherer Puzzle-Lösungsdialog nach Solve/Reveal mit geprüfter Lösungslinie und offline Knowledge-Facts; keine KI-Spoiler vor dem Abschluss.
- Begrenzter 32-Einträge-Sitzungscache; kein automatischer Provideraufruf bei deaktiviertem Coach.
- Lokale Gesamtsuite: 620 Tests bestanden. Reales LM-Studio-Modell, Remote-CI und native Plattformabnahme bleiben offen.

## Unveröffentlicht – E10 Analysis Studio (2026-12-01)

- Analysis Workspace als produktiver Glide-Arbeitsbereich für gespeicherte und aktive Partien.
- Synchronisiertes Analysebrett, Zugliste, Engine-Inspector, Critical-Moment-Liste und Bewertungsverlauf.
- Varianten können ohne Änderung der Originalpartie auf dem Brett vorgeschaut werden.
- Bestehende Analyseberichte, MultiPV-, Cache-, Kandidaten- und Connected-Learning-Verträge werden wiederverwendet.
- 610 lokale Regressionstests bestehen; Remote-CI, native Sicht-/Screenreaderprüfung und reale Engine-Abnahme bleiben offen.

## Unveröffentlicht – E09 Connected Learning (2026-12-01)

- Erklärungsausgaben in der Analyse laufen über den kanonischen Glide-`TaskQueue`; parallele Anfragen werden verhindert und Dialogschließung beendet die Lieferung.
- Ein produktiver Training-Workspace zeigt fällige Wiederholungen, persönliche Übungen, aktive Ketten, gelöste Aufgaben und Schwachpunkte aus lokalen Daten.
- `NavigationState`, `WorkspaceHost` und bestehende Application-Commands erhalten einen gemeinsam verwendeten Training-Arbeitsbereich ohne Ersatz laufender Spielzustände.
- Bestehende personalisierte Übungen, Ketten-Checkpoints und Puzzle-Lab-Pfade bleiben erhalten. 609 lokale Tests bestehen; Remote-CI und native Screenreader-/Brettsichtprüfung bleiben separat offen.

## Unveröffentlicht – Produktstartseite E08 (2026-12-01)

- Startseite als hierarchisierte Bento-Komposition mit prominentem Bot-Einstieg, aktueller nicht-interaktiver Brettvorschau und funktionalen Karten für Training, Analyse, Bibliothek, Eröffnungen, Fortschritt und Softwarekatalog.
- E08-B stärkt die persönliche Blickführung mit größerer Überschrift, zustandsbezogener Hero-Einleitung, kompakteren Aktionszeilen und breiten-/schmalen Brettvorschauproportionen.
- Die Hero-Einleitung unterscheidet aktive Partie, bereite Engine und fehlende Engine anhand bestehender lokaler Daten; keine erfundenen Fortschrittswerte.
- Bot-Aktion setzt eine konfigurierte lokale Engine voraus; andernfalls führt sie in den vorhandenen Einrichtungsdialog. Aktive Partien bleiben über „Fortsetzen“ erreichbar und werden nicht ersetzt.
- Startseitenkennzahlen und Lernfortschritt verwenden die bestehende Tk-freie `DashboardView`-Projektion; leere Profile zeigen Einstiegshinweise statt Nullstatistiken.
- Deutsche und englische Texte sowie responsive, Theme- und Locale-Regressionstests ergänzt. Framework-Kopien und Datenformate unverändert.

## V.0.4.0 – Unveröffentlichter E07-B-Integrationsstand

- Die reguläre Startseite nutzt Glide Bento. Der Arbeitsbereich wechselt zwischen Startseite und aktivem Brett.
- Die lokale Softwareübersicht zeigt Glide, STEPS und Chess & Chains mit Originalmarken und zweisprachigen Beschreibungen.
- Shell 0.12.0 und Bento 0.5.1 stammen aus dem gemeinsamen E07-Checkpoint (inkl. Python-3.11-Kompatibilitätskorrektur in `glide_bento`).
- Framework-Integrität, Lieferdaten und der SHAYE-Release-Entwurf haben überprüfbare lokale Einstiege.

## Unveröffentlicht – Masterprogramm II (2026-11-30)

- Formatiere Repertoire-PGN mit kurzen Zugtextzeilen und standardnah platziertem Metadatenhinweis. Prüfe den vollständigen Variantenbaum mit zwei externen Lesern.
- Melde eine fehlgeschlagene Journalbereinigung nach dem Restore als Finalisierungsfehler. Leite Fehler beim Lesen stark verschachtelter Journale an die Wiederherstellungsanzeige weiter.
- Erfasse spielgleiche Puzzle-Duplikate bei unterschiedlichen FEN-Zählern sowie widersprüchliche Matt-Distanztags außerhalb des Suchbudgets.
- Akzeptiere einen alternativen legalen Schlussmattzug in regelbewiesenen persönlichen Aufgaben. Prüfe markierte mehrzügige Mattaufgaben optional mit dem lokalen Qualitätsaudit.
- Erhalte gemeinsame Repertoire-Fortsetzungen nach Transpositionen und bevorzuge priorisierte Varianten an der Exportgrenze.
- Stelle nach einem Restore-Fehler die ursprüngliche Einstellungsdatei bytegenau wieder her und melde eine fehlgeschlagene Finalisierung nach dem Commitmarker zutreffend.
- Suche direkte Mattzeugen vor tieferen Suchzweigen. Akzeptiere führende UTF-8-BOMs und PGN-Escapezeilen auch beim Import von Hauptvarianten.
- Beende UCI-Prozesse nach Bereitschaftsfehlern und halte gültige Analysecache-Treffer auch bei konkurrierenden Schreibern verfügbar.
- Beende zeitgefilterte Archivseiten nach dem letzten angeforderten Treffer. Der lokale 10.000-Partien-Test prüft Seiteninhalt sowie Backup und Restore.
- Exportiere Repertoire-Nebenlinien als spielbare PGN-Varianten in der Reihenfolge ihrer Zugprioritäten, auch bei Anführungszeichen im Titel. Verwirf Umwandlungsauswahlen nach Wechsel der Partie oder Aufgabe.
- Liefere Lizenzhinweise in sdist und Wheel aus. Ergänze unabhängigen Regelvergleich, Socket-Smoke und Entwicklungsnachweise im [Masterbericht](docs/reports/2026-11-30_W00-W12-masterprogramm-ii.md).

## Unveröffentlicht – Regelkern und Integrationsvorbereitung (2026-11-30)

- Remisvereinbarungen erst nach einem gespielten Zug je Farbe. Aufgaben enden remis, wenn der Regelkern gegnerisches Matt ausschließt. Historische SQLite-Ergebnisse und rückgängig gemachte Endaktionen bleiben wiederherstellbar.
- Partie- und Studien-PGN prüfen Variante und SetUp/FEN gemeinsam. JSON-Einstellungen werden auf das bestehende 128-KiB-Backuplimit begrenzt und bei Dekodierfehlern im Original erhalten.
- Weniger redundante Prüfungen bei Zugverarbeitung und Perft. Referenzprüfungen für Anfangsstellung und Kiwipete ergänzt.
- Integrationsstand und Migrationsreihenfolge in der [Glide-Übergabe](docs/architecture/GLIDE_ECOSYSTEM_HANDOVER.md) aktualisiert.

## Unveröffentlicht – Pre-Glide Product Integrity Gate VII+ (2026-11-29)

- **Defektbehebungen (`PI-01`–`PI-07`):**
  - `PI-01`: `ui/app.py` `_open_position_editor()` nutzt gültiges `OpenIntent.EDIT_COPY` statt nicht existierendem `OpenIntent.EDIT` und übernimmt `SavedPosition` vollständig.
  - `PI-02`: `UnifiedLibraryDialog._open_selected()` übergibt gespeicherte Positionen (`SavedPosition`), `study_id` und `repertoire_id` verbindlich an Editor, `StudyDialog` und `OpeningLabDialog`.
  - `PI-03`: `ChessApp._build_command_bus()` registriert alle 32 `CommandId`-Werte mit `AvailabilityChecker`, `NEEDS_CONFIRMATION` und `BLOCKED`-Rückgaben bei Abbruch/Fehlschlag.
  - `PI-04`: `NavigationState` kehrt nach Schließen modaler Dialoge per `back()` zurück und invalidiert gelöschte Studien/Repertoires über `invalidate_entity()`.
  - `PI-05`: Grafischer Brettannotations-Workflow in `BoardCanvas` und `StudyDialog` (Rechtsklick/Drag, Mark-Modus, Farbwähler `G/R/Y/B`, Entfernen/Clear, gedrehtes Brett, Tastaturalternative, PGN-Roundtrip).
  - `PI-06`: Connected-Learning-UI-Integration für Ketten-Voraussetzungen (`chain_eligibility`), Abbruch (`abort_training_session`), Neustart, Kohorten (`cohort_weakness_profile`) sowie Zeitraum-/Quellenfilter (`compare_custom_periods`, `summarize_chain_outcomes`).
  - `PI-07`: `scripts/verify_application_integration.py --strict` prüft Stockfish 19 und `lichess-core-20k` verbindlich ohne stille Skips und weist alle 16 Szenarien einzeln aus; `scripts/verify_user_journeys.py` prüft 16 übergreifende Benutzerreisen (`UJ01`–`UJ16`) offline.
- **Dokumentations- & QA-Konsolidierung:** `docs/qa/PRODUCT_INTEGRITY_MATRIX.md` (103 Einzelkriterien), `docs/qa/PRODUCT_WORKFLOW_ACCEPTANCE.md` (`UJ01`–`UJ16`) und `docs/reports/2026-11-29_VII-plus-product-integrity.md`.

## Unveröffentlicht – Application Integration & Functional Completion (2026-11-29)

- Einheitliche Tk-freie Anwendungsschicht (`F25.1`–`F25.7`): `application/{errors,commands,viewmodels,navigation,library}.py`, `UnifiedLibraryDialog` und verifizierte Bento-DTO-Verträge (`BentoPointData`, `build_position_summary`).
- Connected-Learning-Abschluss (`V-R1`–`V-R5`): SQLite-V15-Migration (`training_session_outcomes`), DAG-Voraussetzungsprüfung (`chain_eligibility`), expliziter Abbruch (`abort_training_session`), Rating-/Quellkohorten (`cohort_weakness_profile`) und benutzerdefinierte Zeitraumvergleiche.
- Study- & Regelhärtung (`VI-R1`–`VI-R2`, `CORE-R`): `[%cal]`/`[%csl]`-Brettmarkierungen in `BoardCanvas` und `StudyDialog`, `StudyRepository.search_games` sowie Edge-Case-Tests für Regeln und `GameClock`.
- Qualitätssicherung (`F26.1`–`F26.6`): V1–V15-Migrations- und Fault-Injection-Tests, deterministisches GUI-Sharding (`ci_tests.py gui --group core|integration`), 16 Offline-E2E-Prüfungen (`E2E-VII01`–`VII16`) sowie `PRODUCT_ACCEPTANCE_MATRIX.md` und `GLIDE_ECOSYSTEM_HANDOVER.md`.

## Unveröffentlicht – Study & Position Tools (2026-11-29)

- Visueller Positionseditor (`F22.1`–`F22.3`) mit getrenntem Entwurfsstatus, vollständiger FEN-Prüfung, lokalem Undo/Redo und Übergabe an Spiel, Analyse, Studie, Endspielwerkstatt und persönliche Übungen.
- Mehrpartien-PGN-Studien (`F23.1`–`F23.5`) mit verschachtelten Varianten, Kommentaren, NAGs, Uhrannotationen, SQLite-V13-Bibliothek, CAS-Revision, knotenspezifischer Engine-Analyse und PV-Übernahme.
- Lokaler Opening Explorer (`F24.1`), persönliches Eröffnungsrepertoire (`F24.2`, SQLite V14) mit Transpositionen und Zyklusschutz, Endgame Lab (`F24.3`) mit getrennten Evidenzstufen sowie gemischte Connected-Learning-Ketten (`F24.4`).
- Typisierte Application-DTOs (`application/study_tools.py`) und aktualisierte Bento-Readiness ohne Framework-Migration.

## Unveröffentlicht – Connected Learning

- Persönliche Übungen aus Analysepositionen mit mehreren Lösungen offline spielen.
- Gemischte, persönliche und kuratierte Ketten speichern, fortsetzen und anhand von Fälligkeit und Themen priorisieren.
- Lokale Erstversuche, Wiederholungen, Themen und Verlauf auswerten.
- SQLite v9 bis v11 ergänzt Übungen, Kettendefinitionen und historische Versuchsdaten. Profilsicherungen enthalten diese Daten.

## Unveröffentlicht – Engine- und Analyseintegration (2026-11-28)

- Persistente UCI-Registry mit lokaler Freigabe, Binär- und Ressourcenprüfung vor dem Start sowie historischer Konfigurationsreferenz.
- Sitzungsphasen, getrennte Konfliktkopien, bestätigte Engine-Wechsel und Wiederherstellung unterbrochener Profilimporte.
- PGN-Uhrannotationen, getrennte aktive und explizite Pausenzeiten, Favoriten und Tags in der Bibliothek.
- Headless-Benchmark, persistenter Analyse-Cache und Vergleiche kritischer Momente aus derselben Stellung.
- SQLite v8 bewahrt eigenständige, regelvalidierte Analyse-Trainingskandidaten nach dem Löschen ihrer Quellen.

## Unveröffentlicht – Sitzung, Uhr, Analyse und Training (2026-11-27)

- Lokale Partien samt Undo/Redo und konfigurierbarer Fischer-Uhr automatisch sichern und fortsetzen. Beweisbare Ergebnisse nach Zeitablauf automatisch werten.
- Konfigurierte UCI-Engines prüfen und Stellungen oder Bibliothekspartien analysieren.
- Validierte Trainingsstellungen aus der Analyse speichern und fällige Puzzle-Wiederholungen anzeigen.
- SQLite-Schema v5 speichert vollständige Bibliotheksanalysen und die fortsetzbare Matt-Trainingskette. Die Rücksicherung prüft Berichte, Sitzungen und Fortschritt.
- Streaming für lokale Rätselpakete und automatische CI-Zuordnung einschließlich Figurensatztests ergänzen.

[Funktionsumfang und Prüfnachweise](docs/roadmap/FUNCTIONAL_CORE.md)

## Unveröffentlicht – Logo-Integration der drei Inhaber-Master (2026-11-26)

Aktiv sind die Master **V.2** des Inhabers (26.11.2026); V.1 (25.11.2026) liegt in `design/01_Logo/Archiv/Chess-&-Chains_V.1_2026-11-25/`. Keine Versionserhöhung. Vertrag: [`design/01_Logo/README.md`](design/01_Logo/README.md) · Bericht: [`docs/reports/2026-11-26_logo-integration.md`](docs/reports/2026-11-26_logo-integration.md).

- **Logo 01 (In-App-Signet):** ersetzt das orthogonale Connected-System-Signet in Kopfzeile und Themenfarben-Vorschau des Einstellungsdialogs. Beide Kettenglieder in der Themenrolle `view_title`, Trennbänder als transparente Aussparungen, Höhe = Versalhöhe Titel bis Grundlinie Unterzeile.
- **Logo 02 (Markenemblem):** vollfarbig im Info-Dialog.
- **Logo 03 (App-Symbol):** Fenster, Dialoge, Taskleiste/Alt-Tab (ICO), macOS-Dock und `.app`-Bundle (ICNS), README-Kopf, Social Preview, Favicon-Satz, Linux-`.desktop`-Vorlage.
- **`ui/brand_raster.py`:** Standardbibliotheks-SVG-Rasterer für die Master (Matrix-Transformationen, kubische Pfade, `evenodd`, Konturen, Erase), mit Sicherheitsprüfung; ersetzt den alten M/Q/V/H-Linienparser und die Pillow-Abhängigkeit des Dock-Icons.
- **`scripts/build_brand_assets.py`:** erzeugt 41 Ressourcen und das Herkunftsmanifest; `--check` vergleicht Pixel und läuft in der CI.
- **README.md / README.de.md:** zentrierter Markenkopf mit Logo 03, Claim, Badges, Navigation und echten Screenshots.
- **Tests:** `tests/test_brand_assets.py` (27 Tests inkl. Negativfälle), GUI-Test für Logo-Rollen über alle Themes und Themenfarben.
- **Asset-Register:** 5 Logo-Zeilen aktualisiert, 25 ergänzt (inkl. Archiv V.1). Figurensätze, Figurentests und Schachlogik unverändert.

## V.0.3.0 – Drei-Figurenset-Registry (Original V.03 / Draufsicht V.04 / Klassisch V.05) (2026-11-25)

### P0 – Figurenset-Registry (`ui/pieces.py`)
- **`PieceSetInfo`-Dataclass**: Stabile interne ID, Asset-Version, deutsche/englische Bezeichnung, Asset-Pfad, Perspektive, Herkunftsreferenz.
- **Drei eingetragene Sets**: `original` (V.03, Vorderansicht), `top` (V.04, Draufsicht), `classic` (V.05, Vorderansicht / klassische Silhouetten).
- **`get_piece_set(id)` / `list_piece_sets()`**: Zentrales Lookup; unbekannte IDs fallen sicher auf `original` zurück.
- **`OwnerSvgPieces`**: Akzeptiert `piece_set`-Kwarg neben dem bisherigen `top_view`-Argument; exposes `.piece_set` Property und `.set_piece_set()`.
- **V.03 als Standardfigurenset** für Neuinstallationen; `DEFAULT_PIECE_SET = "original"`.

### P0 – SVG-Asset-Aufbereitung & Ablagestruktur
- **36 Einzel-SVGs** (12 Figuren × 3 Sets) in `src/chess_and_chains/ui/piece_assets/original/`, `.../top/`, `.../classic/`.
- **Einheitliche 128×128-ViewBox** innerhalb jedes Sets; transparenter Hintergrund; optisch konsistente Ausrichtung.
- **PNG-Fallback-Atlas** für jeden Satz (`fallback.png`) mit `scripts/build_piece_fallback.py`.
- **Masters-Ablage** in `assets/chess_pieces/masters/V.03/`, `V.04/`, `V.05/` und Archiv in `assets/chess_pieces/archive/V.02/`.
- **`PROVENANCE.md`** pro Satz mit SHA-256-Hashes, Asset-Version, Lizenzstatus (Connected-System-Originalwerk des Inhabers / Tim von Trostorff).
- **`docs/design/ASSET_REGISTER.csv`**: SHA-256 aller 24 SVGs (12 `original` + 12 `top`) und beider Fallback-PNGs aktualisiert; `classic`-Einträge ergänzt.

### P1 – Rendering-Integration
- **`board.py`**: `piece_set` / `piece_view`-Properties; `set_piece_set()` / `set_piece_view()` (rückwärtskompatible Hülle).
- **`marble_board.py`**: `piece_set`-Property; `set_piece_set()`; Renderer-Cache nach `set_id` statt `PieceView`-Literal.
- **`captured_material.py`**: `set_piece_renderer()` / `set_piece_set()` (löscht Bildcache bei Wechsel).

### P1 – App-Integration (`ui/app.py`)
- **`set_piece_set(piece_set, persist=True)`**: Schaltet Brett + beide Materialleisten gleichzeitig um.
- **`set_piece_view()` delegiert** zu `set_piece_set()` (Abwärtskompatibilität).
- **`_cycle_piece_set()`**: Zyklus original → top → classic → original; Tastaturkürzel erhalten.
- **Menü**: „Piece View"-Untermenü durch „Piece Set"-Untermenü (original / top / classic) ersetzt.
- **`_cycle_board_design()` / `_cycle_board_perspective()`** wiederhergestellt (waren versehentlich verloren gegangen).
- **`apply_appearance`** akzeptiert `piece_set`-Kwarg (hat Vorrang vor `piece_view`).

### P1 – Einstellungsdialog (`ui/appearance_dialog.py`)
- **„Figurenset"-Dropdown**: Ersetzt „Perspektive" für die Figurenauswahl; original / top / classic.
- **Live-Vorschau** der sechs weißen Figuren auf abwechselnden Feldern mit dem gewählten Satz.
- **`_snapshot()`** enthält `piece_set`; `_on_piece_set_change()` synchronisiert `piece_view_var`.

### P1 – Einstellungen & Migration (`storage/settings.py`)
- **`Settings.piece_set`-Feld** (Standard `"original"`); `PIECE_SET_CHOICES`, `DEFAULT_PIECE_SET`.
- **Migration**: Liest `piece_view == "top"` aus alten JSON-Dateien und erzeugt daraus `piece_set = "top"`.

### P1 – CLI (`__main__.py`)
- **`--piece-set original|top|classic`**: Neues Argument; Reihenfolge: `--piece-set` hat Vorrang vor `--piece-view`.
- **`--piece-view front|top`** bleibt für Abwärtskompatibilität erhalten.

### P1 – Lokalisierung (`i18n/catalog.py`)
- Neue Keys: `board.piece_set.label`, `board.piece_set.original`, `board.piece_set.top`, `board.piece_set.classic` in DE und EN.

### P2 – Testsuite
- **`tests/test_piece_sets.py`** (11 Tests): Registry-Metadaten, `get_piece_set`-Fallbacks, SVG-Vertragskonformität, Fallback-PNG-Existenz, Provenance-Dateien, Settings-Validierung, Legacy-Migration, CLI-Argumente, GameController-Invarianz.
- Bestehende Tests in `test_app_integration.py` an V.03-Bounds angepasst (nicht mehr uniform; per-Figur-Bounds gemessen).
- **`scripts/generate_piece_proof_sheets.py`**: Generiert SVG- und PNG-Korrekturabzüge für alle drei Sets.
- **Ergebnis: 347/347 Tests bestanden.**

---

## V.0.3.0 – Full Glide v1.0.2 Design Language, Post-Audit Bugfixes & Appearance Customization (2026-11-24)

### P0 – Marmorbrett-Kompatibilität & SVG-Fallback (`ui/board_artwork.py`)
- **Laufzeit-SVG-Erkennung (`_probe_svg_support`)**: Prüft einmalig pro Interpreter, ob `tk.PhotoImage` das Format `svg` nativ unterstützt (Tk 9 / Tk 8.6 mit NanoSVG).
- **Vollständiger Raster-Fallback (`_checkerboard_fallback`)**: Bei fehlender SVG-Unterstützung (vanilla Tk 8.6 unter Linux/Windows) wird ein dynamisch getöntes Schachbrett in Marmor-Grundfarben (`#D4CAB8` / `#8C7B6A`) mit korrekter Themenfarben-Mischung erzeugt.
- **Fehlerbehandlung & Zustandserhalt**: Bei Fehlern bleibt der letzte gültige Bildzustand im Cache erhalten (`test_previous_state_preserved_on_render_error`). Keine externen Abhängigkeiten (kein CairoSVG).
- **Behebt CI-Fehler**: `_tkinter.TclError: image format "svg" is not supported` unter Linux py3.11/py3.14 und Windows py3.11.

### P1 – Einstellungsdialog Transaktionssicherheit & Persistenz-Trennung (`ui/appearance_dialog.py`, `ui/app.py`)
- **Strikte Trennung von Vorschau und Speicherung**: Live-Vorschau ruft `apply_appearance(..., persist=False)` auf und verändert ausschließlich den In-Memory-Laufzeitzustand. Einstellungen werden nicht auf die Festplatte geschrieben.
- **Garantiertes Speichern bei unverändertem Laufzeitzustand**: Beim Klick auf „Übernehmen“ / `_save_and_close()` wird `persist=True` erzwungen, sodass auch dann auf Festplatte gespeichert wird, wenn die Werte durch die Vorschau bereits dem Laufzeitzustand entsprechen.
- **Verlustfreier Abbruch (`_cancel`)**: Stellt den ursprünglichen Zustand (`_initial_snapshot`) über `_emit_preview` mit `persist=False` wieder her, ohne die Einstellungsdatei auf Festplatte zu modifizieren.
- **SHA-256-Dateisystem-Regressionstest**: `SettingsTransactionSafetyTests` in `tests/test_regression_audit.py` belegt per Hash, dass die Datei vor und während der Vorschau sowie nach Abbruch bytegenau identisch bleibt und erst nach „Übernehmen“ persistiert wird.

### P1 – Theme-Parameterkorrektur & Perspektiven-Entkopplung (`ui/appearance_dialog.py`)
- **Theme-Parameter**: Aufruf von `resolve_theme()` in `_apply_live_preview()` korrigiert (Hintergrundauswahl wird als Schlüsselwortargument `background=...` übergeben, nicht fälschlich als Positionsargument `root`).
- **Perspektiven-Entkopplung**: Perspektiven-Dropdown wird für alle Nicht-Marmor-Brettdesigns (inkl. benutzerdefinierte SVG-Bretter) deaktiviert und auf 2D arretiert. Ein benutzerdefiniertes SVG-Brett kann nicht versehentlich durch Perspektivenwahl zum Marmorbrett werden.

### P2 – Einstellungen gestalterisch nachgebessert (`ui/appearance_dialog.py`, `ui/dropdown.py`)
- **Abschlussbuttons rechtsbündig**: „Abbrechen“ und „Übernehmen“ sind gemeinsam unten rechts nebeneinander im Footer platziert (`column=1` und `column=2`, `column=0` als Abstandhalter).
- **GlideDropdown Lesbarkeit & Textmessung**: Pauschale 24-Zeichen-Kürzung (`clip_button_text`) durch pixelgenaue Textmessung (`_fit_text`) ersetzt. Dropdown-Popup passt seine Mindestbreite responsiv an die längste Option an.
- **Bildschirmbegrenzung für Popups**: Horizontale (`screen_w`) und vertikale (`screen_h`) Bildschirmbegrenzung verhindert das Hineinragen in oder Hinausragen aus dem Bildschirmrand.
- **Glide Shell Lifecycle-Vertrag**: Timer und Fokusprüfungen in `GlideDropdown` nutzen `glide_shell.window_lifetime.AfterScope` und werden bei Widget-Abbau sauber beendet.
- **Vollständige Lokalisierung**: Alle Dropdowns, Sektionsüberschriften und Abschlussbuttons sind vollständig DE/EN-lokalisiert.

### P2 – Materialanzeige-Kontrast & Rätselwechsel (`ui/captured_material.py`, `ui/app.py`)
- **WCAG 2.2 AA Kontrast ≥ 4,5:1**: Die `+N`-Vorteilskapsel verwendet `tab_idle` als Hintergrund und wählt automatisch eine Vordergrundfarbe mit mindestens 4,5:1 Kontrast über alle 10 Glide-Themes.
- **Rätsel-Reset**: Bei leerer Rätselauswahl (`self.puzzle is None`) werden die Materialanzeigen zuverlässig auf `None` zurückgesetzt.

### P1 – CI-Testabdeckung vervollständigt (`.github/workflows/checks.yml`)
- Fehlende Testmodule integriert: `tests.test_captured_material`, `tests.test_final_audit`, `tests.test_glide_shell_integration`, `tests.test_regression_audit`.
- Glide-Shell-Selbsttest (`python -m glide_shell.selftest`) und Manifestprüfung in GUI-Jobs integriert.
- Timeout für `gui-native` auf 5 Minuten erhöht, um Runner-Lastspitzen auf macOS abzufangen.

## V.0.3.0 – Full Glide v1.0.2 Design Language, Rounded Canvas Cards & Appearance Customization (2026-11-24)

### Design & Tokens
- **`ui/theme.py` updated to Glide v1.0.2 / Glide Shell 0.6.2 neutral design tokens**: removed pre-Glide yellow-white/parchment defaults (`#FAF6EC`, `#EFE8D8`, `#FFFCF4`, `#F4C400`) from UI palettes and `docs/design/brand-tokens.json`; primary accent is Cobalt blue (`#086FD6` light / `#2C95FF` dark), keeping `#9E4AC8` excluded.
- **All 10 Glide themes + `system` + `w06-provisional` alias**: `light`, `dark`, `glass-light`, `glass-dark`, `dopamine`, `pixel`, `contrast-light`, `contrast-dark`, `minimal-light`, `minimal-dark`, each verified at >= 4.5:1 WCAG 2.2 AA contrast.
- **Full customization API**: 8 `ACCENT_CHOICES`, 10 `BACKGROUND_CHOICES` (`with_accent`, `with_background`, `customize_palette`), 4 `RADIUS_CHOICES` (`18`, `12`, `6`, `0` px), 3 `FONT_SCALE_CHOICES` (`0.9`, `1.0`, `1.15`), and 3 `FONT_WEIGHT_CHOICES` (`auto`, `standard`, `bold`), plus `animations_enabled` and `hints_visible` persisted in `settings.py` and localized in `i18n/catalog.py` (DE/EN).

### Canvas Components & UI Widgets
- **`RoundedSurfaceCard` (`ui/theme.py`)**: rounded Canvas surfaces with `fill_color`, `outline_color`, dynamic `radius`, and `bg_color` matching the parent window/paper for `header_card`, `_side_slot`, `_board_slot`, `_rail_slot`, and `atlas_section` (replacing rectangular `_sheet_pair` frames).
- **`RoundedButton` (`ui/theme.py`)**: seamless `carrier_bg` Canvas corner blending, `button_colors`, natural auto-height, and stretched/un-stretched modes across sidebar action buttons, header buttons, and `TabRail` tabs (with `takefocus=False` on header buttons and focus handoff preserved on `TabRail`).
- **`AppearanceDialog` (`ui/appearance_dialog.py`)**: modal customization dialog (`Cmd/Ctrl+,`, header button, View menu) with live `RoundedSurfaceCard`/`RoundedButton` preview calling `ChessApp.apply_appearance()`.
- **Full component theming**: `board.py`, `marble_board.py`, `atlas.py`, `dialogs.py`, `replay.py`, and `text_board.py` adopt `ThemePalette`; `ReplayDialog` and `TextBoardDialog` adopt `ThemedAutoScrollbar`.

- **Borderless Monochrome In-App Header Logo (`ui/branding.py`, `ui/app.py`, `ui/theme.py`)**: replaced the framed multi-color square `tk.Button` in the header with `HeaderLogoCanvas` (`tk.Canvas`), rendering the cropped inked bounding box (`signet_bounding_box`) of `signet.svg` transparently in the WCAG-verified active theme accent color (`theme.view_title`, via `legible_accent()`) with pure-Python transparent RGBA PNG fallback (`render_signet_rgba_png`), aligned optically to cap-top and subtitle baseline across font scales while keeping original master SVGs and OS icons intact.
- **Uniform 12 px Glide Card Spacing & Standalone Startup**: enforced constant `PANEL_GAP = 12 px` across all panels and unified Glide Settings (`AppearanceDialog` + `start_chess_and_chains.py` / `build_app.py`).
- **Orthogonal Board Design, Perspective & Piece View Decoupling (`ui/board_artwork.py`, `ui/marble_board.py`, `ui/app.py`, `storage/settings.py`)**: decoupled `board_design` (`standard`, `marble`, `custom`), `perspective` (`2d` bird's-eye / `3d` spatial), `piece_view` (`front`, `top`), and `orientation` (`white`, `black`). Added `Marble2DArtwork` rendering the orthogonal 8×8 marble field grid (`board_2d.svg` derived from `Brett.svg`) in 2D bird's-eye view without perspective distortion or game state resets.
- **„Themenfarbe“ / „Theme color“ & Dynamic Chessboard Color Inheritance (`i18n/catalog.py`, `ui/theme.py`, `ui/appearance_dialog.py`)**: renamed user-facing labels from „Akzentfarbe“ to „Themenfarbe“ / „Theme color“ (preserving backwards-compatible `accent_choice` JSON keys), implemented `derive_board_colors()` deriving graduated `square_light`, `square_dark`, `last_move`, `legal_mark`, and `atlas_line` tokens across all 10 Glide themes × 8 theme colors plus subtle marble stone tinting while leaving custom SVG boards untouched.
- **Exact Board & Move Marker Centering (`ui/board.py`, `ui/marble_board.py`)**: snapped 2D square bounds to integer coordinates (`square_bounds`, `square_center`), eliminated sub-pixel/asymmetric Tk oval rounding drift across all concentric move circles, capture rings, selection/focus/hint/check indicators, and projected 3D normal/capture rings via `projected_square_center()` and `_projected_circle_points()`.
- **Dark-Mode Dialog & Promotion Rendering Fix (`ui/app.py`, `ui/theme.py`, `ui/dialogs.py`, `ui/replay.py`, `ui/text_board.py`, `ui/appearance_dialog.py`)**: fixed illegible white-on-light promotion buttons in Dark Mode by replacing native `tk.Button` (whose macOS Aqua bezel ignored custom dark `background` colors) with uniformly sized Glide `RoundedButton` cards honoring `ThemePalette`, `font_spec`, `radius`, keyboard navigation, and `modal_session` focus restoration; switched `install_ttk_theme()` to `clam` so `PositionDialog`, `ReplayDialog`, `TextBoardDialog`, and `_choose_item` dialogs honor Dark Mode contrast (`>= 4.5:1`), and fixed invalid `focus=` kwargs on `modal_session.run_modal` calls.
- **Shortened Labels, Unclipped Header & Single-Line Play Buttons (`i18n/catalog.py`, `ui/app.py`, `ui/theme.py`)**: shortened `"button.claim_draw"` (`"Remis"` / `"Draw"`) and `"button.retry_bot"` (`"Bot erneut"` / `"Retry bot"`), removed header button ellipsis truncation (`"Leiste ausblenden"` / `"Schmale Leiste"`) with Glide hover tooltips, widened default sidebar (`SIDEBAR_WIDTH = 352`) and updated play-panel full-label width measurement so all play/bot buttons render single-line with uniform heights at standard size and stack responsively into one column at larger font scales.
- **Dynamic Captured Pieces & Material Advantage Display (`chess/material.py`, `ui/captured_material.py`, `ui/app.py`, `ui/replay.py`, `i18n/catalog.py`)**: pure Tk-free domain calculation (`calculate_captured_material`) computing captured pieces and material differences (Pawn 1, Knight 3, Bishop 3, Rook 5, Queen 9) directly from game move history, with full support for en passant, quiet/capture promotions, captures of promoted pieces, undo/redo, PGN import, and uninvented FEN history. Built `CapturedMaterialBar` displaying authentic SVG miniatures grouped with multipliers (e.g. `×2`, `×4`), clear side indicators, and active Themenfarbe `+N` advantage pills (shown only for the leader; omitted on tie) with informative tooltips; integrated two bars above/below the board that swap on orientation flips (`white` / `black`) in live play, puzzles, and `ReplayDialog`.

### Verification
- **Full test suite**: `PYTHONPATH=src python3 -m unittest discover -s tests -q` passing (including WCAG contrast checks across all 10 Glide themes and 8 Themenfarben, `test_30` panel spacing/Settings parity/standalone launchers, `test_31` monochrome header logo, `test_32` decoupled board/perspective/piece-view state preservation, `test_33` Themenfarbe rename & board square contrast >= 3.0, `test_34` Dark Mode promotion dialog across White/Black quiet & capture promotions and all 4 pieces, `test_35` Dark Mode dialog theme inheritance + single-line/responsive play controls, and `BoardMarkerCenteringTests` across all 64 squares in 2D/3D).
- **Governance & Policy checks**: `scripts/verify_starter.py`, `scripts/check_policy.py`, and `scripts/verify_document_links.py` passing.

## V.0.2.0 – Full Glide Design Language (ttk Styles, Tokens, Dark/Light) (2026-11-24)

(Former V.0.3.0 content — see above for the definitive V.0.3.0 changelog.)



- **`install_ttk_theme(root, palette)`** in `theme.py`: configures all `ttk` widget styles
  (`TButton`, `TEntry`, `TLabel`, `TFrame`, `TCheckbutton`, `TRadiobutton`, `TScrollbar`,
  `TSeparator`, `TCombobox`) with Glide design tokens — called on startup and on every theme switch.
- **`apply_optionmenu_theme(widget, palette)`**: applies Glide palette to `tk.OptionMenu` and its
  dropdown, used for the bot-level selector.
- **`apply_listbox_theme(widget, palette)`**: applies Glide palette (paper background, semantic
  selection colors, flat border, Glide font) to `tk.Listbox` widgets — used for the move-list panel.
- **`RADII`** spacing tokens now explicitly imported in `app.py`; `SPACING` tokens consistently
  applied to all widget padding/margins.
- **Button styles**: `Glide.TButton` (neutral) and `Glide.New.TButton` (primary/chrome yellow)
  applied to all `ttk.Button` instances in `dialogs.py`, `replay.py`, `text_board.py`.
- **`Glide.TEntry`**: applied to FEN entry in `PositionDialog` with flat border, field background,
  and Glide-aligned focus highlight.
- **`move_list` scrollbar**: migrated from plain `tk.Scrollbar` to `ttk.Scrollbar` for consistent
  Glide styling across all scroll areas.
- **Replay & TextBoard dialogs**: Glide listbox defaults applied via `_style_listbox_from_ttk()`;
  `Glide.TButton`/`Glide.New.TButton` styles used throughout.
- **Dark/Light mode**: all six palettes (`light`, `dark`, `contrast-light`, `contrast-dark`,
  `minimal-light`, `minimal-dark`) correctly propagate through `install_ttk_theme` on `apply_theme`.
- **Test suite**: 275/275 passing (exit 0), zero regressions.

## V.0.1.0 – Glide Shell 0.6.2 Framework Integration & 2-Pane Responsive UI (2026-11-24)

- Migrate entire desktop runtime onto **Glide Shell 0.6.2** (`AppHost`, `window_lifetime.AfterScope`, `modal_session`, `motion.Transitions`, `desktop_adapter`, `action_picker`, `system_appearance`, `window_geometry`, `runtime_paths`, `text_fit`).
- Implement Glide-aligned **2-Pane Layout**: navigation/controls sidebar on the left (`column=0`, minsize=328) with a 64-px narrow symbol rail (`SIDEBAR_RAIL_WIDTH = 64`) and complete hide/show toggle; right board workspace (`column=1`) dynamically expands to 100% width.
- Implement **Compact Mode** (`COMPACT_MIN = (480, 560)`) with separate geometry persistence (`compact_window`) and automatic geometry restoration, without exiting on Escape.
- Implement responsive **Header Density & Height Density Breakpoints** (Width: `>= 1120` full, `900..1119` compact with overflow menu `⋯`, `< 900` minimal; Height: `>= 850` / `780..849` / `< 780`; auto-narrow rail `< 760`).
- Incorporate **Glide Design Guidelines & Themes**: 6 WCAG 2.2 AA (`>= 4.5:1`) palettes (`light`, `dark`, `contrast-light`, `contrast-dark`, `minimal-light`, `minimal-dark`, `system`), Okabe-Ito CVD-safe palette, interactive button hover feedback (`theme.hover`), 24-char button label clipping (`clip_button_text`), and aligned menu checkmarks (`action_picker.check_label`).
- Implement interactive in-app header logo (Connected System signet) opening the accessible `AboutDialog` modal session.

## V.0.0.1 – Development snapshot (2026-11-23)

- Integrate **Glide Shell 0.6.2** from Glide `1.0.2` (`v1.0.2`, commit `7dcd8dc04366f88943fa17827882cef4d81421b8`, MPL-2.0) into `src/glide_shell/` with `SHELL_MANIFEST.json`, packaging support in `pyproject.toml`, and 13/13 selftest verification.
- Migrate `ChessApp` startup, menu bar, keyboard shortcuts, and macOS quit handling to `AppHost` and `desktop_adapter`; migrate timers to `window_lifetime.AfterScope` and `motion.Transitions`; migrate modal dialogs (`PositionDialog`, `ReplayDialog`, `TextBoardDialog`, `EngineDialog`, promotion, and item chooser) to `modal_session`.
- Integrate Connected System Light/Dark/System theme resolution (`system_appearance`, WCAG 2.2 AA contrast), `window_geometry` clamping/validation, `runtime_paths` storage resolution, portable design contract (`docs/design/GLIDE_DESIGN_CONTRACT.md`), and multi-agent skills (`.agents/skills/`, `.claude/skills/`).
- Establish `0.0.1` as the package version and `V.0.0.1` as the display label. The CLI and window title expose the same version as the package metadata. Foundation CI checks the manifest and current documentation.
- Integrate Connected System branding and the optically balanced V.02 front-view pieces with stronger shading for dark pieces. Keep the separate top-view set, editable SVG masters, offline PNG fallbacks, and the Tk 9 session preview for custom SVG boards.
- Test configured local UCI engines through `readyok`, show the advertised name and option count, and clean up the process and the Tk poll independently.
- Stabilize Tk test cleanup and enable crash diagnostics. Branch, PR and post-merge CI for PR #7 passed on Windows, macOS and Linux.
- Reconcile the current documentation with the code, archive prior planning snapshots, and record the next tasks and owner decisions. This is a development version.
- Show keyboard focus when entering the board, localize square and selection feedback, and support Enter on action buttons, including promotion choices.
- Clear the board focus message when keyboard focus leaves the board. Preserve newer action feedback and reject package acceptance records with unresolved blockers.
- End live games automatically when every legal reply is a capture leading to insufficient material. Preserve the recorded moves in older games and supplied puzzle lines.
- Recognize dead positions reached by short forced continuations into stalemate or insufficient material.
- Validate saved games on a temporary copy of an SQLite backup before replacing the active library.
- Show the preserved filename when the app creates a new library after database corruption. Verify repository asset paths and recorded hashes in the Foundation check.
- Show localized demo puzzle themes in the filter and puzzle details. Keep custom theme identifiers visible and preserve the original identifiers used for filtering.
- Add optional quality thresholds and rejection reasons to the offline puzzle builder. Record the origin of each puzzle and correct the source metadata of the bundled demo pack.
- Add an optional seed for repeatable selection from a fully validated puzzle source. Report the source checksum and the number of selected puzzles.
- Keep valid CSV records around malformed UTF-8 bytes and verify the checksums of the archived OneDrive snapshots in Foundation CI.
- Support Enter on library and draw-claim dialog buttons and restore the previous keyboard focus when the chooser closes.
- Reuse SVG board backgrounds for both orientations at the current size and reuse rendered tiles when changing perspective.
- Import verified local puzzle packs from the Puzzle Lab. Keep progress by pack and restore the last selected pack on restart.
- Accept platform aliases above the local puzzle-pack library and reject redirected library and pack directories.
- Exchange the current position via FEN text or a local `.fen` file and start a two-player game from a validated position.
- Browse occupied squares and legal destinations in a text board, with keyboard play for games, promotions and puzzles.
- Find saved games by player, event, result or game number. Keep the selected game consistent when opening or exporting a filtered result.
- Recognize closed pawn barriers as dead positions when neither king can open the barrier or reach the other king.
- Recognize closed pawn barriers with bishops when neither side can breach the wall or give check.
- Audit the local storage and documentation: restructure the roadmap with decision levers and proposed milestones, add next steps per work package and the MVP fulfilment status, index all reports, archive the F0 start guide, and add GitHub issue and pull request templates.
- Fix the asset register path check on macOS, where temporary directories resolve through `/private`, and run the Foundation tests on every platform in CI.
- Filter puzzles by unsolved or attempted without a clean solve. Show the latest attempt and best solve time from local history.
- Replay current or saved games on a separate board. Browse individual plies while keeping the active game and stored record intact.
- Restart the current puzzle and reveal the source piece and target square in two stages. Wrap the piece label at high text scaling.
- Add PGN import and FEN exchange to the local 3D marble board.
- Replay the 3D marble position history with a keyboard-adjustable timeline and return to the live game.
- Switch between the normal board and the projected 3D marble board inside Tk while preserving the live game and move history.
- Stack play actions when large text needs more room so the labels and focused controls remain visible in compact windows.

The dated entries below preserve the development history incorporated into this snapshot.

## Unreleased – Saved game endings and history (2026-11-20)

- Keep local resignation and draw-claim details when reopening a game. SQLite v3 migrates existing libraries after creating a backup.
- Fix saving games that ended before the first move.
- Store individual history entries for undo and redo instead of copying the entire move list and repetition table.
- Keep the play controls reachable in small windows with vertical scrolling and automatic focus visibility.

## Unreleased – PGN exchange and puzzle filters (2026-11-20)

- Import and export a single UTF-8 PGN game from the local library. Bound input size and move count and replace export files atomically.
- Filter Puzzle Lab by theme and rating and show saved solves in the current selection.
- Score resignation against a lone king as a draw, preserving the outcome through undo and redo.

## Unreleased – N02 follow-up (2026-11-20)

- Added draw claims in the Tk app for the current position and for a declared legal move.
- Reset the UCI engine once per game and skip cancelled searches before they can reach the engine.
- Reopen stored games and recorded PGN results in the local two-player interface.
- Validate and, if needed, migrate a backup before restoring it. Preserve the active database on invalid input.
- Reject normalized duplicate puzzle IDs and validate loaded packs beyond their checksum.
- Added external Perft fixtures and a Tk underpromotion regression. Run native Tk CI on Python 3.11 and 3.14.

## Unreleased – N02 Functional Core (2026-11-20, merged in PR #2)

- Evidence-based work-package status model; F0 baseline preserved.
- Chess core: structural SAN parser (PGN import ~14× faster), PGN result
  consistency checks, promotion without `=`, new golden/perft/property tests.
- Game controller with asynchronous bot worker, stale-result protection and
  engine fault handling; project-owned mock UCI engine (not a chess AI).
- Six data-driven bot presets with handshake-based option negotiation.
- Puzzle Lab: streaming Lichess CSV importer (Rating ≥ 1000), versioned
  packs, solving sessions, five project-authored demo puzzles.
- Local storage: platform data paths, SQLite migrations, backup/restore,
  corruption quarantine, atomic JSON settings.
- Tk app: bot modes, levels, engine settings dialog, puzzle tab, save game,
  copy PGN, shortcuts, DE/EN UI, exchangeable piece renderer, SVG contract.
- CI split into foundation/docs, policy, headless OS×Python matrix, GUI jobs.

## Unreleased – Foundation F0 (2026-11-19)

- Initial repository starter, product brief, licensing decision gate and prompt work orders.
- Source scaffolding and standard-library-based validation scripts.
- No chess UI, engine, puzzles or public installers implemented.

## D104 host-only development slice (2026-12-15)

Host-owned bot-level dropdown and DE/EN action copy; existing main Shell 0.18.0 / Bento 0.9.1 retained. Shared D104 Shell 0.19.1 / Bento 0.10.1 and standards migration remain pending qualified upstream checkpoint and owner merge. No native UI, release or cloud-sync acceptance is claimed. AI-assisted; human review required.
