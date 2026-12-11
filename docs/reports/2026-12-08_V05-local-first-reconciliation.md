# V0.5.0 - Local-first reconciliation (2026-12-08)

Status: PARTIAL; development version remains 0.4.1. AI-assisted work, not owner acceptance.

## Inventory and preservation

- Windows DESKTOP-6DNN9P3; original OneDrive main e4274af7d59eeeb754ba3ed4729036cf6cc6a18e, 166 behind/1 ahead of its stale tracking main. Remote main cef0dca4f3b9f25e98ebe40ff1f413f1326fd7eb; PR #75 head 02e74155e69f3e189c20d831c8f18c470587c12e contains current main (merge-base ancestor exit 0).
- Local commit e4274af changes .gitignore security rules; remote equivalent security patterns already present. Original worktree has modified managed app_host.py (removes shutdown methods), and two untracked P11 reports. Do not carry the older AppHost into current framework.
- Original refs and stash preserved in private C:/workspace/chess-v05-evidence/local-refs.bundle (git bundle verify succeeded; SHA256 34AFB2826563562399BDD0F1D5E2FE0F6C0F74D695E7076DDD1C112C4255E936), binary patch and both reports copied. Do not publish this bundle. Restoration and cloud sync not yet verified. Historical macOS worktree paths inaccessible on Windows. All accessible registered Windows worktrees were checked. The 2026-12-05 inventory worktree has 8 modified documents and 2 untracked documents, preserved in a private binary patch plus copies. Detached brand worktree has 75 deleted tracked files, preserved by a separate verified HEAD bundle and binary patch. Seven macOS worktrees unavailable. Local-only objects reviewed: 12e4852 (superseded by current bounded Tcl wait), 3ba1b83 (private recovery; do not publish), b1cb7df (.key narrowing conflicts with current broader security rule), 41ab732 (typing gate superseded by PR #73; importer differs), 709c5af (older framework superseded by #74), de58fd9 (historical report absent on main, copied privately), e4274af (security rules functionally present, blob differs). Exact patch equivalence not claimed. Original stash preserved by bundle; no stash application.
- Separate working clone C:/workspace/chess-v05 at PR #75, no push/merge or version bump. Original OneDrive checkout untouched. C:/dev/chess-and-chains absent. Python 3.15.1/Tk 9 from original venv, explicit PYTHONPATH points to separate clone: non-matrix Python. dev_environment.py check: exit 0, two warnings. No global editable assumed.

## CI evidence, exact PR head

GitHub connector confirmed runs 47903688591 (23 success/2 cancelled) and 47903774317 (22 success/3 cancelled); all cancelled jobs native macOS. Main runs 47900708394 and 47900567354 return zero jobs. Cause not established. No matrix reductions. Targeted retry of failed jobs in 47903774317 rejected with HTTP 403 Resource not accessible by integration. New changes need their own CI. gh CLI authentication unavailable.

## Local verification at pristine 02e7415

Commands with Python 3.15.1, Tk 9 Windows, PYTHONPATH=src: pytest --collect-only -q: 933 tests; scripts/verify_glide_integration.py, verify_starter.py, verify_document_links.py, check_policy.py, build_brand_assets.py --check: each exit 0; python -m glide_shell.selftest and -m glide_bento.selftest: each 16/16, exit 0. All six pinned inputs confirmed by scripts/verify_offline_resources.py on OneDrive directory: exit 0, 20,000 puzzles validated. This is not a runtime offline or packaged acceptance test. Full pytest interrupted after stalling near 6%; no pass claim.

## Follow-up changes (code commit 94766911ed9bc7c92c40641848dcbbfbdc0c8811)

- Cancellation token assigned only after accepted submission, not in folder chooser or provisioning callback; saved/catalog-open paths now pass their own tokens. Closed callback returns before configuring widget. Four targeted lifecycle regressions pass (pytest -q tests/test_app_integration.py -k PackTaskLifecycleTests, exit 0). Cumulative targeted pytest suites test_e12_workflows, test_offline_bundle, test_brand_assets, test_i18n: 71 passed + 3194 subtests, exit 0, 37.85 s; compileall exit 0, version 0.4.1. Initial development setup failed with setuptools ValueError due to sandbox temporary path; retry using dedicated TEMP/TMP succeeded. Pinned Ruff and mypy gates exit 0 (38 files); current imported package points to isolated checkout. Python 3.15 is outside CI matrix. Storage/Application query: 44 findings in 8 files of 24 checked; P2 deferred. Headless command finished exit 1: 688 total, 3 failures (staged resource discovery), 2 errors (symlink WinError 1314 and UCI timeout), 1 skip. The staged bundle was moved into separate evidence folder; resource/UCI retest 21 passed + 3 subtests, exit 0. Symlink error remains unresolved; no artificial skip.
- Managed framework unchanged. TaskQueue.close(wait=True) has five-second join per worker, no completion guarantee; upstream D110 correction needed or safe host lifecycle design. Do not treat as solved. Early signal latch added so startup signal is not lost; hash cancellation added with regression proof, not a substitute for cancelling UCI readiness within its existing timeout. Native same-process repeated Tk probe reproduced remaining worker with 5290.61 ms close, Tk Variable.__del__ errors on Python 3.15.1; earlier reproduction 5611.87 ms. Three independent one-run source processes terminated and restarted correctly (359.54/314.88/518.88 ms; SQLite integrity ok); no packaged or POSIX signal claim. Coach and full atomic resource transition coverage remain open.
- Current roadmap, handover and owner checklist distinguish technical E12 integration from personal acceptance. Prior reports unchanged.

## Consolidated milestone gaps

| Gate | Status | Evidence / action |
|---|---|---|
| P0 inventory | PARTIAL | Main and #75 confirmed; private backup verified, remaining independent worktrees and Mac inventory open |
| P0 CI | BLOCKED | Main no jobs, PR cancelled macOS; investigate provider cause and execute required checks |
| P0 shutdown | PARTIAL | Lifecycle, signal and hash fixes and tests; worker join, resource atomicity, native interruption/restart remain |
| P0 Q-025 | PARTIAL | Separate Windows clone, backup; no retirement or sync claim |
| P1 resource integrity | TESTED | 6/6 plus 20k; Windows offline bundle staged successfully with scripts/stage_offline_bundle.py --platform windows-x86-64, exit 0; source offline-check ok (Stockfish 19 ready, 20k); packaged acceptance open |
| P1 framework | TESTED | 0.13.3/0.5.6, manifest and 16/16 each; keep pin, upstream #234 review open |
| P1 E12 | INTEGRATED | PR #72 F04/F07/F11/F12; cumulative native regression and owner approval open |
| P1 design/performance | PARTIAL | Historical #69/#70/#75 evidence; three new Windows real-resource runs completed, app-wide native proof and matched before/after comparison remain open |
| P1 native installers | NOT TESTED | Existing historical macOS build directories; PyInstaller and Inno Setup not available on current Windows environment; new macOS and Windows packages/acceptance pending |
| P2 typing | PARTIAL | PR #73 gate integrated, PR #75 historical CI static passes; new local lint/mypy pass, Storage/Application baseline 44 findings |
| Accessibility/Owner | NOT TESTED | E1-E5 decisions retained, native accessibility/manual product acceptance unresolved |
| Legal/release | BLOCKED | ADR-001 and distribution gates remain, no public artifact or version bump |

Next: diagnose stalled tests, run cumulative regressions on exact new snapshot, resolve worker lifecycle upstream, stage verified Windows resources and execute native offline/recovery build checks, obtain Mac and CI evidence, verify complete archive and present owner acceptance. Rollback: review or discard only this isolated patch, never reset original worktree. No external changes made.

## Windows performance evidence

Command: python scripts/perf_baseline.py --runs 3, exit 0. JSON in C:/workspace/chess-v05-evidence/perf.json. Base 02e7415 plus local lifecycle diff; Windows 11, Python 3.15.1, Tk 9.0. Three run medians in milliseconds: 20k provisioning 14622.10; indexed catalog 23.36; Stockfish UCI ready 519.66; first bot move 200.19; first analysis 249.69; first window 1589.80; warm restart 1440.69; dashboard refresh 56.51; theme switch 512.36; locale switch 682.46. These demonstrate real Windows Stockfish and puzzle functionality, not packaged acceptance or matched cross-platform before/after comparisons.


## Persistent execution register (2026-12-08)

Execution states are independent of the normative product/owner statuses. Base: 02e74155e69f3e189c20d831c8f18c470587c12e; branch fix/v05-local-first-lifecycle-followup. Code and documentation remain local until reviewed. Actual source changes are the diff against that base.

| Package | Execution | Files / evidence | Next action |
|---|---|---|---|
| P0.1 inventory, preservation | VERIFIED | private local-refs and detached HEAD bundles, original and other Windows-worktree patches, two sets of local reports | verify restoration and obtain missing macOS inventory |
| P0.2 reconciliation | IN_PROGRESS | main ancestry, local-only object review above, roadmaps and project manifest | compare remaining patch equivalence and classify historical reports |
| P0.3 CI | BLOCKED | #75 jobs and 403 retry; zero main jobs | owner/Actions permission and platform root-cause evidence |
| P0.4 lifecycle/cancellation | BLOCKED | ui/app.py, resources/bundled.py, resources/provisioning.py, regression tests, scripts/probe_native_shutdown.py | D110 upstream TaskQueue shutdown barrier: completion and Tk callback lifetime, then re-pin verified checkpoint |
| P1.1 resource verification | VERIFIED | resources.log, stage-windows.log, offline-check.json | package test on supported Python with native toolchain |
| P1.2 performance | VERIFIED | perf.json, three runs, actual Windows engine | matched before/after and memory metrics open |
| P1.3 cumulative E12 | VERIFIED | targeted.log 71 tests incl. E12, offline and translations, 3194 subtests | broader GUI and owner/native acceptance |
| P1.4 design | IN_PROGRESS | spacing historical audit, current Shell/Bento checks | broad geometry, accessibility and visual evidence |
| P1.5 native packaging | BLOCKED | Windows source ready; Inno Setup missing and no supported matrix runtime configured; macOS inaccessible | obtain native build toolchain and frozen source |
| P1.6 handoff | IN_PROGRESS | this report, current registers and private local evidence | reviewed export, verify physical sync and restore |
| P2 typing | VERIFIED | pinned mypy and Ruff pass; Storage/Application baseline captured (44 findings) | separate scoped typing follow-up; not milestone blocker |
| Owner/legal | BLOCKED | ADR-001/005/006 and manual review | no release, version bump or unapproved merge |

D110 upstream evidence: public TaskQueue.close(wait=True) joins each worker with timeout=5 and returns no completion result. Subsequent owner teardown is unsafe when a worker is still active; same-process probe reproduces Tk destructor failures. Desired upstream behavior: explicit stopped/timeout status, callback ownership retained on Tk thread, safe asynchronous quiescence before teardown, no forced termination, regression with consecutive Tk roots and active work. No managed framework modification in this checkout.

## Post-commit verification

- Exact code commit 94766911ed9bc7c92c40641848dcbbfbdc0c8811: 938 tests collected; 4 lifecycle tests passed; offline bundle 29 tests + 4 subtests passed; GUI integration (scripts/ci_tests.py gui --group integration) 128 tests in 160.826 s, exit 0, Windows Python 3.15.1/Tk 9.0. Logs in C:/workspace/chess-v05-evidence.
- Local follow-up bundle SHA256 F7749E6A6D774603EBBE4DD82EEADB14DA3446D4F2D196B48D86C1D984D91B6E; independent restore clone exact HEAD and git fsck --full exit 0. Export copied to OneDrive checkout .integration-handover/V0.5.0-Local-first-2026-12-08 with staged Windows offline resources and SHA256SUMS. Cloud sync unverified. Private original-ref recovery bundle excluded from cloud export.
- Glide upstream PR #234 compare: no background.py change; no adoption, current pin retained.
- uv python install 3.14 --no-bin downloaded CPython 3.14.6 but exited 2 (minor version link directory: access denied, OS error 5). Direct extracted interpreter works and imports Tk 8.6; isolated environment setup in progress.

- GUI core (scripts/ci_tests.py gui --group core) 110 tests in 108.846 s, exit 0, Windows Python 3.15.1/Tk 9.0; together with integration 238/238. P1.4 technical GUI verification advanced; owner visual/accessibility gate remains open.
- Python 3.14.6 extracted runtime usable; pinned native-toolchain installation exit 0, PyInstaller 6.22.3. Internal offline ZIP build started (not installer, not release), log native-build.log. Inno Setup remains unavailable.

## Native Windows build evidence

- Supported Python 3.14.6 / Tk 8.6.14, dev_environment.py setup exit 0, 0 errors/warnings; lifecycle suite 4 passed, exit 0. Internal native build: packaging/build_native.py C:/workspace/chess-v05-evidence/native-win314 --target windows --require-offline --offline-bundle C:/workspace/chess-v05-evidence/staged-windows-x86-64 --no-installer, exit 0. Receipt identifies clean source 62cad9a59454cb3e1cc42b8c1b8f6ca664994d20. ZIP 184209239 bytes, SHA256 05006e0e972c60e7f0bc594e7ef6d0d37d64379df5e629ab9a688959236af7b8; 106 package data files checked, headless and packaged offline checks exit 0, Stockfish 19 ready / 20000 puzzles. P1.5 VERIFIED for internal ZIP and smoke only; installer, macOS, package GUI acceptance and legal gates BLOCKED. ZIP remains private under evidence, not cloud-exported or published. Next: frozen GUI lifecycle, actual installer and macOS matrix; D110 remains BLOCKED.

## GitHub reconciliation and CI recovery (2026-12-08)

### Status classification

- **LOCAL:** `C:/workspace/chess-v05` (isolated checkout, `V.0.4.1` internal development build; `V.0.5.0` remains target milestone, not released). Original OneDrive checkout (`e4274af`) left untouched.
- **COMMITTED:** Follow-up commits `9476691`, `62cad9a`, `4409a8f`, CI/governance commit `a79aeed`, and this report commit.
- **PUSHED:** Fast-forward pushed to `origin/fix/v05-shutdown-caching-i18n-reaudit` (PR #75); no push or merge to `main`.
- **CI VERIFIED:** Previous `02e7415` runs had 22/25 (`47903774317`) and 23/25 (`47903688591`) passing; single-trigger `Checks` run `48003341681` started (`queued`) for `a79aeed`, superseded by pushing this report commit.
- **MERGED:** None (PR #75 remains open in Draft).
- **RELEASED:** None.

### Reconciliation and CI summary table

| Prüfbereich | Tatsächliches Ergebnis |
|---|---|
| Lokaler HEAD | `VERIFIED` — `a79aeed9af28e44844d6d2f5ac0a90f7f0da09ea` (vor diesem Berichtscommit; wird mit diesem Commit auf `fix/v05-shutdown-caching-i18n-reaudit` fortgeschrieben) |
| GitHub Main | `VERIFIED` — `cef0dca4f3b9f25e98ebe40ff1f413f1326fd7eb` (unverändert, kein Push/Merge) |
| GitHub PR-Branch | `VERIFIED` — `fix/v05-shutdown-caching-i18n-reaudit` auf `a79aeed9af28e44844d6d2f5ac0a90f7f0da09ea` (Fast-Forward von `02e74155e69f3e189c20d831c8f18c470587c12e`) |
| Folgecommits übertragen | `FIXED` — 3 lokale Folgecommits (`9476691`, `62cad9a`, `4409a8f`) + CI/Governance-Commit (`a79aeed`) per regulärem Fast-Forward übertragen |
| Working Tree | `VERIFIED` — sauber vor Berichtsänderung; historischer OneDrive-Checkout (`e4274af`) unverändert |
| PR #75 | `IN_PROGRESS` — offen im Draft-Status, `mergeable: MERGEABLE`, Beschreibung wird auf aktuellen Stand synchronisiert |
| Merge-Konflikte | `VERIFIED` — keine Merge-Konflikte gegen `main` (`cef0dca`) |
| CI-Infrastruktur | `FIXED` — Ursache eingegrenzt: `47903774317`/`47903688591` scheiterten an macOS-arm64-Runner-Kapazität (Runner nicht zugewiesen), verschärft durch doppelte `push`+`pull_request`-Trigger; `47900708394`/`47900567354` auf `main` waren transiente `startup_failure`-Fehler bei identischen Workflow-Dateien |
| Workflow-Korrekturen | `FIXED` — `.github/workflows/checks.yml` (`push.branches: [main]`, `workflow_dispatch`, PR-bezogene `concurrency`-Gruppe, `cancel-in-progress` nur auf Nicht-`main`); `.github/workflows/native-builds.yml` unverändert (kein Defekt) |
| GitHub Actions | `IN_PROGRESS` — `48003341681` (einzelner `pull_request`-Run auf `a79aeed`, `queued`); `gh run rerun 47900708394` abgelehnt (`startup_failure` nicht wiederholbar); finaler Run-Stand nach Berichts-Push in PR #75 dokumentiert |
| Repository Governance | `FIXED` — `.github/ISSUE_TEMPLATE/bug_report.yml` Platzhalter auf `V.0.4.1` aktualisiert; Metadaten, Lizenz (`MPL-2.0`), Topics und Templates konsistent |
| Branch Protection | `NOT_REQUIRED` — `main` derzeit ungeschützt (`HTTP 404` / keine Rulesets); konkrete Ruleset-Empfehlung unten dokumentiert, nicht eigenmächtig aktiviert |
| Offene Berechtigungsprobleme | `VERIFIED` — `gh` als `n05a-design` (`repo`, `workflow`, `read:org`, `gist`, `admin: true`) voll funktionsfähig; `startup_failure`-Run `47900708394` technisch nicht per `rerun` wiederholbar |
| Verbleibende Blocker | `BLOCKED` — D110 (`TaskQueue.close` / Tk-Shutdown), fehlendes Inno Setup lokal, native macOS-Validierung, Windows-Symlink-Rechte (`WinError 1314`), rechtliche Distributions- und Owner-Abnahme für V0.5.0 |

### Branch protection / Ruleset recommendation (unapplied)

For a small owner-led repository (`n05a-design/chess-and-chains`), configure a GitHub Repository Ruleset targeting `refs/heads/main` with:
- **Bypass list:** Repository admin / owner (`n05a-design`) allowed to bypass for emergency maintenance.
- **Rules:** Require pull request before merging (0–1 approvals so the owner is not locked out), block force pushes, block branch deletion, require conversation resolution before merging, and require stable `Checks` status checks (`Foundation, status model and documentation`, `Static checks and security policy`, `Coverage (headless + Tk GUI under Xvfb, py3.11)`).

### Created commits and remote write actions

- Commit `a79aeed9af28e44844d6d2f5ac0a90f7f0da09ea`: `ci(workflows): avoid duplicate push/PR Checks runs and add workflow_dispatch` (`.github/workflows/checks.yml`, `.github/ISSUE_TEMPLATE/bug_report.yml`).
- Remote push: `git push origin HEAD:refs/heads/fix/v05-shutdown-caching-i18n-reaudit` (`02e7415..a79aeed`, fast-forward).
- Remote rerun attempt: `gh run rerun 47900708394 --repo n05a-design/chess-and-chains` (exit 1: `startup_failure` cannot be retried).
- Follow-up commit & push: this report update on `fix/v05-shutdown-caching-i18n-reaudit` plus `gh pr edit 75` body synchronization (Draft preserved).


## D110-Übernahme und Produktprüfung

**Stand 09.12.2026 · Chess & Chains V.0.4.1 · Ausgangspunkt `faf99cbd`.**

### Framework und Host

[Glide #235](https://github.com/n05a-design/glide-to-do/pull/235) ist in
`834d652992368514b7e69f3774287004958d6d69` integriert.
Die [Main-CI 48177557397](https://github.com/n05a-design/glide-to-do/actions/runs/48177557397)
einschließlich Windows-Paket und Merge-Tor sowie der separate macOS-Paketlauf
48177557388, Dokumentation 48177557460 und CodeQL 48177557320 waren erfolgreich.
Der Format-2-[Checkpoint](../../integrations/glide_shell/CHECKPOINT.json)
`e7d3c406f958be018271f6dfd38bc3a8a28c59988bba955aa9e6b10f8ce2fe92`
ist in der [Übernahme](../../GLIDE_INTEGRATION_MANIFEST.json) mit Shell 0.14.0,
Bento 0.5.6 und System V1.123.1 gepinnt. Die Übernahme erfolgte mit
`shell_uebernehmen.py --mit-bento --sicherung`. Die alte Shell 0.13.3 und
Bento 0.5.6 wurden in einer separaten Kopie dateigleich wiederhergestellt.

`ChessApp` schließt alle Queues vor der Ressourcenfreigabe. Ein kurzes
gemeinsames Wartebudget lässt bereits beendete Arbeit synchron auslaufen.
Aktive Worker führen zur Wiedervorlage über `AfterScope`. SQLite und das
Profil-Lease bleiben offen. Nach fünf Sekunden wird eine anhaltende
Verzögerung gemeldet. Die abgesicherte Aufräumroutine nach einem unerwarteten
Ende der Ereignisschleife wartet begrenzt und meldet ausstehende Worker als
Fehler. Ein erneuter AppHost-Start sammelt unerreichbare Zyklen des vorigen
Tk-Roots ein, bevor wieder Worker anlaufen.

### Prüfungen und Plattformgrenzen

- macOS 27.2.1 / arm64, Python 3.14.5, Tk 9.0.3. Temporäre Profile und
  vorhandenes natives Stockfish-19/NNUE/lichess-core-20k-Offlinebundle.
  Manifest SHA-256 `3cb95bb1b7fb96b55e8cdda5b33198947f16c6486582aa4ba1f5a69489e9c62e`.
- `python3 -B scripts/probe_native_shutdown.py <neuer Ausgabeordner> --runs 3`
  prüft drei Abbrüche während aktiver Bundle-Verarbeitung und drei
  Wiederanläufe im selben Prozess. In jedem Fall Exit 0 für die Gesamtprobe,
  `remaining []`, SQLite `integrity ok`, Wiederanlauf mit der echten
  Engine und dem Rätselpaket. Abbruchzeiten 58,11 / 47,26 / 53,82 ms,
  Schließen nach Wiederanlauf 58,36 / 61,75 / 61,37 ms. Keine gemeldeten
  Tk-Callback-/Destruktorfehler.
- `scripts/verify_glide_integration.py` Exit 0. Shell-Selbsttest normal
  und optimiert sowie Bento-Selbsttest je 16/16. Acht gezielte Host-Tests
  bestanden, darunter ein absichtlich blockierter Worker mit intaktem
  Profil-Lease und SQLite vor Freigabe. Offline- und Framework-Suite
  bestanden mit 63 Tests und 20 Subtests.
- Die Windows-Offline-Produktprobe und ein Windows-Installer mit realem
  Bundle bleiben BLOCKED, bis die private Windows-Umgebung mit Inno Setup
  und den vorhandenen Ressourcen verfügbar ist. Die öffentliche CI prüft
  Lifecycle und Integration ohne Weitergabe des privaten Offlinebundles.
- Der Integrationsbranch ist ein PR-Kandidat. Produktversion, Main und
  Freigabestatus von Chess & Chains ändern sich erst über ihre jeweiligen Tore.

### 22-Punkte-Abgleich

1–3, 5–6, 8–10, 12–13, 16, 18–20 betreffen Anforderung, Host und
Framework-Grenzen, Tests, Versionspin, Manifeste, Skills, Änderungsverlauf,
Roadmap, QA und Übergabe. Punkt 7 wird durch temporäre Profile,
Shutdown-Sperre, SQLite-Integrität und Wiederanlauf belegt. Punkte 4, 11,
14 und 17 betreffen keine Design-, Benutzerhandbuch-, Ressourcen- oder
Owner-Entscheidungsänderung. Punkte 15, 21 und 22 verwenden den isolierten
Git-Arbeitsbaum, die externe Paketsicherung, das bestehende OneDrive-D110-Verzeichnis
und den PR mit dem tatsächlich geprüften Head.

Nächster Schritt ist die separate Windows-Nachprüfung der echten
Offline-Ressourcen. Danach folgen der Owner-Entscheid über den Chess-Merge
und die noch offenen Installer-, visuellen und rechtlichen Freigabetore.


### D110-Nachlauf · Aqua-Signalverarbeitung und Windows-Abnahmetor

Auf dem bisherigen #77-Head `d1796f7` endete ein direkter SIGTERM-Versuch
nach Offline-Bereitschaft sowohl mit installiertem macOS-Paket als auch im
Quellstart mit Prozess-Exit 1. SQLite meldete jeweils `ok`. Nur das Paket
gab zusätzlich eine Sandboxmeldung aus. Eine instrumentierte Quellprobe
(Python 3.14.5, Aqua Tk 9.0.3) erreichte den vor `Tk()` registrierten
Python-Handler nicht. Nach erneuter Registrierung am fertig aufgebauten
Aqua-Interpreter lief der reguläre Host-Abbau bis Prozess-Exit 0. Der
gezielte Host-Fix erhält den Signal-Latch vor dem Start und setzt die
Handler nach Erstellung des Aqua-Interpreters erneut. Ein nativer
Subprozesstest prüft den vollständigen Abbau bei SIGTERM.

Im früheren privaten Windows-Headless-Log trat `WinError 1314` bereits
beim Aufruf von `Path.symlink_to()` im Setup von
`test_rejects_local_only_symlink_outside_resource_directory` auf.
Der Schutzvertrag wurde dabei nicht erreicht. Der korrespondierende
Verzeichnissymlink-Test meldete einen Skip. Das belegt ein
Berechtigungsproblem im damaligen Testkontext. Die private
Windows-Offline-Produktprobe, das aktuelle Symlink-Verhalten und Inno Setup
müssen auf dem Windows-Rechner geprüft werden.
