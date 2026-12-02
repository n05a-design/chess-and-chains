# E12-B – Integrated Study Editor & Workspace

**Status:** IMPLEMENTED / TESTED locally; E12 remains IN_PROGRESS. The primary
study-editing workflow now runs inside the existing Study Workspace. Native
visual/accessibility acceptance, cross-platform validation, and several
scenario-specific checks remain open; this report does not mark the complete
E12 gate as accepted.

## Scope and provenance

- E12 integrated-main baseline: `68a6654fc94109d313a6f0c435b8e1f0a2a991a7`.
- Preserved E12-A commit: `94d5bbf67e81c74e8a26fbb0d97628b087d1ae01`.
- E12-B implementation commit: `d392c14` (`feat(study): integrate editor into study workspace`).
- Branch: `feat/e12-opening-study-studio`.
- E11 was already integrated through PR #39. No E11 reimplementation was
  performed.
- No push, pull request, merge, tag, release, or E12-C work was performed.

## Implemented

- The searchable E12-A library remains in the `WorkspaceHost`. Opening a study
  displays the existing `StudyDialog` editor embedded beside the library,
  rather than opening the complete editor as a modal dialog.
- The embedded editor reuses the existing StudyGame, `StudyRepository`,
  `save_game` CAS, PGN, annotation, and recovery behavior. No second study
  controller, storage path, or chess-rules implementation was added.
- The existing `BoardCanvas` displays the selected path and legal moves.
  Selecting a tree node refreshes the board; legal moves create or extend
  variants. Tree changes synchronize incrementally, with no former 600-node
  display cap.
- Study navigation carries study/game/node and revision context. Selecting a
  node replaces the current route rather than creating an unbounded history;
  navigating back from Analysis Studio restores the selected study node.
- Analysis Studio receives the selected, validated position and provenance.
  Compatible saved analysis is associated with that exact path. PV insertion
  continues to use the existing explicit confirmation and study validation.
- Personal mate exercises use the existing rule-proof and save contracts.
  After a successful save, Connected Learning refreshes and opens the saved
  training workspace.
- The workspace does not modify the live game. No engine, model, dependency,
  external network behavior, storage schema, Glide-managed file, or asset was
  added or changed.

The existing focused dialogs remain for PGN import/export, study metadata,
game search, promotion, destructive confirmations, PV confirmation, and
analysis details. They are supporting actions, not the primary study editor.

## Verification environment and commands

Environment: macOS 27.2.1 (build 26B131), Python 3.14.5. GUI tests required a
display. The final regression used a temporary `CHESS_AND_CHAINS_DATA_DIR`;
the isolated AppHost launch used a temporary `DataLayout`. No production user
profile was used.

| Command | Result |
| --- | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_app_integration.NativeBoardAnnotationsTests tests.test_app_integration.ProductIntegrityUiTests.test_study_mate_exercise_opens_connected_learning_after_validated_save tests.test_app_integration.ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context -v` | Exit 0; 3 tests passed. |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_app_integration.ProductIntegrityUiTests.test_integrated_study_editor_syncs_board_navigation_and_analysis_context -v` | Exit 0; 1 test passed, including embedded comment persistence. |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | Exit 0; 625 tests passed in 176.791 s. |
| `cd src && python3 -m glide_shell.selftest` | Exit 0; 16/16 checks passed. |
| `cd src && python3 -O -m glide_shell.selftest` | Exit 0; 16/16 checks passed. |
| `PYTHONPATH=src python3 -B -m glide_bento.selftest` | Exit 0; 16/16 checks passed. |
| `python3 scripts/verify_starter.py` | Exit 0; structure/status evidence passed. |
| `python3 scripts/verify_document_links.py` | Exit 0; relative Markdown links passed. |
| `python3 scripts/check_policy.py` | Exit 0; policy scan passed. |
| `python3 -B scripts/verify_glide_integration.py` | Exit 0; pinned Shell/Bento integration verified. |
| `python3 -m compileall -q src app scripts tests` | Exit 0. |
| `CHESS_AND_CHAINS_DATA_DIR=<temporary> PYTHONPATH=src python3 -m chess_and_chains --version` | Exit 0; `Chess & Chains V.0.4.0`. |
| `CHESS_AND_CHAINS_DATA_DIR=<temporary> PYTHONPATH=src python3 -m chess_and_chains --headless-check` | Exit 0; local GUI prototype and mock-bot information reported. |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --version && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --headless-check && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -c 'from pathlib import Path; from tempfile import TemporaryDirectory; from chess_and_chains.storage.paths import DataLayout; from chess_and_chains.ui.app import launch; tmp = TemporaryDirectory(); app = launch(mainloop=False, data_layout=DataLayout(Path(tmp.name) / "data")); app.open_study_workspace(); app.root.update_idletasks(); workspace = app._desktop.view("studies"); assert workspace is not None and workspace.editor is not None and workspace.editor.embedded; print("AppHost launch + embedded Study Workspace: PASS"); app.close(); tmp.cleanup()'` | Exit 0; version/headless checks and isolated productive AppHost launch passed. |
| `git diff --check` | Exit 0; no whitespace errors. |

An earlier full-suite run caught identical German and English training labels.
The German label was restored to “Trainieren”; the final full-suite run above
passed after that correction.

## Acceptance matrix

“PASS” means the named local automated evidence passed. “PARTIAL” means
implementation or adjacent regression evidence exists but the full scenario
was not directly demonstrated. No status below implies native visual or
cross-platform acceptance.

| ID | Status | Evidence / remaining gap |
| --- | --- | --- |
| E12-B01 | PASS | `test_study_workspace_lists_and_opens_selected_study`; full suite. |
| E12-B02 | PASS | `test_integrated_study_editor_syncs_board_navigation_and_analysis_context` asserts an embedded editor in the workspace. |
| E12-B03 | PASS | The same test selects a variation node and checks the BoardCanvas position. |
| E12-B04 | PARTIAL | Existing navigation methods and tree selection are reused; dedicated previous/next/root/end control assertions are still needed. |
| E12-B05 | PASS | The workspace test creates a legal `d2d4` side branch through the existing study rules. |
| E12-B06 | PASS | The test checks the new child and continues to select the original mainline; full study regressions also pass. |
| E12-B07 | PASS | The workspace test writes a comment and reloads it from the selected study node. |
| E12-B08 | PARTIAL | Existing board-mark/annotation regressions pass; workspace-specific NAG and mark interaction coverage is incomplete. |
| E12-B09 | PARTIAL | Existing stale-revision command regression verifies rejection; explicit embedded-editor conflict/recovery UX is not directly exercised here. |
| E12-B10 | PASS | Analysis back-navigation returns to the same study node; library navigation tests pass. |
| E12-B11 | PASS | The integrated-editor test snapshots and verifies the live game remains unchanged. |
| E12-B12 | PASS | Analysis receives the selected path and matching study/game/node/revision provenance. |
| E12-B13 | PARTIAL | Existing explicit PV confirmation/validation path is reused; no new end-to-end confirmation test was added. |
| E12-B14 | PASS | `test_study_mate_exercise_opens_connected_learning_after_validated_save` proves, saves, and opens the personal exercise. |
| E12-B15 | PARTIAL | Existing storage, CAS, and PGN persistence tests pass; restart of the integrated workspace with its selected route was not directly tested. |
| E12-B16 | PASS | Full PGN/study regression suite passed; PGN storage and exchange implementations were reused. |
| E12-B17 | PARTIAL | DE/EN catalog and framework theme checks pass; no native Study Workspace theme/language visual review was performed. |
| E12-B18 | PASS | Full 625-test regression, including existing E09–E11 tests, passed locally. |
| E12-B19 | PASS | Isolated launch succeeds with a temporary profile and default local/mock setup; no model is requested. |
| E12-B20 | PARTIAL | Policy scan finds no source network imports and no network feature was added; a runtime network-isolation trace was not performed. |

## Native acceptance, risks, and handoff

Native screenshot/visual inspection, 860×700 and 1280×800 layout checks,
keyboard/focus review, and Light/Dark inspection were **NOT TESTED**. The
available session had no Chess & Chains desktop window for native review.
Windows/Linux validation and remote CI are **NOT TESTED**. The AppHost smoke
check above proves startup and workspace construction only, not visual
acceptance.

Open E12-B checks are the partial items in the matrix, plus manual accessibility,
small-window, theme, and platform validation. E12 remains IN_PROGRESS. Ordered
handoff:

1. Complete native visual, keyboard/focus, theme, and compact-window review.
2. Add targeted regressions for navigation controls, workspace NAG/mark edits,
   visible CAS conflict recovery, and intentional PV acceptance.
3. Perform platform CI and the remaining E12 acceptance review.
4. Begin E12-C Opening Studio only after explicit scope/authorization; it was
   not started as part of this work.

E12-A is preserved in commit `94d5bbf`; E12-B implementation is locally
committed as `d392c14`. Documentation/report changes are recorded separately.
At report creation, the implementation commit was clean and the worktree
contained seven modified documentation files plus this untracked report; the
branch was two commits ahead of `origin/main`. No remote write was performed.
