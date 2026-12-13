# Chess & Chains – Human product acceptance plan

**Purpose:** a resumable owner-led walkthrough of V.0.4.1. This checklist is
not an automated test plan or a release authorization. Record the commit,
machine, OS, Python/Tk versions, window size, language, theme, profile path,
resource hashes and result for each session.

V.0.4.1 is a development-version and documentation alignment over V.0.4.0;
the acceptance scenarios are unchanged. Passing CI does not count as owner
product acceptance.

## Safe start · internal V.0.5.0 milestone candidate

[PQ09 technical supplement](../reports/2026-12-13_V05-macos-technical-closeout.md) records the three installed
Mac checks and the separate private Mac canvas-fix candidate with build SHA
and checksum. Record which candidate is used. The existing Windows candidate
represents the earlier shared PQ08 source.

The historical PQ08 packages both include the Opening Studio board fix. The E07B source candidate requires a later shared native package pair.
Paths below are relative to the canonical Chess & Chains OneDrive project
folder, under `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/`.
Verify the SHA-256 against the receipt and record the package in each session.

| Platform | Private package path | Build commit | SHA-256 |
|---|---|---|---|
| Windows x64 | `PQ08-Final-Technical-Acceptance/paket/ChessAndChains-0.4.1-windows-x64-offline.exe` | `daaf84d643e94dea79342dc80ae549d019713cfc` | `b05bc88a1f9156f1d8cbc475db41875de8064153b708d89005dca6fa775e4f5e` |
| macOS arm64 | `Final-Consolidation-and-MacOS-Acceptance/paket/Opening-Fix/ChessAndChains-0.4.1-macos-arm64-offline.dmg` | `b7c008ecfbf6ffa32758953bb20659817afed89a` | `4aeb8851f877f0e40f4a4e05d6358e4721c4da1a4105ffb38210153a94f793e6` |

The previous Windows installer and original macOS DMG from `94fce37a`
are historical candidates. The [PQ08 report](../reports/2026-12-13_V05-final-technical-acceptance.md)
records the clipped German “Gespielt” label in Opening Studio, the remaining
installed macOS checks and the procedure for the system-isolated offline
run. Use a separate result sheet for the 22 scenarios on each platform.

Install per user on a test workstation without an existing Chess & Chains
installation, leaving “Launch” unchecked. In PowerShell, use your actual
test installation directory and retain the generated profile path through
all restart scenarios. Launch from this PowerShell session every time:

```powershell
$env:CHESS_AND_CHAINS_DATA_DIR = (New-Item -ItemType Directory "$env:TEMP\cc-owner-$([guid]::NewGuid())").FullName
$app = Join-Path $env:LOCALAPPDATA 'Programs\Chess & Chains\ChessAndChains.exe'
& $app --version
& $app --headless-check
& $app --offline-check
& $app
```

On macOS, mount the checked DMG and copy the app to a private test folder.
Use the same isolated profile for first start, restart and persistence checks,
and a separate isolated target for restore.

```bash
export CHESS_AND_CHAINS_DATA_DIR="$(mktemp -d)"
app="$PWD/Chess & Chains.app/Contents/MacOS/Chess & Chains"
"$app" --version
"$app" --headless-check
"$app" --offline-check
"$app"
```

For a source-only fallback, use the [development setup](../development/DEVELOPMENT_SETUP.md)
and an empty profile outside the checkout. Stage the verified resources for
the native platform with `python3 scripts/stage_offline_bundle.py`. Record the
source SHA and test mode. On first start, observe the resource status until
Stockfish 19 and `lichess-core-20k` (20,000 puzzles) show ready. Record the
visible message and build SHA if provisioning fails.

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
| 16 | Settings: preview DE/EN while a studio or Puzzle Lab is open, verify selections and active work, discard and repeat with Save. Change theme and piece set and verify persistence after restart. Default language is open (Q-010). |  | NOT TESTED |
| 17 | Offline: with network disabled at OS/device level, start, play, analyze with local engine, use full catalog, save and reopen. Capture a runtime network trace separately. |  | NOT TESTED |
| 18 | Native accessibility: keyboard-only navigation, focus visibility/order, dialogs, scaling, high contrast/theme, screen reader and relevant physical keys. |  | NOT TESTED |
| 19 | Dashboard headline (E1, [ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)): Manufacturing Consent “Dein nächster Zug.” / “Your next move.” in Light and Dark, at 100/150/200 % and the smallest window, no clipping, screen reader reads the text. Visual execution is the owner's personal acceptance. |  | NOT TESTED |
| 20 | Puzzle of the day (E2/E3): no catalogue rating on the card; same puzzle after restart on the same day; new puzzle after the date changes; solved state shown; empty state without catalogue; an active training chain is unchanged. Puzzle Lab still shows ratings and filters. |  | NOT TESTED |
| 21 | Overview dialog parity (E4): every function of the former overview dialog is reachable from Home or a workspace by mouse and keyboard, per the parity matrix, before the dialog is removed. |  | NOT TESTED |
| 22 | More software card (E5): compact card at the end of Home shows Glide, STEPS and Chess & Chains offline; external pages open only after a deliberate click; no network request at start. |  | NOT TESTED |

### Qualification follow-up for existing scenarios

- **PQ01 (7, 15, 16)** Restore a backup with the full catalogue selected into
  an isolated profile. On its first start, wait for provisioning and open Puzzle
  Lab. Verify that the selected 20,000-puzzle catalogue appears in this session.
- **PQ02 (20)** Return Home after Training, Study and Analysis. Check that the
  daily puzzle pieces are still visible.
- **PQ03/PQ04 (8, 12–14, 18)** Review navigation states, Settings and card
  alignment. Check wrapped studio actions, full table columns, and whether
  keyboard focus scrolls those actions into view.
- **PQ05 (1–18)** Record the arm64 DMG receipt and keep installation, restart,
  physical input, scaling and the disconnected offline run as separate evidence.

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

The table records personal acceptance on one device. The [technical qualification
report](../reports/2026-12-12_V05-product-qualification.md) records Windows tests,
instrumented Tk and the installer separately. Use the existing walkthrough on
macOS when a current arm64 package is available.

For scenario 18, also record the physical number pad, wheel and trackpad,
focus return when closing dialogs, and scaling at 125/150/200 % on Windows
or native display scaling on macOS. Test Narrator or NVDA on Windows, or
VoiceOver on macOS. The Tk canvas board uses a separate textual board with
named squares and explicit actions. Actual reader announcements, focus and
physical gestures need their own observations. Change network connectivity
for scenario 17 only in an authorized isolated environment.

## Session record

```text
Date/time:
Owner:
Commit:
Installer / SHA-256:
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
