# E08-C – Native Product Acceptance & UX Quality Gate

**Datum:** 2026-12-01
**Status:** **PARTIALLY COMPLETE / BLOCKED** – automatisierte Tk- und Repository-Abnahme PASS; native Sicht-, Screenshot-, DPI- und VoiceOver-Abnahme offen.

## Commit- und Repository-Abgleich

| Prüfpunkt | Ergebnis |
|---|---|
| Repository-Pfad | `$REPO_ROOT` |
| Remote | `origin https://github.com/n05a-design/chess-and-chains.git` |
| Arbeitsbaum vor Prüfung | sauber (`git status --short` leer); keine uncommitteten Benutzeränderungen |
| Branch | `alexmendler333-lang-chess-product-experience-3c3` |
| Ausgangs-HEAD | `6317669e9b51ca0a390fef25d2775b9be08dcf5e` |
| Ausgangscommit | E08-B `feat(e08b): refine dashboard product experience` |
| E08-A / E08-B-Vorfahren | `5afb8e0` und `f31fbdd` sind vorhanden und liegen in der HEAD-Historie |
| Fetch | `git fetch --prune origin` abgeschlossen |
| `origin/main` nach Fetch | `9c6104057e56998a1bb4741bf8dacabd748df287` |
| Vergleich mit `origin/main` | 3 Commits ahead, 0 behind; kein passender Remote-Featurebranch |
| Historie vor Bericht | `5afb8e0` → `f31fbdd` → `6317669` |
| Änderungen an anderen Branches/Worktrees | keine |

Es wurden weder Reset/Clean noch Push, Merge, Tag oder Release ausgeführt. Da keine Codekorrektur
aus einem reproduzierten UI-Mangel erforderlich war, bleibt der E08-C-Code-Basiscommit
`6317669` unverändert; dieser Bericht und der Berichtsindex werden separat lokal committet.

## Pflichtlektüre und Dokumentenabgleich

| Dokument | Ergebnis |
|---|---|
| `AGENTS.md`, `MANIFEST.md` | vorhanden und gelesen |
| `project-manifest.json`, `docs/roadmap/ROADMAP.md`, `docs/roadmap/WORK_PACKAGES.md` | vorhanden und gelesen |
| `docs/reports/2026-12-01_E08-dashboard-redesign.md` (E08-A) | vorhanden und gelesen |
| `docs/reports/2026-12-01_E08B-product-excellence.md` | vorhanden und gelesen |
| `GLIDE_INTEGRATION_MANIFEST.json`, `GLIDE_DEVELOPMENT_CONTRACT.md` | vorhanden und gelesen |
| `src/glide_shell/SHELL_MANIFEST.json` | vorhanden und gelesen |
| `src/glide_bento/BENTO_MANIFEST.json` | vorhanden und gelesen |
| `src/glide_shell/ECOSYSTEM_CATALOG.json` | vorhanden und gelesen; verifizierter Offline-Snapshot vom 2026-11-29, kein Live-Upstream-Abgleich |
| ADR-000, ADR-001, ADR-002, ADR-005, ADR-006 und `ADR_INDEX.md` | vorhanden und gelesen; offene Owner-/Lizenz-/Release-Gates bleiben unverändert |
| `docs/design/GLIDE_DESIGN_CONTRACT.md`, `docs/design/CONNECTED_SYSTEM.md` | vorhanden und gelesen |
| `src/glide_shell/DESIGN_RICHTLINIEN.md`, `src/glide_bento/BENTO_DESIGN_CONTRACT.md` | vorhanden und gelesen |
| `docs/qa/TEST_PLAN.md`, `docs/qa/PRODUCT_ACCEPTANCE_MATRIX.md`, `docs/qa/PRODUCT_WORKFLOW_ACCEPTANCE.md` | vorhanden und gelesen |

Kein angefordertes Dokument musste ersetzt oder durch eine neue Dokumentationsstruktur ergänzt
werden. `BENTO_MANIFEST.json` ist das vorhandene Bento-Komponentenmanifest.

## Tatsächlich geprüfte Plattform

- **PASS:** lokales macOS `27.2.1`, Apple Silicon arm64; Python `3.14.5`; Tk/Tcl `9.0.3`, Windowing-System `aqua`.
- **PASS:** `tk scaling = 1.3346238938053097`; Screen-Bereich `1710 × 1112` Tk-Pixel.
- **BLOCKED:** tatsächliche visuelle Beobachtung des App-Fensters. Computer-Use listete nur ChatGPT
  und GitHub Copilot, keine Chess-&-Chains-App oder startbare Projektanwendung. Es wurden keine
  nativen Screenshots behauptet oder erzeugt.
- **NOT TESTED:** Windows, Linux und physische macOS-Geräte mit explizitem 100/150/200-%-Scaling.
  Der Tk-Skalierungswert allein ist kein Nachweis einer Retina- oder OS-DPI-Abnahme.

Die aktuelle Anwendung wurde in echten lokalen Tk-`ChessApp`-Instanzen über den Projekt-`AppHost`
für Tests und Geometrie-Sweeps aufgebaut. Das ist automatisierte Tk-Integration und kein Ersatz
für die geforderte Sichtprüfung des interaktiven nativen Fensters.

## Visuelle und responsive Prüfmatrix

Der Geometrie-Sweep verwendete die fünf angeforderten Zielgrößen und 12 Theme-Kennungen
(10 kanonische Themes, `system` und Kompatibilitätsalias `w06-provisional`) in Deutsch und
Englisch: 120 Kombinationen. Pro Kombination wurden primäre Aktion und Brettvorschau auf
Erreichbarkeit/Existenz geprüft. Zusätzlich wurden für die Fenstergrößen die sieben Bento-Karten
auf horizontale Begrenzung und gegenseitige Überschneidung geprüft.

| Gewünschte Größe | Tatsächlich gesetzte Tk-Geometrie | Bento-Spalten | Sichtbare Karten | Primäraktion | Rahmen/Überlappung | Ergebnis |
|---|---:|---:|---:|---|---|---|
| 1024 × 768 | 1024 × 768 | 2 | 7 | gemappt, 144 px breit | keine horizontale Abschneidung, keine Überlappung | PASS |
| 1280 × 800 | 1280 × 800 | 3 | 7 | gemappt, 177 px breit | keine horizontale Abschneidung, keine Überlappung | PASS |
| 1440 × 900 | 1440 × 900 | 3 | 7 | gemappt, 177 px breit | keine horizontale Abschneidung, keine Überlappung | PASS |
| 1920 × 1080 | 1710 × 1042 (Displaygrenze) | 3 | 7 | gemappt, 177 px breit | keine horizontale Abschneidung, keine Überlappung | BLOCKED für exakte Zielgröße; verfügbare Fläche PASS |
| 2560 × 1440 | 1710 × 1042 (Displaygrenze) | 3 | 7 | gemappt, 177 px breit | keine horizontale Abschneidung, keine Überlappung | BLOCKED für exakte Zielgröße; verfügbare Fläche PASS |

Die Brettvorschau maß bei diesem Sweep 240 × 240 Tk-Pixel. Dies belegt Widget-Geometrie,
nicht die optische Lesbarkeit der Figuren oder die visuelle Qualität der Gesamtkomposition.

| Visueller Aspekt | Status | Nachweis/Grenze |
|---|---|---|
| Dashboard/Hero, Aktionen, Brettvorschau, Bento-Flächen | BLOCKED | keine native Screenshot-/Sichtbeobachtung verfügbar |
| Layout-Bounds und Bento-Überlappungen | PASS | echte Tk-Widget-Geometrie bei verfügbaren Größen |
| 10 kanonische Themes, `system`, Legacy-Alias | PASS | 120 Tk-Kombinationen mit DE/EN und fünf Größen; keine Widget-/Aktionsausfälle |
| Dark/Light visuelle Farbwirkung | BLOCKED | Themewechsel automatisiert; keine Pixel-/Sichtabnahme |
| Markenlogo und originale Figuren | PASS für Regression, NOT TESTED visuell | Asset-/Brandtests in Vollsuite; tatsächlicher Screenshot fehlt |
| Leer-/Lernfortschritt-Zustände | PASS für Codepfadtests, NOT TESTED visuell | leere und gefüllte DTO-/UI-Zustände in automatisierten Tests |
| Konsistenz zwischen Dashboard und Partie | PASS für Funktionsintegrität, NOT TESTED visuell | Board-/Controllerzustand in UI-Regression erhalten |

## Produktive User Journeys

| Journey | Status | Tatsächlicher Nachweis |
|---|---|---|
| Anwendung starten / Startseite als erste Ansicht | PASS automatisiert; native Sicht BLOCKED | `test_e07b_home_and_catalog_preserve_the_live_board`, AppHost-/Headless-Checks |
| Lokale Partie öffnen/spielen | PASS automatisiert | Dashboard-/Brettregression mit echtem legalem Zug; `test_startup_resumes_autosave_with_redo_without_library_entry` |
| Bot-Partie mit echter Engine | BLOCKED | keine für diesen Lauf konfigurierte Engine benutzt; kein Mock als echte Schach-KI ausgegeben |
| Fehlende Engine und Setup-Weg | PASS automatisiert | `test_home_hero_uses_live_position_and_safe_bot_setup` prüft den bestehenden Setup-Pfad |
| Puzzle starten, Fortschritt und lokale Pakete | PASS automatisiert | Puzzle-UI- und Packimport-/Neustarttests |
| Gespeicherte Partie öffnen/fortsetzen | PASS automatisiert | `test_open_saved_game_to_continue_and_keep_recorded_results` |
| Training fortsetzen / Fortschritt speichern | PASS automatisiert | Puzzle-UI, Packfortschritt und Restart-Regressions |
| Erscheinungsbild ändern | PASS automatisiert | Appearance-Dialogtest und Theme-Sweep |
| Sprache wechseln | PASS automatisiert | DE/EN-Sweep und i18n-Parität |
| Zum Dashboard zurückkehren | PASS automatisiert | E07-B Home-/Board-/Puzzle-Navigationstest |
| Schließen und gespeicherte Sitzung erneut öffnen | PASS automatisiert | Session-Reopen/Redo-Test; gezielte UI-Recovery-Tests |
| Physische Bedienung aller Wege am nativen Fenster | NOT TESTED | kein App-Fenster über Computer-Use verfügbar |

Der historische `verify_user_journeys.py`-Lauf wurde nicht als E08-C-Nachweis wiederverwendet:
er ist ein älterer Stand und benötigt konkrete lokale Engine-/Paketartefakte.

## Accessibility und native Bedienqualität

| Bereich | Status | Befund |
|---|---|---|
| DE/EN-Katalogparität und Lokalisierung | PASS | Tests in Vollsuite und gezieltem Journey-Lauf |
| Textkontrast (Shell-Themes) | PASS automatisiert | `test_27_wcag_contrast_across_all_ten_glide_themes`; Shell-Farbrollenprüfung |
| Dashboard-Aktionswege per Tab/Enter und Fokusreihenfolge | NOT TESTED nativ | generische Shell-/Brett-/Dialogtastaturtests bestehen; Dashboard-Fokusfolge nicht manuell beobachtet |
| Sichtbarkeit des Fokusindikators im Dashboard | NOT TESTED nativ | keine native Pixel-/Sichtprüfung |
| Dialog-Escape und Fokusrückgabe | PASS automatisiert | `modal_session` und Dialog-/Tastaturregressionen |
| Farbunabhängige Statusvermittlung | NOT TESTED visuell | native Verständlichkeitsprüfung fehlt |
| Reduced Motion / Abschalten von Animationen | PASS automatisiert, NOT TESTED visuell | Shell-Motion-Selbsttest und Einstellungsregression; Übergangswirkung nicht visuell geprüft |
| macOS VoiceOver | BLOCKED | keine App-AX-/VoiceOver-Prüfung; keine Aussage über tatsächliche Ansagen |
| Native OS-/Retina-Skalierung und 100/150/200 % | NOT TESTED | Tk scaling erfasst, OS-Skalierungsstufen nicht umgestellt |
| Screenreader auf Windows/Linux | NOT TESTED | Geräte-/Plattformzugriff fehlt |

## Befunde und Korrekturen

- Keine reproduzierbaren P0-, P1- oder P2-Fehler in der aktuellen automatisierten Suite oder den
  gemessenen Tk-Geometrien festgestellt; daher keine Produktcodeänderung.
- Der echte Bot-Start blieb wegen fehlender Engine-Konfiguration BLOCKED. Die vorhandene
  Engine-Einrichtungsaktion funktioniert laut gezieltem UI-Test als Fallback.
- 1920×1080 und 2560×1440 konnten mit der vorhandenen Displayfläche nicht exakt gesetzt werden;
  der Fenstermanager begrenzte auf 1710×1042. Kein Fehler der Anwendung daraus abgeleitet.
- P3-Redesigns wurden nicht vorgenommen.

## Regression, Repository und Offline-Funktion

Alle Befehle wurden im isolierten lokalen Profilkontext oder ohne Profildaten ausgeführt:

| Befehl | Ergebnis | Exit |
|---|---|---:|
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c-regression PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | 608 Tests bestanden in 170.953 s | 0 |
| Gezielter UI-/Journey-Lauf aus `tests.test_glide_shell_integration`, `tests.test_app_integration`, `tests.test_final_audit`, `tests.test_i18n` | 16 Tests bestanden in 7.213 s | 0 |
| `cd src && python3 -m glide_shell.selftest` | Shell 0.12.0: 16/16 | 0 |
| `cd src && python3 -O -m glide_shell.selftest` | Shell 0.12.0: 16/16 | 0 |
| `python3 -B -m glide_bento.selftest` | Bento 0.5.1: 16/16 | 0 |
| `python3 -B scripts/verify_glide_integration.py` | E07-B-Konformität bestätigt | 0 |
| `python3 -B scripts/verify_starter.py` | PASS (Struktur/Status) | 0 |
| `python3 -B scripts/verify_document_links.py` | PASS | 0 |
| `python3 -B scripts/check_policy.py` | PASS | 0 |
| `python3 -B -m compileall -q src app scripts tests` | PASS | 0 |
| `python3 -B scripts/ci_tests.py inventory` | 619 Tests gesammelt, Suite-Inventar ausgegeben | 0 |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c-offline PYTHONPATH=src python3 -B scripts/verify_python_offline.py` | Socket-Audit blockiert Netzzugriff; PGN/Archiv-Roundtrip PASS; 5 Demo-Rätsel | 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c-cli python3 -m chess_and_chains --version` | `Chess & Chains V.0.4.0` | 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-e08c-cli python3 -m chess_and_chains --headless-check` | PASS; keine Engine gebündelt | 0 |

Der gezielte UI-Aufruf wurde zunächst einmal mit einem nicht vorhandenen Testklassennamen
abgesetzt (unittest-Ladefehler, kein Produktfehler). Nach Abgleich der tatsächlichen Klassennamen
lief der korrigierte Lauf mit 16/16 Tests erfolgreich.

## Framework-Kompatibilität

- Shell 0.12.0 / Bento 0.5.1, Quell-Checkpoint `e950875776234c7409f163f8f2fc3cb3c16b4d8c`.
- Beide Teilmanifeste sowie das Integrationsmanifest blieben unverändert.
- `verify_glide_integration.py` und beide Selbsttests PASS.
- Keine Datei unter `src/glide_shell/` oder `src/glide_bento/` geändert.
- Host-/Schach-Domäne bleibt im Chess-&-Chains-Adapter; keine Domain-Abhängigkeit in gemeinsamen Komponenten.
- Ecosystem Catalog bleibt der gepinnte Offline-Snapshot; es wurde keine fremde Repository-Kopie aktualisiert.

## Manuelle native Abnahme-Checkliste (offen)

- [ ] Sichtbares frisches macOS-Fenster mit E08-C-Commit und temporärem leerem Profil öffnen.
- [ ] Screenshots mit Datum/Commit, Fenstergröße, Theme und Sprache für jede geprüfte Matrixzelle ablegen.
- [ ] Dashboard, Hero, Figurenrendering, Markenlogo, Kartenabstände, Brettansicht und Primäraktionen visuell bewerten.
- [ ] Die fünf geforderten Fenstergrößen prüfen; bei 1920×1080 und 2560×1440 ein Gerät mit ausreichender Arbeitsfläche verwenden.
- [ ] Alle Themes, Deutsch/Englisch sowie leeren und befüllten Trainingsstand visuell prüfen.
- [ ] Human-vs-human, Puzzle, gespeicherte Partie und Engine-Setup/echte Engine nur mit freigegebenem Testprofil prüfen.
- [ ] Tab/Shift-Tab, Fokusindikator, Enter/Space, Escape, Dialog-Fokusrückgabe und Fokus nach Rückkehr zum Dashboard prüfen.
- [ ] VoiceOver-Ansagen und Semantik für Hero, Buttons, Status, Karten und Brett auf macOS protokollieren.
- [ ] Tatsächliche OS-Skalierung/Retina auf unterstützten Geräten sowie Lesbarkeit und Button-Schutz prüfen.
- [ ] Fenster während der Interaktion in der Größe ändern; Clipping, Überlappung, Reflow und Rendering-Latenz visuell beurteilen.
- [ ] App schließen und neu starten; aktive Partie, gespeicherte Daten und Fortschritt bestätigen.

## Empfehlung und Übergabe

Nächster Schritt: native App im Computer-Use-fähigen macOS-Desktop bereitstellen und diese offene
Checkliste mit echten Screenshots abschließen. Erst danach E08-C von BLOCKED auf vollständig
abgenommen setzen. Windows-/Linux- und VoiceOver-/DPI-Nachweise sind eigene Plattformgates.
Engine-/Lizenz-, Asset- und Release-Entscheidungen bleiben gemäß ADR-001/005/006 offen.

**Finaler E08-C-Status:** automatisierte lokale Checks **PASS**; native Produktabnahme
**BLOCKED / NOT TESTED**. Kein Release- oder Owner-Acceptance-Status abgeleitet.
