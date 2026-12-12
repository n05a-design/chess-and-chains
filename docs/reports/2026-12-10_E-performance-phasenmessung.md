# Paket E – Phasengetrennte Performance-Messung und zwei gezielte Optimierungen

- **Datum:** 2026-12-10
- **Basis:** `main` `faf99cbdf231b95288d065d6e08052a15ad149ff` · **Version:** V0.4.1 (unverändert)
- **Status:** IMPLEMENTED · TESTED unter Linux/Tk 8.6 mit teilweise synthetischen Ressourcen · macOS/Windows NOT TESTED
- **Bezug:** ergänzt den Bericht [Paket E – Performance-Baseline (macOS, echte Ressourcen)](2026-12-07_E-performance-baseline-und-optimierung.md) und `scripts/perf_baseline.py`. Keine dort bereits umgesetzte Optimierung wurde wiederholt.

Fortsetzung und native Vorher-/Nachher-Messung am tatsächlichen Tk-Öffnungspfad: [Performance E2](2026-12-12_V05-E2-asynchronous-study-loading.md).

## 1. Messumgebung und Kennzeichnung

| Punkt | Wert |
| --- | --- |
| System | Linux x86-64 (Cloud-Container, 4 vCPU, 15 GB), Python 3.12.3, Tk 8.6.14, Xvfb |
| Engine | **Echt:** offizielles Stockfish-19-Release `stockfish-linux-x86-64-universal` (SHA-256 `0f83d24c…c12da19`, eingebettetes Netz). Nur Messung, **nicht** im Ressourcenmanifest (kein Linux-Artefakt freigegeben). |
| NNUE | **Nicht verfügbar** (Quelle im Container gesperrt). Hash-Kosten mit einer Datei gleicher Größe (98.511.183 Byte) gemessen; UCI-Bereitschaft mit dem eingebetteten Netz. |
| Rätselpaket | **Synthetisch:** 20.000 regelgeprüfte Rätsel aus gesetzten Zufallspartien (Seed 20261207, Zuglänge 2–8 Halbzüge), gleicher Pfad wie `lichess-core-20k`. Das echte Paket war im Container nicht erreichbar. |
| Profile | Je Lauf frischer temporärer Profilordner, jede Phase in eigenem Interpreter, 3 Läufe, Median (Min/Max in den JSON-Ergebnissen). |

Absolutwerte sind deshalb **Linux-Containerwerte**. Verhältnisse und Engpassrangfolge sind übertragbar; die Abnahme auf macOS/Windows mit echtem Paket steht aus (Abschnitt 6).

## 2. Messwerkzeug

`scripts/perf_phases.py` misst getrennt, jeweils in einem frischen Prozess:

- Kaltimport (`-X importtime`, Rangliste für Lazy-Import-Kandidaten);
- Binary-Hash, NNUE-Hash, UCI-Probe, Paket-Hash, Paket-Parsen, Zugzeilen-Revalidierung, SQLite-Indexierung, `provision_engine`/`provision_puzzle_pack` gesamt und der idempotente Wiederstartpfad;
- Engine-Prozesskosten (Start bis `uciok`, `isready`, erste Analyse 250 ms, Beenden, Spitzen-RSS des Engine-Prozesses);
- echte App über `launch()`: Hauptfenster sichtbar, Dashboard bedienbar, Ressourcen bereit, Tk-Ereignisschleifen-Latenz **während** der Hintergrundbereitstellung, SQL-Anweisungen je `ChessHome.refresh()`, Figurendarstellung kalt/gecacht, Spitzen-RSS;
- Wiederstart mit demselben Profil;
- Dashboard-Viewmodel mit 300 Partien/2.000 Rätselversuchen (Anweisungszahl, Wiederholung);
- große Studienbäume (421 und 9.323 Knoten): Import, kaltes Laden, Öffnen wie im Studiendialog.

```bash
python3 scripts/perf_phases.py --bundle auto --runs 3 --out perf.json          # echtes Bundle
xvfb-run -a python3 scripts/perf_phases.py --bundle synthetic \
    --engine <stockfish-binary> --runs 3 --out perf.json                        # Container
python3 scripts/perf_phases.py --groups core,ui --runs 3                        # Teilmenge
```

Das Werkzeug lädt nichts herunter, schreibt nur in temporäre Profile und `build/perf-cache/` (ignoriert) und schwächt keine Prüfung ab.

## 3. Ergebnisse (Median aus 3 Läufen)

| Phase | `faf99cb` | dieser Stand | Anmerkung |
| --- | ---: | ---: | --- |
| Interpreter + Importe bis Tk-Start | 0,28 s | 0,29 s | im Prozess ≈ 0,2 s Import |
| **Hauptfenster sichtbar** (Prozessstart → gemappt) | 1,09 s | 1,08 s | davon ≈ 0,42 s Figurenatlas, s. 4.3 |
| **Dashboard bedienbar** (erstes Idle nach Sichtbarkeit) | 1,09 s | 1,08 s | |
| **Ressourcen bereit** (Engine + 20k-Katalog aktiv) | 17,09 s | **12,45 s** | –27 % |
| Ereignisschleife während Bereitstellung p50 / p95 / max | 25 / 58 / 79 ms | 15 / 47 / 66 ms | keine Hänger > 100 ms |
| Engine-Binary-Hash (103 MB) | 74 ms | 73 ms | |
| NNUE-Hash (98,5 MB, Platzhalter gleicher Größe) | 68 ms | 67 ms | |
| UCI-Probe (Start, Hash, `uci`, `isready`) | 617 ms | 593 ms | |
| Paket parsen ohne Revalidierung | 386 ms | 381 ms | |
| **Zugzeilen-Revalidierung 20.000 Rätsel** | 13.404 ms | **9.119 ms** | –32 %, s. 4.1 |
| SQLite-Indexierung 20.000 Rätsel | 1.577 ms | 1.497 ms | |
| `provision_puzzle_pack` gesamt | 15.668 ms | **10.789 ms** | –31 % |
| Wiederstart: Engine-/Paketprüfung | 74 / 21 ms | 73 / 20 ms | NNUE und Binary werden weiter gehasht |
| **Wiederstart sichtbares Fenster** (gleiches Profil) | 1,06 s | 1,08 s | Ressourcen 1,16 s bereit |
| Engine Start bis `uciok` / `isready` | 393 / 0,1 ms | 388 / 0,1 ms | Netzladen im Start enthalten |
| Erste Analyse (`go movetime 250`) | 250,4 ms | 250,1 ms | < 1 ms Overhead |
| Stockfish-Prozess Spitzen-RSS | 318 MB | 318 MB | eingebettetes Netz + Standard-Hash |
| App-Prozess Spitzen-RSS Erststart / Wiederstart | 106 / 98 MB | 107 / 98 MB | Kernphasen allein 121 MB |
| `ChessHome.refresh()` | 21 ms, 14 SQL | 21 ms, 14 SQL | kein DB-Engpass |
| `build_dashboard_view` (300 Partien, 2.000 Versuche) | 17 ms, 6 SQL | 17 ms, 6 SQL | |
| Figuren 36 Bilder kalt / gecacht | 2,0 / 0,04 ms | 1,9 / 0,04 ms | Atlas bereits geladen |
| **Studie 9.323 Knoten öffnen** (Laden + Baumnotation) | 5.332 ms | **2.107 ms** | –60 %, s. 4.2 |
| Studie 9.323 Knoten importieren | 2.744 ms | 2.066 ms | |
| Studie 421 Knoten öffnen | 230 ms | 91 ms | |

Rohdaten: `docs/reports/assets/2026-12-10_E-perf/` (`perf_faf99cb.json`, `perf_after.json`, `data_*.json`).

Vergleich mit den historischen Windows-Werten: Die damalige Erstbereitstellung von ca. 90 s wird auf diesem Stand nicht mehr erreicht (macOS-Bericht vom 07.12.: 10,5 s Paket, hier 10,8 s synthetisch). Der Windows-Lauf vom 08.12. (Tk 9.0, echte Ressourcen) meldete 14,6 s Paketbereitstellung, 1,59 s erstes Fenster und 1,44 s Warmstart. Der historische Wiederstart von 0,27 s hatte eine andere Messgrenze; hier wird ab Prozessstart bis zum gemappten Fenster gemessen, also einschließlich Interpreterstart, Importen, Tk und erster Darstellung.

## 4. Engpässe und Maßnahmen

### 4.1 Revalidierung: Zugobjekte (umgesetzt)

`cProfile` über die Paketrevalidierung zeigte 7,1 Mio. Aufrufe von `Move.__post_init__` (≈ 20 % der Laufzeit): Die Zuggenerierung erzeugte und prüfte immer wieder identische, unveränderliche `Move`-Objekte. `chess/rules.py` nutzt jetzt eine vorab geprüfte Tabelle aller 4.032 Normalzüge und der Umwandlungszüge (1.008 Feldpaare mit je vier Figuren). `Move` ist ein eingefrorener Wertetyp; geteilte Instanzen sind von neuen nicht unterscheidbar. Keine Legalitäts-, Hash- oder Rätselprüfung entfällt. Kosten: ≈ 6 ms zusätzlicher Modulimport. Der differenzielle Orakeltest aus PR #69 und ein neuer Tabellentest (`test_shared_move_table_matches_fresh_validated_moves`) sichern die Gleichheit ab.

### 4.2 Studie öffnen: doppelte Notation (umgesetzt)

`StudyRepository.load_game()` validiert alle Zweige über `StudyGame.notation()`, und der Studiendialog berechnet dieselbe Notation für den Baum erneut – beides auf dem Tk-Thread. Ein LRU-Cache mit vier Einträgen für erfolgreiche Ergebnisse (Schlüssel: das unveränderliche Spiel) entfernt den zweiten Durchlauf. Ungültige Spiele werden nie gecacht und lösen bei jedem Aufruf erneut aus; Aufrufer erhalten eine eigene Kopie (Test `test_notation_cache_returns_copies_and_never_caches_invalid_games`).

### 4.3 Figurenatlas unter Tk 8.6 (Befund, nicht umgesetzt)

Unter Tk 8.6 (kein natives SVG) lädt `OwnerSvgPieces` beim ersten Zeichnen den gesamten Atlas `fallback.png` (1536 × 2968 RGBA) – vor der ersten Fensterdarstellung:

| Figurensatz | Atlas-Dekodierung |
| --- | ---: |
| `original` (Standard) | 416–427 ms |
| `classic` | 515–537 ms |
| `top` | 1.456–1.465 ms |

Das sind ≈ 40 % der Zeit bis zum sichtbaren Fenster und tritt bei jedem Wechsel des Figurensatzes erneut auf. Benötigt wird jeweils nur ein Größenband. **Vorschlag (eigener PR):** `scripts/build_piece_fallback.py` erzeugt zusätzlich je Band eine kleine PNG; `pieces.py` lädt nur das benötigte Band. Das ändert abgeleitete Assets und Paketinhalte und braucht deshalb einen eigenen Prüfweg. Relevant für alle Tk-8.6-Umgebungen; mit Tk 9 (natives SVG) nicht. Der Windows-Lauf vom 08.12. ([Bericht](2026-12-08_V05-local-first-reconciliation.md)) nutzte Python 3.15.1 mit Tk 9.0; welche Tk-Version der Produktbuild je Plattform bündelt, ist beim Build zu bestätigen.

### 4.4 Weitere Befunde

- **Reaktionsfähigkeit beim Erststart:** Die Bereitstellung läuft im Hintergrundthread; durch die GIL-Konkurrenz verspätet sich die Tk-Schleife um p95 47 ms, maximal 66 ms. Kein Hänger über 100 ms. Laut Code zeigt die Startseite währenddessen den Engine-Zustand „wird geprüft“ (`EngineState.CHECKING`); eine Sichtprüfung der Texte war nicht Teil dieser Messung. Keine Maßnahme nötig; Prozessauslagerung wäre erst bei sichtbaren Hängern gerechtfertigt.
- **Studien auf dem Tk-Thread:** Auch nach 4.2 blockiert das Öffnen einer 9.300-Knoten-Studie ≈ 2,1 s. Vorschlag: Laden und Validieren in einen Hintergrundauftrag verlagern (UI-Paket, eigener PR).
- **Wiederstart:** Engine-Binary und NNUE werden bei jedem Start vollständig gehasht (≈ 140 ms Linux, im Hintergrund). Das bleibt bewusst so (Integritätsgarantie aus Paket 3.4).
- **Engine-Prozess:** 318 MB RSS und ≈ 390 ms Start sind Netzladen plus Standard-Hash. Wiederverwendung des Prozesses und Thread-/Hash-Vorgaben sind offene Owner-Entscheidungen aus dem Audit vom 05.12.
- **Lazy-Imports:** Der UI-Import kostet im Prozess ≈ 0,2 s; größter Block ist `application.commands`/`errors` → `storage.database` (≈ 90 ms), der beim Start ohnehin gebraucht wird. Kein lohnender Kandidat.
- **Dashboard-Abfragen und SVG-Rendering:** 14 Anweisungen in 21 ms je Aktualisierung, gecachte Figuren 0,04 ms. Kein Handlungsbedarf.

## 5. Prüfungen (Linux, Python 3.12.3, Tk 8.6.14, Xvfb)

| Befehl | Ergebnis |
| --- | --- |
| `python -m ruff check .` | Exit 0 |
| `python -m mypy` | 38 Dateien, keine Befunde |
| `python -B scripts/ci_tests.py inventory` | 943 Tests erfasst |
| `python -B scripts/ci_tests.py headless` | OK |
| `xvfb-run -a python -B scripts/ci_tests.py gui` | 238 Tests OK (1 skip) |
| `python -B scripts/ci_tests.py pytest` | 11 passed |
| `scripts/check_policy.py`, `scripts/verify_document_links.py` | PASS |
| `python -B -m unittest tests.test_chess_core tests.test_study_pgn tests.test_study_position` | 36 Tests OK |

Coverage-Gate und Tk-9-/Windows-Matrix laufen in der CI des PR.

## 6. Offen

- NOT TESTED: Lauf mit echtem Bundle (`--bundle auto`) auf macOS Apple Silicon und Windows x64, inklusive echter NNUE und echtem `lichess-core-20k`.
- Vorschlag PR „Figurenatlas je Größenband“ (4.3) und PR „Studie im Hintergrund laden“ (4.4).
- Owner-Entscheidung Engine-Prozesswiederverwendung/Threads/Hash (Audit 05.12.) unverändert offen.

KI-Unterstützung: Messwerkzeug, Messungen, Optimierungen und dieser Bericht wurden mit Claude erstellt; die Produktabnahme bleibt beim Owner.
