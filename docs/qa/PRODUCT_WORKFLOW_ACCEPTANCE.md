# Product Workflow Acceptance – Cross-Feature User Journeys (`UJ01`–`UJ16`)

**Status:** `VERIFIED` (Apple Silicon macOS, Python 3.14.5, Tk/Tcl 9.0.3, `sandbox-exec` netzwerkgesperrt)  
**Produktstand:** `V.0.3.0` · SQLite `V15` · Glide Shell `0.6.2` (unverändert)  
**Reproduzierbarer Nachweis-Runner:** `scripts/verify_user_journeys.py`

```bash
sandbox-exec -p '(version 1) (allow default) (deny network*)' \
  env PYTHONPATH=src:scripts CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 \
  python3 scripts/verify_user_journeys.py \
  --registry /Users/shaye/.local/share/chess-and-chains-iv-a/2026-11-28/stockfish-19/test-profile/learning/engine_registry.sqlite3 \
  --engine-id 9d52cd79-33d4-4a41-9ee8-3f3eac50319f \
  --pack-dir /Users/shaye/.local/share/chess-and-chains-iv-a/2026-11-28/stockfish-19/test-profile/learning/puzzle_packs
```

## 1. Abgrenzung Headless vs. Native UI

- **Headless / Service-Ebene (`scripts/verify_application_integration.py --strict`, `tests/test_application.py`, `tests/test_storage.py`):** Prüft fachliche Verträge, SQLite-V15-Transaktionen, Stockfish-19-Analyse, Katalog-20k-Abfragen, Migrations- und Restore-Pfade ohne Tk-Eventloop.
- **Native UI-Ebene (`tests/test_app_integration.py`, `scripts/verify_user_journeys.py`):** Prüft dieselben Fachdienste über echte `ChessApp`-, `UnifiedLibraryDialog`-, `PositionEditorDialog`-, `StudyDialog`-, `OpeningLabDialog`- und `EndgameLabDialog`-Instanzen mit Tk-Widgets, Canvas-Markierungen, Fokus- und Dialogabläufen.

## 2. Durchgeführte Benutzerreisen (`UJ01`–`UJ16`)

| ID | Benutzerreise | Ausgeführte Schicht & Assets | Beobachtetes Ergebnis (`task-552`, Exit `0`) | Status |
| :--- | :--- | :--- | :--- | :--- |
| `UJ01` | Bot-Partie starten, spielen, speichern, schließen und fortsetzen | `GameController` + `UCIBot` (Stockfish 19) + `Database` | `game_id: 1`, `plies: 2`, Wiederaufnahme nach `shutdown()` erfolgreich | `VERIFIED` |
| `UJ02` | Gespeicherte Partie analysieren und kritischen Zug auswählen | `AnalysisService` (Stockfish 19) + `critical_moments` + `save_analysis_training_candidate` | `candidate_ply: 2` aus `AnalysisMode.GAME` gespeichert | `VERIFIED` |
| `UJ03` | Persönliche Übung erzeugen, validieren und offline lösen | `AnalysisTrainingCandidate.engine_exercise` + `PuzzleSession` | `offline_uci_searches: 0`, Lösung offline akzeptiert | `VERIFIED` |
| `UJ04` | Persönliche und kuratierte Aufgaben (`lichess-core-20k`) gemeinsam trainieren | `TrainingCatalog` + `adaptive_queue` + `TrainingChain` (`ChainKind.MIXED`) | `personal:local` + `lichess-core-20k` (`IiqdY`) in gemeinsamer Kette | `VERIFIED` |
| `UJ05` | Kette pausieren, wiederaufnehmen, bewusst abbrechen und neu starten | `save_training_checkpoint` + `resume` + `abort_training_session` + Neustart | `outcomes: ["aborted", "completed_passed"]` atomar erfasst | `VERIFIED` |
| `UJ06` | Abhängige Kette definieren und nach erfüllter Voraussetzung freischalten | `TrainingChain.prerequisites` + `Database.chain_eligibility` | Initial `blocked`, nach Abschluss von `uj-c1` Status `eligible` | `VERIFIED` |
| `UJ07` | Gespeicherte Stellung über Unified Library exakt wieder öffnen | Native `UnifiedLibraryDialog` + `PositionEditorDialog` (2 Stellungen) | Exakte ID, Titel und Revision (`UJ Pos 1:1`, `UJ Pos 2:1`) geöffnet | `VERIFIED` |
| `UJ08` | Mehrpartien-PGN importieren, Variante bearbeiten, grafisch annotieren, exportieren | Native `StudyDialog` + `BoardCanvas` (`[%cal Ge2e4]`, `[%csl Rd4]`) + `export_study_pgn` | 2 Partien importiert, grafische Markierungen in PGN exportiert | `VERIFIED` |
| `UJ09` | Studienknoten analysieren und Ergebnis am Knoten persistieren | `StudyRepository.save_analysis` mit realem Stockfish 19 | `pv: "e7e5"` am Knoten gespeichert und abrufbar | `VERIFIED` |
| `UJ10` | Repertoire bearbeiten, Transposition erkennen und Recall trainieren | `RepertoireGraph.add_move` + `explore_opening_position` + `repertoire_exercise` + `OpeningLabDialog` | Kante `e2e4` erkannt, Recall-Übung gespeichert, exakte ID selektiert | `VERIFIED` |
| `UJ11` | Endspielstellung öffnen und entsprechend Evidenzstatus trainieren | Native `EndgameLabDialog` (`local-kqk-dual-mate`) | Übung aus lokalem Evidenzkatalog erstellt und gespeichert | `VERIFIED` |
| `UJ12` | Lernfortschritt nach Zeitraum, Quelle und Rating auswerten | `cohort_weakness_profile` + `compare_custom_periods` (`LearningFilter`) | `cohorts: 3`, `current_tasks: 1` mit getrennten Nennern | `VERIFIED` |
| `UJ13` | Zwischen zentralen Bereichen navigieren ohne aktive Inhalte zu verlieren | Native `ChessApp._show_panel` + `NavigationState` | Zug `d2d4` bleibt beim Wechsel `play` -> `puzzles` -> `play` erhalten | `VERIFIED` |
| `UJ14` | Backup erstellen und sämtliche Inhaltstypen wiederherstellen | `write_backup` + `restore_backup` in frischem Profil | Partien, Positionen, Studien, Repertoires, Übungen, Ketten, Berichte vollständig | `VERIFIED` |
| `UJ15` | Fehlende Engine bzw. fehlendes Puzzle-Pack kontrolliert behandeln | Native `ChessApp.command_bus` (`ANALYSIS_START`) ohne Engine/Pack | Kontrolliertes `CommandStatus.BLOCKED` ohne Absturz | `VERIFIED` |
| `UJ16` | Anwendung während aktiver Sitzung sicher schließen | Native `ChessApp.close()` | Sauberes Beenden ohne Ressourcenleck oder Tcl-Fehler | `VERIFIED` |
