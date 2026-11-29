# Auftrag VI – Study & Position Tools (F22.1–F24.4) · Abnahmebericht

**Datum:** 2026-11-29  
**Branch:** `codex/study-position-tools`  
**Worktree:** `/Users/shaye/.codex/worktrees/chess-and-chains-study-position-tools`  
**Ausgangsbasis (`origin/main`):** `bc8879348ed6d7d65b6b33a2c582f075cea59681` (PR #29 Connected Learning + PR #30 Windows Tk CI Hardening, SQLite V11, 505 Tests)  
**Zielschema:** SQLite V14 (`saved_positions` V12, `studies` / `study_games` / `study_nodes` / `study_analyses` V13, `repertoires` / `repertoire_edges` V14)

## 1. Umgesetzte Arbeitspakete (F22.1–F24.4)

| Paket | Status | Zentrale Module |
| --- | --- | --- |
| F22.1 Positionseditor | `IMPLEMENTED`, `NATIVE_TESTED` | `chess/positions.py`, `storage/positions.py`, `ui/position_editor.py` |
| F22.2 FEN-Import/Export/Validierung | `IMPLEMENTED`, `FIXTURE_TESTED` | `chess/notation.py`, `chess/positions.py`, `storage/exchange.py` |
| F22.3 Übergabe Spiel/Analyse/Training/Studie/Endspiel | `IMPLEMENTED`, `REAL_ENGINE_TESTED`, `NATIVE_TESTED` | `chess/positions.py`, `ui/app.py`, `puzzles/personal.py` |
| F23.1–F23.3 PGN-Studien, RAV, Annotationen | `IMPLEMENTED`, `FIXTURE_TESTED` | `chess/studies.py`, `chess/study_pgn.py` |
| F23.4 Persistente Studienbibliothek | `IMPLEMENTED`, `NATIVE_TESTED` | `storage/studies.py`, `storage/database.py`, `ui/study_dialog.py` |
| F23.5 Studien-Engine-Analyse & PV-Übernahme | `IMPLEMENTED`, `REAL_ENGINE_TESTED`, `OFFLINE_TESTED` | `storage/studies.py`, `ui/study_dialog.py`, `engines/analysis.py` |
| F24.1 Opening Lab (lokaler Explorer) | `IMPLEMENTED`, `NATIVE_TESTED` | `chess/openings.py`, `storage/openings.py`, `ui/opening_dialog.py` |
| F24.2 Persönliches Eröffnungsrepertoire | `IMPLEMENTED`, `NATIVE_TESTED` | `chess/openings.py`, `storage/openings.py`, `ui/opening_dialog.py` |
| F24.3 Endgame Lab | `IMPLEMENTED`, `NATIVE_TESTED` | `chess/endgames.py`, `ui/endgame_dialog.py` |
| F24.4 Connected-Learning-Integration | `IMPLEMENTED`, `REAL_CATALOG_TESTED`, `OFFLINE_TESTED` | `puzzles/personal.py`, `application/learning.py`, `application/study_tools.py` |

## 2. Identitäten, Grenzen und Schutzbereiche

- **Pfad- vs. Eröffnungsidentität:** `PositionPath.fingerprint` (Start-FEN + vollständige UCI-Folge inkl. Zähler) für Analyse und Wiederholung; `opening_position_key` (normalisiertes `ChessRules.position_key()`) für Explorer-Transpositionen und Repertoiregraphen; `StudyNode` behält eigene stabile `node_id` ohne FEN-Merging.
- **Schutzbereiche:** `src/glide_shell/` (0.6.2, 13/13 Selftest), Markenassets (41/41 Ausgaben), Figurensets, `lichess-core-20k`-Payload und der reguläre OneDrive-Checkout blieben unverändert.
- **Keine ungefragten Downloads oder Framework-Migration:** Alle Analysen und Katalogabfragen laufen lokal/offline; Bento 0.4.0 bleibt gemäß `BENTO_INTEGRATION_READINESS.md` vorbereitet ohne Shell-Änderung.

## 3. Offline-End-to-End-Nachweis (`E2E-VI01`–`E2E-VI12`)

Ausgeführt unter `sandbox-exec -p '(version 1) (allow default) (deny network*)'` gegen die lokal freigegebene **Stockfish 19**-Instanz (`SHA-256: 8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5`) und das lokale **`lichess-core-20k`**-Paket (`puzzle_packs`):

- `VI01_draft_roundtrip` .. `VI12_backup_restore`: **12/12 bestanden** (`network_denied: true`).
- `VI06_node_analysis_cache`: `new_searches: 2`, `cache_searches: 0` bei Wiederholung.
- `VI11_mixed_chain` & `VI12_backup_restore`: Gemischte Kette aus Study-Matt, Repertoire-Recall (`1. e4`), Endgame-Unterpromotion (`f7f8r`) und realer Lichess-Aufgabe mit `0` UCI-Suchen während des Lösens und nach Restore.

## 4. Vollständige lokale QA-Matrix (Apple Silicon, Python 3.14.5, Tk/Tcl 9.0.3)

| Prüfung | Ergebnis | Laufzeit / Umfang |
| --- | --- | --- |
| `scripts/ci_tests.py inventory` | PASS | 529 Tests registriert (0 unzugewiesen) |
| `PYTHONWARNINGS=error::ResourceWarning scripts/ci_tests.py headless` | PASS | 347 / 347 Tests in 78,090 s |
| `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 scripts/ci_tests.py gui` | PASS | 171 / 171 Tests in 95,016 s |
| `scripts/ci_tests.py pytest` | PASS | 11 / 11 Figurensatztests in 0,11 s |
| `glide_shell.selftest` (normal & `-O`) | PASS | je 13 / 13 Checks |
| `scripts/build_brand_assets.py --check` | PASS | 41 / 41 Markenausgaben |
| `verify_starter.py`, `verify_document_links.py`, `check_policy.py`, `compileall` | PASS | alle Struktur-, Link- und Policy-Prüfungen grün |

## 5. Klassifizierte Restanforderungen & offene Gates

- **A. Technische Merge-Blocker:** keine festgestellt (`merge-base` ist aktueller `origin/main` `bc8879348ed6d7d65b6b33a2c582f075cea59681`).
- **B. Fachliche Restanforderungen:**
  - Aus Auftrag V erhalten: direkte Bearbeitung von Titel/Notiz in weiteren Dialogpfaden, ausführlichere Zeitraum-/Kohortenvergleiche (`F21.2`/`F21.3`).
  - Aus Auftrag VI: grafische Brettbearbeitung für `%cal`/`%csl`-Markierungen (Text-Roundtrip und Anzeige sind umgesetzt).
- **C. Spätere Komfort- und Produktverbesserungen:** erweiterte Suche über Partietags innerhalb großer Studien, manuelle Hoch-DPI-/Screenreader-Sonderfallproben, Übergabe in Auftrag VII (*Application Integration & Functional Completion*).
- **D. Externe Plattform-, Compliance- und Release-Gates:** Remote-CI auf Windows/Linux/macOS (Python 3.11 / 3.14), Lizenz-/Distributionsgate (Stockfish GPLv3 / Lichess-Pack), Plattformsignierung und spätere Glide-Bento-0.4.0-Migration (Auftrag VIII; verifiziert: Glide `main` `e8eee591`, PR #201 `a5662506`).

## 6. Nächste Schritte

- Push von `codex/study-position-tools` und Pull Request gegen `main` (freigegeben, kein automatischer Merge).
- Auswertung der Push-CI und PR-CI inklusive Windows-Tk-Laufzeiten (Python 3.11 und 3.14 gegen das 270-s-Limit).
