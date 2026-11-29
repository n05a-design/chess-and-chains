# Order VII Report – Application Integration & Functional Completion (`F25`–`F26`, `V-R`, `VI-R`, `CORE-R`)

**Date:** 2026-11-29  
**Branch:** `codex/application-integration-completion`  
**Base (`main`):** `6084e89b858ad1bc8f518e01c8a79a414bfc8edb`  
**Version / Schema / Shell:** `V.0.3.0` · SQLite `V15` · Glide Shell `0.6.2` (unmodified)

## 1. Implemented Work Packages

- **VII-A (`532177d`):** Delta audit (`docs/reports/2026-11-29_VII-delta-audit.md`).
- **VII-B (`813f939`):** Neutral `application/errors.py`, `application/commands.py`, `application/viewmodels.py`, and `tests/test_application.py`.
- **VII-C (`d8c79bd`):** `application/navigation.py`, `application/library.py`, `ui/library_dialog.py` (`UnifiedLibraryDialog`), DE/EN i18n keys, and `NativeUnifiedLibraryTests`.
- **VII-D (`764c234`):** SQLite `V15` (`training_session_outcomes` + backfill from `training_chain_completions`), `ChainEligibility`, `_check_prerequisite_dag`, `abort_training_session`, and `ChainLifecycleAndMetadataTests`.
- **VII-E (`88049a5`):** Cohort weakness (`RATING_BANDS`, `cohort_weakness_profile`), `compare_custom_periods`, `summarize_chain_outcomes`, `adaptive_queue` catalog cohort integration, and `CohortAndHistoryTests`.
- **VII-F (`942ab79`):** `[%cal]`/`[%csl]` board mark parser/renderer (`chess/annotations.py`, `ui/board.py`, `ui/study_dialog.py`), `StudyRepository.search_games`, and `CoreRulesHardeningTests` + `NativeBoardAnnotationsTests`.
- **VII-G (`b232d13`):** `BentoIntegrationContractTests` (`build_position_summary` `draft_fen()` fix), `SchemaV1ToV15AndFaultInjectionTests`, and deterministic GUI sharding (`scripts/ci_tests.py gui --group core|integration`).
- **VII-H (`0a1cd9f` + Final Gate):** `ApplicationBus` & `NavigationState` wired into `ChessApp` (`ui/app.py`), `.github/workflows/checks.yml` updated to `group: [core, integration]` (`gui-linux` and `gui-native`), cumulative 38-scenario offline verification, and SSOT handover docs.

## 2. Cumulative Offline Real-Asset Verification (38 / 38 Scenarios)

Executed under macOS `sandbox-exec -p '(version 1) (allow default) (deny network*)'` with local Stockfish 19 (`SHA-256: 8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5`) and `lichess-core-20k` (`SHA-256: 2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6`):

- **Order V (`scripts/verify_connected_learning.py`):** `V01`–`V10` **10/10 passed** (`uci_searches: 17`, `offline_replay_searches: 0`).
- **Order VI (`scripts/verify_study_position_tools.py`):** `VI01`–`VI12` **12/12 passed** (`new_searches: 2`, `cache_searches: 0`).
- **Order VII (`scripts/verify_application_integration.py`):** `E2E-VII01`–`VII16` **16/16 passed**.
