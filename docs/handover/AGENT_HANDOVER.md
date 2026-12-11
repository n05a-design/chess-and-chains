# Chess & Chains – Agent handover

**Snapshot:** 2026-12-08 · **Product:** V.0.4.1 development snapshot ·
**Status:** local technical prototype; not released.

This is the agent-independent entry point. The normative decisions remain in
the linked ADRs and question register; this handover records verified state and
the next bounded work, not new product approvals. Set up a workstation only as
described in the [development setup guide](../development/DEVELOPMENT_SETUP.md)
and start every session with `python3 scripts/dev_environment.py check`.

## Current continuation (2026-12-08)

- **Project & milestone state:** `Chess & Chains`, internal development snapshot **V.0.4.1** (target milestone **V.0.5.0 – Ecosystem & Offline Foundation**, **not released**).
- **Canonical GitHub state:** `main` at `baf2cbd55878a2ce614bfa9d6c33e37e8312fb13` (PR #68–70, #72–75 merged; PR #71 superseded; PR #75 merged `2026-12-08T07:08:46Z`).
- **Active Repository Ruleset:** `Main Branch Protection` (`ID 28999036`, `enforcement: active`, `refs/heads/main`, `bypass_mode: pull_request`, Required Check `Checks gate`, `deletion`, `non_fast_forward`, `required_review_thread_resolution: true`).
- **Verified commits integrated in PR #75 (`baf2cbd`):**
  - `02e7415` – Shutdown stability, `brand_raster` caching, `HeaderCard` settle & i18n fixes.
  - `9476691` – Cooperative cancellation token ownership, signal latch, hash cancellation, `scripts/probe_native_shutdown.py`, reconciliation report.
  - `62cad9a`, `4409a8f` – Follow-up verification & Windows Python 3.14.6 internal offline ZIP evidence.
  - `a79aeed` – CI trigger optimization (`push` scoped to `main`, `workflow_dispatch`, PR-scoped `concurrency`) and `bug_report.yml` `V.0.4.1` placeholder.
  - `2ea9116` – GitHub reconciliation and CI recovery report.
  - `f89b168` – Central `Checks gate` aggregator job (`scripts/ci_checks_gate.py`, `.github/workflows/checks.yml`, `tests/test_dev_environment.py`).
  - `366bcb2` – GitHub+OneDrive continuity DoD, handover, and persistent D110 work order.
- **CI evidence:**
  - PR #75 Run `48005261019` (`Checks`, `pull_request` on `366bcb26cd910f558425d94b0617830456b86197`): **26/26 `completed/success`** including `Checks gate` (`147276433884`).
  - Post-merge `main` Run `48008110707` (`Checks`, `push` on `baf2cbd55878a2ce614bfa9d6c33e37e8312fb13`, started `2026-12-08T07:08:48Z`): active (`20/25 completed/success`, `5 in_progress` at last check).
  - `.github/workflows/native-builds.yml` is not triggered by doc/CI-gate changes (`paths:` filter); last equivalent packaging run `47891360602` passed (11m 5s).
- **Pinned frameworks:** `Glide Shell 0.13.3` / `Glide Bento 0.5.7` / `Glide System V1.128.0` (upstream `n05a-design/glide-to-do@40529200a4e745931581c1f9fbef0f59b57c31e9`, see [integration manifest](../../GLIDE_INTEGRATION_MANIFEST.json)).
- **Completed vs. open work & blockers:**
  - Completed in PR #75: cooperative `PackCancelled`/`BundleCancelled` cancellation, `brand_raster` LRU caching, DE/EN i18n fix, E12/lifecycle/gate regression tests, CI trigger & `Checks gate` hardening, OneDrive continuity consolidation.
  - Open product/release blockers (outside PR #75, keeping V.0.5.0 unreleased): **D110** (`TaskQueue.close` / Tk-shutdown), Windows Inno Setup installer & macOS native builds, Windows symlink permissions (`WinError 1314`), ADR-001/005/006 legal distribution review, signing/notarization, and owner visual/product acceptance.
- **Verified vs. unexecuted checks:**
  - Verified on `2ea9116`: full 25/25 GitHub Actions matrix (`48003475146`). Local Python `3.15.1` (outside CI matrix) & `3.14.6` targeted suites, `verify_starter.py`, `verify_glide_integration.py`, `verify_document_links.py`, `check_policy.py`, `ci_tests.py inventory` (941 tests), and `tests/test_dev_environment.py` (16 tests) passed.
  - Not executed locally in final handover pass: full local test suite, performance benchmarks, native macOS build, Inno Setup installer.
- **Internal Windows development build (`INTERNAL DEVELOPMENT BUILD – V.0.4.1 – NOT RELEASED`):**
  - Artifact: `ChessAndChains-0.4.1-windows-x64-offline.zip` (184,209,239 B, SHA-256 `05006e0e972c60e7f0bc594e7ef6d0d37d64379df5e629ab9a688959236af7b8`) + `.receipt.json`, built from source commit `62cad9a59454cb3e1cc42b8c1b8f6ca664994d20` on Windows 11 (`Python 3.14.6`, `Tk 8.6.14`, `PyInstaller 6.22.3`, Stockfish 19 + NNUE + `lichess-core-20k`). Unsigned, not for public release, backed up privately in the OneDrive handover folder `.integration-handover/V0.5.0-Local-first-2026-12-08/builds/native-win314/`.
- **OneDrive persistence & sync discipline:**
  - Active clones stay outside cloud-sync folders (`C:\dev\chess-and-chains` on Windows; `~/Developer/chess-and-chains` on macOS). Canonical OneDrive project folder (`~/Library/CloudStorage/OneDrive-Persönlich/Github/chess-and-chains/` on macOS; corresponding Windows OneDrive `Github\chess-and-chains`) holds the full physical project, central handover index (`.integration-handover/INDEX.md`), leading continuity handover (`.integration-handover/V0.5.0-Local-first-2026-12-08/` with `FILE_INVENTORY.json`, `SHA256SUMS_CONTINUITY.txt`, `HANDOVER_MANIFEST_CONTINUITY.md`, `ChessAndChains-0.4.1-src-main-baf2cbd.zip`, `chess-and-chains-main-baf2cbd.bundle`, and the `62cad9a` Windows offline build). The historical OneDrive `.git` (`e4274af`) remains untouched until ADR-009 steps 1–10 are complete. Never claim `CLOUD_SYNC_VERIFIED` from local client status alone without independent cloud verification.
- **Owner approvals required (remaining):**
  1. Authorize the separate D110 upstream fix in `n05a-design/glide-to-do`.
  2. Separate ADR-001/005/006 legal, signing, native acceptance, and V.0.5.0 release approvals.

### Persistent follow-up work order: D110 (Upstream `TaskQueue` shutdown barrier)

- **Primary responsible repository:** `https://github.com/n05a-design/glide-to-do` (pinned `Glide Shell 0.13.3` / `Glide Bento 0.5.7`, commit `40529200a4e745931581c1f9fbef0f59b57c31e9`), followed by controlled checkpoint adoption via `shell_uebernehmen.py` into `chess-and-chains` (never edit `src/glide_shell/` directly).
- **Affected interfaces:** `TaskQueue.close`, `TaskQueue._destroyed`, `AfterScope`, worker-thread lifecycle, Tk-thread callback delivery in `src/glide_shell/background.py`, and `ChessApp._release_resources` in `src/chess_and_chains/ui/app.py`.
- **Documented reproduction:** Repeated same-process `tk.Tk()` open/close under active 20,000-puzzle provisioning via `scripts/probe_native_shutdown.py` (Windows 11, Python 3.15.1 / Tk 9.0) reproduces remaining `glide-shell-task-*` daemon threads, `5290.61 ms` / `5611.87 ms` close durations (matching the fixed 5s join), and `Tk Variable.__del__` errors; single-run processes exit cleanly (`359.54 / 314.88 / 518.88 ms`, SQLite `ok`).
- **Measurable acceptance criteria:**
  1. Upstream `TaskQueue.close(wait=..., timeout=...)` returns an explicit stopped/timeout status, keeps `AfterScope` callback ownership strictly on the Tk thread, and avoids forced termination of active workers.
  2. Upstream regression test with ≥ 3 consecutive `tk.Tk()` lifecycles in one process under active worker load passes with zero remaining worker threads and zero `Tk Variable.__del__`/`RuntimeError` failures.
  3. Controlled checkpoint adoption via `shell_uebernehmen.py` passes `scripts/verify_glide_integration.py` (exit 0) and `glide_shell.selftest` / `glide_bento.selftest` (16/16 each).
  4. After updating `ChessApp._release_resources()`, `scripts/probe_native_shutdown.py --runs 3` exits 0 with `remaining == []` and `integrity == "ok"`, plus a multi-root regression test in `tests/test_app_integration.py` passes on Windows, Linux (Tk 8 & Tk 9), and macOS, with full GitHub + OneDrive persistence per ADR-009.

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

1. Execute the prepared **D110** upstream `TaskQueue` shutdown fix in `n05a-design/glide-to-do` and adopt the verified checkpoint into `chess-and-chains` via `shell_uebernehmen.py` (see persistent work order above).
2. Complete the macOS clean acceptance checkout (`~/Developer/chess-and-chains-abnahme`), native macOS build/GUI validation, and [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) steps 1–9 on macOS before retiring the shared OneDrive `.git`.
3. Build and test the native Windows Inno Setup installer (once Inno Setup 6 is installed) and resolve Windows symlink test permissions (`WinError 1314`).
4. Complete owner human acceptance ([`HUMAN_ACCEPTANCE_PLAN.md`](HUMAN_ACCEPTANCE_PLAN.md)) and ADR-001/005/006 legal, signing, and release gates before any V.0.5.0 tag or publication.

## P1.4-B · Studio Experience (10.12.2026)

[Prüfbericht](../reports/2026-12-10_W04-p14b-studios.md) zu Analyse-Aktionen,
Lernkarten und nativer Zugänglichkeit. Die Entwicklung gehört in
[Draft PR #78](https://github.com/n05a-design/chess-and-chains/pull/78)
auf `feat/v05-product-excellence-macos`. Die private Übergabe ergänzt
`P1.4-Product-Excellence/P1.4-B` mit den Aufnahmen und Prüfsummen.

1. CI und Remote-SHA am PR prüfen. Review und getrennte Owner-Merge-Freigabe
   einholen.
2. Native VoiceOver-Ausgabe für die Canvas-Aktion und die Beschriftung im
   Ansicht-Menü vergleichen. Danach die physische macOS-Systemskalierung
   prüfen. Der Bericht hält die reproduzierte AX-Grenze fest.
3. Sobald die unabhängigen Parallel-PRs aufgenommen sind, die Kombination
   auf dem dann aktuellen Main regulär qualifizieren.

## P1.4-C · Board Experience (10.12.2026)

[Prüfbericht](../reports/2026-12-10_W04-p14c-board.md) zu Letzter-Zug-Markierung,
umbrechender Brettleiste mit größerem Brett, Titel des klassischen Sets und der
nativen AX-Gegenprobe. Entwicklung weiter in
[Draft PR #78](https://github.com/n05a-design/chess-and-chains/pull/78); private
Nachweise unter `P1.4-Product-Excellence/P1.4-C`.

1. CI und Remote-SHA am PR prüfen, Review und getrennte Owner-Merge-Freigabe.
2. Owner: VoiceOver-Hörtest und physische Skalierung nach
   [Abnahmeplan, Szenario 18](HUMAN_ACCEPTANCE_PLAN.md#scenario-18-in-detail-voiceover-and-physical-scaling-p14-c-10122026).
3. Glide-Auftrag vorbereiten: Canvas-Bedienelemente unter Tk 9.1 mit
   `::tk::accessible` beschriften; HiDPI-Figuren auf Retina prüfen.
