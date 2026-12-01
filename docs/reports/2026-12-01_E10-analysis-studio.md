# E10 – Analysis Studio & Intelligent Game Review

**Status:** IMPLEMENTED and locally TESTED; remote CI, native visual/Screenreader
acceptance and real-engine platform acceptance remain NOT TESTED / OPEN.

## Ausgangsstand und Abhängigkeit

- Ausgangs-SHA E09: `78345c294268fa031c8a3b0d226cac3ad09aa123`
- E09-Abschluss: `docs/reports/2026-12-01_E09-connected-learning-workspace.md`
- Branch: `feat/e10-analysis-studio`
- E09 remains local-only: `origin/main` did not contain the E09 commits.
- Remote `main` CI run `46690050432` remains failed at the E08 integrated SHA
  `b0d063a8`.
- E10 feature implementation commit: `4af2230`

## GitHub-Abgleich

- `origin/main` fetched and pruned.
- `origin/main...HEAD`: 0 4 before E10; E09 was 4 commits ahead.
- E10 was created from verified E09 commit `78345c2`.
- No push, PR, merge, tag or release was performed.

## Umgesetzte Funktionen

- Dedicated Analysis workspace through `WorkspaceHost` and `NavigationState`.
- Saved-game and saved-analysis entry points.
- Current-game analysis entry reuses `AnalysisService` and existing modal lifecycle.
- Board synchronized with SAN move list and first/previous/next navigation.
- Evaluation graph built from `AnalysisProgress` via a Tk-free application readmodel.
- Centipawn, mate and missing evaluations remain distinct.
- Score bounds and cached-position metadata are exposed where present.
- Existing `critical_moments` function supplies the inspector categories and
  thresholds. No new tactical labels or Elo-like claims are invented.
- MultiPV variants are selectable and projected onto a preview copy of the
  `ChessGame`; the original game/board state is not mutated.
- Existing `_save_training_position` reuses the F19/F20 candidate contract.
- Optional coach remains unchanged and offline; no automatic provider request
  was added.
- No SQLite migration was required.

## Architecture and Framework

- New `application/analysis.py` readmodel does not depend on Tk.
- Existing `AnalysisService`, cache, report, `critical_moments`, `ChessGame`,
  `NavigationState`, Command IDs and storage remain authoritative.
- Presentation uses `WorkspaceHost`, `BentoGrid`, `BentoCard`, `LineChart`,
  `BoardCanvas`, Shell buttons and existing theme/i18n providers.
- No framework files under `src/glide_shell/` or `src/glide_bento/` were changed.

## Test Evidence

| Check | State | Result |
| --- | --- | --- |
| Full GUI/unit suite | PASS | 610 tests, exit 0, 173.436 s |
| Analysis readmodel test | PASS | CP/mate/missing/cache semantics |
| Analysis navigation test | PASS | Analysis route and back navigation |
| Engine analysis suite | PASS | 24 tests |
| Explanation UI suite | PASS | 5 targeted tests |
| Connected learning regressions | PASS | Personal exercise and checkpoint resume |
| Glide Shell selftest, normal | PASS | 16/16 |
| Glide Shell selftest, optimized | PASS | 16/16 |
| Glide Bento selftest | PASS | 16/16 |
| Glide integration verifier | PASS | exit 0 |
| Starter/document links/policy/compileall | PASS | exit 0 |
| CLI version/headless | PASS | exit 0 |
| Isolated app smoke | PASS bounded | 12 s timeout; no crash output |
| Remote CI | NOT TESTED | No push/PR authorization |
| Native visual/Screenreader/DPI | NOT TESTED | No native acceptance session |
| Real Stockfish journey | NOT TESTED | Existing local resources; no installation/distribution |
| Live network isolation | NOT TESTED | Policy AST check passes; no provider/network code added |

## Lifecycle and Remaining Gaps

- The workspace preserves the live `GameController` board because switching
  workspaces changes only the `WorkspaceHost` view.
- Analysis variants are a copied `ChessGame` preview and cannot mutate the saved
  original or active game.
- Running analysis remains governed by existing modal/job cancellation behavior.
- A saved report is reopened offline through the existing decode/cache path.
- Native compact-window geometry and Screenreader behavior require manual tests.
- Remote macOS CI and the previous explanation test need a real branch run.

## Git and Handoff

- Local commits:
  - `4af2230` `feat(analysis): introduce analysis workspace`
- Documentation commit follows this report.
- Git status must be checked after the documentation commit.

## E11 Handoff

E11 may stabilize the optional Local Chess Coach without changing the Analysis
Studio's engine/evaluation authority or Training candidate validation.
