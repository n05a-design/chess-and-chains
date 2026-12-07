# Paket E – Performance-Baseline und gezielte Erststart-Optimierung

- **Datum:** 2026-12-07
- **Branch:** `perf/v05-first-start-and-dashboard` (Basis `main` `71a8c21d89986f503c460a6441231be8108fb76d`)
- **Version:** V0.4.1 (keine Versionsanhebung)
- **Umgebung:** macOS Apple Silicon, Python 3.14.5, Tk 9.0, reales gestagtes Offline-Bundle `build/offline-bundle/macos-universal` (Stockfish 19, `nn-1a298aa575a0.nnue`, `lichess-core-20k` mit 20.000 validierten Rätseln aus `OneDrive-Persönlich/Github/chess-and-chains/build/offline-resources/2026-12-02/`).

## 1. Vorher-/Nachher-Messwerte (isolierte Profile, echte Ressourcen)

| Messpunkt | Vorher (`71a8c21d`) | Nachher (`perf/v05-first-start-and-dashboard`) | Veränderung |
| --- | ---: | ---: | ---: |
| Python-Modulimport (`chess_and_chains.ui.app`) | 258,43 ms | 229,00 ms | –11 % |
| Bundle-Erkennung (`discover_bundle`) | 0,45 ms | 0,55 ms | konstant |
| SQLite-Erstinitialisierung (`Database.open`) | 12,26 ms | 13,64 ms | konstant |
| Erststart Engine + NNUE + UCI-Probe (`provision_engine`) | 962,97 ms | 847,12 ms | –12 % |
| **Erststart 20.000 Rätsel validieren & indexieren (`provision_puzzle_pack`)** | **38 893,94 ms** | **10 487,69 ms** | **–73,0 % (3,71× schneller)** |
| Katalog öffnen (`open_catalog`, 20.000 Rätsel) | 12,72 ms | 14,08 ms | konstant |
| Stockfish 19 UCI + NNUE bereit (`is_ready`) | 683,73 ms | 404,99 ms | – |
| Erster echter Bot-Zug (`go movetime 200`, Stockfish 19) | 200,41 ms | 200,59 ms | 0,6 ms Overhead |
| Erste echte Analyse (`go movetime 250`, Stockfish 19) | 250,40 ms | 249,98 ms | < 1 ms Overhead |
| Tcl/Tk-Initialisierung (`tk.Tk()`) | 923,15 ms | 811,67 ms | konstant |
| Erststart sichtbares Hauptfenster (`ChessApp`, frisches Profil) | 2 827,40 ms | 2 897,49 ms | konstant |
| E2: Wiederstart idempotente Engine-Prüfung | 105,29 ms | 109,31 ms | konstant |
| E2: Wiederstart idempotente Katalog-Prüfung | 28,24 ms | 27,95 ms | konstant |
| E2: Warmstart sichtbares Hauptfenster (30 Partien, 10 Stellungen, 20k-Katalog) | 906,16 ms | 971,71 ms | < 1 s |
| E3: `ChessHome.refresh()` gesamt (inkl. `root.update()`) | 240,56 ms | 238,33 ms | konstant |
| E3: Alle 7 Dashboard-SQLite-Abfragen zusammen | 1,18 ms | 1,16 ms | kein DB-Engpass |
| E3: Theme-Wechsel Hell ↔ Dunkel | 385,53–432,80 ms | 390,01–435,06 ms | konstant |
| E3: Sprachwechsel DE ↔ EN | 431,72–456,73 ms | 449,34–464,61 ms | konstant |

## 2. Identifizierter Hauptengpass und gezielte Optimierung (E4)

`cProfile` auf 1.000 realen Lichess-Rätseln zeigte, dass ~88 % der 38,9 s Erststart-Katalogvalidierung aus zwei vermeidbaren Allokations- und Scan-Schleifen im Regelkern (`src/chess_and_chains/chess/rules.py` und `game.py`) stammten:

1. **`ChessRules.legal_moves` / `_leaves_king_in_check`:** Für jeden pseudolegalen Zug wurde bisher ein vollständiges `GameState`-Objekt inkl. 64-Felder-`__post_init__`-Typprüfung und `king_square()`-Volllauf allokiert. Die Prüfung erfolgt jetzt auf einer flachen 64-Elemente-Kopie ohne temporäre `GameState`-Allokation.
2. **`ChessRules.is_square_attacked`:** Ersetzt den 64-Felder-Volllauf durch gezielte Rückwärtssuche vom Zielfeld (2 Bauernfelder, ≤ 8 Springerfelder, ≤ 8 Königsfelder, 4 Diagonal- und 4 Orthogonalstrahlen).
3. **`ChessRules.has_legal_move` in `ChessGame.outcome`:** Bei `adjudicate_forced_capture_draws=False` (wie in `validate_solution_line`) bricht die Prüfung auf Schachmatt/Patt beim ersten legalen Zug ab, statt alle legalen Züge auszuzählen.

**Integritätsgarantie:** Sämtliche SHA-256-Hashprüfungen, Manifest-Prüfungen und die vollständige regelkonforme Zugvalidierung aller 20.000 Lichess-Rätsel bleiben vollständig unverändert.

## 3. Unabhängige differenzielle Regelkernprüfung & 3-Lauf-Streuung

- **Differenzieller Abgleich (`71a8c21d` Original vs. optimierte Implementierung):**
  - Korpus: **1.013 Positionen** (alle 6 Standard-Perft-Stellungen, 7 Randfälle inkl. Matt/Patt/En-passant/Fesselung/Umwandlung/totes Material, sowie **1.000 reale Lichess-Rätselpositionen** aus `lichess-core-20k`).
  - Prüfumfang: **129.664** Feld-Angriffsprüfungen (alle 64 Felder × beide Farben), `legal_moves()`, `has_legal_move()`, `is_in_check()`, `ChessGame.outcome()` (`adjudicate_forced_capture_draws=False/True`) und **1.325** `apply()`-Zugübergänge — **0 Abweichungen**.
  - Dauerhafter unabhängiger Orakel-Regressionstest in `tests/test_chess_core.py` (`test_differential_rules_oracle_all_squares_and_outcomes`).
- **Reproduzierbare 3-Lauf-Streuung (`python scripts/perf_baseline.py --runs 3 --no-ui`, Commit `0c04c73d`):**
  - `e1_provision_20k_pack_ms`: Min **10 472,02 ms**, Median **10 968,18 ms**, Max **12 102,82 ms**, Stdev **835,97 ms** (gegenüber Vorher 38 893,94 ms = **3,55× schneller im Median**).
  - `e1_provision_engine_and_nnue_ms`: Min 813,45 ms, Median **871,16 ms**, Max 1 022,36 ms (Stdev 107,89 ms).
  - `e1_load_indexed_20k_ms`: Min 12,44 ms, Median **12,71 ms**, Max 13,50 ms (Stdev 0,55 ms).
  - `e2_reprovision_pack_ms`: Min 21,80 ms, Median **22,21 ms**, Max 24,68 ms (Stdev 1,56 ms).

## 4. Verifikation

- `tests.test_chess_core` (19/19 inkl. unabhängigem Orakel-Test), `tests.test_training` — PASS.
- `ruff check .`, `scripts/ci_tests.py inventory`, `headless`, `gui`, `pytest`, Coverage ≥ 78 % (80 %), Shell-/Bento-Selbsttests 16/16 — vor Push ausgeführt.
