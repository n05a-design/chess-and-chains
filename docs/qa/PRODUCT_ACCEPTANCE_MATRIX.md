# Product Acceptance Matrix – Master Order VII (`V.0.3.0`)

Historical acceptance baseline for Master Order VII. Current project
integration, active Glide pins and remaining gates are maintained in the
[W00–W12 matrix](../roadmap/WORK_PACKAGES.md) and [roadmap](../roadmap/ROADMAP.md).

Legend: `IMPLEMENTED` · `FIXTURE_TESTED` · `NATIVE_TESTED` · `REAL_ENGINE_TESTED` · `REAL_CATALOG_TESTED` · `OFFLINE_TESTED` · `REMOTE_CI_TESTED` · `OWNER_ACCEPTANCE_REQUIRED`

## 1. Work Packages (21 / 21) & 103 Acceptance Criteria Summary

| WP | Title | Scope & Code Evidence | Verification Tags |
| :--- | :--- | :--- | :--- |
| `F25.1` | Unified Command & Error Model | `application/commands.py`, `application/errors.py`, `ChessApp._build_command_bus` | `IMPLEMENTED`, `NATIVE_TESTED`, `OFFLINE_TESTED` |
| `F25.2` | Typed ViewModels & Dashboard | `application/viewmodels.py` (`DashboardView`, `StatusNotice`, `JobView`) | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `F25.3` | Cross-Feature Navigation & Route State | `application/navigation.py` (`WorkspaceArea`, `AppRoute`, `NavigationState` in `ChessApp`) | `IMPLEMENTED`, `NATIVE_TESTED`, `OFFLINE_TESTED` |
| `F25.4` | Unified Library | `application/library.py` (`query_unified_library`), `ui/library_dialog.py` (`UnifiedLibraryDialog`) | `IMPLEMENTED`, `NATIVE_TESTED`, `OFFLINE_TESTED` |
| `F25.5` | Active Session & Dirty-State Protection | `ChessApp` modal isolation, `NavigationState.invalidate_entity`, CAS revisions | `IMPLEMENTED`, `NATIVE_TESTED`, `OFFLINE_TESTED` |
| `F25.6` | Recovery, Conflict & Shutdown Sequence | `SHUTDOWN_SEQUENCE`, `map_exception`, `Database` quarantine/restore | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `F25.7` | Glide Bento Integration Readiness | `application/study_tools.py` (`BentoPointData`, `build_position_summary`), `BentoIntegrationContractTests` | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `V-R1` | Chain Prerequisites & DAG Validation | `ChainEligibility`, `_check_prerequisite_dag`, `Database.chain_eligibility` | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `V-R2` | Explicit Chain Abort & Restart | `Database.abort_training_session`, `training_session_outcomes` (V15) | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `V-R3` | Comparable Source & Rating Cohorts | `RATING_BANDS`, `CohortKey`, `cohort_weakness_profile`, `adaptive_queue` | `IMPLEMENTED`, `REAL_CATALOG_TESTED`, `OFFLINE_TESTED` |
| `V-R4` | Period Comparison & Chain Outcomes | `compare_custom_periods`, `summarize_chain_outcomes`, `LearningFilter` | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `V-R5` | Personal Exercise Metadata Editing | `Database.update_personal_exercise_metadata` (preserves solution revision & history) | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `VI-R1` | Study Board Marks (`[%cal]`/`[%csl]`) | `chess/annotations.py`, `ui/board.py`, `ui/study_dialog.py`, `NativeBoardAnnotationsTests` | `IMPLEMENTED`, `NATIVE_TESTED`, `OFFLINE_TESTED` |
| `VI-R2` | Study Game Metadata Search | `StudyRepository.search_games` (no node materialization) | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `CORE-R` | Core Rules & Clock Hardening | `CoreRulesHardeningTests` (capture-promo, EP pin, rook capture castling, mate > 75-move, `GameClock`) | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `F26.1` | Cumulative Offline E2E Verification | `verify_connected_learning.py` (`V01`–`V10`), `verify_study_position_tools.py` (`VI01`–`VI12`), `verify_application_integration.py` (`VII01`–`VII16`) | `REAL_ENGINE_TESTED`, `REAL_CATALOG_TESTED`, `OFFLINE_TESTED` |
| `F26.2` | SQLite V1–V15 Migration & Fault Injection | `SchemaV1ToV15AndFaultInjectionTests` (V1->V15, V14->V15 backfill, backup/restore, corrupt DB, downgrade reject) | `IMPLEMENTED`, `FIXTURE_TESTED`, `OFFLINE_TESTED` |
| `F26.3` | Security, Privacy, Links & Asset Checks | `verify_starter.py`, `verify_document_links.py`, `check_policy.py`, `build_brand_assets.py --check`, `glide_shell.selftest` | `IMPLEMENTED`, `NATIVE_TESTED`, `OFFLINE_TESTED` |
| `F26.4` | Deterministic Serial GUI Sharding | `scripts/ci_tests.py gui --group core\|integration` + `.github/workflows/checks.yml` | `IMPLEMENTED`, `NATIVE_TESTED` (local; `REMOTE_CI_TESTED` via PR) |
| `F26.5` | Consolidated SSOT Documentation | `PRODUCT_ACCEPTANCE_MATRIX.md`, `ROADMAP.md`, `WORK_PACKAGES.md`, `DATA_CONTRACTS.md`, `TEST_PLAN.md`, `CHANGELOG.md` | `IMPLEMENTED` |
| `F26.6` | Glide Ecosystem Handover | `GLIDE_ECOSYSTEM_HANDOVER.md` (with live upstream `n05a-design/glide-to-do` check) | `IMPLEMENTED`, `OWNER_ACCEPTANCE_REQUIRED` (for Order VIII) |

**Akzeptanzstatus.** Alle 103 Original-IDs sind im [Einzelabgleich](PRODUCT_INTEGRITY_MATRIX.md#4-abgleich-mit-den-103-originalkriterien-aus-auftrag-vii) nachvollzogen. Die Werte 97/2/4 gehören zur historischen rekonstruierten Matrix. Die [Abnahme der Benutzerreisen](PRODUCT_WORKFLOW_ACCEPTANCE.md#3-abgleich-mit-den-originalen-e2e-szenarien-vii) erläutert die offenen kombinierten Originalabläufe.

## E12 – Opening, Study, Endgame & Position Studios

The final E12 order defines 22 scenarios (E12-F01–F22). Their evidence and
individual PASS / FAIL / BLOCKED / NOT TESTED / NOT APPLICABLE statuses are in
the dated [final integration report](../reports/2026-12-02_E12-final-studio-integration.md).
The earlier 27-item E12-01–E12-27 record in
[the workspace integration report](../reports/2026-12-02_E12-opening-study-studio.md)
is retained as historical evidence and does not replace the final order's
scenario IDs. Local automated results do not imply native visual/accessibility
acceptance, target-platform validation, or release approval.
