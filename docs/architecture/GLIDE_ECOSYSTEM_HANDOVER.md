# Glide Ecosystem Handover – Order VIII Readiness (`V.0.3.0`)

## 1. Frozen Technical Baseline

- **Product Version:** `V.0.3.0` (`pyproject.toml`, `chess_and_chains --version`)
- **SQLite Schema Version:** `SCHEMA_VERSION = 15` (`training_session_outcomes` + V1–V14 tables)
- **Desktop Foundation:** Glide Shell `0.6.2` (`src/glide_shell/`, pinned to `n05a-design/glide-to-do` tag `v1.0.2`, commit `7dcd8dc04366f88943fa17827882cef4d81421b8`, unmodified)
- **Glide Upstream Reference:** `n05a-design/glide-to-do` `main` `e8eee5911bed6b76363b259a9f64296572e93014`, PR #201 `a5662506b91182d00697811366e12b955429a8f2`

## 2. Clean Layer Boundaries for Order VIII

`chess_and_chains.chess`, `game`, `engines`, `puzzles`, `storage`, and `application` contain **zero** `tkinter` or `glide_shell` imports. Any future Glide Bento / Desktop adapter can consume the following neutral contracts directly:

- **Commands & Errors:** `application/commands.py` (`CommandId`, `CommandContext`, `ApplicationBus`) and `application/errors.py` (`ErrorCategory`, `RecoveryAction`, `AppErrorInfo`, `SHUTDOWN_SEQUENCE`, `map_exception`)
- **Navigation & Unified Library:** `application/navigation.py` (`WorkspaceArea`, `OpenIntent`, `AppRoute`, `NavigationState`) and `application/library.py` (`LibraryKind`, `LibraryQuery`, `LibraryPage`, `query_unified_library`)
- **ViewModels & Bento DTOs:** `application/viewmodels.py` (`DashboardView`, `DashboardSection`, `build_dashboard_view`) and `application/study_tools.py` (`BentoPointData`, `bento_points_for_opening_moves`, `build_position_summary`, `build_study_tree_view`, `build_study_learning_link`)
- **Learning & Cohort Analytics:** `application/learning.py` (`TrainingCatalog`, `adaptive_queue`) and `application/learning_analytics.py` (`CohortKey`, `LearningFilter`, `cohort_weakness_profile`, `compare_custom_periods`, `summarize_chain_outcomes`)

## 3. Open External Gates (Outside Order VII)

1. Push `codex/application-integration-completion` and run full Windows/Linux/macOS PR-CI matrix (requires explicit Owner push/PR authorization).
2. Finalize `docs/legal/LICENSE_STRATEGY.md` before bundling any GPLv3 engine binaries.
3. Order VIII framework/Bento migration and release packaging.
