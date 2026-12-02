# E12 – Pre-owner integration and GitHub handoff

**Status:** E12 PR open; remote verification was in progress at the time of this
report. This is an integration handoff, not merge or release approval.

## A – Git-Ausgangsstand

- Repository: `n05a-design/chess-and-chains`; `origin` points to the canonical
  GitHub repository. The freshly fetched `origin/main` was
  `68a6654fc94109d313a6f0c435b8e1f0a2a991a7`, matching the requested base.
- Initial branch: `feat/e12-opening-study-studio`, HEAD
  `277d082f2e77967eaa9983b372ee523a612b644a`, clean, 8 commits ahead and 0
  behind `origin/main`.
- The eight E12 commits are `94d5bbf`, `d392c14`, `168cf75`, `bb8b654`,
  `5f3f8f5`, `5c77aba`, `4054aca` and `277d082`. They contain E12-A/B/C/D/E/F
  implementation, tests, reports and documentation.
- E09/E10/E11 feature refs are already reachable from `origin/main`. PR #39
  integrated E11; no E09–E11 feature code was replayed.
- `integrate/e11-main-closure` is 2 commits ahead / 1 behind by ancestry, but
  its only distinct patch is the E11 closure report `de58fd9`; the other
  relevant commit is the historical merge `5c541e1`. Neither was pushed or
  replayed because PR #39 already integrated E11.
- `backup/e08c2-pre-rewrite-20261201` is 3 commits ahead / 32 behind and remains
  local and unchanged, as explicitly required. The separate local `main`
  ref is at `e4274af` (1 ahead / 37 behind) in another checkout; it was not
  inspected or changed. Six other listed worktrees, the existing stash, and
  all unrelated refs were left untouched.
- Other E07/W06/W07 and E09–E11 local feature refs have no commits ahead of
  `origin/main`; they were not republished.
- The local W11 test follow-up `12e4852` is superseded by the already
  integrated main commits `805689e` and `4fec02e`, which use a native Tk wait
  loop for the same flaky test. Its PR #41 was closed without merging; its
  local branch is retained. The newly pushed remote branch ref remains
  available for owner cleanup; it is not part of E12 PR #40.

## B – Konsolidierung und Integrität

- Published E12 branch: `feat/e12-opening-study-studio` at
  `277d082f2e77967eaa9983b372ee523a612b644a`.
- PR #40 contains the complete eight-commit E12 range directly against `main`.
  No recovery branch, historical E11 integration branch, installer or
  product-data branch was pushed.
- A complete `origin/main...HEAD` inventory contains source, tests and
  documentation only. No binary additions, mode-only changes, database,
  engine, NNUE, model, puzzle pack, installer, screenshot or temporary test
  profile was found. Glide Shell 0.12.0, Bento 0.5.1 and Glide System 1.105
  manifests/pins are unchanged; no new dependency or migration was added.
- The full proposed diff was scanned for common credential/private-key
  patterns and absolute user paths; no matches. `git diff --check` passed.
  Dedicated local `gitleaks`/`detect-secrets` executables were not installed;
  no external secret-scanning service was used.
- The brief publication of the superseded W11 branch and closure of PR #41
  are recorded above; its commit was not merged into E12.

## C – Pull Request

| PR | Head | Base | Head SHA | Status |
| --- | --- | --- | --- | --- |
| [#40 – E12: Complete Opening & Study Studio integration](https://github.com/n05a-design/chess-and-chains/pull/40) | `feat/e12-opening-study-studio` | `main` at `68a6654fc94109d313a6f0c435b8e1f0a2a991a7` | `277d082f2e77967eaa9983b372ee523a612b644a` | Open, regular reviewable PR; mergeable, no conflict reported; Actions pending at this report snapshot. |
| #41 – superseded W11 test stabilization | `alexmendler333-lang-chess-product-experience-3c3` | `main` | `12e4852c5f5995e10f32505cf3e700efb545002f` | Closed without merge after confirming equivalent newer main commits. |

No PR is merged. E12 PR #40 must be rechecked after the report-only commit
below, since that commit changes its head and triggers a new Actions run.

## D – Verifikation

### Local

The final source/test commit was `4054aca183f78c5bb3ffe4f37b7f085e44319f52`.
The succeeding commit `277d082` changed documentation only; no source or test
files changed after the full run. Environment: macOS 27.2.1, Python 3.14.5,
Tk 9.0. All profile-backed test commands used isolated data.

| Command | Result |
| --- | --- |
| `DATA_DIR="$(mktemp -d)" && trap 'rm -rf "$DATA_DIR"' EXIT && PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR="$DATA_DIR" CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v` | Exit 0; 628 tests in 178.169 s at source/test SHA `4054aca`. |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-and-chains-e12-focused-20261202 PYTHONPATH=src:tests CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest test_openings test_endgames test_study_pgn.StudyLibraryTests test_app_integration.NativeOpeningLabTests test_app_integration.NativeEndgameLabTests test_i18n.CatalogTests -v` | Exit 0; 25 focused tests. |
| `python3 scripts/verify_starter.py` | Exit 0. |
| `python3 scripts/verify_document_links.py` | Exit 0 after final E12 report updates. |
| `python3 scripts/check_policy.py` | Exit 0. |
| `python3 -B scripts/verify_glide_integration.py` | Exit 0. |
| `python3 -m compileall -q src app scripts tests` | Exit 0. |
| `cd src && python3 -m glide_shell.selftest` and `cd src && python3 -O -m glide_shell.selftest` | Exit 0; 16/16 each. |
| `PYTHONPATH=src python3 -B -m glide_bento.selftest` | Exit 0; 16/16. |
| Isolated `launch(mainloop=False)` AppHost smoke | Exit 0; Study, Opening, Endgame and Positions views mounted; live game unchanged. |

### Remote CI

- Workflow: `Checks`; run
  [46930808042](https://github.com/n05a-design/chess-and-chains/actions/runs/46930808042),
  event `push`, exact tested SHA
  `277d082f2e77967eaa9983b372ee523a612b644a`.
- At the latest readout: 17/20 jobs completed successfully, 2 were in progress
  and 1 was queued. No failed, cancelled or skipped job had been reported.
- Completed successfully: Foundation/status/docs; static/security; Linux
  Python 3.11 and 3.14; Xvfb GUI core and integration on Python 3.11 and 3.14;
  native macOS GUI core/integration Python 3.11 and 3.14; native Windows GUI
  core Python 3.11 and 3.14; native Windows GUI integration Python 3.11 and
  3.14.
- Still in progress: headless Windows Python 3.11/3.14. Still queued: native
  macOS GUI core Python 3.11.
- This is explicitly **not a completed CI pass**. Recheck all 20 jobs on the
  final PR head after the report-only commit.

## E – Offene Produktabnahmen und Release-Gates

The final F01–F22 matrix records **16 PASS / 6 NOT TESTED**. The six remaining
scenarios are:

| ID | Open check |
| --- | --- |
| F04 | Complete repertoire create/duplicate/edit/delete UI cycle. |
| F07 | Play a complete selected-endgame sequence. |
| F11 | One Study→Analysis→validated exercise→graded progress→restart journey. |
| F12 | Restart and resume the exact repertoire-training checkpoint. |
| F19 | Native theme/language/window-size/focus and accessibility review. |
| F21 | Runtime network-denial trace for the application. |

The earlier E12 opening/study report has a separate 27-row matrix
(19 PASS / 7 PARTIAL / 1 NOT TESTED); E12-B has its own matrix as well. These
scopes are preserved, not numerically merged. Their remaining partial checks
include embedded NAG/mark and conflict-recovery presentation, explicit PV
confirmation, a real user repertoire dataset, Coach UI/model review, native
accessibility/platform acceptance and runtime network tracing.

None of these open product checks is represented as a critical defect.
Automated CI platform tests do not substitute for native manual acceptance.
The E12 reports do not approve a release.

## F – Owner-Entscheidungen und Übergabe

- **Release blockers:** ADR-001 engine/licensing and distribution; ADR-005
  remaining brand/asset approvals; ADR-006 platform/distribution decisions;
  W11 native installation/offline acceptance. No engine, model or puzzle pack
  is bundled.
- **Still-open product decisions:** ADR-000 product principles; ADR-003
  puzzle quality/quantity; ADR-004 local profile model; ADR-007 bot calibration;
  Q-007 release platform priority, Q-009 puzzle volume, Q-012 profile model,
  Q-014/Q-015 remaining brand/imprint details and Q-016 Apple signing.
- **Recommendation:** consider technical integration only after every required
  Actions job for the exact final PR head succeeds and review finds no critical
  security, license or data-integrity issue. The owner alone decides whether
  to merge.
- **Next actions:** allow the current CI run to complete; resolve only concrete
  failures with focused regressions; recheck all jobs after the report-only
  commit; owner reviews the open product gates before any merge decision.
- **Release status:** NOT RELEASE-READY. No merge, tag, release, installer,
  distribution or E13/E14 work was performed.
