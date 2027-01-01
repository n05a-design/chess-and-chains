# QA-Matrix – Foundation / Produkt

**Projektversion: V.0.4.1**, integriert in `main` durch PR #46; PR #47
aktualisierte anschließend Handover- und Statusdokumentation. Die oben
aufgeführten 620 Tests und der PR-#21-Lauf sind historische V.0.4.0-Belege;
aktuelle lokale und Remote-Prüfungen sind im
[Konsolidierungsaudit](../reports/2026-12-04_W00-W12-consolidation-audit.md)
dokumentiert.

## E11 Local Chess Coach – zusätzliche Prüfschichten

| Prüfschicht | Nachweis |
| --- | --- |
| Sicherheits- und Fachvalidator | `tests.test_ai_coach`: 23 fokussierte Tests decken Opt-in, Loopback, Schema, Feldtypen, illegale Züge, mehrzügige Varianten, Mate-/Score-/Bestzug-Fakten und Cache ab. |
| GUI-Datenübernahme | `tests.test_analysis_explain_ui`: TaskQueue-Duplikate, Callback-Ausgabe und bestehende macOS-GUI-Regression. |
| Puzzle-Nachabschluss | `tests.test_app_integration.PuzzleUiTests.test_completed_puzzle_explanation_uses_verified_line_without_provider_when_disabled`: Reveal aktiviert die Erklärung, deaktivierter Coach erzeugt keine Provideranfrage und zeigt deterministische Fakten samt verifizierter Lösungsfolge. |
| Lokale Gesamtsuite | 620 Tests bestanden auf macOS mit GUI-Display-Anforderung am 2026-12-01. |

**Historische Prüfbasis V.0.4.0:** Die oben genannten 620 Tests stammen vom
01.12.2026. Der [Merge-Lauf von PR #21](https://github.com/n05a-design/chess-and-chains/actions/runs/44972693793)
bestand damals 14 von 14 Jobs; in beiden nativen macOS-Tk-Jobs blieb die
Partie beim Wechsel auf das Marmorbrett und zurück erhalten. Der damalige
Entwicklungsabgleich dokumentierte Folgecommits, installiertes Wheel und den
OneDrive-Vergleich. Diese Belege sind keine Prüfung des V.0.4.1-Diffs. Die
aktuelle lokale V.0.4.1-Prüfung steht im
[Konsolidierungsaudit](../reports/2026-12-04_W00-W12-consolidation-audit.md).
Die native Windows-Probe für PGN-Dateidialoge, Backup/Restore und Brettfokus
ist separat dokumentiert.
[Entwicklungsabgleich](../reports/2026-11-21_W11-entwicklungsabgleich.md) ·
[W10-Dialogtastatur](../reports/2026-11-21_W10-dialogtastatur.md) ·
[W06-SVG-Brettvorschau](../reports/2026-11-21_W06-svg-brettcache.md)

| Bereich | Testmodul | Umfang des automatisierten Nachweises |
| --- | --- | --- |
| Foundation/Status | `test_foundation`, `scripts/verify_starter.py` | Struktur, Status-Evidenz und Versionskonsistenz über Laufzeit, Paketquelle, Manifest und Einstiegsdokumente. Pfade und Prüfsummen des Assetregisters und OneDrive-Archivs |
| Chess Core | `test_chess_core`, `test_chess_golden`, `test_dead_positions` | Perft (Start d4, CPW 2–6), Spiegel-Symmetrie, SAN, PGN-Fehlerfälle, Roundtrips, deklarierte Remisansprüche, Aufgabe gegen blanken König, Matt mit zwei Springern, Wiederholungszähler nach Undo/Redo und Abzweigung, Performance-Budget. Tote Stellungen in kurzen Zwangsfolgen zum Patt oder Materialremis mit Matt und Zugwahl als Gegenproben. [W05-Nachweis](../reports/2026-11-21_W05-mehrzuegige-tote-stellungen.md) |
| UCI | `test_uci_engine` | Nur Mock-Engine; echte Engine NICHT getestet |
| Schachuhr und Zeitablauf | `test_game_clock`, `test_helpmate`, `test_app_integration` | Fischer-Inkrement, Zeitgrenze, gezielt gefundene Mattfolgen, Material ohne Mattmöglichkeit, erzwungener Schlag zum Remis, automatische Remisgrenzen, individuelle Eingabe und PGN-Zeitablauf. [Prüfbericht](../reports/2026-11-27_F03-F06-zeitablauf.md) |
| Bot/Controller | `test_game_controller`, `test_bot_presets` | Vertical Slice, Crash, Timeout, verworfene Suchaufträge, UCI-Partiewechsel, Undo, Shutdown mit Mock-Engine |
| Analyse und Trainingskette | `test_engine_analysis`, `test_training`, `test_app_integration` | Archivieren, offline erneut öffnen, beschädigte Sicherung abweisen. Mattkette nach Hinweis fortsetzen und Lösung genau einmal werten. [Prüfbericht](../reports/2026-11-27_F07-F10-analysearchiv-mattkette.md) |
| Puzzle | `test_puzzles`, `test_app_integration` | Rating ≥ 1000, Setup-Zug-Regression, Importgrenzen, Seed-Auswahl und Demo-Herkunft. Lokale Paketinstallation mit Prüfung von Zugfolgen, parallelen Importen, Fortschrittszuordnung und Neustart. [W08/W09-Prüfnachweis](../reports/2026-11-21_W08-W09-lokale-raetselpakete.md) |
| Storage | `test_storage` | Migration älterer Bibliotheken auf v5, automatische Sitzung, Uhrzustände und Trainingskandidaten, gespeicherte Partieenden, PGN- und FEN-Dateiaustausch, Importgrenzen und atomare Einstellungen. Rücksicherung prüft widersprüchliche Partien vor dem Austausch. Simulierte Schreibfehler und abgebrochener SQLite-Transfer erhalten den aktiven Stand. [FEN-Prüfnachweis](../reports/2026-11-21_W05-W09-fen-austausch.md) · [Rücksicherung](../reports/2026-11-21_W09-sichere-wiederherstellung.md) |
| Windows-Dateiaustausch | Native Dialogprobe und `test_app_integration` | PGN importiert und exportiert, Züge und Event-Tag erneut geprüft, SQLite-Sicherung in ein zweites Testprofil wiederhergestellt. FEN aus isolierten Testdateien geöffnet und gespeichert, Zwischenablage, Bestätigungsabbruch und Spielfortsetzung geprüft. Die FEN-Tests ersetzen die Systemdialoge durch Dateipfade. |
| Materialanzeige | `test_captured_material`, `test_app_integration.CapturedMaterialUiTests` | Regel- und Controller-Tests laufen headless. Brettausrichtung, Undo/Redo und Materialverlauf im Replay laufen in der Tk-Suite. [CI-Korrektur](../reports/2026-11-27_PR25-ci-materialanzeige.md) |
| UI | `test_board_ui`, `test_app_integration` | Brett, Umwandlung, Tastaturfokus, Partie/Rätsel, Original V.06, Draufsicht V.04.2, Klassisch V.05.1, PNG-Fallback sowie UCI-Dialog. Nativ auf Windows/macOS und unter Xvfb auf Linux, jeweils Python 3.11 und 3.14 |
| Marke und Logos | `test_brand_assets`, `scripts/build_brand_assets.py --check`, `test_app_integration.BrandingUiTests`, `test_final_audit`, `test_glide_shell_integration` (Test 26, 31) | Drei Logo-Master unverändert (SHA-256, LF), Rollenzuordnung, Pixelvergleich aller 41 Ableitungen, ICO/ICNS/Favicon vollständig, sichtbare Begrenzung von Logo 01, transparente Aussparungen, Einfärbung in allen Themes und Themenfarben, Logo 02/03 in Originalfarben, Apple-Icon-Raster. Negativfälle: fehlender, geänderter oder beschädigter Master, nicht unterstützte SVG-Funktionen, veraltete, fehlende und unerwartete Ausgaben. [Bericht](../reports/2026-11-26_logo-integration.md) |
| i18n | `test_i18n` | Schlüssel-/Platzhalter-Parität, UI-Abdeckung, eindeutige DE/EN-Bezeichnungen aller Demo-Themen und Fallback für zusätzliche Kennungen |
| Study & Position Tools | `test_study_position`, `test_study_pgn`, `test_openings`, `test_endgames`, `test_app_integration` | Positionsentwürfe, FEN-Grenzen, Mehrpartien-PGN mit verschachtelten RAVs/Annotationen (`[%cal]`/`[%csl]`), Studienbibliothek V13 + `search_games`, lokaler Opening Explorer, Repertoiregraph V14, Endgame-Material/Evidenz, gemischte V-Ketten, native Dialoge und E12-WorkspaceHost-Routen für Opening, Endgame und gespeicherte Positionen |
| Application Integration & QA | `test_application`, `test_storage`, `scripts/ci_tests.py`, `scripts/verify_application_integration.py`, `scripts/verify_user_journeys.py` | CommandBus (32/32)/Errors, NavigationState, UnifiedLibrary (exakte Entitäten), Ketten-Voraussetzungen/Abbrüche V15, Kohorten-/Periodenanalytik, Bento-DTOs, V1–V15-Migration/Fault-Injection, GUI-Sharding (`--group shell\|workflows\|integration`, [CI-GUI-Architektur](../development/CI_GUI_TEST_ARCHITECTURE.md)), Offline-E2E `VII01`–`VII16` (`--strict`) und 16 Benutzerreisen (`UJ01`–`UJ16`) |
| Security | `scripts/check_policy.py` | Kein `shell=True`, keine Netzwerk-Imports, keine Engine-Binaries |
| Bedienqualität | `test_app_integration` und Windows-Tk-Probe | Feldfokus, Zug, Unterverwandlung per Eingabetaste und Tab-Wechsel als Regressionen. PGN-Import, Export und Abbruch über den Tastaturdialog samt Fokusrückkehr geprüft. Zugliste, Bibliotheksdialog und Puzzle mit Tk-Textskalierung 100/150/200 % geprüft. Sichtprobe mit 96 nativen Fenster-DPI. Weitere native DPI-/Screenreader-Prüfungen offen. |
| Release | – | NICHT IMPLEMENTIERT |

Golden-Tests für [Bauernsperren mit Läufern](../reports/2026-11-22_W05-bauernsperren-mit-laeufern.md)
prüfen Farbspiegelung, Gegenzüge mit möglichem Schach oder Durchbruch,
das Schließen der Sperre, Rückgängig/Wiederholen sowie neue und historische PGNs.
Lokale Gesamtläufe und Abgrenzung zur CI der Merge-Basis stehen in der [N02-Übergabe](../reports/2026-11-20_N02-follow-up.md).

Nächste QA-Stufe für W10/W11:

Die GUI-Suite enthält Regressionen für erreichbare Spielaktionen bei
200 % Tk-Textskalierung (DE) sowie Tastaturzüge und Tab-Wechsel auf dem
Marmorbrett bei 150 % (EN). Für die native Abnahme gilt das
[Prüfprotokoll](../reports/2026-11-22_W10-W11-bedienabnahme.md).

1. Bei nativen Skalierungsstufen 100/150/200 % prüfen, soweit das jeweilige
   System sie anbietet. OS, Tk-Version, Bildschirmauflösung und effektive
   Skalierung protokollieren.
2. Per Tab und Shift+Tab durch die Anwendung gehen. Einen legalen Zug,
   eine Unterverwandlung, Rückgängig/Wiederholen und ein Demo-Rätsel nur mit
   Tastatur ausführen. Sichtbaren Fokus, Rückkehr aus Dialogen und
   erreichbare Inhalte bei kleinen Fenstern prüfen.
3. Zugliste, Bibliothek und System-Dateidialoge mit dem Screenreader des
   Zielsystems prüfen. Ansagen für Brettfeld, Belegung, Zugstatus und
   Fokuswechsel mit Plattform und Toolversion dokumentieren.
4. Vor der W06-Abnahme die Markierungen und Figuren auf den gelieferten
   Inhaber-SVGs in beiden Brettorientierungen prüfen.

Keine x/100-Testzahlen ohne tatsächlich gemessenen Lauf in einem datierten Bericht.

## Suite-Zuordnung für CI

`python scripts/ci_tests.py inventory` gleicht jedes Testmodul sowie die
pytest-Kollektion mit den produktiven CI-Einträgen ab. Der Runner
`headless` übernimmt unittest-Fachtests, `gui` die fünf nativen Tk-Suiten
in der festgelegten Reihenfolge, und `pytest` die Figurensatz-Gruppe.
Für Inventar und pytest muss pytest installiert sein. Diese Abhängigkeit
gehört zur Entwicklung. Der Workflow startet Tk unter Linux mit Xvfb.
Unerwartete unittest-Skips schlagen in der CI fehl. Seit F01 zugelassene
Ausnahmen stehen direkt im Runner. Die separate native macOS-Panelprobe
bleibt eine Plattformprobe im Workflow. App-Installation, System-Standby,
reale UCI-Engine und physische Bedienhilfen brauchen eigene Abnahmen.
[Prüfbericht zum Entwicklungsbranch](../reports/2026-11-27_F01-F12-functional-core.md)

## Navigation und Einstellungen (ADR-010)

`tests/test_navigation_architecture.py` prüft die Shell-Seitenleiste mit drei
Zuständen, das Brett mit eigenem Seitenfeld (`Workspace.sidebar=False`), den
unveränderten gespeicherten Navigationszustand, die Migration aus
`sidebar_visible`/`sidebar_narrow`, den Erhalt von Stellung, Zügen und
Orientierung über Navigationswechsel sowie genau einen ScrollRouter.
`tests/test_settings_window.py` prüft das Einstellungsfenster auf der
gemeinsamen `SettingsView`: keine leere Kategorie, Über/Weitere
Projekte/Lizenz unten, Speichern über die bestehenden Host-Pfade, keine
Premium-Funktion. Sichtprüfung je Änderung bei 480×560, 860×700, 1280×800 und
maximiert, Light/Dark, DE/EN; Containerbelege als „Linux/Tk 8.6, künstliche
Daten“, native Windows- und macOS-Belege nur mit echten Bildschirmfotos.

## Auftrag III – Integrationsnachweise

- `test_engine_registry` prüft lokale Freigaben über Neustarts,
  Binär- und Ressourcenänderungen, Widerruf und Benchmark-Smoketest.
- `test_game_session`, `test_game_clock` und die native Session-Suite
  prüfen Zeitkontrolle, aktive und pausierte Zeit, Konfliktzweige,
  bewusstes Verwerfen und bestätigten Wechsel der Engine.
- `test_storage` prüft Migrationen aus v1–v7, ZIP-Kompatibilität,
  isolierte Engine-Referenzen, Prozessabbruch und unterbrochene Recovery.
- `test_engine_analysis` zählt reale UCI-Befehle des Projekt-Fixtures
  für Cache-Treffer und geänderte Budgets. Separate
  `searchmoves`-Anfragen prüfen beide Zugfarben.
- Die native Archivsuite prüft Labels, Fortsetzung und das Laden
  eines Analyse-Trainingskandidaten nach dem Löschen seiner Quellen.

Die bestehende Actions-Matrix umfasst Windows, macOS und Linux mit
Python 3.11 und 3.14. Lokale Ergebnisse und offene Plattformabnahme
sind im [Auftragsbericht](../reports/2026-11-28_phase-a-completion-phase-b-engine-analysis.md) getrennt.

## Auftrag IV-B – Realdaten für das Puzzle Lab

`scripts/build_lichess_core_pack.py` bindet den Build an eine bekannte
komprimierte SHA-256 und erzeugt außerhalb des Repositories das Paket
samt vollständigem Profil. Der gezielte Regressionstest prüft
Nachrücker und semantische Duplikate. `scripts/verify_lichess_core_pack.py`
führt die Abnahme mit einem frisch installierten Paket und einer
isolierten nativen Tk-Instanz aus. Geprüft werden Aufbauzug, Rating bis
3000+, kombinierte Filter, Versuche, Hinweise, Review und
Sicherungswiederherstellung. Messwerte und Plattformvermerk stehen im
[IV-B-Prüfbericht](../reports/2026-11-28_W08-IV-B-lichess-produktdaten.md).

## Integrationsgate III / IV-B

Die vollständigen Headless-, nativen und pytest-Suiten werden einmal auf
der konsolidierten Basis ausgeführt. Die Einzelauftragszahlen dienen
weiterhin ihren historischen Berichten. Zusätzlich verwendet
`scripts/verify_integration_gate.py` den lokal vorhandenen validierten
Katalog bei gesperrtem Netzwerk in einem frischen Profil. Die Prüfung
umfasst Engine-Registry, UCI-Protokoll-Fixture, Cache, Analysebericht,
Trainingskandidat, reales Puzzle Lab, Fortschritt und Profilwiederherstellung.
[Integrationsbericht](../reports/2026-11-28_Integration-Gate-III-IV-B.md)


## Connected Learning

Die vorhandenen Headless-Runner decken Aufgabenidentität, Regelbeweise,
historische Nenner, Ketten-Checkpoints, SQLite-Migrationen und Restore ab.
Der Native-GUI-Runner prüft zusätzlich das Öffnen einer persönlichen
Revision und die Wertung einer Alternative. Die reale Engine- und
Katalogprüfung läuft gezielt über
`scripts/verify_connected_learning.py` unter einer Netzsperre. Sie setzt
bereits vorhandene und genehmigte lokale Artefakte voraus.
[Abnahmebericht und Befehle](../reports/2026-11-28_V-connected-learning-abnahme.md)

Die ergänzende Prüfung im [Final Integration Gate](../reports/2026-11-29_V-final-integration-gate.md)
prüft Titel- und Notizbearbeitung im nativen Dialog, leere
Zeitraumvergleiche, Wiederaufnahme nach Rückkehr eines Fixture-Packs
und die Ablehnung illegaler persönlicher Checkpoints beim Restore.

## Lokaler Offline-Nachweis und Windows-Sandbox · Auftrag II

Eine Ablehnung an 127.0.0.1:9 mit Windows-Fehler 10061 meldet, dass der angesprochene Dienst keine Verbindung annahm. Der Strict-Runner erwartet ein durchsetzendes Zugriffshindernis. Ein geschlossener Port belegt weder dieses Hindernis noch die Isolation externer Kindprozesse.

- **Python-Smoke ohne externe Prozesse:** scripts/verify_python_offline.py installiert einen CPython-Audit-Hook im Testprozess. Die Positivkontrolle führt einen blockierten Socket-Aufruf aus. Anschließend prüft der Lauf PGN/SQLite und fünf projekteigene Demo-Aufgaben. Der Bericht gilt für auditierte Socket-Operationen dieses Prozesses.
- **Windows-Systemtest als separater Schritt:** Eine isolierte Test-VM oder bereits eingerichtete Windows Sandbox mit Networking Disabled verwenden. Freigegebene lokale Artefakte schreibgeschützt bereitstellen und das Gastprofil separat anlegen. In der Umgebung Netzwerkadapter/-routen, unter der Test-Policy erwartete Verbindungsergebnisse und Child-Prozess-Abdeckung belegen. Der vorhandene Loopback-Test benötigt für Windows eine an diese Umgebung gebundene Gegenprobe, weil abgeschalteter externer Netzwerkzugang Loopback nicht notwendigerweise sperrt. Verschlechterungen am produktiven Hostprofil oder der Host-Firewall sind dafür entbehrlich. [Microsoft Sandbox-Konfiguration](https://learn.microsoft.com/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)

Die vorhandene macOS-Sandbox-Regel und ihr Strict-Runner bleiben das Verfahren für den historischen IV-A-/IV-B-Stand. Windows-Gastsystem, Kandidat des Netztests und Freigabe der tatsächlichen Engine-/Pack-Artefakte bleiben Voraussetzungen für das gleichwertige Zielgerät-Gate.


## E07-B-Konformität

Die bestehende Fach- und Tk-Matrix bleibt maßgeblich. Hinzu kommen
python -B scripts/verify_glide_integration.py, je 16 Shell-/Bento-Selbsttests,
GUI-Regressionen für Bento-Startseite und Katalog, bytegenaue Übernahme- und
Rückkehrproben sowie der Start aus einem isoliert installierten Wheel.
Nachweis und offene Abnahmen stehen im [E07-B-Bericht](../reports/2026-11-30_E07B-glide-integration.md).

## Abnahme des vollständigen Offline-Installers (W11/W12)

Die Build-Eingaben mit dem [Ressourcenprüfer](../../scripts/verify_offline_resources.py)
gegen das [Ressourcenmanifest](../../packaging/offline-resources.json) prüfen.
Die [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) dokumentiert die sechs gepinnten Eingaben,
die vollständige Puzzle-Revalidierung und den UCI-Einzeltest auf macOS arm64.
Die Installerabnahme erfolgt anschließend am gebauten Plattformartefakt.
Je freigegebener OS-/Architektur-Kombination das gebaute Artefakt auf einem
sauberen Zielsystem mit deaktiviertem Netz installieren. Im frischen Profil
ohne externe Engine oder LM Studio testen:

- Start, Bot-Partie und Analyse mit Stockfish 19 und dem erwarteten lokalen NNUE.
- Vollständiger Standardkatalog mit 20.000 Rätseln, Zugriff ab Erststart
  einschließlich Suche/Filtern, Lösung und Neustart mit gespeichertem Fortschritt.
- Originalassets im Produkt, reguläre Produktabläufe und lokale Speicherung.
- Lizenz-/Quellenhinweise, Artefakt-SHA-256 sowie Installation, Upgrade und
  Deinstallation. [Release-Gates](../release/RELEASE_STRATEGY.md)
