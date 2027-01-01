# Product Integrity & Traceability Matrix (Orders I–VII+)

**Historische Baseline:** `V.0.3.0` · 2026-11-29 · SQLite `V15` · Glide Shell `0.6.2`
**Branch:** `codex/product-integrity-pre-glide` (Basis `origin/main` `29bea40df115a47d1e9abc012fd965eca4d723ae`)  
**Statuslegende:** `VERIFIED` · `IMPLEMENTED_NOT_VERIFIED` · `PARTIAL` · `NOT_IMPLEMENTED` · `UNREACHABLE` · `REGRESSION` · `BLOCKED_EXTERNAL` · `OWNER_ACCEPTANCE_REQUIRED` · `NOT_APPLICABLE`

> [!NOTE]
> Dieser Traceability-Snapshot friert die Prüfkriterien des Pre-Glide-Auftrags ein. Er beschreibt nicht die aktuellen Framework-Pins oder den aktuellen Merge-Stand; siehe [Work Packages](../roadmap/WORK_PACKAGES.md) und [Roadmap](../roadmap/ROADMAP.md).
>
> **Prüfgrenze für historische Spezifikationen:** Die externen Master-Prompts V, VI und VII sind im Repository nicht als eigene Markdown-Dateien abgelegt. Die Soll-Anforderungen der **103 Kriterien (`A25.1-01`–`A26.6-04`)** wurden aus dem verbindlichen Delta-Audit ([2026-11-29_VII-delta-audit.md](../reports/2026-11-29_VII-delta-audit.md)), der bisherigen Abnahmematrix ([PRODUCT_ACCEPTANCE_MATRIX.md](PRODUCT_ACCEPTANCE_MATRIX.md)), den Architektur- und Datenverträgen ([DATA_CONTRACTS.md](../architecture/DATA_CONTRACTS.md), [CONNECTED_LEARNING_CONTRACT.md](../architecture/CONNECTED_LEARNING_CONTRACT.md), [STUDY_POSITION_CONTRACT.md](../architecture/STUDY_POSITION_CONTRACT.md), [BENTO_INTEGRATION_READINESS.md](../architecture/BENTO_INTEGRATION_READINESS.md)), den Funktionsinventaren (`F01`–`F26`), `MVP_CONTRACT.md` (`P-01`–`P-10`) und den vorhandenen Testspezifikationen rekonstruiert. Wo ein externes Originaldokument fehlt, ist diese Grenze benannt; es werden keine Prüfnachweise erfunden.

Die Fortsetzung hat die externen Originale V, VI und VII aufgefunden.
Alle 103 IDs aus VII sind vorhanden, die Originalanforderungen unterscheiden
sich teilweise erheblich von den historischen Zeilentexten in Abschnitt 3.
Abschnitt 4 führt den aktuellen Einzelabgleich. Die historische Einstufung
unten bezieht sich auf die rekonstruierten Prüfpunkte.

---

## 1. Historische Einstufung der rekonstruierten Kriterien

- **Geprüfte Kriterien Order VII:** `103` (`A25.1-01`..`A26.6-04`)
- **Davon `VERIFIED` (lokal nachgewiesen auf aktuellem Stand):** `97`
- **Davon `PARTIAL` (lokal geprüft, Plattform-/Kalibrier-/Sonderfallabnahme auf Drittsystem offen):** `2` (`ACORE-04`, `A26.4-05`)
- **Davon `OWNER_ACCEPTANCE_REQUIRED` (externe Freigabe / Design / Lizenz / Order-VIII-Start):** `4` (`A26.3-04`, `A26.6-01`, `A26.6-03`, `A26.6-04`)
- **Davon `NOT_IMPLEMENTED` / `UNREACHABLE` / `REGRESSION`:** `0` (alle in VII+ identifizierten Defekte `PI-01`..`PI-07` behoben und verifiziert)

---

## 2. Konsolidierte Aufträge I–VI (`P-01`–`P-10` & `F01`–`F26`)

| ID | Soll-Anforderung (rekonstruiert) | Implementierungsstelle | UI-Einstiegspunkt | Persistenzvertrag | Tests / Nachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `P-01` / `F03` / `F01` | 64-Felder-Brett, Koordinaten, Orientierung, Auswahl/letzter Zug | `ui/board.py`, `ui/marble_board.py`, `chess/model.py` | Hauptfenster `BoardCanvas` | `settings.json` (`board_orientation`) | `test_board_ui`, `test_glide_shell_integration` | Keine; native High-DPI-Prüfung auf Fremdgeräten separat | `VERIFIED` |
| `P-02` / `F03` | FIDE-Zuglegalität, Rochade, EP, alle Umwandlungen, Remis, tote Stellungen | `chess/rules.py`, `chess/game.py`, `chess/dead_positions.py`, `chess/mating.py` | Hauptbrett + Zugliste + Remis/Aufgabe-Menü | `games`, `active_session` | `test_chess_core`, `test_chess_golden`, `CoreRulesHardeningTests` | Bekannte Grenzen der Erkennung im [W05-Bericht](../reports/2026-12-31_W05-tote-stellungen-allgemein.md#grenzen), Owner-Abnahme offen | `PARTIAL` |
| `P-03` / `F04` / `F07` / `F16` | Offline-Bot via lokalem UCI-Prozess, Timeout/Crash-Schutz | `engines/uci.py`, `engines/bot.py`, `engines/registry.py`, `game/controller.py` | Spielmodus Bot, Engine-Dialog | `engine_registry.sqlite3` | `test_uci_engine`, `test_game_controller`, `test_engine_registry`, `UJ01` (Stockfish 19) | Distribution/Bundle durch `ADR-001` blockiert | `OWNER_ACCEPTANCE_REQUIRED` |
| `P-04` / `F04` | Sechs reproduzierbare Bot-Presets ohne falsche Elo-Versprechen | `engines/presets.py`, `engines/presets.json` | Bot-Stufenauswahl | `settings.json` (`bot_preset_id`) | `test_bot_presets` | Statistische Kalibrierung (`Q-023`, `ADR-007`) offen | `PARTIAL` |
| `P-05` / `F05` / `F08` / `F13` | Puzzle-Import `>=1000`, Setup-Zug vor Lösung, alle Züge legal | `puzzles/importer.py`, `puzzles/pack.py`, `puzzles/catalog.py`, `puzzles/session.py` | Puzzle Lab + Paketmanager | `puzzle_packs/`, `puzzle_packs-catalogs/` | `test_puzzles`, `verify_lichess_core_pack.py` (20k CC0) | Veröffentlichung/Bündelung (`Q-022`, `ADR-003`) offen | `OWNER_ACCEPTANCE_REQUIRED` |
| `P-06` / `F07` / `F09` / `F17` | Trainingsfortschritt, Uhr, Backup/Restore, Profilsperre | `storage/database.py`, `storage/backup_bundle.py`, `storage/profile_lock.py`, `game/clock.py` | Puzzle Lab, Uhr-Menü, CLI `--backup`/`--restore` | SQLite V15, `settings.json`, `.profile-lock.sqlite3` | `test_storage` (48/48), `test_game_clock`, `UJ14` | Mehrprofile (`Q-012`) offen | `VERIFIED` |
| `P-07` / `F06` | Dokumentierte Assets, 3 Figurensets, 10 Themes, Skalierung/Tastatur | `ui/pieces.py`, `ui/theme.py`, `ui/appearance_dialog.py`, `ui/branding.py` | Menü Ansicht/Erscheinungsbild, `AppearanceDialog` | `settings.json` | `test_piece_sets` (11/11), `test_brand_assets`, `test_glide_shell_integration` | Finale Owner-Bretter (`Q-004`) / `ADR-005` offen | `OWNER_ACCEPTANCE_REQUIRED` |
| `P-08` / `F15` | PGN-/FEN-Import/Export und Bibliothekssuche | `chess/notation.py`, `storage/exchange.py`, `storage/database.py` | Menü Datei / Bibliothek / Textbrett | `games`, Dateisystem (atomar) | `test_storage`, `test_app_integration` | Native Dateidialogprobe Linux/macOS separat | `VERIFIED` |
| `P-09` / `F10` | DE/EN-Lokalisierung, Katalogparität, Tastatur/Textbrett | `i18n/catalog.py`, `ui/text_board.py`, `ui/dialogs.py` | Menü Sprache, `TextBoardDialog` | `settings.json` (`locale`) | `test_i18n`, `test_app_integration` | Screenreader-/Ziffernblock-Probe auf Zielgeräten offen | `PARTIAL` |
| `P-10` / `F11` / `F12` | Signierte Desktop-Installer & Release-Artefakte | `packaging/`, `.github/workflows/checks.yml` | Nicht in App (Build/CI) | – | `verify_starter.py`, `check_policy.py` | `ADR-001`, `ADR-005`, `ADR-006`, `Q-016` offen | `BLOCKED_EXTERNAL` |
| `F02` / `F14` | `GameController`, `GameSessionSnapshot`, CAS/Konflikt, Engine-Wechsel | `game/controller.py`, `game/session.py`, `ui/app.py` | Automatische Fortsetzung, Neues Spiel | `active_session` | `test_game_session`, `SessionRecoveryUiTests` | – | `VERIFIED` |
| `F08` / `F18` | `AnalysisService`, MultiPV, Same-Position-Vergleich, SQLite-Cache | `engines/analysis.py`, `engines/analysis_cache.py`, `engines/analysis_report.py` | Analyse-Dialog, Analysearchiv | `analysis_cache.sqlite3`, `analysis_reports` | `test_engine_analysis`, `UJ02` | – | `VERIFIED` |
| `F19`–`F21` | Persönliche Übungen, gemischte Ketten, Statistiken & Lernverlauf | `puzzles/personal.py`, `puzzles/training.py`, `application/learning*.py` | Connected-Learning-Menü | `personal_exercises`, `training_chains`, `training_attempts`, `training_session_outcomes` | `test_training`, `test_application`, `verify_connected_learning.py`, `PI-06` | `PI-06` UI-Verdrahtung ergänzt | `VERIFIED` |
| `F22`–`F24` | Positionseditor, Mehrpartien-PGN-Studien, Opening/Repertoire, Endgame Lab | `chess/positions.py`, `chess/studies.py`, `chess/study_pgn.py`, `chess/openings.py`, `chess/endgames.py`, `ui/*_dialog.py` | Menüs/Dialoge Position, Studie, Eröffnung, Endspiel | `saved_positions` (V12), `studies*` (V13), `repertoires*` (V14) | `test_study_position`, `test_study_pgn`, `test_openings`, `test_endgames`, `verify_study_position_tools.py`, `UJ07`–`UJ11` | `PI-01`, `PI-02`, `PI-05` behoben | `VERIFIED` |
| `F25`–`F26` | Einheitliche Commands, Navigation, Unified Library, QA-Gate & Handover | `application/*.py`, `ui/library_dialog.py`, `scripts/ci_tests.py` | `ChessApp._build_command_bus`, `UnifiedLibraryDialog` | SQLite V15 | `test_application`, `ProductIntegrityUiTests`, `verify_application_integration.py --strict` | `PI-01`..`PI-07` behoben | `VERIFIED` |

---

## 3. Historische rekonstruierte Prüfpunkte (`A25.1-01`–`A26.6-04`)

### 3.1 `F25.1` – Unified Command & Error Model (`A25.1-01`–`A25.1-05`)

| Kriterien-ID | Soll-Anforderung (aus Delta-Audit & Verträgen) | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.1-01` | Tk-freies `CommandId`-Enum und `CommandContext`/`CommandResult`-Vertrag | `application/commands.py` | `ChessApp.command_bus` | – | `test_application`, `test_foundation` | `ci_tests.py headless` (0 Tk-Imports) | Keine | `VERIFIED` |
| `A25.1-02` | `ApplicationBus` prüft Registrierung, Verfügbarkeit und fängt Exceptions typisiert ab | `application/commands.py:106-181` | `ChessApp.command_bus.dispatch` | – | `ApplicationCommandTests`, `ProductIntegrityNegativeTests` | Unbekannte Commands -> `ERROR`, gesperrte -> `BLOCKED` | Keine | `VERIFIED` |
| `A25.1-03` | Produktive `ChessApp._build_command_bus()` deckt sämtliche definierten `CommandId`s ab | `ui/app.py:3254-3616` | `ChessApp._build_command_bus` | – | `ProductIntegrityUiTests.test_pi03_...` | `set(registered_ids()) == set(CommandId)` (32/32) | War vorher nur 6/32 (`PI-03`); vollständig behoben | `VERIFIED` |
| `A25.1-04` | Bestätigungsanforderungen (`NEEDS_CONFIRMATION`) und abgebrochene Aktionen liefern niemals `OK` | `ui/app.py:3277-3575` | `PLAY_NEW`, `PLAY_RESIGN`, `LEARNING_ABORT_CHAIN`, `LEARNING_RESTART_CHAIN`, `PROFILE_RESTORE`, `POSITION_OPEN_EDITOR` | – | `ProductIntegrityUiTests.test_pi01_pi04_...`, `test_pi03_...` | Abbruch liefert `BLOCKED`, unbestätigt `NEEDS_CONFIRMATION` | `PI-03` korrigiert (`OpenIntent`, Cancel-Status, Repertoire-Signatur) | `VERIFIED` |
| `A25.1-05` | Einheitliche Fehlerabbildung (`ErrorCategory`, `RecoveryAction`, `map_exception`) | `application/errors.py` | `ChessApp._build_command_bus` (`map_exception`) | – | `ApplicationErrorTests`, `VII01` | `StorageError` -> `STORAGE_FAILURE`, `EngineConfigError` -> `BLOCKED` | Keine | `VERIFIED` |

### 3.2 `F25.2` – Typed ViewModels & Dashboard (`A25.2-01`–`A25.2-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.2-01` | Typisierte Status- und Hinweismodelle (`ViewStatus`, `StatusNotice`, `ActionState`) | `application/viewmodels.py` | Neutraler Handover-Vertrag (Bento) | – | `ApplicationViewModelTests` | Headless `test_application` | Keine | `VERIFIED` |
| `A25.2-02` | Asynchrones `JobView`-Modell für Hintergrundaufgaben (Analyse/Import/Training) | `application/viewmodels.py` | Neutraler Handover-Vertrag | – | `ApplicationViewModelTests` | Headless `test_application` | Keine | `VERIFIED` |
| `A25.2-03` | `DashboardView` und `DashboardSection` ohne Tk- oder Widget-Referenzen | `application/viewmodels.py` | `build_dashboard_view(db)` | Liest `games`, `saved_positions`, `studies`, `repertoires` | `ApplicationViewModelTests`, `BentoIntegrationContractTests` | `VII02_dashboard` bestanden | Keine | `VERIFIED` |
| `A25.2-04` | Konsolidierte Zähler und aktueller Status für leere und befüllte Datenbanken | `application/viewmodels.py` (`build_dashboard_view`) | `build_dashboard_view(db)` | SQLite V15 | `ApplicationViewModelTests` | Leere und gefüllte DB geprüft | Keine | `VERIFIED` |
| `A25.2-05` | Nenner-/None-Schutz in Auswertungs- und Dashboard-Projektionen | `application/viewmodels.py`, `application/study_tools.py` | `bento_points_for_opening_moves` | – | `BentoIntegrationContractTests`, `VII11_bento_contract` | `None` bei Nenner `0` erhalten | Keine | `VERIFIED` |

### 3.3 `F25.3` – Cross-Feature Navigation & Route State (`A25.3-01`–`A25.3-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.3-01` | `WorkspaceArea` und gültige `OpenIntent`-Verträge ohne undefinierte Enum-Werte | `application/navigation.py` | `ChessApp.navigation` | – | `NavigationAndLibraryTests`, `ProductIntegrityNegativeTests`, `ProductIntegrityUiTests` | `OpenIntent.EDIT` entfernt -> `OpenIntent.EDIT_COPY` | War `REGRESSION`/`PI-01` (`ui/app.py:3260`); behoben | `VERIFIED` |
| `A25.3-02` | `AppRoute` Serialisierung (`encode`/`decode`) inkl. Fallback bei fehlerhafter Eingabe | `application/navigation.py:50-82` | `CommandResult.route` | JSON-Routenkodierung | `NavigationAndLibraryTests`, `ProductIntegrityNegativeTests` | Ungültiges JSON liefert `(PLAY, used_fallback=True)` | Keine | `VERIFIED` |
| `A25.3-03` | Begrenzter `NavigationState`-Verlauf (`MAX_HISTORY = 32`) mit `open` und `back` | `application/navigation.py:84-113`, `ui/app.py` | Alle zentralen Dialoge + Tab-Rail | – | `ProductIntegrityUiTests.test_pi01_pi04_...`, `UJ13` | Schließen modaler Dialoge ruft `navigation.back()` im `finally` | Vorher fehlte `back()` nach Dialog-Schließen (`PI-04`); behoben | `VERIFIED` |
| `A25.3-04` | Stabile Entitäts-Invalidierung (`invalidate_entity`) beim Löschen von Position/Studie/Repertoire | `application/navigation.py:114-127`, `ui/study_dialog.py`, `ui/opening_dialog.py` | Löschen in Studie / Repertoire | – | `NavigationAndLibraryTests`, `ProductIntegrityNegativeTests`, `VII03` | Gelöschte Entität setzt `stale_notice` und kehrt sicher zurück | `invalidate_entity` in `StudyDialog._delete` und `OpeningLabDialog._delete_repertoire` ergänzt (`PI-04`) | `VERIFIED` |
| `A25.3-05` | Erhalt aktiver Partie- und Trainingszustände bei Navigation zwischen Arbeitsbereichen | `ui/app.py` (`_show_panel`, Dialoge) | Tab-Rail `play`/`puzzles` + modale Dialoge | `active_session`, `training_checkpoints` | `NativeUnifiedLibraryTests`, `UJ13` | Zug `d2d4` bleibt nach Bereichswechsel erhalten | Keine | `VERIFIED` |

### 3.4 `F25.4` – Unified Library (`A25.4-01`–`A25.4-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.4-01` | Einheitliche Bibliothekssuche über `game`, `position`, `study`, `repertoire` | `application/library.py` (`query_unified_library`) | `UnifiedLibraryDialog` | SQLite V15 | `NavigationAndLibraryTests`, `VII04_unified_library` | 4 Inhaltstypen im gemeinsamen Index | Keine | `VERIFIED` |
| `A25.4-02` | Textsuche mit Literal-Wildcard-Schutz (`%`/`_`) und Typfilter | `application/library.py` | `UnifiedLibraryDialog.kind_box`, `query_var` | SQLite `LIKE ... ESCAPE` | `NavigationAndLibraryTests.test_unified_library_queries_all_kinds_and_literal_wildcards` | Wildcards werden escaped | Keine | `VERIFIED` |
| `A25.4-03` | Exakte Entitätsidentität beim Öffnen gespeicherter Stellungen (FEN, Titel, Notiz, Revision) | `ui/library_dialog.py:110-112`, `ui/position_editor.py:73-135`, `ui/app.py:3262` | `UnifiedLibraryDialog._open_selected` | `saved_positions` (V12) | `ProductIntegrityUiTests.test_pi02_...`, `UJ07` | 2 Positionen getestet, exakte ID/Titel/Revision geöffnet | War defekt (`ChessGame()` übergeben, `PI-02`); behoben | `VERIFIED` |
| `A25.4-04` | Exakte Entitätsadressierung beim Öffnen gespeicherter Studien und Repertoires | `ui/library_dialog.py:108-114`, `ui/study_dialog.py`, `ui/opening_dialog.py` | `UnifiedLibraryDialog._open_selected` | `studies` (V13), `repertoires` (V14) | `ProductIntegrityUiTests.test_pi02_...`, `UJ10` | Je 2 Studien & 2 Repertoires exakt selektiert | War defekt (ohne `study_id`/`repertoire_id`, `PI-02`); behoben | `VERIFIED` |
| `A25.4-05` | Exaktes Öffnen gespeicherter Partien inkl. Zuggeschichte und Fähigkeiten (`LibraryCapabilities`) | `ui/library_dialog.py:105-107`, `application/library.py` | `UnifiedLibraryDialog._open_selected` | `games` | `ProductIntegrityUiTests.test_pi02_...`, `BentoIntegrationContractTests` | Je 2 Partien exakt im Replay geöffnet | Keine | `VERIFIED` |

### 3.5 `F25.5` – Active Session & Dirty-State Protection (`A25.5-01`–`A25.5-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.5-01` | Modale Isolation (`modal_session`) und Fokus-Rückgabe | `ui/app.py`, `ui/*_dialog.py` | Alle Dialoge | – | `test_glide_shell_integration`, `test_app_integration` | Grab gehalten und bei Schließen gelöst | Keine | `VERIFIED` |
| `A25.5-02` | Schutz ungespeicherter Änderungen im Positionseditor (`_confirm_discard`) | `ui/position_editor.py:372-394` | Schließen/Öffnen/Launch im Editor | `saved_positions` | `test_app_integration` | Prompt bei Änderung gegen `_saved` | Keine | `VERIFIED` |
| `A25.5-03` | CAS-Revisionsschutz für Positionen, Studien, Repertoires und Checkpoints | `storage/positions.py`, `storage/studies.py`, `storage/openings.py`, `storage/database.py` | Editor, Studie, Repertoire, Training | SQLite CAS `WHERE revision = ?` | `test_storage`, `test_study_position` | `SessionConflict` bei stale Revision | Keine | `VERIFIED` |
| `A25.5-04` | Aktive Spielsitzung & Konfliktbehandlung beim Fortsetzen/Neustart | `ui/app.py`, `game/session.py` | Startup, Neues Spiel, Bibliothek | `active_session` | `SessionRecoveryUiTests` | Konfliktkopie bewahrt beide Linien | Keine | `VERIFIED` |
| `A25.5-05` | Dirty-/Laufzeitschutz bei `CommandId.PLAY_NEW` über `ApplicationBus` | `ui/app.py:3277-3292` | `CommandId.PLAY_NEW` | `active_session` | `NativeUnifiedLibraryTests`, `ProductIntegrityUiTests` | Ohne `confirmed=True` bei laufender Partie `NEEDS_CONFIRMATION` | `PI-03` ergänzt | `VERIFIED` |

### 3.6 `F25.6` – Recovery, Conflict & Shutdown Sequence (`A25.6-01`–`A25.6-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.6-01` | Definierte `SHUTDOWN_SEQUENCE` für Tk-Timer, Worker, Engine und Datenbank | `application/errors.py`, `ui/app.py` (`close`) | Fenster schließen / `AppHost` | `active_session`, `settings.json` | `ApplicationErrorTests`, `BotVerticalSliceTests.test_close_terminates_engine_process`, `UJ16` | 6-stufige Shutdown-Sequenz verifiziert | Keine | `VERIFIED` |
| `A25.6-02` | Sicheres Beenden während laufender Hintergrundarbeit (Bot-Suche / Analyse / Import) | `ui/app.py`, `ui/study_dialog.py`, `game/controller.py` | Fenster/Dialog schließen | – | `BotVerticalSliceTests`, `UJ16` | Worker sauber gestoppt, kein hängender Prozess | Keine | `VERIFIED` |
| `A25.6-03` | Quarantäne beschädigter DB-/Settings-Dateien statt stillem Überschreiben | `storage/database.py`, `storage/settings.py` | App-Start / Profilöffnung | `*.corrupt-*` | `DatabaseTests.test_corrupt_file_is_quarantined_not_deleted`, `SettingsTests` | Beschädigte Datei isoliert gesichert | Keine | `VERIFIED` |
| `A25.6-04` | Atomarer Backup/Restore mit `.profile-restore.json`-Recovery-Journal | `storage/backup_bundle.py`, `storage/profile_lock.py` | CLI `--backup`/`--restore`, `CommandId.PROFILE_BACKUP`/`RESTORE` | ZIP-Bundle + Journal | `BackupBundleTests`, `UJ14` | Abbruch während Restore wird sauber zurückgerollt | Keine | `VERIFIED` |
| `A25.6-05` | Ablehnung von Schema-Downgrades ohne Modifikation der Datenbank | `storage/database.py` | `Database.open` | `PRAGMA user_version` | `DatabaseTests.test_newer_schema_is_refused_without_modification` | `StorageError` bei höherer Schema-Version | Keine | `VERIFIED` |

### 3.7 `F25.7` – Glide Bento Integration Readiness (`A25.7-01`–`A25.7-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A25.7-01` | Neutrale DTOs für Position, Studie, Eröffnung, Repertoire, Endspiel ohne Tk | `application/study_tools.py` | Handover-Schnittstelle (Order VIII) | – | `BentoIntegrationContractTests`, `test_foundation` | 0 Tk-/Glide-Imports in `application/` | Keine | `VERIFIED` |
| `A25.7-02` | `build_position_summary` verarbeitet sowohl gültige als auch unvollständige Entwürfe | `application/study_tools.py` | Handover-Schnittstelle | `saved_positions` | `BentoIntegrationContractTests`, `VII11_bento_contract` | `draft_fen()`-Fix verifiziert | Keine | `VERIFIED` |
| `A25.7-03` | `bento_points_for_opening_moves` bewahrt `None` bei Nenner `0` | `application/study_tools.py` | Handover-Schnittstelle | – | `BentoIntegrationContractTests`, `VII11_bento_contract` | `pts[1].value is None` | Keine | `VERIFIED` |
| `A25.7-04` | `build_study_tree_view` und `build_study_learning_link` für Bento-Adapter | `application/study_tools.py` | Handover-Schnittstelle | `studies`, `personal_exercises` | `test_application` | Typisierte Views ohne Widget-Referenzen | Keine | `VERIFIED` |
| `A25.7-05` | Dokumentation der Bento-Kompatibilität und Beibehaltung von Glide Shell `0.6.2` | `docs/architecture/BENTO_INTEGRATION_READINESS.md`, `GLIDE_ECOSYSTEM_HANDOVER.md` | – | – | `glide_shell.selftest` (13/13) | Shell `0.6.2` unverändert (`7dcd8dc04366`) | Keine | `VERIFIED` |

### 3.8 `V-R1` – Chain Prerequisites & DAG Validation (`AVR1-01`–`AVR1-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVR1-01` | Ketten-Definition erlaubt Speichern mit noch unerfüllten Voraussetzungen | `storage/database.py` (`save_training_chain`) | `_choose_learning_chain` -> `learning.set_prerequisite` | `training_chains` | `ChainLifecycleAndMetadataTests.test_vr1_...`, `UJ06` | Gesperrte Kette speicherbar ohne sofortiges `chain.open()` | UI-Setzen von Voraussetzungen in `PI-06` ergänzt | `VERIFIED` |
| `AVR1-02` | `Database.chain_eligibility(chain_id)` meldet Status (`blocked`/`eligible`) und fehlende IDs | `storage/database.py:1338` | `_choose_learning_chain` (Status-Badge) & `_activate_learning_chain` | `training_chains`, `training_chain_completions` | `ChainLifecycleAndMetadataTests`, `ProductIntegrityUiTests.test_pi06_...`, `UJ06` | UI zeigt gesperrte/bereite Ketten & blockiert Öffnen gesperrter Ketten | Fehlte in UI (`PI-06`); behoben | `VERIFIED` |
| `AVR1-03` | DAG-Validierung lehnt Zyklen und unbekannte Voraussetzungs-IDs ab | `storage/database.py` (`_check_prerequisite_dag`) | `learning.set_prerequisite` | `training_chains` | `ChainLifecycleAndMetadataTests.test_vr1_...` | `ValueError` bei unbekannter/zyklischer Voraussetzung | Keine | `VERIFIED` |
| `AVR1-04` | Freischaltung abhängiger Kette nach Abschluss aller Voraussetzungen | `storage/database.py`, `ui/app.py` | `_activate_learning_chain` | `training_chain_completions`, `training_session_outcomes` | `ChainLifecycleAndMetadataTests`, `UJ06` | `blocked` -> `eligible` nach Abschluss von `uj-c1` | Keine | `VERIFIED` |
| `AVR1-05` | `CommandId.LEARNING_OPEN_CHAIN` prüft `chain_eligibility` und blockiert bei gesperrten Ketten | `ui/app.py:3478-3489` | `ChessApp.command_bus` | SQLite V15 | `ProductIntegrityUiTests` | Liefert `CommandStatus.BLOCKED` (`prerequisites-unmet`) | Fehlte in `_build_command_bus` (`PI-03`/`PI-06`); behoben | `VERIFIED` |

### 3.9 `V-R2` – Explicit Chain Abort & Restart (`AVR2-01`–`AVR2-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVR2-01` | Expliziter transaktionaler Abbruch (`abort_training_session`) mit CAS-Revision | `storage/database.py:1521-1580` | Menü `learning.abort` & Kettenauswahl-Aktion | `training_checkpoints`, `training_session_outcomes`, `training_attempts` | `ChainLifecycleAndMetadataTests.test_vr2_...`, `ProductIntegrityUiTests.test_pi06_...` | Atomarer Abbruch geprüft | UI-Anbindung fehlte (`PI-06`); behoben | `VERIFIED` |
| `AVR2-02` | Aktive unbewertete Aufgabe wird beim Abbruch als `AttemptStatus.ABANDONED` erfasst | `storage/database.py:1541-1554` | `_abort_chain_by_id` | `training_attempts` | `ChainLifecycleAndMetadataTests.test_vr2_...` | Letzter Versuch `ABANDONED` | Keine | `VERIFIED` |
| `AVR2-03` | Abgebrochener Sitzungsabschluss wird in `training_session_outcomes` (`outcome='aborted'`) gespeichert | `storage/database.py:1555-1565` | `_abort_learning_chain`, `_abort_chain_by_id` | `training_session_outcomes` (V15) | `ProductIntegrityUiTests.test_pi06_...`, `UJ05`, `VII05` | `outcome == "aborted"` verifiziert | Keine | `VERIFIED` |
| `AVR2-04` | Kontrollierter Ketten-Neustart unter Erhalt historischer Abschlüsse und Abbrüche | `ui/app.py:4780-4800` | Menü `learning.restart_chain` & Kettenauswahl-Aktion | `training_session_outcomes` | `ProductIntegrityUiTests.test_pi06_...`, `UJ05` | Vorheriger Verlauf bleibt in Outcomes erhalten | UI-Aktion fehlte (`PI-06`); behoben | `VERIFIED` |
| `AVR2-05` | `CommandId.LEARNING_ABORT_CHAIN` und `LEARNING_RESTART_CHAIN` mit Bestätigungsschutz | `ui/app.py:3491-3517` | `ChessApp.command_bus` | SQLite V15 | `ProductIntegrityUiTests.test_pi03_...` | Ohne `confirmed=True` -> `NEEDS_CONFIRMATION` | Fehlte in `_build_command_bus` (`PI-03`); behoben | `VERIFIED` |

### 3.10 `V-R3` – Comparable Source & Rating Cohorts (`AVR3-01`–`AVR3-06`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVR3-01` | Vergleichbare Ratingbänder (`RATING_BANDS`, `unrated`, `<1000`, `1000-1399`, `1400-1799`, ...) | `application/learning_analytics.py` | `_show_learning_statistics` | `training_attempts` | `CohortAndHistoryTests.test_vr3_...` | Grenze `1399` vs `1400` und `unrated` exakt | Keine | `VERIFIED` |
| `AVR3-02` | Trennung nach `PuzzleSource` (`CATALOG` vs. `PERSONAL`) im `CohortKey` | `application/learning_analytics.py` | `_show_learning_statistics` (`learning.cohort_line`) | `training_attempts` | `CohortAndHistoryTests.test_vr3_...`, `VII06` | `CATALOG` und `PERSONAL` getrennt ausgewiesen | UI-Anzeige in `_show_learning_statistics` ergänzt (`PI-06`) | `VERIFIED` |
| `AVR3-03` | `cohort_weakness_profile` berechnet Schwächen innerhalb vergleichbarer Kohorten | `application/learning_analytics.py:329` | `_show_learning_statistics` | `training_attempts` | `CohortAndHistoryTests`, `VII06`, `UJ12` | Kohorten-Zeilen in UI-Statistik ausgegeben | UI-Anzeige fehlte (`PI-06`); behoben | `VERIFIED` |
| `AVR3-04` | Kein Vermischen persönlicher (unbewerteter) Übungen in Katalog-Ratingkohorten | `application/learning_analytics.py` | `_show_learning_statistics` | – | `CohortAndHistoryTests` | Persönliche Aufgaben immer `unrated` + `PERSONAL` | Keine | `VERIFIED` |
| `AVR3-05` | Integration von `cohort_weakness_profile` in `adaptive_queue` mit `LearningFilter` | `application/learning.py:87` | `_create_learning_chain` | `training_attempts` | `VII07_adaptive_queue` (mit `lichess-core-20k`) | 5 Aufgaben mit Katalog-Kohorten gewählt | Keine | `VERIFIED` |
| `AVR3-06` | Reale Katalog-Kohortenprüfung gegen `lichess-core-20k` (20.000 Aufgaben) | `scripts/verify_application_integration.py` | – | `puzzle_packs/` | `VII07`, `VII15` | 20.000 Aufgaben offline geprüft | Keine | `VERIFIED` |

### 3.11 `V-R4` – Period Comparison & Chain Outcomes (`AVR4-01`–`AVR4-06`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVR4-01` | `LearningFilter` unterstützt Filterung nach Quelle und Rating | `application/learning_analytics.py` | `_show_custom_learning_period` | `training_attempts` | `CohortAndHistoryTests`, `UJ12` | Filter `CATALOG` vs `PERSONAL` vs `all` | UI-Filter fehlte (`PI-06`); behoben | `VERIFIED` |
| `AVR4-02` | `compare_custom_periods` vergleicht zwei benutzerdefinierte UTC-Zeitfenster | `application/learning_analytics.py:421` | `_show_learning_periods`, `_show_custom_learning_period` | `training_attempts` | `CohortAndHistoryTests`, `VII06`, `UJ12` | Custom-Zeitraum (1–365 Tage) + 7/30/90 Tage | UI nutzte altes `compare_learning_periods` (`PI-06`); behoben | `VERIFIED` |
| `AVR4-03` | Erst- und Wiederholungsversuche bleiben über gesamte Vorgeschichte getrennt | `application/learning_analytics.py` | `_show_learning_periods` | `training_attempts` | `CohortAndHistoryTests.test_vr3_...` | Wiederholung `att-2` wird nicht als `first_tasks` gezählt | Keine | `VERIFIED` |
| `AVR4-04` | `summarize_chain_outcomes` weist abgeschlossene und abgebrochene Sitzungen getrennt aus | `application/learning_analytics.py:387` | `_show_learning_statistics`, `_show_learning_periods` | `training_session_outcomes` (V15) | `CohortAndHistoryTests`, `VII06` | `learning.outcomes_summary` in Statistik & Periodenvergleich | Fehlte in UI (`PI-06`); behoben | `VERIFIED` |
| `AVR4-05` | Null-Nenner liefern `None` (Anzeige `–`), niemals `0 %` | `application/learning_analytics.py`, `ui/app.py:4514` | `_show_learning_periods` | – | `ProductIntegrityNegativeTests`, `PuzzleUiTests.test_period_view_displays_missing_rates_without_zero_percent` | `is None` geprüft | Keine | `VERIFIED` |
| `AVR4-06` | SQLite V15 Backfill historischer `training_chain_completions` nach `training_session_outcomes` | `storage/database.py` (V15 Migration) | Automatisch bei `Database.open` | `training_session_outcomes` | `SchemaV1ToV15AndFaultInjectionTests` | V14->V15 Backfill geprüft | Keine | `VERIFIED` |

### 3.12 `V-R5` – Personal Exercise Metadata Editing (`AVR5-01`–`AVR5-04`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVR5-01` | Bearbeitung von Titel und Notiz persönlicher Übungen mit CAS-Altwertvergleich | `storage/database.py` (`edit_personal_exercise_details`) | `_open_personal_collection` -> `learning.edit` | `personal_exercises` | `ChainLifecycleAndMetadataTests.test_vr5_...` | `expected_title` / `expected_note` geprüft | Keine | `VERIFIED` |
| `AVR5-02` | Titel-/Notizänderung erhält Lösungsrevision, `content_sha256` und Versuchshistorie | `storage/database.py` | `_open_personal_collection` -> `learning.edit` | `personal_exercises`, `training_attempts` | `ChainLifecycleAndMetadataTests.test_vr5_...`, `test_app_integration` | Hash & Revision unverändert | Keine | `VERIFIED` |
| `AVR5-03` | `CommandId.LEARNING_EDIT_METADATA` im `ApplicationBus` registriert | `ui/app.py:3519-3529` | `ChessApp.command_bus` | `personal_exercises` | `ProductIntegrityUiTests.test_pi03_...` | Handler ruft `edit_personal_exercise_details` auf | Fehlte in `_build_command_bus` (`PI-03`); behoben | `VERIFIED` |
| `AVR5-04` | Erreichbarkeit der Metadatenbearbeitung in der Sammlung inkl. nativem Dialog | `ui/app.py:4164-4176`, `ui/dialogs.py` (`ask_exercise_details`) | Connected Learning -> Sammlung -> Bearbeiten | `personal_exercises` | `test_app_integration` | Native Bearbeitung geprüft | Keine | `VERIFIED` |

### 3.13 `VI-R1` – Study Board Marks (`AVI1-01`–`AVI1-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVI1-01` | Strukturierter Parser & Serializer für `[%cal]`-Pfeile und `[%csl]`-Felder (`G/R/Y/B`) | `chess/annotations.py` (`ArrowMark`, `SquareMark`, `parse_board_marks`, `update_board_marks`) | `StudyDialog` | `study_nodes.annotations_json` | `test_study_pgn`, `VII08_board_marks` | Roundtrip + Erhalt fremder Direktiven (`[%clk]`) | Keine | `VERIFIED` |
| `AVI1-02` | Grafisches Zeichnen auf dem Brett (Pfeile, Felder, Farbwahl, gedrehtes Brett) | `ui/board.py` (`_draw_annotations`, `_on_mark_press/release`, `set_mark_mode`), `ui/study_dialog.py` | `StudyDialog` Brett (Rechtsklick/Drag & Mark-Modus + Farbwähler + Flip) | `study_nodes` | `ProductIntegrityUiTests.test_pi05_...`, `UJ08` | Pfeile & Felder auf Weiß- & Schwarz-Orientierung geprüft | War vorher nur Text-Dialog (`PI-05`); grafischer Workflow ergänzt | `VERIFIED` |
| `AVI1-03` | Einzelne Markierungen entfernen und alle Markierungen löschen | `ui/study_dialog.py` (`_on_board_mark` Toggle, `_clear_marks`) | Rechtsklick/Mark-Modus erneut oder Clear-Button | `study_nodes` | `ProductIntegrityUiTests.test_pi05_...` | Einzelnen Pfeil wieder abgewählt | Fehlte vor `PI-05`; ergänzt | `VERIFIED` |
| `AVI1-04` | Tastatur-/Textalternative für Brettmarkierungen bleibt erhalten | `ui/study_dialog.py:_edit_marks` | `StudyDialog` Button `study.marks` | `study_nodes` | `NativeBoardAnnotationsTests` | Textdialog + Validierung fehlerhafter Marks | Keine | `VERIFIED` |
| `AVI1-05` | PGN-Export/-Reimport-Roundtrip inkl. `CommandId.STUDY_ANNOTATE` | `chess/study_pgn.py`, `ui/app.py:3400-3425` | `StudyDialog` Export + `ApplicationBus` | `study_nodes` + PGN | `ProductIntegrityUiTests.test_pi05_...`, `UJ08` | `[%cal Ge2e4]` / `[%csl Rd4]` im Export erhalten | `STUDY_ANNOTATE` + `game.nodes` Fix ergänzt (`PI-03`/`PI-05`) | `VERIFIED` |

### 3.14 `VI-R2` – Study Game Metadata Search (`AVI2-01`–`AVI2-04`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AVI2-01` | `StudyRepository.search_games` sucht nach Text, Tag und Studienfilter ohne Vollbaumladung | `storage/studies.py` (`search_games`) | `StudyDialog` / `UnifiedLibraryDialog` | `studies`, `study_games` | `test_study_pgn`, `VII09_study_search` | Liefert `StudyGameSummary` ohne Knotenmaterialisierung | Keine | `VERIFIED` |
| `AVI2-02` | Sicheres Escaping von SQL-Wildcards (`%`/`_`) in Suchanfragen | `storage/studies.py` | `StudyRepository.search_games` | SQLite `LIKE ... ESCAPE` | `test_study_pgn` | Literal-Wildcards matchen keine Fremdeinträge | Keine | `VERIFIED` |
| `AVI2-03` | Deterministische Sortierung und Pagination (`limit`/`offset`) | `storage/studies.py` | `StudyRepository.search_games` | SQLite V13 | `test_study_pgn` | Sortierung & Limit geprüft | Keine | `VERIFIED` |
| `AVI2-04` | Erhalt von PGN-Tags & Metadaten für die Suche bei Multi-Game-Import | `storage/studies.py`, `chess/study_pgn.py` | `StudyDialog._import` | `study_games` | `test_study_pgn`, `UJ08` | Tags nach Import durchsuchbar | Keine | `VERIFIED` |

### 3.15 `CORE-R` – Core Rules & Clock Hardening (`ACORE-01`–`ACORE-06`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ACORE-01` | Schlag-Umwandlung (`capture-promotion`) räumt Rochaderecht & aktualisiert Zustand | `chess/rules.py` | Hauptbrett + PromotionDialog | `games`, `active_session` | `CoreRulesHardeningTests` (`g7h8q`) | Rochaderecht entfernt, Dame gesetzt | Keine | `VERIFIED` |
| `ACORE-02` | Horizontaler En-passant-Pin auf Königsreihe wird als illegal erkannt | `chess/rules.py` | Hauptbrett | – | `CoreRulesHardeningTests` (`K2pP2r`, `e5d6` abgelehnt) | `e5d6` nicht in `legal_moves` | Keine | `VERIFIED` |
| `ACORE-03` | Turmschlag auf Ausgangsfeld (`a1/h1/a8/h8`) löscht betroffenes Rochaderecht | `chess/rules.py` | Hauptbrett | `games`, FEN | `CoreRulesHardeningTests` (`b2h8` -> `KQq`) | Rochaderecht `k` gelöscht | Keine | `VERIFIED` |
| `ACORE-04` | Schachmatt hat Vorrang vor 75-Züge-Regel bei `halfmove_clock == 150`; K+N vs K+N nicht automatisch tot | `chess/game.py`, `chess/rules.py` | Hauptbrett + Statusleiste | `games` | `CoreRulesHardeningTests`, `VII10` | Matt-Priorität & K+N vs K+N geprüft; tote Stellungen erweitert, [Grenzen](../reports/2026-12-31_W05-tote-stellungen-allgemein.md#grenzen) dokumentiert | `PARTIAL` |
| `ACORE-05` | `GameClock` schützt gegen negative Restzeit, pausiert korrekt bei Uhrsprüngen | `game/clock.py` | Uhr-Anzeige + Pause/Fortsetzen | `active_session`, `clock_annotations` | `CoreRulesHardeningTests`, `test_game_clock`, `VII10` | Restzeit >= 0 und Pause invariant | Keine | `VERIFIED` |
| `ACORE-06` | Zeitablauf mit Mattmöglichkeitsprüfung (beweisbarer Sieg vs. ausgeschlossenes Matt -> Remis) | `chess/mating.py`, `game/controller.py` | `ChessApp` Zeitablauf-Handler | `games` (`Termination "time forfeit"`) | `test_game_clock`, `SessionRecoveryUiTests` | Automatisches Urteil verifiziert | Keine | `VERIFIED` |

### 3.16 `F26.1` – Cumulative Offline E2E Verification (`A26.1-01`–`A26.1-04`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A26.1-01` | Reproduzierbare `V01`–`V10` Offline-E2E unter Netzsperre mit Stockfish 19 & Lichess 20k | `scripts/verify_connected_learning.py` | CLI / QA-Runner | Isoliertes Profil | `verify_connected_learning.py` | `10/10` unter `sandbox-exec deny network*` (`task-577`, Exit 0) | Keine | `VERIFIED` |
| `A26.1-02` | Reproduzierbare `VI01`–`VI12` Offline-E2E unter Netzsperre mit Stockfish 19 & Lichess 20k | `scripts/verify_study_position_tools.py` | CLI / QA-Runner | Isoliertes Profil | `verify_study_position_tools.py` | `12/12` unter `sandbox-exec deny network*` (`task-577`, Exit 0) | Keine | `VERIFIED` |
| `A26.1-03` | Reproduzierbare `VII01`–`VII16` Offline-E2E inkl. `--strict`-Modus (keine stillen Skips) | `scripts/verify_application_integration.py` | CLI / QA-Runner | Isoliertes Profil | `verify_application_integration.py --strict`, `ProductIntegrityNegativeTests` | `16/16` einzelne IDs unter `sandbox-exec` (`task-577`, Exit 0); fehlende Assets erzwingen Fehler (`PI-07`) | `PI-07` behoben (`--strict`, Entbündelung `VII07`/`VII15` & `VII13`/`VII16`) | `VERIFIED` |
| `A26.1-04` | Produktabnahmematrix + produktübergreifende Benutzerreisen (`UJ01`–`UJ16`) | `docs/qa/PRODUCT_INTEGRITY_MATRIX.md`, `PRODUCT_WORKFLOW_ACCEPTANCE.md`, `scripts/verify_user_journeys.py` | Native App + Service-Runner | Isoliertes Profil | `verify_user_journeys.py` (`task-552`) | `16/16` Benutzerreisen mit Stockfish 19 + Lichess 20k bestanden | Neu ergänzt für VII+ | `VERIFIED` |

### 3.17 `F26.2` – SQLite V1–V15 Migration & Fault Injection (`A26.2-01`–`A26.2-06`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A26.2-01` | Vollständiger Migrationspfad von SQLite `V1` bis `V15` unter Erhalt der Bestandsdaten | `storage/database.py` (`MIGRATIONS`) | Automatisch bei `Database.open` | SQLite V1–V15 | `SchemaV1ToV15AndFaultInjectionTests`, `DatabaseTests.test_all_supported_legacy_database_versions_migrate_to_current` | `test_storage` (48/48) | Keine | `VERIFIED` |
| `A26.2-02` | Vormigrationssicherung (`*.pre-migration-*.bak`) vor Schema-Upgrade | `storage/database.py` | Automatisch bei Migration | `*.pre-migration-*.bak` | `DatabaseTests.test_migration_from_v1_creates_backup_and_keeps_data` | Backup-Datei vor Migration erzeugt | Keine | `VERIFIED` |
| `A26.2-03` | Schema `V15` (`training_session_outcomes`) inkl. Backfill aus `V14` | `storage/database.py` | Automatisch bei V14->V15 | `training_session_outcomes` | `SchemaV1ToV15AndFaultInjectionTests` | Historische Abschlüsse erhalten | Keine | `VERIFIED` |
| `A26.2-04` | Transaktionsabbruch / Fault-Injection bei Restore & Settings-Fehlern ohne Datenverlust | `storage/backup_bundle.py`, `storage/database.py` | Restore / Migration | `.profile-restore.json` | `BackupBundleTests`, `DatabaseTests.test_interrupted_restore_rolls_back_the_live_copy_and_keeps_the_safety_backup` | Aktiver Stand bleibt bei Fehler unverändert | Keine | `VERIFIED` |
| `A26.2-05` | Ablehnung korrupter DBs (Quarantäne) und neuerer Schema-Versionen (Downgrade-Schutz) | `storage/database.py` | `Database.open` | `*.corrupt-*` | `SchemaV1ToV15AndFaultInjectionTests`, `DatabaseTests` | Downgrade abgelehnt (`StorageError`), korrupte DB isoliert | Keine | `VERIFIED` |
| `A26.2-06` | Eindeutige Versuchsschlüssel & Revisionsschutz gegen doppelte Wertung bei Retry/Restore | `storage/database.py` (`attempt_id` PK, CAS) | Puzzle/Chain-Abschluss | `training_attempts` | `DatabaseTests.test_chain_save_is_transactional_and_stale_writer_cannot_duplicate_attempts` | Keine Doppelwertung bei Retry | Keine | `VERIFIED` |

### 3.18 `F26.3` – Security, Privacy, Links & Asset Checks (`A26.3-01`–`A26.3-04`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A26.3-01` | Statische Policy-Prüfung (kein `shell=True`, keine Netzwerk-Imports in `src/`, keine Engine-Binaries) | `scripts/check_policy.py` | CI & QA | – | `check_policy.py` | `Policy check PASS` (`task-570`, Exit 0) | Keine | `VERIFIED` |
| `A26.3-02` | Struktur-, Manifest-, Link- und Bytecode-Kompilierungsprüfungen | `scripts/verify_starter.py`, `scripts/verify_document_links.py` | CI & QA | – | `verify_starter.py`, `verify_document_links.py`, `compileall` | Alle Prüfungen PASS (`task-570`) | Keine | `VERIFIED` |
| `A26.3-03` | Schutz & Pixel-Identität der 3 Logo-Master und 41 Markenausgaben + Figurensets | `scripts/build_brand_assets.py`, `ui/pieces.py` | Header, About, Icon, Brett | – | `build_brand_assets.py --check`, `test_brand_assets`, `test_piece_sets` | `41/41` Markenausgaben + `11/11` Figurenset-Tests PASS | Keine | `VERIFIED` |
| `A26.3-04` | Lizenz- und Distributionsgate (Stockfish GPLv3 vs. MPL-2.0, Lichess CC0-Bündelung) | `docs/legal/LICENSE_STRATEGY.md`, `ADR-001`, `ADR-003` | – | – | – | Keine Engine/Pack in Git gebündelt (`check_policy.py`) | Externe Owner-/Rechtsentscheidung erforderlich | `OWNER_ACCEPTANCE_REQUIRED` |

### 3.19 `F26.4` – Deterministic Serial GUI Sharding (`A26.4-01`–`A26.4-05`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A26.4-01` | Vollständiges Test-Inventar (`scripts/ci_tests.py inventory`) ohne unzugeordnete Tests | `scripts/ci_tests.py` | CI | – | `ci_tests.py inventory` | `550 tests collected`, 0 unzugeordnet (`task-570`) | Keine | `VERIFIED` |
| `A26.4-02` | Deterministisches GUI-Sharding (`--group core` & `--group integration`) partitioniert `SUITES["gui"]` | `scripts/ci_tests.py:54-62` | CI | – | `ci_tests.py gui --group core`, `gui --group integration`, `VII13` | `core`: 84 Tests (33.92s), `integration`: separat ausgeführt | Keine | `VERIFIED` |
| `A26.4-03` | Watchdog (270s je Gruppe auf non-Linux) + Laufzeitmessung (`GuiTimingResult`) | `scripts/ci_tests.py:111-163` | CI | – | `ci_tests.py gui --group core\|integration` | Beide Gruppen deutlich unter 270s | Keine | `VERIFIED` |
| `A26.4-04` | Glide Shell `0.6.2` Selftest (normal & `-O`) unverändert `13/13` | `src/glide_shell/selftest.py` | `AppHost` | – | `python3 -m glide_shell.selftest` & `-O` | Je `13/13 checks passed` (`task-570`) | Keine | `VERIFIED` |
| `A26.4-05` | Multi-Plattform-CI-Matrix (Windows/Linux/macOS, Python 3.11 & 3.14, Tk 8.6 & 9) | `.github/workflows/checks.yml` | GitHub Actions | – | Lokal macOS Python 3.14.5 / Tk 9.0.3 geprüft | Lokaler Lauf grün; Windows/Linux/Python 3.11/Tk 8.6 warten auf Branch-Push/PR-CI | `PARTIAL` |

### 3.20 `F26.5` – Consolidated SSOT Documentation (`A26.5-01`–`A26.5-04`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A26.5-01` | Konsolidiertes Funktionsinventar (`F01`–`F26`) und Roadmap entsprechen dem Realstand | `docs/roadmap/FUNCTIONAL_CORE.md`, `ROADMAP.md` | – | – | `verify_document_links.py` | In PI-G auf VII+-Stand aktualisiert | Vorher fehlten VII+-Abgrenzungen; aktualisiert | `VERIFIED` |
| `A26.5-02` | Architektur- und Datenverträge (`V1`–`V15`, Identitäten) sind widerspruchsfrei | `docs/architecture/ARCHITECTURE.md`, `DATA_CONTRACTS.md` | – | SQLite V15 | `verify_document_links.py` | In PI-G konsolidiert (`application/` ergänzt) | `ARCHITECTURE.md` um `application/`-Schicht aktualisiert | `VERIFIED` |
| `A26.5-03` | Testplan & Produktabnahmematrix bilden reale Testläufe und offene Gates ehrlich ab | `docs/qa/TEST_PLAN.md`, `PRODUCT_ACCEPTANCE_MATRIX.md`, `PRODUCT_INTEGRITY_MATRIX.md` | – | – | `verify_starter.py`, `verify_document_links.py` | Exakte gemessene Testzahlen & Gates dokumentiert | In VII+ um `PI-01`..`PI-07` & 103 Einzelzeilen ergänzt | `VERIFIED` |
| `A26.5-04` | Historische Berichte bleiben unverändert; neuer VII+-Bericht & Changelog verlinkt | `docs/reports/2026-11-29_VII-plus-product-integrity.md`, `docs/reports/README.md`, `CHANGELOG.md` | – | – | `verify_document_links.py` | Historische Berichte unverändert, VII+ ergänzt | Keine | `VERIFIED` |

### 3.21 `F26.6` – Glide Ecosystem Handover (`A26.6-01`–`A26.6-04`)

| Kriterien-ID | Soll-Anforderung | Implementierungsstelle | UI-Einstiegspunkt | Persistenz | Tests | Prüfnachweis | Abweichung / Korrektur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `A26.6-01` | Dokumentiertes Handover-Paket für Auftrag VIII mit frozen Baseline (`0.6.2`) | `docs/architecture/GLIDE_ECOSYSTEM_HANDOVER.md` | – | – | `verify_document_links.py` | Baseline `V.0.3.0`, V15, Shell `0.6.2` dokumentiert; Start von VIII bedarf Owner-Freigabe | `OWNER_ACCEPTANCE_REQUIRED` |
| `A26.6-02` | Vollständige Layer-Trennung: 0 `tkinter`/`glide_shell`-Imports in Domäne & `application/` | `src/chess_and_chains/{chess,game,engines,puzzles,storage,application}` | – | – | `test_foundation` | Statische Importprüfung grün | Keine | `VERIFIED` |
| `A26.6-03` | Keine vorzeitige Bento-0.4.0-/Shell-0.11.0-/PR-#201-Migration in VII/VII+ | `src/glide_shell/` | – | – | `glide_shell.selftest` (13/13), `git diff` | `src/glide_shell/` byte-identisch zu `origin/main` | Bento-Migration wartet auf Auftrag VIII + PR-#201-Freigabe | `OWNER_ACCEPTANCE_REQUIRED` |
| `A26.6-04` | Lokaler PR-Entwurf außerhalb des Repos; kein automatischer Push/PR/Merge | Lokales Artifact `PR_DRAFT_VII_PLUS.md` | – | – | `git status` | Keine externen Writes ohne Owner-Freigabe (`Q-019`) | Externe GitHub-Aktion wartet auf Owner | `OWNER_ACCEPTANCE_REQUIRED` |

## 4. Abgleich mit den 103 Originalkriterien aus Auftrag VII

Die Originaldatei hat SHA-256 `c48e7573c7667f1d5bfde4196bcc36a55b5e584c09ba6cf4299e4c8b56d9e261`. Die IDs stimmen vollständig und eindeutig überein. Die Statusspalte bewertet jedes Originalkriterium am Closure-Funktionsstand. `VERIFIZIERT` kennzeichnet die in diesem Auftrag zusätzlich geschlossenen Einzelkriterien. Historische Einstufungen stehen weiterhin in Abschnitt 3. Der [Fortsetzungsbericht](../reports/2026-11-29_VII-plus-product-integrity.md#6-fortsetzung--abnahme-am-integrationsstand) dokumentiert die ausgeführten Pfade.

| Original-ID | Aktueller Status | Abgleich und Restnachweis |
| --- | --- | --- |
| `A25.1-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Headless Dispatch weist ungeeignete Mappings, Nicht-String-Schlüssel und ungültige Revisionsformate typisiert ab. Feldverträge und erwartete Revision sind an den betroffenen Handlern geprüft. Ein explizites Payload-Schema pro Command bleibt offen. |
| `A25.1-02` | `TEILWEISE_IMPLEMENTIERT` | Neustart, Zug, Undo/Redo, Positionsübergabe, Bibliothek und Kettenbuttons verwenden ausgewählte gemeinsame Application-Handler. Andere Einstiegspunkte laufen über direkte Fachadapter. Eine vollständige Zwei-Einstiegs-Nativprobe je relevanter Aktion fehlt. |
| `A25.1-03` | `TEILWEISE_IMPLEMENTIERT` | Request-ID blockiert bereits erfolgreiche oder laufende Requests innerhalb derselben ApplicationBus-Instanz. Ketten-Session und Bibliotheksrevision verhindern gezeigte Wiederholungen. Nicht jeder produktive Einstieg setzt eine Request-ID. |
| `A25.1-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Neustartregression prüft eine Zustandsänderung während der Nachfrage. E2E-VII04 und VII11 prüfen Play-Cancel und veraltete Kettenbestätigung. Weitere Bestätigungsadapter brauchen durchgängige Zustandsbindung. |
| `A25.1-05` | `TEILWEISE_IMPLEMENTIERT` | Alle 32 IDs sind in Abschnitt 5 auf produktive Aufrufer, Payload, Schutz und Prüfnachweis abgebildet. Einige Handler bleiben direkte Adapter oder besitzen keinen nativen Dispatch-Nachweis. |
| `A25.2-01` | `VERIFIZIERT` | Native Dashboard-Abnahme zeigt leeres Profil, fehlenden Katalog, nicht ausgewählte Engine und anschließende lokale Bereitstellung. Die Headless-Projektionen bleiben Tk-/Bento-frei. |
| `A25.2-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Fehlende Nenner bleiben im Bento-DTO erhalten. Keine vollständige Prüfung aller DTOs auf vorzeitige Lösungsdaten. |
| `A25.2-03` | `TEILWEISE_IMPLEMENTIERT` | Katalog-/Analysewiederöffnung hat eigene Cache-Tests. Kein Nachweis einer Dashboard-Aktualisierung nach allen drei Ereignissen. |
| `A25.2-04` | `TEILWEISE_IMPLEMENTIERT` | Stabile Reihenfolge bei statischer Abfrage. Keine Cursor-/Invalidierungsprobe bei parallelen Metadatenänderungen. |
| `A25.2-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII01 prüft native Statusanzeige und aktualisierten Archivtreffer. Vollständige Bedienprobe für Sprache, Theme und Fortsetzen-/Fehlerwechsel fehlt. |
| `A25.3-01` | `VERIFIZIERT` | E2E-VII02 prüft mit realer Engine und pausiertem Zustand dieselbe Sitzung, Uhr, Zug-/Redo-Folge und Generation über Library und Study. |
| `A25.3-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Wiederaufnahme mit Hinweis und einmaliger Wertung getestet. Wechsel über einen anderen Workspace nur teilweise belegt. |
| `A25.3-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Position-Cancel-/Fokus-Tests und Study-CAS vorhanden. Kombinierter Cancel/Save/Discard-Ablauf mit stale Bestätigung offen. |
| `A25.3-04` | `TEILWEISE_IMPLEMENTIERT` | NavigationState invalidiert Routen im Prozess. Bibliothek meldet veraltete Bibliotheks-ID, Neustart/Restore mit archivierter Route offen. |
| `A25.3-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Tastatur- und Dialogtests vorhanden. Vollständiger Lifecycle-Nachweis über alle Einstiegspunkte fehlt. |
| `A25.4-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII16 führt eine einzige nativ gespielte Archividentität bis zu Analyse, Studienpfad, persönlicher Übung, Kette, Versuch und Empfehlung durch. Weitergehende native Analyse- und Apply-Einstiege bleiben separat offen. |
| `A25.4-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII04/06 sichern Positionsübergaben und getrennte Study-Pfadidentitäten. Die beiden Nachweise verwenden unterschiedliche Fixtures. |
| `A25.4-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Repertoire, Endgame und gemischtes Training getrennt belegt. V/VI/UJ decken unterschiedliche Quellen und Abfolgen ab. |
| `A25.4-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII03 zählt null neue Suchen beim gespeicherten Bericht und kompatiblen Cachezugriff. E2E-VII09/14/16 sichern ausgewählte Lern-/Restore-Pfade ohne neue Suche. |
| `A25.4-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Widget-Pfade ausgewählt geprüft. Fehler-/Abbruch-/Exportverhalten der gesamten Lernschleife bleibt offen. |
| `A25.5-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Vier Typen, gleichnamige Einträge, lesbare IDs, Sortieren und gezieltes Öffnen sind in E2E-VII13 und nativen Regressionen vertreten. Die volle Intent-Matrix bleibt offen. |
| `A25.5-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | NFC-/Casefold, Anführungszeichen und Literal-Wildcards über Typen und stabile Seiten verifiziert. Die UI invalidiert bei Änderung eines Seiten-Snapshots. Zusätzliche Querprüfung aller Suchgrenzen bleibt offen. |
| `A25.5-03` | `TEILWEISE_IMPLEMENTIERT` | Capability-gesteuerte Bibliotheksaktionen mit Revision und CAS für Studien, Repertoires und Positionen. Partielabels verwenden CAS auf gelesenen Favoriten/Tags. E2E-VII13 sichert persönliche Übungsrevision und Versuche nach Study-Löschung. Weitere Quellen-/Aktionstypen bleiben als Kombination offen. |
| `A25.5-04` | `VERIFIZIERT` | 10.000 Metadatensätze über die Typgrenzen hinweg. Der Regressionstest findet je einen alten gleichnamigen Studien- und Repertoiretreffer, prüft erste und letzte Seite und sperrt veraltete Folgeseiten. Keine Vollbaumladung. |
| `A25.5-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Vier native Zieltypen und stale Study-Auswahl belegt. Neustart, Detailbearbeitung und Fokusrückgabe in einer gemeinsamen Probe offen. |
| `A25.6-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Headless-Fehlermapping für ausgewählte Klassen und Availability belegt. Produktweite Recovery-Parität und Lokalisierung offen. |
| `A25.6-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII15 verzögert reales UCI und bestätigt ausbleibende Speicherung nach Cancel. Ketten- und Partie-Generation besitzen separate Tests. Verspätete Antworten nach Restore bleiben eine kombinierte Produktprobe. |
| `A25.6-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII04/13/15 sichern ausgewählte Cancel-, CAS- und Restore-Konflikte. Nicht alle Recovery-Typen gleichzeitig abgenommen. |
| `A25.6-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Close und einzelne Cancel-/Dialogtests bestanden. Keine vollständige Fehlerpfadfolge inklusive ThemeChanged-Diagnose. |
| `A25.6-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Profilsperre/Backup/Restore und Pack-Ausfall haben separate Tests. Produktweite Kombination mit persönlicher Offline-Aufgabe offen. |
| `A25.7-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Headless-Importgrenzen und unveränderter Glide-Shell-Baum im Delta bestätigt. |
| `A25.7-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII01/16 verwenden das neutrale Dashboard, DTO-Test deckt Studien- und Chartwerte ab. Vollständiger Consumer über alle DTOs bleibt offen. |
| `A25.7-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Transposition und Variantenbaum sind separat getestet. Gemeinsamer Consumer mit lückenhafter Zeitreihe offen. |
| `A25.7-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Command- und Routenverträge vorhanden. Vollständige Generation-/Availability-Proben am UI-Adapter fehlen. |
| `A25.7-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Quell-SHAs und Kompatibilität im Glide-Handover abgeglichen. Upstream-CI und Framework-Freigabe als offene Abhängigkeit geführt. |
| `AVR1-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII10 speichert gesperrtes B und startet es erst nach bestandenem A. Native Ansicht und Eligibility sind separat durch PI-06 abgedeckt. |
| `AVR1-02` | `VERIFIZIERT` | E2E-VII10 prüft abgeschlossene CLEAN-Aufgabe mit Hinweis, fortbestehende Sperre und spätere einmalige Freigabe mit einem sauberen Versuch. |
| `AVR1-03` | `VERIFIZIERT` | DAG-Diamant, fehlender Elternknoten, Zyklus und atomarer Erhalt aller Definitionen im neuen Test. Selbstreferenz und Duplikate werden an der Typgrenze abgewiesen. |
| `AVR1-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Wiederaufnahme-/Quellfehler und Kettensignaturen separat getestet. Kombinierter Restore unabhängiger Ketten fehlt. |
| `AVR1-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native PI-06-Widgets zeigen gesperrt und Neustart. Vollständige Bedienfolge mit Fokusrückgabe offen. |
| `AVR2-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | UJ05 prüft Pause/Resume und terminalen Abbruch. Vollständiger Cancel und unveränderter Versuchspräfix separat zu prüfen. |
| `AVR2-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Abbruch unterscheidet unfertige, gelöste und aufgedeckte aktive Aufgaben. E2E-VII11 prüft einen laufenden Versuch mit Hinweis; die komplette zeitliche Grenzmatrix fehlt. |
| `AVR2-03` | `VERIFIZIERT` | E2E-VII11 hält die zweite Kette unverändert, vergibt eine neue Session-ID und weist erneuten Abort sowie verspätete Checkpoints zurück. Der alte bewertete und der aktive ungewertete Versuch bleiben einmalig erhalten. |
| `AVR2-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Transaktions-Fault- und Restore-Tests vorhanden. Prozessabbruch genau zwischen Outcome/Checkpoint nur teilweise belegt. |
| `AVR2-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Pack-Ausfall und Neustart separat geprüft. Zwei aktive Ketten plus Dialog-Rückweg als Kombinationsprobe offen. |
| `AVR3-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Headless-Kohorten für Quelle/Rating belegt. Alle Ratinggrenzen und historischen Nichtwerte nicht einzeln nachgewiesen. |
| `AVR3-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Kohorten-DTO erhält Nenner. Schwellen 2/5/9/10 und konfliktierende Duplikate nicht als vollständige Matrix belegt. |
| `AVR3-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII12 prüft, dass Wiederholung nach Filtergrenze auch in der Tagesreihe Wiederholung bleibt. Separate Revisionstests sichern persönliche Schlüssel und Metadatenedit. |
| `AVR3-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Persistierte historische Eigenschaften und entkoppelte persönliche Quellen im Test. Kombination mit Pack-Wechsel offen. |
| `AVR3-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII12 prüft deterministische Empfehlung für die tatsächliche Katalog-/Ratingkohorte mit echten Treffern und Sollwerten. Persönliche Aufgaben nutzen eine eigene Vergleichsgruppe. |
| `AVR3-06` | `IMPLEMENTIERT_TEILGEPRÜFT` | PI-06 zeigt native Filter. Ableitung einer passenden Empfehlung aus derselben Kohorte bleibt offen. |
| `AVR4-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Historische Abschlussarten und UJ05 belegt. Mehrfachabschluss plus Neustart/Restore im selben Lauf offen. |
| `AVR4-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII12 enthält einen DST-Übergang mit UTC-/lokaler Periodenberechnung. Schaltjahr, Monatsgrenzen und rückgestellte Systemuhr bleiben separat. |
| `AVR4-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | 7/30/90 und Custom mit Soll-Nennern, fehlenden Metadaten und Wiederholung in E2E-VII12. Scope weiterer UI-Filter bleibt offen. |
| `AVR4-04` | `TEILWEISE_IMPLEMENTIERT` | Quellen-/Ratingfilter und gemischte Ketten vorhanden. Historische Migration mit gesamter Filtermatrix offen. |
| `AVR4-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Frühere Erst-/spätere Wiederholung sind separat abgedeckt. Erhalt nach Quelllöschung im selben Bericht offen. |
| `AVR4-06` | `IMPLEMENTIERT_TEILGEPRÜFT` | PI-06 prüft native Filter und Historie, UJ12 projiziert Werte headless. Native Gleichheit mit allen gespeicherten Ereignissen offen. |
| `AVR5-01` | `TEILWEISE_IMPLEMENTIERT` | Sammlung und CAS-Service ändern Titel/Notiz. Vier native Ursprungspfade mit unverändertem Checkpoint nicht vollständig belegt. |
| `AVR5-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Metadaten-CAS und fachliche Unveränderlichkeit im Headless-Test. Native Cancel-/Grenzwertkombination offen. |
| `AVR5-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Restore und Metadatenerhalt separat belegt. Archiv-/UI-/UCI-Kombination nicht durchgeführt. |
| `AVR5-04` | `TEILWEISE_IMPLEMENTIERT` | Native Sammlung vorhanden. Durchgängiger zusätzlicher Study-/Chain-/Library-Pfad fehlt als negativer oder positiver Produktnachweis. |
| `AVI1-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | PI-05 und Study-PGN-Tests prüfen Clock/Prosa, Markierungen und Varianten. Vollständige Direktivenkombination am nativen Brett offen. |
| `AVI1-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Grafik/Flip geprüft. Umfärben, Cancel, Resize und Theme im selben Ablauf fehlen. |
| `AVI1-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII05 importiert mehrere Partien mit verschachtelten Varianten, markiert nativ und prüft kanonischen Re-Export einschließlich Glyph, Prosa, Uhr- und Fremddirektive. Adversarielle Größen-/Fehlertoken-Abnahme bleibt separat. |
| `AVI1-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | CAS und Restore separat getestet. Nachweis unverändert gespeicherter Analyse beim grafischen Edit mit gezählter UCI-Suche fehlt. |
| `AVI1-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Maus- und Textpfad vorhanden. Native Tastatur-/Overlay-/Cache-Abnahme über beide Orientierungen teilweise. |
| `AVI2-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Gemeinsame Metadatensuche filtert Scope, Text, Tag/Value, Resultat und Archive. Tests prüfen Unicode, Literalsuche und Tagkombinationen über 1.000 Partien. |
| `AVI2-02` | `VERIFIZIERT` | 1.000 synthetische Studienpartien, fünf disjunkte Seiten und kombinierte Tag-/Text-/Resultatfilter. Der Test bricht bei jedem Zugriff auf einen Studienbaum ab. |
| `AVI2-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Suche und Restore getrennt belegt. Änderung/Löschen/Duplikat/Cursor als kombinierter Vertrag offen. |
| `AVI2-04` | `TEILWEISE_IMPLEMENTIERT` | Studienpartiensuche ist von Study und Unified Library erreichbar. Gewählte Studie, Partie und Revision werden an denselben Command übergeben. Vollständige native Abbruch- und Seitenstabilitätsprobe nach Änderungen fehlt. |
| `ACORE-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Alle 550 bisherigen Identitäten bleiben im Inventar. Zusätzliche Regression für Schlagumwandlung in alle vier Figuren mit PGN/FEN und Undo/Redo für beide Farben. |
| `ACORE-02` | `EXTERNE_ABHÄNGIGKEIT` | Begrenzter Beweis und UNKNOWN-Pfad vorhanden. Vollständiger allgemeiner Mattmöglichkeitsbeweis bleibt offen. |
| `ACORE-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Regel-, Clock-, Undo- und Notationstests ausgeführt. Gemeinsame Historienprobe mit allen geforderten Identitäten teilweise. |
| `ACORE-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Fake monotone Clock belegt. DST, rückgestellte UTC-Uhr und Race in der Gesamtheit nicht reproduziert. |
| `ACORE-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Promotion-, Brett- und Tastaturtests ausgewählt belegt. Vollständige Probe beider Perspektiven inklusive Training fehlt. |
| `ACORE-06` | `OWNER_FREIGABE_ERFORDERLICH` | Manuelle Zielgeräteprüfungen für Screenreader, Ziffernblock, Skalierung und Standby offen. |
| `A26.1-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | 21 VII-Arbeitspakete und F01–F26 dokumentiert. Originalabgleich ergänzt, V-/VI-Restlücken bleiben sichtbar. |
| `A26.1-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Zentrale UI-Dialoge im nativen Test erreichbar. Ungenutzte Command-Adapter bleiben dokumentiert. |
| `A26.1-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Historische Matrix und neuer Bericht trennen reale, Fixture-, native und Remote-Ergebnisse. Ursprüngliche E2E-Zuordnung korrigiert. |
| `A26.1-04` | `TECHNISCHER_ABNAHMEBLOCKER` | Die vollständige Offline-Szenarien-Ausführung ersetzt die zuvor fehlende durchgängige Nachweisstufe. A25.1 bleibt technisch offen. Dazu gehören einheitliche Feldverträge für alle 32 Commands, konsistente Teilimport-Semantik und produktive Nachweise für dieselbe Aktion über alle relevanten nativen Adapter. |
| `A26.2-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII14 migriert ein repräsentatives V14-Mischprofil mit Vormigrationsbackup. Frühere Schemas sind durch die bestehenden Migrationstests abgedeckt. Repräsentative Mischdaten pro Altversion fehlen. |
| `A26.2-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | V15-Backfill und Prozess-Fault-Test vorhanden. Identische Legacy-Quoten und fehlende Metadaten nicht für jeden Altstand ausgeführt. |
| `A26.2-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII14 vergleicht Annotationen, Standort, Repertoire, Kettenhistorie und persönliche Revision nach portablem Restore. Das identische Paket wird mit allen Task-IDs wieder eingebunden. |
| `A26.2-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Mehrere negative Restore- und CAS-Fälle in der Regression. Alle kombinierten ZIP-/DB-Invarianten nicht einzeln abgenommen. |
| `A26.2-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Prozessabbruch-Tests für Migration/Restore und Checkpoint-Transaction-Tests vorhanden. Lock-/Handle-Matrix nicht vollständig nachgewiesen. |
| `A26.2-06` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native Profilwiederaufnahme und Headless-Restore getrennt geprüft. Native Restore-/Worker-Stale-Probe fehlt. |
| `A26.3-01` | `VERIFIZIERT` | Separater Original-Runner führt VII01–VII16 durch und protokolliert Eingänge, Ausgänge, Assertions, Prüfpfade, UCI-Zähler, Zeiten und Exitcodes. Verbleibende feinere native Nachweisgrenzen sind in der Workflow-Abnahme genannt. |
| `A26.3-02` | `VERIFIZIERT` | V und VI werden mit realen Artefakten am selben Funktionsbaum erneut ausgeführt. Ergebnis im aktuellen Fortsetzungsbericht. |
| `A26.3-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | E2E-VII03/06/09/12/13/14/16 messen UCI-Befehle und null zusätzliche Suchen in den jeweiligen Cache-, Lern-, Projektion- und Restore-Phasen. |
| `A26.3-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Der neue Runner verwendet native Widgets, Commands und Realdaten in ausgewählten Schritten. Instrumentierte Dialogantworten und fehlende physische Zielgeräteproben bleiben ausgewiesen. |
| `A26.4-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Historische Vergleichsmessungen vorhanden. VII+-Messung für vollständigen Produktkatalog und alle Ressourcengrenzen fehlt. |
| `A26.4-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Native GUI-Core-/Integration und Lifecycle-Checks ausgeführt. Wiederholungsprobe aller Theme-/Overlay-/Atlas-Zyklen nur teilweise belegt. |
| `A26.4-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Test-ID-Vereinigung und disjunkte Shards bestätigt. Fehler-/Skip-/Watchdog-Pfade wurden hier nicht eigens mutiert. |
| `A26.4-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | 20-Job-Workflow gegenüber Main bytegleich. Lokale Regression und Remote-Matrix im Fortsetzungsbericht getrennt ausgewiesen. |
| `A26.4-05` | `IMPLEMENTIERT_TEILGEPRÜFT` | Push-/PR-Matrix und Windows-Zeiten gelten jeweils für den veröffentlichten Head. Das [PR-Protokoll](https://github.com/n05a-design/chess-and-chains/pull/33) dokumentiert die headgenauen Ergebnisse. |
| `A26.5-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Produktversion, Schema, Shell und Main-Basis abgeglichen. CI gilt jeweils für den im Bericht genannten Commit. |
| `A26.5-02` | `IMPLEMENTIERT_TEILGEPRÜFT` | Funktions- und Abnahmematrix verlinkt, Original-IDs vollständig abgeglichen. Restanforderungen aus V und VI bleiben dokumentiert. |
| `A26.5-03` | `IMPLEMENTIERT_TEILGEPRÜFT` | Struktur, Links, Policy, Branding und Shell mit reproduzierbaren Befehlen im Fortsetzungsbericht. |
| `A26.5-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Stichprobe an Commands, UI, SQLite und CI durchgeführt. Abweichende E2E- und Command-Befunde als offen geführt. |
| `A26.6-01` | `IMPLEMENTIERT_TEILGEPRÜFT` | Glide-Handover nennt Architektur-, DTO-, Command- und Lifecycle-Verträge und markiert offene Integrationsgrenzen. |
| `A26.6-02` | `EXTERNE_ABHÄNGIGKEIT` | Glide PR 201 exakt nach SHA und Versionsdateien geprüft. Lokale Shell unverändert. Upstream-Freigabe bleibt offen. |
| `A26.6-03` | `OWNER_FREIGABE_ERFORDERLICH` | Owner-/Release-Gates bleiben in ADR und Fragenregister bestehen. Fehlende Original-E2E-Evidenz explizit. |
| `A26.6-04` | `IMPLEMENTIERT_TEILGEPRÜFT` | Prüfmerge durchgeführt und aktueller PR-Entwurf erstellt. Veröffentlichungsfreigabe stammt aus dem neuen VII+-Auftrag. |

## 5. Produktive Application-Command-Zuordnung

Die Handler liegen in `ChessApp._build_command_bus`. `–` bedeutet, dass der
aktuelle Vertrag das Feld für diesen Handler nicht verwendet. Ein direkt
aufgerufener Fachadapter wird als solcher genannt. Bestätigungen binden
Identität, Revision und Generation nur dort, wo der Adapter diese Werte
erfasst und erneut übergibt. Die optionale Request-ID verhindert Wiederholung
bereits erfolgreicher oder laufender Aufrufe im selben Bus. Das ist ein
begrenzter In-Memory-Vertrag.

| Command | Einstieg und Handler | Payload | Availability und Bestätigung | Entität / Revision / Sitzung / Generation | Ergebnis und Prüfbeleg |
| --- | --- | --- | --- | --- | --- |
| `play.new` | Menü, Toolbar, Shortcut und Zeitwahl → `_new_game` → `cmd_play_new` | optional `time_control` | Bestätigung bei bestehender Partie oder Konflikt | Aktive Partie / Halbzug / Session / Controller-Generation | OK nach Spielstart, Cancel ohne Dispatch, stale → ERROR. Native Neustartprobe, E2E-VII02. |
| `play.resume` | Menü für Checkpoint und Archiv-Fortsetzen verwenden `_restore_session` bzw. `_continue_saved_game`; `cmd_play_resume` teilt beide Fachwege | `allow_engine_change` | Profil, Engine- und Archivprüfung; Ersatzdialog in den Adaptern | optionale Archiv-ID / – / geladene Session / Generation beim Ersetzen | Nur restaurierte Session als OK, sonst BLOCKED oder ERROR. Native Sessionregression, E2E-VII02. |
| `play.move` | Brett, Textbrett, Promotion → `_play_move` → `cmd_play_move` | Move oder UCI `move` | Spiel statt Puzzle, legaler Zug, Zugrecht | Aktive Partie / Halbzug / Session / Generation | OK bei Annahme; illegal → BLOCKED, ungeeigneter Payload → ERROR. Native Brettregression, E2E-VII02/16. |
| `play.undo` | Menü, Toolbar, Shortcut → `_undo` → `cmd_play_undo` | – | Undo verfügbar und Puzzle inaktiv | Aktive Partie / Halbzug / Session / Generation | OK nach Controller-Aufruf, fehlender Verlauf → BLOCKED. Native Undo- und Shortcut-Tests. |
| `play.redo` | Menü, Toolbar, Shortcut → `_redo` → `cmd_play_redo` | – | Redo verfügbar und Puzzle inaktiv | Aktive Partie / Halbzug / Session / Generation | OK nach Controller-Aufruf, fehlender Verlauf → BLOCKED. Native Redo-Tests, E2E-VII02. |
| `play.resign` | Toolbar → `_resign` → `cmd_play_resign` | – | Aktive Partie, explizite Bestätigung | Aktive Partie / Halbzug / Session / Generation | NEEDS_CONFIRMATION, OK oder stale. Cancel bricht vor Dispatch ab. Native Aufgabe-Regression und PI-03. |
| `play.claim_draw` | Draw-Aktion und `cmd_play_claim_draw` teilen `_claim_draw` | – | Anspruch verfügbar, nötige Zugauswahl im Dialog | Aktive Partie / – / – / – | OK bei beanspruchtem Remis, Cancel oder fehlender Anspruch → BLOCKED. Native Draw-Regression. |
| `play.save` | Menü/Toolbar teilen `_save_game` mit `cmd_play_save` | – | Profil erforderlich | Aktive Partie → Archiv-ID / optionaler Halbzug / Checkpoint / optionale Generation | OK mit Archiv-ID, fehlgeschlagener Save → BLOCKED. E2E-VII02/16, Request-ID-Test. |
| `archive.open` | Unified-Library-Menü und `cmd_archive_open` teilen `_open_unified_library` | – | Profil erforderlich | – / – / – / – | OK nach Dialogöffnen, Profil fehlt → BLOCKED. E2E-VII02/13; Menü und Command nicht gemeinsam angetrieben. |
| `analysis.start` | Menü → `_analyse_position` → Command; Archiv/Study/Position nutzen passende Analyseports | `game`, `mode`, `source_game_id` | Freigegebene Engine, Job-Singleton, Bot darf nicht blockieren | Partie/Position / optionaler Halbzug / optionale Session / optionale Generation | OK wenn Analyse gestartet, Ressourcen/Busy → BLOCKED. E2E-VII01/03/04/15 und Analyse-Archivregression. |
| `analysis.cancel` | Analyse-Dialog verwendet Job-Cancel, `cmd_analysis_cancel` denselben Job oder Validation-Abbruch | – | Aktiver Job erforderlich | Analysejob / – / – / separate Validierungsgeneration im Lifecycle | Kein Job → BLOCKED; laufender Job → Cancel. E2E-VII15 prüft spätes Resultat. |
| `position.open_editor` | Menü, Studie, Bibliothek nutzen `_open_position_editor`; Command und Bibliotheksadapter validieren gespeicherte IDs | `game`, `source`, `saved_position` | Freier Draft ohne Profil möglich; gewählte ID/Revision muss existieren | Positions-ID / Revision / – / – | OK bei Save oder Übergabe, Cancel/Missing → BLOCKED, stale → ERROR. PI-01/02 und E2E-VII04/15. |
| `position.launch` | Editor-Intent → `cmd_position_launch` → `_launch_position` | `request: PositionLaunchRequest` | Gültiger Pfad; spezieller Zieladapter bestätigt Play oder prüft Engine | Positions-ID und Pfad / Revision / – / – | Stale → ERROR; Cancel → BLOCKED; erfolgreicher Start → OK. E2E-VII04. |
| `study.open` | Study-Menü direkt, Studienpartiensuche → `cmd_study_open`, beide öffnen `_open_studies` | `game`, `origin`, `study_id`, `game_id` | Profil und passende Studie/Partie notwendig | Studie/Spiel / optionale Revision / – / – | Fehlende oder stale Auswahl → BLOCKED/ERROR; Modal → OK. Native Such- und Studienpfade. |
| `study.import` | Study-PGN-Dialog importiert mit eigenem Preview; `cmd_study_import` teilt Repository-Import | `pgn_text`, `title` | Profil, gültiger kompletter Preview; UI kann Teilimport bestätigen | optionale Study-ID → Spiel-IDs / optionale Revision / – / – | Fehlerhafte Eingabe mutiert nichts. E2E-VII05/15 und native Command-Regression. |
| `study.annotate` | Native Brett-/Textmarkierung und `cmd_study_annotate` teilen PGN-Funktionen und `save_game` | `study_id`, `game_id`, `node_id`, `arrows`, `squares` | Profil, vorhandener Knoten | Studie/Spiel/Knoten / Study-CAS / – / – | OK mit Markertext, stale → ERROR. Native Command-Regression und E2E-VII05. |
| `opening.explore` | Menü/Opening Lab und `cmd_opening_explore` nutzen denselben Explorer | `path` oder `focus_repertoire` | Profil, zulässiger Pfad | optionale Repertoire-ID / – / – / – | OK mit DTO oder Modal. E2E-VII07 prüft zwei unabhängige Quellen und Transposition. |
| `repertoire.add_move` | Graph-UI und `cmd_repertoire_add_move` nutzen Legalkante und CAS-Save | `repertoire_id`, `path`, `move`, `role` | Profil, legaler Zug und passende Rolle | Repertoire-ID / CAS-Revision / – / – | OK mit neuer Revision, stale/illegal → ERROR oder BLOCKED. E2E-VII07 und Repertoire-Tests. |
| `repertoire.train` | Recall-UI und `cmd_repertoire_train` nutzen `repertoire_exercise` | `repertoire_id`, `path` | Profil, geeignete Graphkanten | Repertoire → Übung / optionale Revision / – / – | OK mit Übungs-ID; fehlende Daten → BLOCKED/ERROR. E2E-VII07/09. |
| `endgame.open` | Menü, Positionsübergabe und `cmd_endgame_open` nutzen Endgame Lab | optional `initial_fen` | Profil und gültige Stellung | FEN / – / – / – | OK nach Modal; ungültige FEN → ERROR. E2E-VII08. |
| `endgame.train` | Endgame-Button → `cmd_endgame_train` | `fixture: LocalEndgamePosition` oder `path: PositionPath` | Profil; freier unbekannter Eintrag kann keine Übung erzeugen | Endgame-FEN oder Fixture → Übung / – / – / – | OK mit Übungs-ID, fehlender Beweis → BLOCKED. E2E-VII08/09. |
| `learning.queue` | Lernmenü und `cmd_learning_queue` verwenden `adaptive_queue` | `as_of`, `limit` | Profil, gültige Filter/Zeit | Task-IDs im DTO / Task-Revision / – / – | OK mit deterministischer Queue. E2E-VII12/16, UI-Filterpfade breiter als Command. |
| `learning.open_chain` | Fortsetzen/Start und `cmd_learning_open_chain` verwenden `_activate_learning_chain` | `chain_id` | Profil, gültige Aufgaben, erfüllte Prerequisites | Ketten-ID / Checkpoint-CAS / Session-ID / – | OK bei Aktivierung, locked/Cancel → BLOCKED. E2E-VII09/10/16. |
| `learning.abort_chain` | Abbruchbutton → `_run_chain_action` → `cmd_learning_abort_chain` | – | Profil, aktiver Checkpoint, explizite Bestätigung | Ketten-ID / Checkpointrevision / Session-ID / – | NEEDS_CONFIRMATION, OK, fehlend → BLOCKED, stale → ERROR. E2E-VII11. |
| `learning.restart_chain` | Neustartbutton → `_run_chain_action` → `cmd_learning_restart_chain` | – | Profil, Eligibility, Ressourcen, Bestätigung | Ketten-ID / Checkpointrevision / alte→neue Session / – | Atomarer Abschluss und Ersatz der Sitzung. E2E-VII11 und gezielter Rollback-Test. Duplicate/Stale → BLOCKED oder ERROR. |
| `learning.edit_metadata` | Sammlung und `cmd_learning_edit_metadata` teilen Repository-CAS | `exercise_id`, `title`, `note`, erwartete Titel-/Notizwerte | Profil, vorhandene Übung | Übungs-ID / Altwert-CAS / – / – | OK mit Metadaten; stale → ERROR. AVR5-Regression, weitere Startorte offen. |
| `library.search` | Native Suche, Sortierung und Seitenschalter → `cmd_library_search` | `query: LibraryQuery` samt Snapshot | Profil, gültige Filter | Bibliotheks-IDs / Snapshot / – / – | OK mit Seite, veraltet → ERROR und Neustart der Suche. 10.000er- und Native-Tests. |
| `library.open` | Native Library und Dashboard → `cmd_library_open` | `kind`, optionale `entity_id` | Profil, Existenz und Revision | Typisierte Entität / optionale Revision / – / – | OK nach Zielmodal, stale → ERROR. PI-02 und E2E-VII13. |
| `profile.backup` | CLI und `cmd_profile_backup` verwenden `write_backup`; kein dedizierter Tk-Aufrufer | `path` | Profil und Ziel erforderlich | Profil / – / – / – | OK mit Backup, Fehler typisiert. E2E-VII14. |
| `profile.restore` | CLI und `cmd_profile_restore` verwenden `restore_backup`; laufender Tk-Host hält Lease | `path` | Profil, Eingang und Bestätigung, exklusiver Restore-Lock | Profil / – / – / – | NEEDS_CONFIRMATION, OK unter exklusivem Zugriff, sonst ERROR. Headless E2E-VII14/15. |
| `navigate.open` | Tab-Rail und Command verwenden `_show_panel`; modale Ziele besitzen eigene Fachadapter | `route: AppRoute` für Play, Analyze oder Puzzle | Unterstützte Route ohne Entitätsanker | – / – / – / – | Synchronisierte Route und Panel als OK, nicht umgesetzte Route → BLOCKED. Native Navigation-Regression. |
| `navigate.back` | Modale Schließpfade und Command verwenden den vorhandenen Navigationsstack | – | Vorheriger unterstützter Tab; Modale haben ihren eigenen Rückweg | Vorherige Route / – / – / – | Zurück mit synchronisiertem Widget, unbehandelter Vorgänger → BLOCKED. Native Navigation-Regression. |
