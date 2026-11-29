# Product Acceptance Matrix – Orders I–VII (`V.0.3.0`)

Status: `TESTED` (local Apple Silicon + real Stockfish 19 + `lichess-core-20k` + native Tk); external Windows/Linux PR-CI & release/license gates remain `OPEN`.

| Area / ID | Scope | Implementation | Automated Tests | Real Engine / Real Pack | Native Tk | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `F1`–`F12` | Core chess rules, legal moves, FEN/PGN, clock, 2D/3D board, i18n, Glide Shell `0.6.2` | `chess/`, `game/`, `ui/`, `glide_shell/` | `test_chess_*`, `test_game_*`, `test_board_ui`, `test_glide_shell_integration` | — | Yes | `TESTED` |
| `CORE-R` | Capture-promotion, EP pin, rook-capture castling clear, checkmate over 75-move draw, `GameClock` non-negative | `chess/rules.py`, `chess/game.py`, `game/clock.py` | `CoreRulesHardeningTests` | — | — | `TESTED` |
| `F13`–`F20` | Persistent UCI registry, analysis cache, personal exercises, adaptive chains, V1–V11 | `engines/`, `puzzles/`, `storage/` | `test_engine_*`, `test_puzzles`, `test_training`, `test_storage` | Stockfish 19 + `lichess-core-20k` | Yes | `TESTED` |
| `F21` / `V-R1..R5` | Chain eligibility & DAG prerequisites (`V15`), explicit abort outcomes (`training_session_outcomes`), cohort weakness (`RATING_BANDS`), custom period comparison | `application/learning_analytics.py`, `application/learning.py`, `storage/database.py` | `ChainLifecycleAndMetadataTests`, `CohortAndHistoryTests` | `lichess-core-20k` (`E2E-VII05`–`VII07`) | — | `TESTED` |
| `F22`–`F24` | Position Editor (`V12`), Multi-game Study Lab (`V13`), Opening Explorer & Repertoire (`V14`), Endgame Lab | `chess/{positions,studies,study_pgn,openings,endgames}.py`, `ui/*_dialog.py` | `test_study_position`, `test_study_pgn`, `test_openings`, `test_endgames` | Stockfish 19 (`E2E-VI01`–`VI12`) | Yes | `TESTED` |
| `VI-R1`–`VI-R2` | `[%cal]`/`[%csl]` board mark overlays (`MAX_MARKS_PER_NODE=256`), `StudyRepository.search_games` | `chess/annotations.py`, `ui/board.py`, `ui/study_dialog.py`, `storage/studies.py` | `test_board_marks_and_study_game_search`, `NativeBoardAnnotationsTests` | — | Yes | `TESTED` |
| `F25.1`–`F25.7` | Neutral `application/{errors,commands,viewmodels,navigation,library}.py`, `UnifiedLibraryDialog`, `BentoPointData` | `application/`, `ui/library_dialog.py` | `test_application`, `NativeUnifiedLibraryTests`, `BentoIntegrationContractTests` | `E2E-VII01`–`VII04`, `VII11` | Yes | `TESTED` |
| `F26.1`–`F26.6` | V1–V15 migration/backup/fault tests, deterministic GUI sharding (`--group core\|integration`), E2E-VII01..VII16, SSOT handover | `scripts/ci_tests.py`, `scripts/verify_application_integration.py`, `docs/` | `SchemaV1ToV15AndFaultInjectionTests`, `ci_tests.py inventory/headless/gui` | Stockfish 19 + `lichess-core-20k` (`E2E-VII01`–`VII16`) | Yes | `TESTED` |
| External Gates | Windows/Linux PR-CI matrix, GPLv3 Stockfish distribution decision, signed release bundles | — | — | — | — | `OPEN` |
