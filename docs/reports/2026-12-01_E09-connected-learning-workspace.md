# E09 – Product Workspace & Connected Learning

**Status:** IMPLEMENTED and locally TESTED; remote CI, native visual/Screenreader
acceptance and release distribution remain NOT TESTED / BLOCKED as applicable.

## Ausgangsstand

- Repository: `n05a-design/chess-and-chains`
- Ausgangs-SHA: `b0d063a8eab7cd09919e4011ebadd5fd9e38b8f2`
- Lokaler Branch: `it568-feat-e09-connected-learning-workspace`
- GitHub-Abgleich: `origin/main` matched HEAD before edits; `0 0` ahead/behind.
- Main-CI known explanation test was present at baseline as a timer symptom. The
  dialog still used raw daemon threading, so the implementation was migrated.
- Abschlusssha der Implementierung: `b91552a`; documentation commit will follow.

## Umgesetzte Arbeitspakete

- **E09-0:** Explanation work now uses
  `glide_shell.background.TaskQueue` with Tk-thread callbacks, bounded one-worker
  delivery, dialog destruction cancellation and duplicate-in-flight prevention.
- **E09-A:** Existing `WorkspaceHost` and `NavigationState` gain a productive
  Training workspace while Home, board, game, puzzle and active game state stay
  intact. Existing 32 Command IDs are reused; no parallel action system was added.
- **E09-B:** Training workspace shows real due counts, solved attempt count,
  personal exercise count, active/saved chain checkpoint, recent activity and
  weakness priorities. It provides continue, due review, mixed chain,
  personal collection, Puzzle Lab, Endgame Lab and Opening Lab actions.
- **E09-C:** Existing saved-game/analysis/candidate/personal-exercise/puzzle
  chain journey remains connected and is covered by integration tests.
- **E09-D:** Optional coach remains offline/local and existing UI controls remain
  available; no new network/provider/startup behavior was added.
- **E09-E:** Progress cards use existing Tk-free learning aggregates. Empty and
  insufficient-data states are explicit. No Elo, streak, badge or synthetic
  gamification values are created.

## Architektur und Datenverträge

- Presentation remains on `WorkspaceHost`, `BentoGrid`, `BentoCard`,
  `BentoMetric`, Shell controls and existing theme/i18n contracts.
- Learning data remains in `Database`, `TrainingCatalog`, `adaptive_queue`,
  `learning_statistics`, `review_summary` and `weakness_profile`.
- No chess rules, engine, puzzle or learning aggregate moved into Tk.
- No schema or migration added.
- Explanation delivery no longer uses an independent polling thread: worker
  computation runs in `TaskQueue`, while UI completion callbacks execute through
  the Tk owner scope.

## Testmatrix

| Prüfpunkt | Zustand | Nachweis |
| --- | --- | --- |
| Explanation UI targeted | PASS | `tests.test_analysis_explain_ui`, 10 isolated explanation runs |
| Training navigation | PASS | Navigation and workspace integration test |
| Personal exercise journey | PASS | `PuzzleUiTests.test_connected_learning_opens_personal_revision_and_records_the_alternative` |
| Chain checkpoint recovery | PASS | `PuzzleUiTests.test_missing_pack_blocks_chain_without_losing_checkpoint_then_resumes` |
| Training aggregates | PASS | `tests.test_training` |
| Full local suite | PASS | 609 tests, exit 0, 161.893 s |
| Glide Shell selftest | PASS | 16/16 checks |
| Glide Bento selftest | PASS | 16/16 checks |
| Glide integration verifier | PASS | exit 0 |
| Starter/verifier/links/policy/compileall | PASS | all commands exit 0 |
| CLI version/headless | PASS | exit 0 |
| App isolated smoke | PASS as bounded smoke | 12 s timeout exit 124, no crash output |
| Remote CI | NOT TESTED | Push/PR/Merge not authorized |
| Native visual/VoiceOver/DPI | NOT TESTED | No native approval session available |
| Real Stockfish/local engine journey | NOT TESTED in this work | No new engine resources or license change |
| Network isolation | NOT TESTED by live network probe | Policy check passes; existing app remains offline/local |

## E09-0 macOS CI Follow-up (2026-12-02)

The first E09 push run, [46775443198](https://github.com/n05a-design/chess-and-chains/actions/runs/46775443198),
reproduced the known failure in
`tests.test_analysis_explain_ui.AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation`.
The runner was macOS/Aqua, Python 3.14.10, Tk 9.0.5. The fake worker ran, but
the assertion did not observe the UI completion within the test's five-second
manual nonblocking `dooneevent` loop. The run logged 106 GUI tests and one
failure; this does not establish a production callback failure.

The test now waits through Tk's native `wait_variable` event loop, with a
bounded Tk timer, so the existing `AfterScope`/TaskQueue poll is serviced by a
real Tcl event loop rather than repeated nonblocking event drains.

| Exact command | Environment | Result |
| --- | --- | --- |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_analysis_explain_ui.AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation -q` (10 sequential isolated invocations) | macOS 27.2.1, Python 3.14.5 | PASS, each run 1 test, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest tests.test_analysis_explain_ui -v` | macOS 27.2.1, Python 3.14.5 | PASS, 3 tests, Exit 0 |
| Remote E09 PR CI | [run 46776773230](https://github.com/n05a-design/chess-and-chains/actions/runs/46776773230), native macOS/Python 3.14 integration job `143104276701` | PASS, full PR matrix 20/20 jobs completed; no failures or cancellations |

## Git and Commits

- `805689e` – `fix(ci): stabilize local explanation UI lifecycle`
- `7dd13a2` – `feat(workspace): consolidate product navigation`
- `b91552a` – `fix(workspace): preserve home puzzle entry`
- `4fec02e` – `test(analysis): use native Tk wait loop`; remote verification
  remains pending.

## Verbleibende Risiken

- Remote CI could differ from the local macOS GUI runtime.
- Native compact-window, Light/Dark, DE/EN and keyboard visual acceptance remain
  to be performed on a desktop session.
- Real engine availability and distribution remain governed by ADR-001.
- E10 Analysis Studio and E11 full coaching remain intentionally not started.

## Next Actions

1. Run remote CI only after explicit push/PR authorization.
2. Perform native E09 screen, keyboard, compact-window and theme smoke checks.
3. Re-check the training workspace after a real profile has attempts/checkpoints.
4. Continue with E10 Analysis Studio only after owner scope confirmation.
