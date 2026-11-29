# Glide Ecosystem Handover – Order VIII Readiness (`V.0.3.0`)

**Pre-Glide Product Integrity Gate (`VII+`).** Die Fach- und DTO-Verträge sind
auf dem VII+-Branch vorhanden. Die [Original-Traceability](../qa/PRODUCT_INTEGRITY_MATRIX.md#4-abgleich-mit-den-103-originalkriterien-aus-auftrag-vii)
dokumentiert die ausgeführten Original-Szenarien und die ausstehenden Command- und nativen Einzelnachweise. Auftragsbeginn
VIII setzt die separate Framework-Freigabe und eine Owner-Entscheidung zum
VII+-Integrationsstand voraus.

## 1. Frozen Technical Baseline

- **Product Version:** `V.0.3.0` (`pyproject.toml`, `chess_and_chains --version`)
- **SQLite Schema Version:** `SCHEMA_VERSION = 15` (`training_session_outcomes` + V1–V14 tables)
- **Local Desktop Foundation (Unmodified):** Glide Shell `0.6.2` (`src/glide_shell/`, pinned to `n05a-design/glide-to-do` tag `v1.0.2`, commit `7dcd8dc04366f88943fa17827882cef4d81421b8`)
- **Upstream `n05a-design/glide-to-do` Status (Checked 2026-11-29):**
  - `main`: `e8eee5911bed6b76363b259a9f64296572e93014`
  - [PR #201](https://github.com/n05a-design/glide-to-do/pull/201) ist offen und konfliktfrei (`MERGEABLE`), Status `UNSTABLE`, Head `11188a482886d777cf70ce597a79d6ebb854cb53`. Verifizierte Versionsdateien dieses Heads: Glide-System **1.101**, Shell **0.11.0**, Bento **0.4.1**, Mindest-Shell **0.11.0**. Beim Prüfstand waren 9 Prüfungen erfolgreich, 6 übersprungen und 2 Linux/Tk-9.1-Vollprüfungen liefen. Beobachtete Vorab-Releases: `v1.0.3` und `v1.0.2`. Eine Owner-Freigabe für den Migrationsstand liegt nicht vor.


## 2. Clean Layer Boundaries & Available Contracts

`chess_and_chains.chess`, `game`, `engines`, `puzzles`, `storage`, and `application` contain **zero** `tkinter` or `glide_shell` imports.

- **Application Commands (`application/commands.py`):** `ApplicationBus` mit vollständiger Registrierung aller **32/32** `CommandId`-Werte (`PLAY_*`, `ARCHIVE_OPEN`, `ANALYSIS_*`, `POSITION_*`, `STUDY_*`, `OPENING_EXPLORE`, `REPERTOIRE_*`, `ENDGAME_*`, `LEARNING_*`, `LIBRARY_*`, `PROFILE_*`, `NAVIGATE_*`) inklusive `AvailabilityChecker`, `NEEDS_CONFIRMATION` und `BLOCKED`-Schutz bei Abbruch/Fehlschlag in `ChessApp._build_command_bus()`.
- **Error & Shutdown Contracts (`application/errors.py`):** `ErrorCategory`, `RecoveryAction`, `AppErrorInfo`, `SHUTDOWN_SEQUENCE`, `map_exception`.
- **Workspace Identities & Navigation (`application/navigation.py`):** `WorkspaceArea` (`PLAY`, `ANALYZE`, `PUZZLE`, `LIBRARY`, `STUDY`, `POSITION`, `OPENING`, `ENDGAME`, `SETTINGS`), `OpenIntent` (`EDIT_COPY` statt entferntem `EDIT`), `AppRoute`, `NavigationState` (mit automatischem `back()` nach Dialog-Schließen und `invalidate_entity` beim Löschen).
- **ViewModels & Bento DTOs (`application/viewmodels.py`, `application/study_tools.py`):** `DashboardView`, `DashboardSection`, `ActionState`, `StatusNotice`, `JobView`, `build_dashboard_view`; `BentoPointData`, `bento_points_for_opening_moves` (preserves `None` for zero-denominator moves), `build_position_summary`, `build_study_tree_view`, `build_study_learning_link`.
- **Data Sources (`application/library.py`, `application/learning.py`, `application/learning_analytics.py`):** `query_unified_library` (`LibraryKind`: `game`, `position`, `study`, `repertoire`), `TrainingCatalog`, `adaptive_queue`, `cohort_weakness_profile`, `compare_custom_periods`, `summarize_chain_outcomes`.

## 3. Lifecycle Requirements, Protected Assets & Open Risks

- **Lifecycle:** Single Tk root (`AppHost`), `window_lifetime.AfterScope`, `modal_session`, background UCI worker isolation, ordered `SHUTDOWN_SEQUENCE`.
- **Protected Assets (Unchanged):** `src/glide_shell/` (`0.6.2`), `design/` logo masters, `assets/` piece sets and PNG atlases, `LICENSE`, `pyproject.toml`, local Stockfish 19 / Lichess 20k artifacts, and OneDrive checkout.
- **Open Integration Risks / Gates:**
  1. Upstream PR #201 in `n05a-design/glide-to-do` is still `OPEN`; Bento `0.4.1` / Shell `0.11.0` migration requires a reviewed and explicitly approved baseline.
  2. `docs/legal/LICENSE_STRATEGY.md` (GPLv3 Stockfish vs MPL-2.0 app/shell) must be decided before bundling engines.
  3. Native Stockfish acceptance on Windows/Linux and signed release packaging remain open.

## 4. Übergabestand nach der Originalabnahme

Der Funktionscommit `dca1dc8b1aba142fb6794dd4bd2bc99b17bb849e` enthält
den nativen Dashboard-Consumer, die revisionsbewusste Bibliotheks- und
Studienpartiensuche sowie die [durchgängigen Offline-Szenarien](../qa/PRODUCT_WORKFLOW_ACCEPTANCE.md#4-original-runner-am-closure-funktionsstand).
Konsumiere diese Fachports unter denselben Identitäts-, CAS- und
Lifecycle-Verträgen. Die [Command-Zuordnung](../qa/PRODUCT_INTEGRITY_MATRIX.md#5-produktive-application-command-zuordnung)
weist verbleibende Adapterlücken aus. PR #33 bleibt bis zum
Abnahmeentscheid im Draft. Upstream PR #201 blieb beim Closure-Abruf
`OPEN` und `UNSTABLE` auf demselben Head. Framework-Freigabe, Owner-
Gates und Zielgeräteabnahme bleiben Voraussetzungen des späteren Starts.
