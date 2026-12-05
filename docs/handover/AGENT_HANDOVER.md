# Chess & Chains – Agent handover

**Snapshot:** 2026-12-05 · **Product:** V.0.4.1 development snapshot ·
**Status:** local technical prototype; not released.

This is the agent-independent entry point. The normative decisions remain in
the linked ADRs and question register; this handover records verified state and
the next bounded work, not new product approvals.

## Repository and verified base

- Repository: `n05a-design/chess-and-chains`; canonical integration branch:
  `main`.
- Verified integrated `origin/main` (2026-12-05):
  `e1b5140bb7d1dd14fec2e2c821f576db027ded4f` (PR #48 merged 2026-12-04
  21:40Z; main-CI run 47430852772, 20/20 jobs passed). Verify newer state
  directly on GitHub instead of adding documentation-only follow-up PRs.
- PRs #40 (E12), #42 (offline package contract), #43 (offline resource
  evidence), #44 (R02 verifier/handover), #45 (CI-history correction) and #46
  (0.4.1 consolidation) are merged. Documentation follow-up PR #47 was
  merged by `n05a-design` at 2026-12-04 15:10:47Z as
  `ae8cd3796ef3d96ae4838056337ada8f284acdfc`. Main-CI run
  [47361932405](https://github.com/n05a-design/chess-and-chains/actions/runs/47361932405)
  completed successfully; 20/20 jobs passed on that merge commit.
- PR #47's PR-CI run
  [47352232862](https://github.com/n05a-design/chess-and-chains/actions/runs/47352232862)
  passed 20/20 jobs. A separate push run had one macOS Python 3.14
  integration job cancelled; the `gh run watch --exit-status` command
  therefore returned 1. Its log was unavailable, so no test failure or cause
  was established. The same job passed in PR-CI and main-CI.
- PR #44 was merged by `n05a-design` at 2026-12-04 10:21:48Z. The report-only
  correction records that two superseded CI runs were cancelled, not passed.
  PR #45 incorporated that correction and the final handover state; its final
  head `30f79170b4107384337682fdd35df67fcad1d531` passed both push run
  `47319743057` and PR run `47319748730`, 20/20 jobs each. Neither merge was
  performed by this agent. See the [R02 report](../reports/2026-12-04_R02-resource-handover-closure.md)
  and [consolidation audit](../reports/2026-12-04_W00-W12-consolidation-audit.md).
- Framework pins: Glide Shell 0.12.0 and Glide Bento 0.5.1. Do not edit
  managed framework files outside the verified checkpoint process.
- No dependencies, product features, storage migrations, public resources,
  installers, tags or releases are authorized by this handover.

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
study-to-learning restart journey remain open. See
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
  calibration; Q-025: repository placement and cleanup of OneDrive conflict
  copies/branches. The present order settles the full-copy requirement, not
  the remaining Q-025 cleanup choices.
- No owner-led human acceptance has been recorded. Native visual,
  accessibility, Windows/Linux, offline runtime-network trace and installer
  acceptance remain separate gates. Product release is not approved.

## Packaging state

- The macOS builder at `packaging/macos/build_app.py` creates a local
  ad-hoc-signed development `.app` using the active Python framework; it
  does not establish a self-contained Python/Tcl/Tk runtime or a complete
  product package.
- Windows and Linux packaging directories contain plans and icon resources,
  not completed installer builders. No installer is included in Git.
- The product 20k ZIP is required in the end-user installer; the raw Lichess
  snapshot is a build/reproduction input only.
- Signing/notarization, native Windows/Linux build environments, offline
  first run with the full catalog, Engine/Puzzle integration in a clean
  product profile, and final per-installer SBOM/notices remain open.

## Ordered next actions

1. Reconcile uncommitted changes from other worktrees only after their
   owner-authorized contents are brought into an authorized review workspace;
   this session did not inspect them.
2. From an authorized resource checkout, run the verifier directly against
   the canonical resource directory and record existence, readability,
   hydration, checksum and synchronization as separate facts.
3. If the canonical resource folder is accessible in the authorized
   workspace, create a source-only archive tied to the exact reviewed commit;
   record SHA-256, bytes and members. Keep the old archive as historical
   evidence and do not upload either archive to GitHub.
4. Run the human acceptance checklist in
   [`HUMAN_ACCEPTANCE_PLAN.md`](HUMAN_ACCEPTANCE_PLAN.md) with an isolated
   profile and the locally verified engine/catalog. Do not mark owner
   acceptance on the owner's behalf.
5. Continue only the remaining human/platform/release gates. Do not start
   E13/E14 or repeat completed feature work without a new owner order.
