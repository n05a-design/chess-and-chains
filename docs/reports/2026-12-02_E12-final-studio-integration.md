# E12 – Final Studio Integration and E12-F01–F22 Acceptance

**Status:** IMPLEMENTED LOCALLY; local automated acceptance is recorded below.
This does not mean native, platform, network-trace or release acceptance.
The final order's statuses use only PASS, FAIL, BLOCKED, NOT TESTED and
NOT APPLICABLE.

## Integration status addendum (2026-12-04)

PR #40 subsequently integrated E12 into `main` as
`e6abd38ac357e1c04507cad92d68d5bce22903a5`. The current main commit
`8b4ae29932b7aa07111d099b99225ae1d2f3d700` passed 20/20 CI jobs. This
changes the GitHub integration status, not the scenario results below:
native visual/accessibility, platform, runtime-network and owner acceptance
remain separate open gates. See the [current W00–W12 consolidation audit](2026-12-04_W00-W12-consolidation-audit.md).

## Provenance and scope

- Repository: `n05a-design/chess-and-chains`
- Branch: `feat/e12-opening-study-studio`
- Verified integrated base: `origin/main` at
  `68a6654fc94109d313a6f0c435b8e1f0a2a991a7`; PR #39 CI passed 20/20 jobs and
  Main-CI run [46826351362](https://github.com/n05a-design/chess-and-chains/actions/runs/46826351362)
  succeeded. No new PR or remote write was made.
- E12-A remains at `94d5bbf67e81c74e8a26fbb0d97628b087d1ae01`; E12-B remains
  at `d392c14` with its separate documentation commit `168cf75`.
- Task starting HEAD: `5c77aba6db4e6204428e1bc576b8c377fa19d48e`, clean before
  this work. The branch was 6 commits ahead and 0 behind `origin/main`.
- Code completion SHA: `4054aca183f78c5bb3ffe4f37b7f085e44319f52`.
- Environment: macOS 27.2.1, Python 3.14.5, Tk 9.0.
- No dependencies, storage migrations, managed Glide files, chess rules,
  database schemas, engine binaries, imported puzzle packs or new assets were
  added. E12-A/B reports remain unchanged.

## Implemented

- Opening Explorer now has a localized local-source filter and exact local
  source handoff to saved games or the corresponding study game/node. Existing
  observations remain the sole source of opening counts; the empty state does
  not invent statistics.
- Repertoire move priority is visible in the Explorer and can be reordered
  among edges from the same transposition-aware position. Existing repertoire
  graph, persistence, duplicate-edge protection, PGN export and exercise
  contracts remain in use.
- Repertoire training saves a personal exercise and enters the existing
  `TrainingCatalog` / `TrainingChain` flow, creating or resuming its ordinary
  checkpoint. It does not add a review or repetition policy.
- Endgame Lab filters the existing fixture set by material and theme. It
  identifies terminal rule results and bounded local mate proofs separately
  from curated goals and unproven practice. Engine evaluations stay in Analysis
  Studio; the UI explicitly makes no tablebase or theoretical-result claim
  without local evidence.
- Position Studio retains the existing `PositionEditorDialog` and saved
  `PositionDraft` contracts, adding a scrollable, keyboard-operable saved
  position list and localized empty/selection states. No retrolegal proof or
  silent position correction was introduced.
- DE/EN labels were added for new controls and evidence. A category-filter
  combobox now explicitly selects “all” at initialization.
- The existing Study Workspace/editor, `StudyRepository`, CAS revisions,
  `NavigationState`, Analysis Service, personal exercise validation, training
  chain/checkpoint, backup and restore paths remain authoritative.

## E12-F01–F22 acceptance matrix

PASS means the named local automated evidence ran successfully. NOT TESTED
means the complete scenario was not directly demonstrated; adjacent tests do
not upgrade it to PASS.

| ID | Status | Test evidence or remaining gap |
| --- | --- | --- |
| E12-F01 | PASS | `NativeEndgameLabTests.test_opening_endgame_and_position_studios_mount_in_workspace_host`; isolated AppHost smoke. |
| E12-F02 | PASS | `ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context`; `NativeStudyTests.test_study_widget_opens_branch_and_preserves_live_game`. |
| E12-F03 | PASS | `OpeningExplorerTests.test_explorer_counts_denominators_open_results_and_variants_separately`; `NativeOpeningLabTests.test_opening_study_source_opens_the_exact_saved_study_path`. Uses only persisted local game/study/repertoire observations. |
| E12-F04 | NOT TESTED | Existing domain tests cover adding/removing edges, ordering, transpositions and PGN export; the complete create/duplicate/delete/edit UI cycle was not exercised end-to-end. |
| E12-F05 | PASS | `OpeningExplorerTests.test_transpositions_share_key_and_keep_rights_distinct`; `PersonalRepertoireTests.test_repertoire_transposition_edge_removal_training_and_restore`; `test_repertoire_priority_is_visible_and_reorderable`. |
| E12-F06 | PASS | `NativeOpeningLabTests.test_opening_lab_explores_played_game_and_creates_repertoire_exercise` asserts the personal checkpoint and active Puzzle Lab route. |
| E12-F07 | NOT TESTED | Endgame selection and handoff are tested, but the complete selected-position play sequence was not played through; engine use was not required or attempted. |
| E12-F08 | PASS | `NativeEndgameLabTests.test_endgame_lab_filters_material_and_creates_exercise` checks bounded proof, curated-goal, rule-result and no-tablebase wording; `EndgameLabTests.test_material_classification_and_evidence_levels` checks rule evidence. |
| E12-F09 | PASS | `EditablePositionTests.test_strict_editor_fields_without_breaking_fen_exchange`; `EditablePositionTests.test_position_roundtrip_cas_and_local_mate_survives_source_removal`; `ProductIntegrityUiTests.test_pi01_pi04_position_editor_uses_valid_intent_and_restores_route_on_cancel`. |
| E12-F10 | PASS | `ProductIntegrityUiTests.test_pi01_pi04_position_editor_uses_valid_intent_and_restores_route_on_cancel`; `ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context`; `NativeOpeningLabTests.test_opening_study_source_opens_the_exact_saved_study_path`; `StudyLibraryTests.test_board_marks_and_study_game_search` (includes `find_game`). |
| E12-F11 | NOT TESTED | `ProductIntegrityUiTests.test_study_mate_exercise_opens_connected_learning_after_validated_save` and the Analysis-context test pass separately; a single study→analysis→validated exercise→graded progress→restart run was not performed. |
| E12-F12 | NOT TESTED | Repertoire training creates a checkpoint (F06) and generic resume is covered by `ChainCheckpointTests.test_resume_preserves_active_puzzle_and_excludes_time_offline`; restart/resume of that exact repertoire chain was not directly exercised. |
| E12-F13 | PASS | `NativeEndgameLabTests.test_endgame_lab_filters_material_and_creates_exercise`; `ConnectedLearningMixedChainTests.test_mixed_chain_across_study_repertoire_endgame_and_catalog_without_uci`. |
| E12-F14 | PASS | `ConnectedLearningMixedChainTests.test_mixed_chain_across_study_repertoire_endgame_and_catalog_without_uci` backs up, restores and resumes persisted progress. |
| E12-F15 | PASS | `ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context`; `PositionExchangeUiTests.test_position_file_copy_save_and_continue_from_black_to_move`; `ProductIntegrityUiTests.test_pi01_pi04_position_editor_uses_valid_intent_and_restores_route_on_cancel`. |
| E12-F16 | PASS | `StudyLibraryTests.test_study_library_atomic_revisions_resume_and_restore`; `PersonalRepertoireTests.test_repertoire_transposition_edge_removal_training_and_restore`; `EditablePositionTests.test_position_roundtrip_cas_and_local_mate_survives_source_removal`. |
| E12-F17 | PASS | `AICoachTests.test_coach_disabled_and_offline_fallback`; existing coach validation/fallback code and policy checks are unchanged. |
| E12-F18 | PASS | `AICoachTests.test_coach_disabled_and_offline_fallback`; endgame/repertoire training regressions run without a model or UCI engine. |
| E12-F19 | NOT TESTED | DE/EN catalog and theme-role automated checks pass; no native Light/Dark, keyboard/focus, 860×700 or 1280×800 visual review was performed. |
| E12-F20 | PASS | Final full test suite and the pre-existing E09–E12-B regressions ran together. |
| E12-F21 | NOT TESTED | `scripts/check_policy.py` passes and no network code was added; a runtime network-denial trace for the final application was not run. |
| E12-F22 | PASS | `DatabaseTests.test_backup_and_restore_round_trip`; `PersonalRepertoireTests.test_repertoire_transposition_edge_removal_training_and_restore`; `StudyLibraryTests.test_study_library_atomic_revisions_resume_and_restore`; mixed-chain backup/restore test. |

No scenario is recorded as FAIL, BLOCKED or NOT APPLICABLE. Overall,
**16 PASS / 6 NOT TESTED**; local completion is not full product acceptance.

## Verification

Final command results are recorded after the final verification run. All
profile-backed tests use isolated temporary data. GUI tests require the local
Tk display.

| Command | Result |
| --- | --- |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | Exit 0; 628 tests passed in 177.525 s. |
| `python3 scripts/verify_starter.py && python3 scripts/verify_document_links.py && python3 scripts/check_policy.py && python3 -B scripts/verify_glide_integration.py && python3 -m compileall -q src app scripts tests` | Exit 0; structure/status, Markdown links, policy, pinned Glide integration and Python compilation passed. |
| `cd src && python3 -m glide_shell.selftest && python3 -O -m glide_shell.selftest` | Exit 0; both runs reported 16/16 checks passed. |
| `PYTHONPATH=src python3 -B -m glide_bento.selftest` | Exit 0; 16/16 checks passed. |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --version && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --headless-check` | Exit 0; `Chess & Chains V.0.4.0`; headless check reported the local prototype and no bundled engine. |
| Isolated `launch(mainloop=False)` AppHost smoke with Study, Opening, Endgame and Positions views | Exit 0; all four views mounted and the live game object was unchanged. Command below. |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-and-chains-e12-focused-20261202 PYTHONPATH=src:tests CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest test_openings test_endgames test_study_pgn.StudyLibraryTests test_app_integration.NativeOpeningLabTests test_app_integration.NativeEndgameLabTests test_i18n.CatalogTests -v` | Exit 0; 25 tests passed on final wording. |

The AppHost smoke command was:

```sh
DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --version && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --headless-check && PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from chess_and_chains.storage.paths import DataLayout
from chess_and_chains.ui.app import launch

with TemporaryDirectory() as folder:
    app = launch(mainloop=False, data_layout=DataLayout(Path(folder) / "data"))
    try:
        live_game = app.game
        app.open_study_workspace()
        app.root.update_idletasks()
        assert app._desktop.view("studies").editor.embedded
        app._open_opening_lab()
        app.root.update_idletasks()
        assert app._desktop.view("openings") is not None
        app._open_endgame_lab()
        app.root.update_idletasks()
        assert app._desktop.view("endgames") is not None
        app._desktop.show("positions")
        app.root.update_idletasks()
        assert app._desktop.view("positions") is not None
        assert app.game is live_game
        print("Isolated AppHost launch, E12 workspaces and live-game preservation: PASS")
    finally:
        app.close()
PY
```

An earlier full-suite run caught a positional-constructor compatibility
regression and three English-identical German strings. Both were corrected;
the final full-suite result (628 tests) is the one recorded above. The local project
contains the demo puzzle pack but no engine binary or imported product pack in
`engines/binaries/` or `data/puzzle_packs/`. The engine-backed 16-journey
runner was therefore not run, and no external or unverified user resource was
used.

## Native acceptance and release readiness

No Chess & Chains native visual session or screenshot was available for this
task. Native theme/language/size/focus review, screen-reader checks and
Windows/Linux execution remain untested. The `Tk 9.0` GUI integration suite
uses real widgets but is not a substitute for manual visual/accessibility
acceptance.

| Area | Observed project state |
| --- | --- |
| Build/package configuration | `pyproject.toml` provides the Python/setuptools package and developer wheel metadata. `packaging/macos/build_app.py` creates a local macOS `.app` development bundle with ad-hoc signing; it was not run and is not a release installer. |
| Windows/Linux packaging | Planning/readme material exists under `packaging/windows/` and `packaging/linux/`; no installer/build implementation or artifacts were found. |
| Native artifacts/icons | No `.app`, `.dmg`, `.pkg`, `.msi`, `.exe`, `.AppImage`, wheel or zip release artifact was present. Owner-derived SVG/PNG/ICO/ICNS icons are present. |
| Puzzle and engine resources | The packaged demo puzzle set is present. `data/puzzle_packs/` documents user-imported packs; none were present there. `engines/binaries/` contains only its README; no engine binary was included or exercised. |
| Licenses | The project and Glide files carry their existing MPL-2.0 notices. `docs/legal/LICENSE_STRATEGY.md` keeps Stockfish/GPL distribution and the concrete release form open; no license decision is made here. |
| First-run/offline distribution | CLI version/headless checks and local demo workflows work; a clean-machine packaged install, offline installer first run, update/uninstall, signing and platform startup were not tested. |

**Release recommendation: not approved.** No installer work, legal decision,
distribution, or E13 implementation was performed. Open ADR and platform
gates remain owner/release decisions.

## Ordered handoff toward E13

1. Complete the six NOT TESTED scenarios above, especially full repertoire
   CRUD, exact repertoire checkpoint restart, the combined Study-to-Learning
   journey, and an application runtime network trace.
2. Perform manual visual, keyboard/focus, screen-reader and compact/large
   window acceptance in Light/Dark and DE/EN; validate Windows/Linux after the
   authorized branch integration path is chosen.
3. Keep release, engine, puzzle distribution and licensing decisions open
   until the owner closes their gates.
4. Hand off to E13 Play Experience only after the remaining E12 scenarios are
   reviewed. This report does not authorize E13, a push, PR, merge, tag or
   release.
