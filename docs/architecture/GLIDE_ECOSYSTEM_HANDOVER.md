# Glide Ecosystem Handover – Order VIII Readiness (`V.0.3.0`)

## 1. Frozen Technical Baseline

- **Product Version:** `V.0.3.0` (`pyproject.toml`, `chess_and_chains --version`)
- **SQLite Schema Version:** `SCHEMA_VERSION = 15` (`training_session_outcomes` + V1–V14 tables)
- **Local Desktop Foundation (Unmodified):** Glide Shell `0.6.2` (`src/glide_shell/`, pinned to `n05a-design/glide-to-do` tag `v1.0.2`, commit `7dcd8dc04366f88943fa17827882cef4d81421b8`)
- **Upstream `n05a-design/glide-to-do` Status (Checked 2026-11-29):**
  - `main`: `e8eee5911bed6b76363b259a9f64296572e93014`
  - PR #201 (*"Glide-Zwischenstand der Master-Serie (Teile 01–04)"*): `OPEN` / `MERGEABLE`, Head `22be45489a22b62c97ec28af23a9d01206a93773` (Glide `1.98`, Glide Shell `0.11.0`, Glide Bento `0.4.0` — **not** yet an approved migration target; no shell/Bento migration performed in Order VII).

## 2. Clean Layer Boundaries & Available Contracts

`chess_and_chains.chess`, `game`, `engines`, `puzzles`, `storage`, and `application` contain **zero** `tkinter` or `glide_shell` imports.

- **Application Commands (`application/commands.py`):** `ApplicationBus` (`PLAY_NEW`, `PLAY_RESUME`, `PLAY_MOVE`, `PLAY_UNDO`, `PLAY_REDO`, `PLAY_RESIGN`, `PLAY_CLAIM_DRAW`, `PLAY_SAVE`, `ARCHIVE_OPEN`, `ANALYSIS_START`, `ANALYSIS_CANCEL`, `POSITION_OPEN_EDITOR`, `POSITION_LAUNCH`, `STUDY_OPEN`, `STUDY_IMPORT`), wired in `ChessApp._build_command_bus()`.
- **Error & Shutdown Contracts (`application/errors.py`):** `ErrorCategory`, `RecoveryAction`, `AppErrorInfo`, `SHUTDOWN_SEQUENCE`, `map_exception`.
- **Workspace Identities & Navigation (`application/navigation.py`):** `WorkspaceArea` (`PLAY`, `ANALYZE`, `PUZZLE`, `LIBRARY`, `STUDY`, `POSITION`, `OPENING`, `ENDGAME`, `SETTINGS`), `OpenIntent`, `AppRoute`, `NavigationState` (wired in `ChessApp`).
- **ViewModels & Bento DTOs (`application/viewmodels.py`, `application/study_tools.py`):** `DashboardView`, `DashboardSection`, `ActionState`, `StatusNotice`, `JobView`, `build_dashboard_view`; `BentoPointData`, `bento_points_for_opening_moves` (preserves `None` for zero-denominator moves), `build_position_summary`, `build_study_tree_view`, `build_study_learning_link`.
- **Data Sources (`application/library.py`, `application/learning.py`, `application/learning_analytics.py`):** `query_unified_library` (`LibraryKind`: `game`, `position`, `study`, `repertoire`), `TrainingCatalog`, `adaptive_queue`, `cohort_weakness_profile`, `compare_custom_periods`, `summarize_chain_outcomes`.

## 3. Lifecycle Requirements, Protected Assets & Open Risks

- **Lifecycle:** Single Tk root (`AppHost`), `window_lifetime.AfterScope`, `modal_session`, background UCI worker isolation, ordered `SHUTDOWN_SEQUENCE`.
- **Protected Assets (Unchanged):** `src/glide_shell/` (`0.6.2`), `design/` logo masters, `assets/` piece sets and PNG atlases, `LICENSE`, `pyproject.toml`, local Stockfish 19 / Lichess 20k artifacts, and OneDrive checkout.
- **Open Integration Risks / Gates:**
  1. Upstream PR #201 in `n05a-design/glide-to-do` is still `OPEN`; Bento `0.4.0` / Shell `0.11.0` migration belongs to Order VIII.
  2. `docs/legal/LICENSE_STRATEGY.md` (GPLv3 Stockfish vs MPL-2.0 app/shell) must be decided before bundling engines.
  3. Native Stockfish acceptance on Windows/Linux and signed release packaging remain open.
