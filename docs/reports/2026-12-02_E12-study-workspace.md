# E12 – Study Workspace initial implementation

**Status:** IN_PROGRESS — the first Study Workspace slice is implemented and
locally tested. E12 is not complete; native visual acceptance and the wider
workspace scope remain open.

## Auftrag und Grenzen

Start E12 from the verified integrated `origin/main` commit
`68a6654fc94109d313a6f0c435b8e1f0a2a991a7`, on
`feat/e12-opening-study-studio`. E11 was already integrated through PR #39;
this work does not repeat that integration. No push, PR, merge, tag, release,
or E13 work was performed.

## Änderungen

- Added a `studies` `WorkspaceHost` view and mapped it to `WorkspaceArea.STUDY`
  for native navigation and back behavior.
- Added a local study list with title/tag search, favorite and archive filters,
  game/move counts, details, selection preservation, scroll support, and
  keyboard/double-click opening.
- Added workspace entry points to the existing study/variation editor,
  opening/repertoire lab, Analysis Studio, Connected Learning, Endgame Lab,
  and Position Editor. Existing domain and storage implementations are reused.
- Added German and English labels, updated both public READMEs and the
  changelog, and added focused navigation/list/filter coverage.
- No chess rules, study persistence schema, engine behavior, dependencies,
  Glide-managed files, assets, or application version were changed.

## Nachweise

Environment: macOS 27.2.1 (build 26B131), Python 3.14.5. Tests and CLI checks
used temporary data directories where applicable. E12 worktree base/HEAD at
report time: `68a6654fc94109d313a6f0c435b8e1f0a2a991a7`; changes are local and
uncommitted.

| Command | Result |
| --- | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_app_integration.ProductIntegrityUiTests.test_navigation_command_updates_native_panel_and_back tests.test_app_integration.ProductIntegrityUiTests.test_study_workspace_lists_and_opens_selected_study -v` | Exit 0; 2 tests passed. |
| `DATA_DIR="$(mktemp -d)" && PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` (final serialized run) | Exit 0; 622 tests passed in 165.828 s. |
| `cd src && python3 -m glide_shell.selftest` | Exit 0; 16/16 checks passed. |
| `cd src && python3 -O -m glide_shell.selftest` | Exit 0; 16/16 checks passed. |
| `PYTHONPATH=src python3 -B -m glide_bento.selftest` | Exit 0; 16/16 checks passed. |
| `python3 -B scripts/verify_glide_integration.py` | Exit 0; pinned Shell/Bento integration verified. |
| `python3 scripts/verify_starter.py && python3 scripts/check_policy.py && python3 -m compileall -q src app scripts tests` | Exit 0; structure, policy, and compilation checks passed. |
| `DATA_DIR="$(mktemp -d)" && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --version && CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" PYTHONPATH=src python3 -m chess_and_chains --headless-check` | Exit 0; V.0.4.0 reported and local headless startup passed. |
| `python3 scripts/verify_document_links.py` | Exit 0; all relative Markdown links passed. |
| `git diff --check && git diff --summary` | Exit 0; no whitespace errors or file-mode changes. |

During validation, an overlapping GUI test run exited 139 while running
`test_34_promotion_dialog_all_pieces_colors_captures_and_dark_mode_contrast`.
A subsequent standalone full run found `study.workspace.training` identical
in both catalogues; the German text was corrected. The final, serialized
full-suite run passed. These intermediate failures are not counted as passing
evidence.

## 22-Punkte-Abschluss und Status

Requirements, architecture, design-system usage, tests, regression, data
integrity, bilingual public documentation, roadmap, changelog, QA report and
handoff have been updated for this slice. No migration or external backup was
needed: no stored data format changed, and the isolated feature worktree is the
rollback boundary. No user-facing engine, asset, or framework resources were
added; no new user handbook, ADR, skill, system version, package version, or
manifest entry is required for this UI-only slice. The existing project
manifest continues to describe W00–W12 and its project version remains 0.4.0.

**Not yet accepted:** visual inspection at 860×700 and 1280×800, screen-reader
and native keyboard review, Windows/Linux platform CI, and full E12 scope.
Current Study Workspace is a productive library/launch page; study editing,
repertoire, endgame and position details still open their existing editors or
dialogs rather than being embedded in one multi-pane workspace. The optional
coach remains in Analysis Studio.

## Offene Punkte und nächste Schritte

1. Complete local verification of the dated report and documentation links.
2. Extend the workspace toward the specified study-board and variation-tree
   composition, while retaining existing `GameController`, CAS and modal
   lifecycle contracts.
3. Verify repertoire resume and study-to-analysis/learning handoffs through
   focused integration tests; keep existing domain logic authoritative.
4. Perform native design/accessibility review and platform checks before
   marking E12 complete.

**Lieferstatus:** LOCAL only; no commit, push, PR, merge, tag, or release.
