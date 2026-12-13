# Chess & Chains – Agent handover

**Snapshot:** 2026-12-12 · **Product:** V.0.4.1 development snapshot ·
**Status:** local technical prototype; not released.

This is the agent-independent entry point. The normative decisions remain in
the linked ADRs and question register; this handover records verified state and
the next bounded work, not new product approvals. Set up a workstation only as
described in the [development setup guide](../development/DEVELOPMENT_SETUP.md)
and start every session with `python3 scripts/dev_environment.py check`.

## PQ06/PQ07 · Live-Sprache und Produktkandidaten (2026-12-13)

- `c78c57c625e0b9a85037e05ec75de8c9eb1b3ceb` enthält den gemergten PR #94. [Post-Merge 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/49045717749).
- PQ04.5 relabelt montierte Studios und Puzzle Lab ohne Wechsel der fachlichen Auswahl. Der korrigierte Produktcommit ist `94fce37a4ea0cd1670edc6ca75bc1191f2c4da53`. Windows-Kandidat, Prüfgrenzen, aktueller Apple-Silicon-Folgeauftrag und offene Owner-Gates stehen im [PQ06/PQ07-Bericht](../reports/2026-12-13_V05-localization-cross-platform-acceptance.md).
- Private Nachweise `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ06-PQ07-Localization-and-Cross-Platform-Acceptance/`.

## Produktqualifikation V.0.5.0 (2026-12-12, historisch)

- Verifiziertes Ausgangs-Main `30a0c2f7cf63aba7bd90e7a9755e35ed0b05f2e9` nach [PR #93](https://github.com/n05a-design/chess-and-chains/pull/93). [Post-Merge-CI 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/49000746649). PQ01–PQ03 sind integriert.
- PQ04 beseitigt abgeschnittene Studioaktionen, erhält den Zugriff auf Tabellen und richtet Position Studio am Arbeitsbereichsraster aus. PQ05 qualifiziert den privaten macOS-arm64-Kandidaten. Quellstände, native Messungen, abgegrenzte Tests und offene Fälle stehen im [Nachfolgebericht](../reports/2026-12-12_V05-global-ux-native-continuation.md).
- Private Ablage `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ04-PQ05-UX-and-Native-Continuation/`. Der ältere Windows-x64-Installer trägt PQ01–PQ03. Für eine gemeinsame Abnahme die Windows-Ausgabe mit PQ04 bauen und anschließend den [Abnahmeplan](HUMAN_ACCEPTANCE_PLAN.md) je Plattform ausführen. Den physisch getrennten Offlinelauf und die Vertriebsentscheidungen getrennt protokollieren.

## Frühere technische Nachweise vom 12.12.2026

- Performance E3 ist über [PR #91](https://github.com/n05a-design/chess-and-chains/pull/91) auf `main` `e3363548865ff721cbbf8609ab48aa57d80d81f7` integriert. Qualifizierter PR-Head `0a64f5a226630fe6fb34dc0e1f4ffb3a3d6facf2`, [PR-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48970207135) und [Post-Merge-CI 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/48970361824). Der [E3-Bericht](../reports/2026-12-12_V05-E3-startup-resource-performance.md) dokumentiert Messung und D110. Alle 24 Einträge des lokalen SHA-256-Manifests in `.integration-handover/V0.5.0-E3-Startup-Performance-2026-12-12/` wurden bei E4 nachgeprüft.
- Performance E4 lädt PNG-Figuren nach Größenband und hält die dekodierten Bänder im jeweiligen Tk-Interpreter. Messwerte, Paketierung und ausstehende native Produktabnahmen stehen im [E4-Bericht](../reports/2026-12-12_V05-E4-rendering-performance.md). Der [Rendering-Vertrag](../development/PIECE_RENDERING.md) enthält den Generator und den Cachevertrag. Quellstand und Nachweise liegen im zugehörigen E4-PR und der OneDrive-Übergabe `.integration-handover/V0.5.0-E4-Rendering-Performance-2026-12-12/`.

- Basis für E2 ist `main` `f5aa47014add939110abfac8a127f13bfe29b8da` nach [PR #89](https://github.com/n05a-design/chess-and-chains/pull/89). PR-Head `07798d9f`, [PR-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48957775540), [Main-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48959299591) erfolgreich. PR #88 ist seit `8d9a4bc3` integriert ([Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48952967920)). Die folgenden Stände sind historisch.
- Unified Appearance ist integriert. Die gemeinsame SettingsView führt transaktionale Vorschau, Persistenz und Rollback. `ui/appearance_dialog.py` bleibt ein im Integrationsmanifest geführter Kompatibilitätsadapter. [Paritätsmatrix](../reports/2026-12-12_V050-unified-appearance-integration.md)
- Codex hat die E2-Entwicklung von Claude Code auf `perf/v05-async-study-loading` übernommen. Die Studie wird über eine eigene Leseverbindung in Glide TaskQueue validiert, der Variantenbaum wird portionsweise aufgebaut und der Knoten revisionsgebunden gespeichert. Messung, Tests, Rückkehr und offene Freigaben stehen im [E2-Bericht](../reports/2026-12-12_V05-E2-asynchronous-study-loading.md).
- E2 ist über [PR #90](https://github.com/n05a-design/chess-and-chains/pull/90) auf `main` `7e85bd0671328dcde29c14e1dcd86d4b5bb92e2b` integriert. Qualifizierter Head `dd034d4c8be2da73f2fbc1a1d92034b1dae2a4e2` mit [PR-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48963992721); [Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/48965180686) 34/34. Übergabeablage `.integration-handover/V0.5.0-E2-Async-Studies-2026-12-12/`. Die persönliche Produktabnahme bleibt offen.
- Framework-Basis Shell 0.17.0 / Bento 0.8.0 / System V1.131.0, Checkpoint `240d2b60`. Unter Windows `core.autocrlf=false` im sauberen Arbeitsbaum außerhalb OneDrive verwenden.

## Stand (2026-12-12, Final Integration Gate PR #87; historisch)

Dieser Block geht den älteren Abschnitten unten vor.

- PR #87 (`claude/project-thread-demgma`) ist **kein Draft mehr**, konfliktfrei auf `main` `774c76eb` (Main-CI `48851412339` SUCCESS); PR #85 und #86 sind integriert; Framework unverändert Shell 0.17.0 / Bento 0.8.0 / V1.131.0, Checkpoint `240d2b60`.
- Erledigt in diesem Gate: CI-F01 (Budgetüberschreitung = Exit 1, Watchdog vor Fixtures), Testisolation gegen lokale Offline-Bundles, SettingsView S01 (Router nach Rebuild) und S03 (Kopfzeile), native Windows-Qualifikation und D110-Probe 3/3. Bericht: [Final Integration Gate](../reports/2026-12-12_V05-final-integration-gate.md).
- Offen: Owner-Abnahme, High-DPI, Screenreader, macOS nativ, Merge-Freigabe (nur durch den Owner); `AppearanceDialog` bleibt bis zur Paritätsprüfung (Live-Vorschau, Figurenvorschau, 3D-Abhängigkeit).

## Aktueller Stand (2026-12-11, Glide-Checkpoint 240d2b60 und Navigation)

Dieser Block geht den älteren Abschnitten unten vor.

- Branch `claude/project-thread-demgma` (Draft-PR, kein Merge ohne Owner-Freigabe): Glide Shell 0.17.0 / Bento 0.8.0 / System V1.131.0 aus dem kanonischen Checkpoint `240d2b60` (Glide `3c43321b`), übernommen mit `tools/shell_uebernehmen.py --mit-bento` **aus dem Checkpoint**.
- Verbindlich: [ADR-010](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md). Globale Navigation = Shell-Seitenleiste (3 Zustände, Einstellungen unten); Brett mit eigenem Seitenfeld (`Workspace.sidebar=False`); ein ScrollRouter je Fenster; Einstellungen in `ui/settings_window.py` auf `SettingsView` mit Über, Weitere Projekte, Lizenz (keine Premium-Funktion).
- Prüfung im Container (Linux/Tk 8.6, künstliche Daten): volle Suite, ruff, mypy, Shell-/Bento-Selftest 16/16, `verify_glide_integration.py`.
- Offen: Endqualifikation und Merge erst nach PR #86 auf stabilisiertem `main`; native Windows- und macOS-Prüfung mit echten Bildschirmfotos; `AppearanceDialog` bleibt bis zur Paritätsprüfung; das Brett erzwingt wie auf `main` eine Mindestgröße 860×700, 480×560 gilt nur außerhalb des Bretts; Glide-Upstream-Befunde zur `SettingsView` (Mausrad per `bind_all`, Roh-IDs im `OptionMenu`, Kopfzeile unter ~600 px überlappt).

## Stand (2026-12-11, Windows Native Qualification)

Dieser Block geht den älteren Abschnitten unten vor; sie bleiben als Verlauf erhalten.

- CI-Stabilisierung (Branch `fix/v05-ci-scalability-and-runner-stability`, PR offen, Merge nur nach Owner-Freigabe des exakten Heads): Main `6ac980d` hatte rote CI `48800118844` (Xvfb 403 auf Ubuntu 26.04; zwei Windows-GUI-Timeouts nach 270 s bei byteidentischem Tree zu PR #85). Korrektur siehe [Bericht](../reports/2026-12-11_V05-ci-scalability.md) und [Architektur](../development/CI_GUI_TEST_ARCHITECTURE.md). Nächster Auftrag: Glide-Übernahme bei qualifiziertem Checkpoint, sonst E-2.
- `main` `b2dbf26` (PR #77–83 integriert, Main-CI `48773706838` 26/26). Framework unverändert Shell 0.14.0 / Bento 0.5.6; Zwischencheckpoint `2a133b94` nicht übernehmen.
- Native Windows-Nachweise (TVT0325, Python 3.14.7, Tk 9.0.4): D110-Probe 3/3, Installer `ChessAndChains-0.4.1-windows-x64-offline.exe` (SHA-256 `1859e5d286cc…c026a1`), GUI-Suite 275/275, `perf_phases` 3 Läufe, WinError 1314 nicht reproduzierbar. Details: [Bericht](../reports/2026-12-11_V05-windows-native-qualification.md).
- Zwei native Produktfehler behoben (Branch `fix/v05-windows-native-qualification`, PR offen, Merge nur nach Owner-Freigabe).
- Offen: persönliche Abnahme (Oberfläche, Logo, Figuren, Screenreader, High-DPI 125–200 %), echte Netzwerktrennung, OneDrive-Web-Verifikation, rechtliche und Signierungs-Gates, E-2 (große Studien im Hintergrund laden, 3,9 s Hauptthread-Blockade bei 9 323 Knoten), Glide-Übernahme nach kanonischem Checkpoint ([Matrix](../reports/2026-12-11_G4-G6-uebernahmematrix.md)).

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
- **Frameworks vor D110 (historischer Main-Pin):** `Glide Shell 0.13.3` / `Glide Bento 0.5.6` / `Glide System V1.122` (upstream `n05a-design/glide-to-do@bd67a96ded47f40a6c5ce14d6ddf3aef22fb2e88`, see [integration manifest](../../GLIDE_INTEGRATION_MANIFEST.json)).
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
  1. Review and separately approve the Chess & Chains D110 PR.
  2. Separate ADR-001/005/006 legal, signing, native acceptance, and V.0.5.0 release approvals.

### D110-Übernahme und native Abnahme

- Glide [PR #235](https://github.com/n05a-design/glide-to-do/pull/235) ist in Main `834d652992368514b7e69f3774287004958d6d69` integriert. Der [Main-Lauf 48177557397](https://github.com/n05a-design/glide-to-do/actions/runs/48177557397) ist grün.
- Dieser Integrationsbranch pinnt Shell 0.14.0, Bento 0.5.6 und System V1.123.1. Die [Provenienz](../../GLIDE_INTEGRATION_MANIFEST.json) bindet den [Checkpoint](../../integrations/glide_shell/CHECKPOINT.json) `e7d3c406f958be018271f6dfd38bc3a8a28c59988bba955aa9e6b10f8ce2fe92`. Die vorherige Kombination bleibt über Chess-Main `faf99cbd` reproduzierbar.
- Der Host hält Profil-Lease und SQLite bei noch aktiven Workern offen. Ein Tk-Timer setzt die Freigabe nach dem Worker-Abschluss fort. Vor erneutem Tk-Start werden unerreichbare Widget-Zyklen auf dem Tk-Thread eingesammelt.
- Die Abnahme dieses Branches und offene Plattformgrenzen stehen im [D110-Nachlauf](../reports/2026-12-08_V05-local-first-reconciliation.md#d110-übernahme-und-produktprüfung). Der Chess-Merge bleibt eine gesonderte Inhaberentscheidung.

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

## Logo V.03 · Übergabe (09.12.2026)

Die drei neuen Chess-&-Chains-Master sind in der [Logo-Referenz](../../design/01_Logo/README.md)
dokumentiert. **Offener Folgeauftrag:** Chess-&-Chains-Kataloglogo und PNG-Fallback
in **Glide und STEPS** aus V.03-03 übernehmen. Der Logo-Vertrag nennt den
Austauschpfad und die Framework-Grenze.

## Ordered next actions

1. Prüfe den D110-Übernahme-PR am finalen Head. Führe die reale Offline-Produktprobe auf Windows aus und entscheide danach über den Chess-&-Chains-Merge.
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
