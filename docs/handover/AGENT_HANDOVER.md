# Chess & Chains – Agent handover

**Snapshot:** 2026-12-08 · **Product:** V.0.4.1 development snapshot ·
**Status:** local technical prototype; not released.

This is the agent-independent entry point. The normative decisions remain in
the linked ADRs and question register; this handover records verified state and
the next bounded work, not new product approvals. Set up a workstation only as
described in the [development setup guide](../development/DEVELOPMENT_SETUP.md)
and start every session with `python3 scripts/dev_environment.py check`.

## Current continuation (2026-12-08)

**Aktueller Abgleich 08.12.2026 (V0.4.1; Ziel V0.5.0):** GitHub-main `cef0dca4f3b9f25e98ebe40ff1f413f1326fd7eb` enthält PR #68–70, #72–74; PR #71 ist ersetzt. PR #75 (`02e74155e69f3e189c20d831c8f18c470587c12e`) liegt darüber und ist nicht integriert. Shell 0.13.3 / Bento 0.5.6 / System V1.122 bleiben gepinnt. F04, F07, F11, F12 sind technisch implementiert und in PR #72 integriert ([E12-Nachweis](../reports/2026-12-07_E12-ende-zu-ende-nutzerablaeufe.md)); persönliche und neue native Abnahme bleiben offen. Aktuelle CI- und Meilenstein-Gates siehe [Bestandsabgleich](../reports/2026-12-08_V05-local-first-reconciliation.md).

## Repository and historical verified base

- Repository: `n05a-design/chess-and-chains`; canonical integration branch:
  `main`.
- Latest verified merge at preparation was PR #49 at
  `d21f885ac70efef1784a836b8037d818761b8ff5`. For newer work verify the
  current GitHub head and its Checks run. The prior [main run for PR #54](https://github.com/n05a-design/chess-and-chains/actions/runs/47515961216) passed 20/20 jobs.
- Merged since the 2026-12-04 snapshot, each by `n05a-design`:

  | PR | Content | Merge commit | Merged (UTC) |
  | --- | --- | --- | --- |
  | [#48](https://github.com/n05a-design/chess-and-chains/pull/48) | Record PR 47 merge and final verification | `e1b5140` | 2026-12-04 21:40 |
  | [#51](https://github.com/n05a-design/chess-and-chains/pull/51) | P4.1 internal native builds (PyInstaller, Inno Setup, DMG) | `5c23d5a` | 2026-12-05 10:42 |
  | [#52](https://github.com/n05a-design/chess-and-chains/pull/52) | `.gitignore` security rules aligned with Glide | `554a602` | 2026-12-05 11:23 |
  | [#53](https://github.com/n05a-design/chess-and-chains/pull/53) | Owner brief "About Chess & Chains and shared product catalog" | `f80c3bc` | 2026-12-05 11:34 |
  | [#54](https://github.com/n05a-design/chess-and-chains/pull/54) | Two latent `NameError`s in learning statistics and study analysis | `d82ef33` | 2026-12-05 11:43 |
  | [#49](https://github.com/n05a-design/chess-and-chains/pull/49) | P3.4 offline first start with integrity and user preference checks | `d21f885` | 2026-12-06 00:32 |

- PR #49's reviewed head passed both regular workflows and the native build
  matrix. Check the [main run for PR #49](https://github.com/n05a-design/chess-and-chains/actions/runs/47588266527)
  for post-merge evidence. [PR #50](https://github.com/n05a-design/chess-and-chains/pull/50)
  (P1.3 Glide alignment) was gated by the upstream Glide Windows full check;
  that gate passed on Glide `main` `2d848ba` (2026-12-06).
- History before 2026-12-05, including the cancelled macOS push job for
  PR #47 and successful PR and main runs, is recorded in the
  [R02 report](../reports/2026-12-04_R02-resource-handover-closure.md)
  and the [consolidation audit](../reports/2026-12-04_W00-W12-consolidation-audit.md).
- Historical P1.3 pins: Glide Shell 0.13.0 and Glide Bento 0.5.2; superseded by PR #74 (0.13.3/0.5.6). Do not
  edit managed framework files outside the verified checkpoint process.
- No dependencies, product features, storage migrations, public resources,
  installers, tags or releases are authorized by this handover. The `dev`
  extra (pytest, identical to the CI pin) is development tooling only.

## Workstations and local storage

- One Git clone per machine, outside cloud-sync folders
  (`~/Developer/chess-and-chains`, `C:\dev\chess-and-chains`). Machines
  exchange work only through GitHub. A `.git` directory is never shared
  through OneDrive.
- The owner-designated OneDrive folder stays the physical copy of resources,
  handovers and archives, not an active worktree. On 2026-12-05 the OneDrive
  worktree was 74 commits behind `main`, showed CRLF drift and an overwritten
  `app_host.py`, and the system Python had an editable install of it.
- The owner requested a separate clean acceptance checkout
  (`~/Developer/chess-and-chains-abnahme`, own venv). Existing branches and
  seven worktrees, possibly owned by the Windows PC, are kept and only
  inventoried. Their retirement follows the non-destructive sequence in
  [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) (Q-025, decided 2026-12-07).
- 2026-12-06 inventory ([V0.5.0-A report](../reports/2026-12-06_A-bestandsabgleich-v05.md)):
  the acceptance checkout exists and was fast-forwarded to `4711789`; the
  OneDrive worktree is 127 commits behind with CRLF drift only (plus the old
  `app_host.py`). Of the four Codex follow-ups, the #49/#50 preview is
  integrated; the Inno Setup requirement and bundle-swap recovery were
  re-implemented; the full Windows offline bundle needs the Windows PC.

## Integrated product areas

The local Python/Tk prototype includes legal local chess, optional clocks,
UCI engine registration and analysis, Puzzle Lab, SQLite game/puzzle
progress, Connected Learning, Analysis Studio, optional loopback-only Local
Chess Coach, Study Workspace/editor, Opening Studio, Endgame Studio and
Position Studio. The original owner piece sets and branding are in Git. These
are implementation claims, not a substitute for human/native acceptance.

The E12 final matrix records **16 PASS / 6 NOT TESTED** for its local E12
scope. In particular, complete repertoire CRUD, an endgame position played
through a full game, exact repertoire-chain restart and the combined
study-to-learning restart journey were historically open; PR #72 subsequently implemented and integrated these four workflows. Personal acceptance remains open. See
[E12 acceptance evidence](../reports/2026-12-02_E12-final-studio-integration.md).

## Build resources and integrity

- Package 3.4 (owner-approved 2026-12-05): the app discovers the bundled
  `offline/` directory relative to the program and provisions Stockfish 19
  with NNUE and `lichess-core-20k` on first start without user action. Stage
  it with `scripts/stage_offline_bundle.py`; a source start then finds
  `build/offline-bundle/<platform>` automatically. See the
  [package 3.4 report](../reports/2026-12-05_P34-offline-erststart.md).

- Canonical resource manifest: [`packaging/offline-resources.json`](../../packaging/offline-resources.json).
- Expected resource directory: `build/offline-resources/2026-12-02/`, selected
  with `CHESS_AND_CHAINS_BUILD_RESOURCES_DIR` when stored elsewhere.
- The six pinned inputs are Stockfish macOS Universal, Stockfish Windows
  x86-64, Stockfish 19 source, the separate NNUE, the pinned Lichess CC0 raw
  snapshot and `lichess-core-20k`.
- The 2026-12-04 evidence records all six file sizes and hashes matching the
  Git manifest, all 20,000 puzzles revalidated, and a macOS arm64 Stockfish 19
  UCI search using the separate NNUE. That is a valid historical result for
  those exact files, not a fresh measurement of every copy or proof of cloud
  synchronization. No hashes were changed by R02.
- `SHA256SUMS.txt` must contain all six pinned resources exactly once. It may
  additionally contain the exact local manifest and a local source archive
  whose filename includes the legacy source commit `aa3358ebb460` and a
  manifest-approved archive suffix. Those files are hash-checked but are
  explicitly local-only; unexpected extras are rejected and none becomes an
  installer or release asset.
- The current isolated worktree does not contain `build/offline-resources/`.
  The central OneDrive checkout and the resource-review worktree were not
  opened. File presence, local readability, full local availability,
  checksum verification and OneDrive cloud synchronization must be reported
  separately.
- The previous app source archive is labeled with the older
  `aa3358ebb460c9506b0b8db6a488ea5b1f558d45` source commit. It is not evidence
  for current `main`. No replacement archive was created in this isolated
  worktree; create one only in an authorized backup location, excluding
  private profiles and generated build artifacts.

## Decisions and release gates

### Decided by the owner

- Free, complete offline product; Stockfish 19 with required NNUE; exactly
  20,000 Lichess puzzles; owner-provided original assets; optional LM Studio.
- Large, versioned build resources are planned as GitHub Release assets after
  their separate legal and integrity gates.
- A complete physical local project/resource/handover copy belongs in the
  owner-designated OneDrive project folder.
- 2026-12-07: dashboard decisions E1–E5 are OWNER APPROVED in
  [ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md) (E4 only after
  proven feature parity); Q-025 is decided in
  [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md): one Git clone per
  machine, the shared OneDrive `.git` is retired only after a verified
  backup, OneDrive stays the complete project copy. Approval is not
  implementation or acceptance; both ADRs track those states separately.
- The R02 task and current consolidation order authorize code/document
  commits, pushes and PRs. They do not authorize a merge, resource upload,
  installer publication, release or tags.

### Still open

- Q-001: expert review of the concrete Stockfish/NNUE/app distribution,
  source correspondence and notices.
- Q-004: final boards and visual exports; Q-007: target platforms;
  Q-008: rating ceiling; Q-010: default language; Q-011: clock modes;
  Q-012: profile model.
- Q-014: final public asset/small-size exports; Q-015: publisher/imprint
  details; Q-016: Apple Developer ID; Q-017: documented repository
  visibility confirmation; Q-018: canonical editable-artwork location.
- Q-019: general future agent push/PR authority remains per-task; Q-023: bot
  calibration.
- Q-025 migration (ADR-009 steps 1–10) is NOT STARTED. It needs access to
  the owner's machines; the Windows PC is currently unreachable. Unsaved work
  on an unreachable machine does not count as consolidated.
- No owner-led human acceptance has been recorded. Native visual,
  accessibility, Windows/Linux, offline runtime-network trace and installer
  acceptance remain separate gates. Product release is not approved.

## Packaging state

- Since PR #51, [`packaging/build_native.py`](../../packaging/build_native.py)
  builds PyInstaller one-folder apps with embedded Python/Tcl/Tk: macOS app
  (ad-hoc signed) with DMG, Windows x64 with Inno Setup (ZIP without ISCC),
  Linux tarball for development only. It smoke-tests the frozen app with a
  fresh profile and writes a source-bound `*.receipt.json`. See the
  [P4.1 report](../reports/2026-12-05_P41-native-builds.md).
- The workflow `native-builds.yml` builds macOS arm64 and Windows x64 without
  the offline bundle and uploads receipts only, because the repository is
  public.
- `packaging/macos/build_app.py` remains the quick development `.app` using
  the local python.org framework.
- Not yet possible from `main`: product candidates with Stockfish, NNUE and
  the 20k catalog, universal macOS builds, signing and
  notarization, installer acceptance on clean machines, final per-installer
  SBOM and notices.
- The product 20k ZIP is required in the end-user installer; the raw Lichess
  snapshot is a build/reproduction input only.

## Ordered next actions

1. Create the clean acceptance checkout on the owner's Mac following the
   [development setup guide](../development/DEVELOPMENT_SETUP.md), copy the
   resource revision `2026-12-02` out of OneDrive and run
   `scripts/verify_offline_resources.py` there. Record existence,
   readability, hydration, checksum and synchronization as separate facts.
2. Inventory the OneDrive worktree, its branches and the seven worktrees
   without changing them; bring unmerged work to GitHub branches. Remove the
   system-Python editable install only after that inventory.
3. Verify the Glide gate for PR #50 and build a product candidate with
   `build_native.py --offline-bundle … --require-offline` on macOS arm64.
4. Run the human acceptance checklist in
   [`HUMAN_ACCEPTANCE_PLAN.md`](HUMAN_ACCEPTANCE_PLAN.md) with an isolated
   profile and the locally verified engine/catalog. Do not mark owner
   acceptance on the owner's behalf.
5. Dashboard finalisation PR on `main` (PR #65 is merged): E1 headline, E2/E3 missing
   regression tests, E4 parity matrix before removing `DashboardDialog`, E5
   check against the PR #53 contract ([ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)).
6. Continue only the remaining human/platform/release gates. Do not start
   E13/E14 or repeat completed feature work without a new owner order.
