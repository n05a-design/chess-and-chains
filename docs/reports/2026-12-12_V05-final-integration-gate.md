# V.0.5.0 – Final Integration Gate PR #87

**Stand:** 12.12.2026 · **Branch:** `claude/project-thread-demgma` (PR #87, kein Draft, konfliktfrei) ·
**Ausgangs-HEAD:** `fa390fab` · **Main:** `774c76eb` (Main-CI `48851412339`, Versuch 2, SUCCESS) ·
**Framework:** Shell 0.17.0, Bento 0.8.0, Glide-System V1.131.0, Checkpoint `240d2b605216…f3b9` (unverändert).
PR #85 und #86 sind integriert; die neuen GUI-Testgruppen (shell, workflows, integration) sind übernommen.

## 1. CI-F01 (behoben)

Vorher setzte `GuiTimingResult` bei Budgetüberschreitung `budget_exceeded` und rief `stop()` auf, aber
`evaluate_test_result()` ignorierte das; der Lauf konnte grün enden.

| Änderung (`scripts/ci_tests.py`) | Wirkung |
| --- | --- |
| `_check_budget` an `startTest`, `stopTest` und `stopTestRun` | auch Überschreitung im letzten Test oder im letzten Klassen-Cleanup wird erkannt |
| `evaluate_test_result`: `budget_exceeded` oder `shouldStop` → Exit 1 | unvollständiger Lauf ist nie erfolgreich |
| Watchdog in `startTestRun` scharf, `_disarm` per `finally`, zusätzlich `finally` in `main()` | wirksam vor `setUpModule`/`setUpClass`; kein Rest-Timer nach dem Lauf |
| unverändert | Skip-Allowlist, Coverage-Floor, `Checks gate`, Gruppen, Xvfb, Zeitgrenzen |

Regressionstests (`tests/test_ci_tests.py`, 23 Tests, lokal grün): Budgetüberschreitung im letzten Test und im letzten
Cleanup (deterministische Uhr), echter Kindprozess mit `main()` und **Exitcode 1** bei Überschreitung, Exitcode 0 mit
abgebrochenem Watchdog (3,5 s über dem 2-s-Limit ohne `Timeout`), Watchdog-Abbruch in `setUpClass`. Auf dem alten
`ci_tests.py` schlagen 5 dieser Tests fehl (Gegenprobe ausgeführt), auf dem neuen bestehen alle.

## 2. Testisolation (P1)

Reproduziert: Mit einem gestagten `build/offline-bundle/windows-x86-64` startet `launch()` Provisioning
(`discover_bundle()` im Quelltext-Checkout). Die Engine steht dann auf „Prüfung …“ statt „Fehlt“, und der Worker hält
`.profile-lock.sqlite3` beim Aufräumen (WinError 32). Ohne Bundle waren beide Tests grün; die frühere Annahme
„Maschinenzustand“ war damit richtig und ist jetzt belegt.

Korrektur: `tests/tk_support.py` entfernt `CHESS_AND_CHAINS_{OFFLINE_BUNDLE_DIR,RESOURCES_DIR,ENGINE_PATH,ENGINE,PUZZLE_PACK_DIR}`
und ersetzt `ui.app.discover_bundle` durch „kein Bundle“ (Opt-out `CHESS_AND_CHAINS_TEST_USE_LOCAL_RESOURCES=1`).
Tests, die Provisioning prüfen, patchen weiterhin selbst. Keine Assertion abgeschwächt, keine produktive Ressource
gelöscht. Neuer Test `test_launch_ignores_machine_local_offline_resources`. Mit gestagtem Bundle laufen alle drei GUI-Gruppen
lokal grün: shell 78, workflows 97, integration 121 (1 erlaubter Skip), jeweils über `scripts/ci_tests.py gui --group …`.

## 3. SettingsView S01–S04

Die verwaltete Datei `glide_bento/settings_view.py` bleibt unverändert; Korrekturen liegen im Host (`ui/settings_window.py`).

| Befund | Ergebnis |
| --- | --- |
| S01 Scrollrouting | **Bestätigt und behoben.** Die View bindet das Mausrad per `bind_all` bei Zeigereintritt und baut ihr Canvas bei jedem Theme-/Sprachwechsel neu auf; der Router kannte danach nur das zerstörte Canvas. Host: aktuelles Canvas nach jedem Neuaufbau am einen Router des Fensters registrieren, `bind_all`-Fallback entfernen. Tests schlugen vorher fehl. |

**S01-Nachschärfung (PR #88, Review 12.12.2026):** `_retire_view_wheel()` erkannte eigene Callbacks per Regulärausdruck auf `<id>_wheel`. Ein fremder Callback mit dem Methodennamen `_wheel` hat dasselbe Namensmuster und wurde mitentfernt; bei mehreren Skripten auf einer Sequenz ging das ganze Binding verloren (reproduziert: `test_p0_foreign_callback_named_wheel_survives_retire_and_lifecycle`, `…multiple_wheel_callbacks…`, `…second_toplevel…` rot gegen den alten Stand). Korrektur im Host (`settings_window.py`, kein Framework-Dateieingriff): `view.bind_all` wird instanzweit umhüllt und merkt sich den eindeutigen Tcl-Commandnamen jedes `view._wheel`-Callbacks (`Misc.bind_all` registriert auf dem Root und liefert den Namen). Entfernt werden nur Skriptzeilen mit diesen Namen; übrige Zeilen werden unverändert zurückgeschrieben; die eigenen Commands werden gelöscht und aus der Command-Liste des Root entfernt. Weitere Tests: Mehrfach-Callbacks, zweites Toplevel, Rebuilds mit Theme- und Sprachwechsel, Ressourcenbereinigung, verschachtelte Scrollflächen, einmalige Ausführung je Ereignis. Die generische Lösung bleibt Aufgabe des kanonischen Glide-Entwicklungsprozesses (Upstream-Hinweis).
| S02 Auswahlfelder | **Bereits korrekt.** Alle Auswahllisten über 3 Einträge nutzen den beschrifteten `GlideDropdown`, ≤3 beschriftete Radiobuttons; DE/EN-Labels sind nie Roh-IDs. Neue Tests prüfen Labels und dass der interne Wert gespeichert wird. Der rohe `OptionMenu` der View ist damit für Chess & Chains nicht erreichbar; Upstream-Befund bleibt. |
| S03 Responsivität | Bei 560–980 px unter Windows/Tk 9.0.4 (Standardschrift) **nicht reproduzierbar**; die Kopfzeile überlappte dort auch ohne Korrektur nicht. Als Vorsorge verengt `_fit_header` das Suchfeld (min. 8 Zeichen) bei schmalen Fenstern bzw. großen Schriften. Generischer Layoutfehler bleibt Upstream-Befund (Kopfzeile mit fester 28-Zeichen-Suche). |
| S04 AppearanceDialog | Bleibt bestehen. Noch **nicht** in `SettingsView` abgebildet: Live-Vorschau mit Abbrechen-Rollback, Themenfarben-Muster mit Signet, Figuren-/Brettvorschau, Abhängigkeit „3D nur mit Marmorbrett“ (die App fällt bei 3D ohne Marmor sicher auf 2D zurück, aber das Feld wird nicht deaktiviert), Kopplung Figurenset ↔ Figuransicht (läuft über `apply_appearance`). Nichts wurde entfernt. |

## 4. Native Qualifikation Windows (TVT0325)

Umgebung: Windows 11, Python 3.14.7, Tk 9.0.4, Anzeigeskalierung 100 %, 1920×1080. Skript: echte `ChessApp` mit
Temp-Profil und echtem Bundle (Stockfish 19, NNUE, `lichess-core-20k`), Fensteraufnahmen per `PrintWindow`
(`PW_RENDERFULLCONTENT`) vom echten Fenster. Die Aufnahmen sind echte Windows-Tk-Darstellung, **aber** vom Skript gesteuert
(Events über Tk-API), nicht von einer Person per Maus und Tastatur bedient.

| Prüfpunkt | Ergebnis |
| --- | --- |
| Dreistufige Navigation (expanded, compact, hidden) | Zustand und gespeicherte Präferenz stimmen in allen drei Stufen |
| Brett-Seitenfeld (ADR-010) | Präferenz `compact` bleibt am Brett unverändert, Brett zeigt eigenes Seitenfeld |
| Arbeitskontext | Zugliste nach Brett → Start → Brett identisch |
| Einstellungsmigration, Wiederherstellung | nach Neustart mit gleichem Profil: Theme `dark`, Navigation `compact`, Sprache `en` wiederhergestellt |
| Einstellungen: Footer, Kategorien, Speichern, Verwerfen | Footer (Lizenz, Über, Weitere Projekte) sichtbar, 8 Kategorien, Speichern persistiert, Verwerfen setzt zurück |
| Größen | 480×560 (Start, nicht Brett), 860×700, 1280×800, maximiert (1920×989) je Light/DE und Dark/EN; Brett 860×700 und 1280×800 |
| Kopfzeile Einstellungen | 980, 600, 560 px ohne Überlappung |

Grenzen: **nicht ausgeführt** wurden High-DPI (nur 100 %), Screenreader (Narrator), physische Tastaturbedienung,
echte Mausrad-Hardware und macOS (kein Mac verfügbar). Im Brettaufnahmeskript wurde die Sprache ohne UI-Neuaufbau
umgeschaltet; gemischte DE/EN-Beschriftungen in den Brettaufnahmen sind ein Skriptartefakt, kein Produktbefund.
Ein Screenshot-Versuch per `CopyFromScreen` lieferte nur schwarze Bilder (Sitzung ohne sichtbaren Desktop) und wurde
verworfen. Die Bilder liegen in der Projektablage (Abschnitt 7), nicht im Repository.

## 5. D110-Regressionsprobe

`scripts/probe_native_shutdown.py <Ausgabeordner> --runs 3` mit `CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR` auf das gestagte
Windows-Bundle (Stockfish 19, NNUE, `lichess-core-20k`, SHA-256 aus `stage_offline_bundle.py` geprüft): 3/3 Läufe, Abbruch
143,9 / 152,5 / 144,9 ms, Wiederanlauf 228,3 / 150,9 / 148,1 ms, jeweils `remaining []` und SQLite-`integrity ok`; danach
kein Stockfish-Prozess. Die Probe bricht bei Restworkern oder Integritätsfehler ab.

## 6. Offene Abnahmen und Upstream-Befunde

Owner: persönliche Oberflächenabnahme, High-DPI 125–200 %, Narrator/VoiceOver, macOS nativ, echte Netzwerktrennung,
rechtliche und Signierungs-Gates, Merge-Freigabe. Upstream (Glide, hier nur dokumentiert): `SettingsView` bindet das
Mausrad per `bind_all` und verliert die Registrierung beim Neuaufbau, roher `OptionMenu` ab 5 Einträgen, feste
Suchfeldbreite in der Kopfzeile.

## 7. Persistenz

Ablage in der Projektablage (OneDrive): `.integration-handover/V0.5.0-Final-Integration-Gate-2026-12-12/` mit
Aufnahmen, `native_results.json`, D110-Ausgabe, Quellstand-Bundle, `SHA256SUMS.txt`. Lokale Integrität (SHA-256
nachgerechnet), OneDrive-Client-Status und unabhängig bestätigter Cloud-Abruf werden getrennt geführt; ein Cloud-Abruf
wurde **nicht** unabhängig bestätigt.
