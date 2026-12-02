# E12 – Opening & Study Studio: Final Integration and Acceptance

**Status:** IMPLEMENTED / TESTED locally; overall acceptance remains PARTIAL.
This report distinguishes local implementation and automated evidence from
native acceptance, integration to `main`, and release approval.

## Provenance

- Repository: `n05a-design/chess-and-chains`
- Branch: `feat/e12-opening-study-studio`
- Verified integrated base: `origin/main` at
  `68a6654fc94109d313a6f0c435b8e1f0a2a991a7`. PR #39 is merged; its PR-CI
  passed 20/20 jobs and Main-CI run
  [46826351362](https://github.com/n05a-design/chess-and-chains/actions/runs/46826351362)
  succeeded. No E11 reimplementation was made.
- E12-A (`94d5bbf`) and E12-B (`d392c14`) are preserved on the branch.
- The integrated E09–E11 local baseline is 621 tests in the E11-I checkpoint;
  the historical E12-B report records 625. The final E12 run below is 626.
  These counts refer to different tested commits and are not interchangeable.
- The new workspace implementation is commit
  `bb8b654fc72e15529cdf2283173f4796edf7ef23`; the documentation/report commit
  follows it. The branch was four commits ahead of `origin/main` after the
  implementation commit. No push, pull request, merge, tag, or release was
  created.
- Verification environment: macOS 27.2.1, Python 3.14.5, Tk 9.0.3.
- All test profiles and AppHost smoke data used temporary directories.
  Existing, previously approved local engine-registry and puzzle-pack
  resources were read for the offline user-journey runner. No engine binary,
  puzzle pack, model, personal data, or temporary file was added to Git.
  Each `<temporary>` command value below was created with
  `DATA_DIR="$(mktemp -d)"` and removed by `trap 'rm -rf "$DATA_DIR"' EXIT`.

## Implemented

- Added WorkspaceHost views for Opening Lab, Endgame Lab and saved positions.
- Embedded the existing Opening and Endgame dialogs rather than duplicating
  Explorer, repertoire, endgame-evidence or chess logic. Opening routes retain
  a selected repertoire, including when the same workspace is already visible.
- Endgame snapshots from a FEN use the existing evidence assessment and can
  hand off to Play, Position Editor, Study, Analysis and training contracts.
  Embedded actions no longer destroy the parent workspace; destroyed content
  is remounted when the user returns.
- Position Studio lists local saved positions and opens the existing editor
  for selected or new positions.
- Added GUI regressions for workspace mounting, focused-repertoire routing,
  endgame handoff/remount and saved/new position editor entry.
- No dependency, storage schema, engine, asset, or managed Glide file changed.
  The pinned Glide Shell 0.12.0 and Glide Bento 0.5.1 remain unchanged.

## Verification

The final full suite ran after the last source change. Exit codes below are
from the commands themselves. The focused GUI test and framework checks used
the current source commit; documentation-link validation is recorded after
the report was added.

| Command | Result |
| --- | --- |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_app_integration.NativeEndgameLabTests -v` | Exit 0; 2 tests passed in 1.082 s. |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | Exit 0; 626 tests passed in 177.519 s. |
| `cd src && time python3 -m glide_shell.selftest` | Exit 0; 16/16 checks, 1.376 s. |
| `cd src && time python3 -O -m glide_shell.selftest` | Exit 0; 16/16 checks, 0.641 s. |
| `time env PYTHONPATH=src python3 -B -m glide_bento.selftest` | Exit 0; 16/16 checks, 0.825 s. |
| `time python3 -B scripts/verify_glide_integration.py` | Exit 0; pinned Shell/Bento integration verified, 1.193 s. |
| `time python3 scripts/verify_starter.py` | Exit 0; structure/status evidence passed, 0.171 s. |
| `time python3 scripts/verify_document_links.py` | Exit 0; Markdown relative links passed, 0.246 s. |
| `time python3 scripts/check_policy.py` | Exit 0; policy scan passed, 0.203 s. |
| `time python3 -m compileall -q src app scripts tests` | Exit 0, 0.091 s. |
| `time env CHESS_AND_CHAINS_DATA_DIR=<temporary> PYTHONPATH=src python3 -m chess_and_chains --version` | Exit 0; `Chess & Chains V.0.4.0`, 0.081 s. |
| `time env CHESS_AND_CHAINS_DATA_DIR=<temporary> PYTHONPATH=src python3 -m chess_and_chains --headless-check` | Exit 0; local prototype information reported, 0.081 s. |
| Isolated AppHost launch calling `open_study_workspace()`, `_open_opening_lab()`, `_open_endgame_lab()` and `WorkspaceHost.show("positions")` | Exit 0; all four views mounted, 1.622 s. This is a startup/workspace smoke check, not visual acceptance. |
| `time sandbox-exec -p '(version 1) (allow default) (deny network*)' env PYTHONPATH=src:scripts CHESS_AND_CHAINS_DATA_DIR=<temporary> CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 scripts/verify_user_journeys.py --registry <approved-local-registry> --engine-id <configured-id> --pack-dir <approved-local-pack>` | Exit 0; UJ01–UJ16 passed in 20.623 s; runner reported `offline_network_denied: true`. Personal local paths and the configured ID are intentionally omitted from this committed report. |
| `time git diff --cached --check` | Exit 0; no whitespace errors, 0.011 s. |

`verify_user_journeys.py` exercised the existing study, repertoire, endgame,
position, analysis, learning, restore and lifecycle paths with network access
denied. It is not a native visual review or proof of a whole-application
network trace. No real LM Studio model was available or tested.

The AppHost smoke used this isolated command:

```sh
DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && time env CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from chess_and_chains.storage.paths import DataLayout
from chess_and_chains.ui.app import launch

tmp = TemporaryDirectory()
app = launch(mainloop=False, data_layout=DataLayout(Path(tmp.name) / "data"))
try:
    app.open_study_workspace()
    app.root.update_idletasks()
    assert app._desktop.view("studies") is not None
    app._open_opening_lab()
    app.root.update_idletasks()
    assert app._desktop.view("openings") is not None
    app._open_endgame_lab()
    app.root.update_idletasks()
    assert app._desktop.view("endgames") is not None
    app._desktop.show("positions")
    app.root.update_idletasks()
    assert app._desktop.view("positions") is not None
    print("Isolated AppHost launch + E12 workspaces: PASS")
finally:
    app.close()
    tmp.cleanup()
PY
```

## E12 acceptance matrix

`PASS` means the cited behavior was exercised by the named local test or
runner. It does not imply native visual, accessibility, platform, or release
acceptance.

| ID | Status | Test identity or evidence / remaining gap |
| --- | --- | --- |
| E12-01 | PASS | `NativeEndgameLabTests.test_opening_endgame_and_position_studios_mount_in_workspace_host`; isolated AppHost smoke. |
| E12-02 | PASS | `NativeStudyTests.test_study_widget_opens_branch_and_preserves_live_game`; `ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context`. |
| E12-03 | PASS | `ProductIntegrityUiTests.test_study_workspace_lists_and_opens_selected_study`. |
| E12-04 | PARTIAL | `StudyLibraryTests.test_study_library_atomic_revisions_resume_and_restore` covers persistence; a new-study save through the integrated workspace is not directly exercised. |
| E12-05 | PASS | `ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context` checks selected-node BoardCanvas synchronization. |
| E12-06 | PASS | `NativeStudyTests.test_study_widget_opens_branch_and_preserves_live_game` and the integrated editor regression cover branch editing and selection. |
| E12-07 | PARTIAL | Comment persistence and `StudyLibraryTests.test_board_marks_and_study_game_search` are covered; combined embedded-workspace NAG/mark interaction is not. |
| E12-08 | PASS | `StudyPGNTests.test_multi_game_nested_tree_annotations_and_semantic_roundtrip`. |
| E12-09 | PASS | `StudyLibraryTests.test_study_library_atomic_revisions_resume_and_restore` and `ProductIntegrityUiTests.test_study_commands_import_atomically_and_check_annotation_revision`; native conflict-recovery presentation is not independently reviewed. |
| E12-10 | PARTIAL | `NativeOpeningLabTests.test_opening_lab_explores_played_game_and_creates_repertoire_exercise` uses a saved game in an isolated profile, and UJ10 covers repertoire recall; no existing user-profile opening dataset was used. |
| E12-11 | PASS | `NativeEndgameLabTests.test_opening_endgame_and_position_studios_mount_in_workspace_host` selects an existing repertoire route; `NativeOpeningLabTests.test_opening_lab_explores_played_game_and_creates_repertoire_exercise` edits it. |
| E12-12 | PASS | `OpeningExplorerTests.test_transpositions_share_key_and_keep_rights_distinct`; `PersonalRepertoireTests.test_repertoire_transposition_edge_removal_training_and_restore`; UJ10. |
| E12-13 | PASS | `NativeOpeningLabTests.test_opening_lab_explores_played_game_and_creates_repertoire_exercise`; UJ10 verifies the existing repertoire-exercise path. |
| E12-14 | PARTIAL | Workspace regression verifies the Endgame action reaches `_start_editor_game` without destroying its host; a full native move sequence from the selected endgame is not covered. |
| E12-15 | PASS | `EndgameLabTests.test_material_classification_and_evidence_levels`; `NativeEndgameLabTests.test_endgame_lab_filters_material_and_creates_exercise`; UJ11. |
| E12-16 | PASS | `EditablePositionTests.test_strict_editor_fields_without_breaking_fen_exchange`, `EditablePositionTests.test_position_roundtrip_cas_and_local_mate_survives_source_removal`, `NativeEndgameLabTests.test_opening_endgame_and_position_studios_mount_in_workspace_host`, and `ProductIntegrityUiTests.test_pi01_pi04_position_editor_uses_valid_intent_and_restores_route_on_cancel`. |
| E12-17 | PASS | `ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context`. |
| E12-18 | PARTIAL | Existing explicit PV-confirmation and validation contracts are reused; the E12-B report records no new end-to-end confirmation test. |
| E12-19 | PARTIAL | Position-bound coach/service regressions pass in `tests.test_ai_coach`; no new Coach UI route from these studios or real model was tested. |
| E12-20 | PASS | `AICoachTests.test_coach_disabled_and_offline_fallback`, `PuzzleUiTests.test_completed_puzzle_explanation_uses_verified_line_without_provider_when_disabled`; isolated AppHost smoke uses no model. |
| E12-21 | PASS | `NativeEndgameLabTests.test_endgame_lab_filters_material_and_creates_exercise`, `ProductIntegrityUiTests.test_study_mate_exercise_opens_connected_learning_after_validated_save`, UJ03 and UJ11. |
| E12-22 | PASS | `PuzzleUiTests.test_mate_chain_resumes_a_hint_and_grades_once_after_reopening`, `ChainCheckpointTests.test_resume_preserves_active_puzzle_and_excludes_time_offline`, UJ05. |
| E12-23 | PASS | `DatabaseTests.test_backup_and_restore_round_trip`; UJ14 restores all exercised entity types. |
| E12-24 | NOT TESTED | Native Theme, DE/EN, compact/large-window and focus review could not run; no Chess & Chains window was present in the native-app inventory. |
| E12-25 | PARTIAL | UJ01–UJ16 ran with network denied and `scripts/check_policy.py` passed; a whole-app runtime network trace was not performed. |
| E12-26 | PASS | E11 remains integrated at the verified base; `AICoachTests.test_coach_disabled_and_offline_fallback` and the full suite cover the existing validation/fallback path. |
| E12-27 | PASS | Final 626-test regression and the network-denied UJ01–UJ16 runner passed. |

## Native acceptance and release readiness

The Computer Use inventory contained only ChatGPT and GitHub Copilot; no
Chess & Chains window was running. Native screenshots, 860×700 and 1280×800
layout review, Light/Dark and DE/EN review, keyboard/focus and screen-reader
testing are **NOT TESTED**. Windows and Linux execution and remote CI for this
branch are also **NOT TESTED**. The AppHost smoke proves construction only.

**Release recommendation: do not release.** This remains a local development
branch, not merged or remotely validated. Existing owner/legal gates remain
unchanged, including ADR-001, ADR-003, ADR-004, ADR-005, ADR-006 and ADR-007.
No installer, bundled engine, model, tablebase, puzzle pack, or new version was
created. No E13 work was started.

## Ordered handoff

1. Perform native visual, theme, language, keyboard/focus and accessibility
   acceptance at the required window sizes and target platforms.
2. Close the partial E12 scenarios with an actual Endgame-to-Play sequence,
   embedded NAG/mark editing, explicit PV confirmation, and a reviewed
   position-bound Coach flow where an approved local model is available.
3. Keep the existing license and release decisions open until their owners
   explicitly decide them; run branch CI only after authorized remote
   publication.
4. Hand off to E13 Play Experience only after E12 acceptance decisions; this
   report does not authorize E13 or a release.
