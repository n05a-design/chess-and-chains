# Chess & Chains – Human product acceptance plan

**Purpose:** a resumable owner-led walkthrough of V.0.4.1. This checklist is
not an automated test plan or a release authorization. Record the commit,
machine, OS, Python/Tk versions, window size, language, theme, profile path,
resource hashes and result for each session.

V.0.4.1 is a development-version and documentation alignment over V.0.4.0;
the acceptance scenarios are unchanged. Passing CI does not count as owner
product acceptance.

## Safe start

Use a clean checkout outside OneDrive set up with the
[development setup guide](../development/DEVELOPMENT_SETUP.md) (owner
request 2026-12-05: `~/Developer/chess-and-chains-abnahme` with its own venv)
and an empty disposable profile. Do not
point the app at a personal profile or place profile data in the repository.
On macOS, from the repository root:

```bash
ACCEPTANCE_DATA_DIR="$(mktemp -d -t chess-chains-acceptance)"
CHESS_AND_CHAINS_DATA_DIR="$ACCEPTANCE_DATA_DIR" \
  PYTHONPATH=src python3 -B start_chess_and_chains.py
```

Keep the printed `ACCEPTANCE_DATA_DIR` for later save/reopen checks and remove
that specific temporary directory only after reviewing any desired evidence.
Before starting the interactive app, verify the source commit with
`git rev-parse HEAD`. Do not launch a bundle as though it were a release
installer: the current macOS builder creates a development bundle.

The current isolated R02 worktree has no `build/offline-resources/` assets and
no Chess & Chains desktop window was available during this order. The
resources were not copied, extracted or registered here. Once the owner has
the authorized local resource directory, verify it without downloads:

```bash
CHESS_AND_CHAINS_BUILD_RESOURCES_DIR="<local-resource-directory>" \
  python3 scripts/verify_offline_resources.py
```

Since package 3.4 no manual engine registration or pack import is needed.
Stage the platform bundle once from the verified resources; it lands in the
git-ignored `build/offline-bundle/macos-universal/`:

```bash
CHESS_AND_CHAINS_BUILD_RESOURCES_DIR="<local-resource-directory>" \
  python3 scripts/stage_offline_bundle.py
```

The next source start with an empty acceptance profile registers Stockfish 19
with the separate NNUE as `EvalFile`, checks both SHA-256 values, installs the
20,000-puzzle catalogue into the acceptance profile and selects both. Scenario
1 therefore also checks that a fresh profile is immediately ready. Do not add
these resources to Git or use a personal profile. If the app reports an
offline-resource problem, stop and record message and commit.

## Resumable owner walkthrough

For each item, mark `NOT TESTED` until the owner actually performs it. Attach
evidence only with the owner's explicit approval; avoid personal data in
screenshots. Suggested result values: PASS, PARTIAL, FAIL, BLOCKED,
NOT TESTED.

| # | Scenario | Owner observation / evidence | Result |
|---:|---|---|---|
| 1 | Fresh isolated first start; Home opens and explains the available local actions. |  | NOT TESTED |
| 2 | Local two-player game: start, make legal moves, undo/redo, save and return Home. |  | NOT TESTED |
| 3 | Confirm automatic Stockfish 19 provisioning; confirm engine identity, `readyok`, selected NNUE, bot side and a legal reply; close game and confirm process exit. |  | NOT TESTED |
| 4 | Run analysis on a saved/current game; inspect one result and close without leaving an engine process running. |  | NOT TESTED |
| 5 | Play without a clock and with the chosen clock presets; confirm pause/reopen behavior. Product defaults remain an owner decision (Q-011). |  | NOT TESTED |
| 6 | Review each owner piece set and available board designs in Light/Dark, both board orientations and readable window sizes. Final board choices remain open (Q-004). |  | NOT TESTED |
| 7 | Confirm automatic provisioning of `lichess-core-20k`; confirm 20,000 available, rating filter, start one task, make the solution move, save progress and reopen. |  | NOT TESTED |
| 8 | Connected Learning: inspect due/personal work, complete one validated task and verify only real stored progress is shown. |  | NOT TESTED |
| 9 | Analysis Studio: select a position, inspect move/evaluation synchronization, save/reopen a report. |  | NOT TESTED |
| 10 | Optional Local Chess Coach: leave disabled by default; only if owner elects to test, explicitly configure loopback LM Studio and inspect fallback/error behavior. |  | NOT TESTED |
| 11 | Study Workspace: find a study, edit a variation/comment, save, close and resume. |  | NOT TESTED |
| 12 | Opening Studio: perform full repertoire create/read/update/delete, including duplicate handling and transposition-aware move ordering. E12-F04 is technically integrated (PR #72); owner acceptance remains open. |  | NOT TESTED |
| 13 | Endgame Studio: select a position and play a complete endgame game through completion. E12-F07 is technically integrated (PR #72); owner acceptance remains open. |  | NOT TESTED |
| 14 | Position Studio: create/edit/save a valid position; reopen, analyze or play it; confirm invalid FEN is rejected. |  | NOT TESTED |
| 15 | Resume: complete study → analysis → validated personal exercise → progress → restart; resume the exact repertoire chain after restart. E12-F11/F12 are technically integrated (PR #72); owner acceptance remains open. |  | NOT TESTED |
| 16 | Settings: change language/theme/piece set and verify persistence after restart. Default language is open (Q-010). |  | NOT TESTED |
| 17 | Offline: with network disabled at OS/device level, start, play, analyze with local engine, use full catalog, save and reopen. Capture a runtime network trace separately. |  | NOT TESTED |
| 18 | Native accessibility: keyboard-only navigation, focus visibility/order, dialogs, scaling, high contrast/theme, screen reader and relevant physical keys. |  | NOT TESTED |
| 19 | Dashboard headline (E1, [ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)): Manufacturing Consent “Dein nächster Zug.” / “Your next move.” in Light and Dark, at 100/150/200 % and the smallest window, no clipping, screen reader reads the text. Visual execution is the owner's personal acceptance. |  | NOT TESTED |
| 20 | Puzzle of the day (E2/E3): no catalogue rating on the card; same puzzle after restart on the same day; new puzzle after the date changes; solved state shown; empty state without catalogue; an active training chain is unchanged. Puzzle Lab still shows ratings and filters. |  | NOT TESTED |
| 21 | Overview dialog parity (E4): every function of the former overview dialog is reachable from Home or a workspace by mouse and keyboard, per the parity matrix, before the dialog is removed. |  | NOT TESTED |
| 22 | More software card (E5): compact card at the end of Home shows Glide, STEPS and Chess & Chains offline; external pages open only after a deliberate click; no network request at start. |  | NOT TESTED |

### Scenario 18 in detail: VoiceOver and physical scaling (P1.4-C, 10.12.2026)

Prepared because an agent must not switch VoiceOver or the display mode on the
owner's Mac. Both steps change system state only while the owner performs them.
Background and the reproduced AX boundary are in the
[P1.4-C report](../reports/2026-12-10_W04-p14c-board.md).

1. Start the app as in *Safe start* (Aqua Tk 9.0.3 from the project venv) and
   open the board (`View → Open board`).
2. Turn on VoiceOver with `Cmd+F5`. Move with `Tab` from the board selectors to
   the board and note what VoiceOver says for: the menu item *Open board*,
   the checkbox *3D marble board*, the three board selectors and the board.
   Expected with Tk 9.0.3: the menu item is spoken, the canvas controls are
   not (Aqua Tk 9.0.3 exposes no widget accessibility).
3. Optional comparison with Tk 9.1 (Homebrew `wish9.1`, same Mac): run
   `wish9.1` with the minimal script from the private P1.4-C handover
   (`Quellen/minimal.tcl`) while VoiceOver is on and note whether
   *Tk AX control* and *Canvas AX action* are spoken.
4. Turn VoiceOver off with `Cmd+F5`.
5. Physical scaling: *System Settings → Displays*, choose *Larger Text*
   (1280 × 832 points) and then *More Space* (1710 × 1112 points, the state of
   10.12.2026). In each mode open the board at 860 × 700 and maximised and note
   clipped controls, blurred pieces or misplaced coordinates. Restore the
   previous mode afterwards.

Record the spoken phrases verbatim with the session record. A passing CI run
or an AX tree dump does not replace this listening test.

## Acceptance boundary and follow-up

The E12 final integration report records 16 PASS and 6 NOT TESTED for local
automated scenarios, including open gaps for complete repertoire CRUD,
complete Endgame-to-Play, combined restart/recovery, native visual review and
runtime network tracing. These remain separate from this owner's acceptance.
The detailed prior evidence is in
[`2026-12-02_E12-final-studio-integration.md`](../reports/2026-12-02_E12-final-studio-integration.md).

Windows and Linux native execution, native dialogs, full installer
install/upgrade/uninstall, packaged offline first start, package signing,
notarization and the concrete GPL/NNUE distribution review are NOT TESTED or
OPEN. Record each device/session separately. Do not infer platform or product
acceptance from GUI unit tests, a Stockfish UCI smoke, puzzle revalidation,
successful CI, or a development `.app` build.

## Session record

```text
Date/time:
Owner:
Commit:
OS / device / architecture:
Python / Tk:
Language / theme / window size:
Isolated profile path:
Resource manifest revision and verifier result:
Stockfish archive + NNUE SHA-256:
Puzzle pack ID / count / SHA-256:
Scenarios completed:
Issues or questions:
Owner's acceptance decision (if any):
```
