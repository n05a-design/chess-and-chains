# R02 – Resource closure and agent handover

**Date:** 2026-12-04
**Status:** PARTIAL
**Repository:** `n05a-design/chess-and-chains`
**Product:** V.0.4.0 development snapshot; not released

This report closes the work that could be performed in the isolated R02
worktree. It does not claim that the central OneDrive checkout, resource
folder, desktop product, or native platform acceptance was inspected.

## GitHub and local worktree

- Repository root: the current dedicated Copilot worktree for
  `n05a-design/chess-and-chains`; remote `origin` points to the repository
  above.
- Verified integration base: `origin/main` at
  `5b0949842e486e6122d44872e31bf6ed52ffb4fe`.
- PRs #40 (E12), #42 (offline package contract) and #43 (offline resource
  evidence) are integrated. Main CI run
  [47301348243](https://github.com/n05a-design/chess-and-chains/actions/runs/47301348243)
  is **PASS**, 20/20 jobs, for that exact SHA.
- R02 branch: `fix/r02-resource-handover-closure`, created from that base.
  The R02 verifier implementation is committed as
  `864bd60cfa6297356439c9c965243bbcd6bedfd0`. The documentation closeout and
  report are a subsequent commit; the PR head is the final branch commit.
- Before editing, Git metadata was used to inventory the current repository,
  branches, stashes and worktrees. Other worktrees—including the central
  checkout and a resource-review worktree—were not opened. Existing local
  branches, the local `main`, `stash@{0}` and other worktrees were not
  modified, deleted, rebased or cleaned. The other worktrees' contents and
  uncommitted changes are therefore **NOT TESTED**.
- No open PR was present for this branch at the time of the inventory. No
  remote branch or PR exists now. Publishing was attempted: `git push -u
  origin fix/r02-resource-handover-closure` was rejected with HTTP 403
  (`Permission to n05a-design/chess-and-chains.git denied to design-shaye`).
  The native PR creation attempt then resolved both head and base to `main`
  and failed with HTTP 422 (`No commits between main and main`). A follow-up
  PR list was empty and `git ls-remote` returned no matching branch. No
  alternate account, remote or write path was used.

## R02-A/B – Verifier contract and regressions

**IMPLEMENTED:** all six resources in `packaging/offline-resources.json`
remain mandatory. Each must exist as a regular file beneath the resource
directory, match its pinned byte size and SHA-256, and match the corresponding
entry in `SHA256SUMS.txt`. Missing or duplicate entries, malformed digests,
absolute or traversing paths, escaping symlinks and unclassified entries are
rejected.

The manifest explicitly classifies only `offline-resources.json` and at most
one historical source archive containing the legacy source commit prefix
`aa3358ebb460` with an approved archive suffix as local-only checksum entries.
They must exist and match their listed SHA-256; they are not build assets,
installer inputs, product resources or GitHub release assets. No pinned
resource hash or puzzle-validation rule changed.

**Focused verification — PASS, exit 0:**
`python3 -m unittest discover -s tests -p 'test_offline_resource_verifier.py' -v`
ran 19 tests. Coverage includes six pinned resources; valid local-only
manifest/archive entries; missing files and checksum entries; size/hash
mismatch; duplicate, malformed and unexpected entries; path traversal and
absolute paths; a resource-directory escape symlink; at-most-one historical
archive; and environment-variable resource resolution.
**NOT TESTED:** direct execution against the actual OneDrive resource
directory. The previous report's exit code 1 describes the pre-R02 verifier
and remains valid historical evidence; its successful filtered-list run also
remains historical evidence. The new implementation has not been run against
those exact files in this worktree.

## R02-C – OneDrive and resource evidence

The canonical OneDrive project folder is designated by the owner, but its
directory contents were not inspected from this worktree. The Git worktree
metadata identifies a separate main checkout; this task did not open or
modify that checkout. Its recorded path uses NFD Unicode normalization for
the `OneDrive-Persönlich` component; the absolute path is intentionally not
reproduced in versioned documentation.

| Evidence | Status |
| --- | --- |
| Canonical resource files currently exist in the designated folder | **NOT TESTED** |
| Files are locally readable and fully hydrated | **NOT TESTED** |
| The six files were size/hash-verified on 2026-12-04 | **PASS — historical report only** |
| The 20,000-puzzle pack was revalidated on 2026-12-04 | **PASS — historical report only** |
| The new verifier passes against that exact folder | **NOT TESTED** |
| OneDrive cloud synchronization completed | **NOT TESTED** |
| Stockfish 19 macOS arm64 UCI/NNUE depth-8 smoke on 2026-12-04 | **PASS — historical report only** |
| Windows engine, installer and distribution acceptance | **NOT TESTED / OPEN** |

The historical report records six pinned build inputs totalling 583,252,455
bytes. No resources were downloaded, copied, extracted, modified or uploaded
for this work.

The previously mentioned app-source archive is tied to the older
`aa3358ebb460` source commit and cannot represent the current `main`. No
replacement archive was created: the authorized worktree did not include the
canonical backup/resource directory. Its actual current filename, bytes,
members and hash are **NOT TESTED**. Preserve historical archives; make any
new source-only snapshot in the authorized backup location after selecting
the exact reviewed commit, and record its SHA-256, size and member list. Do
not add it or other large resources to the public Git repository.

## R02-D/F – Handover and owner acceptance

**IMPLEMENTED:** [Agent handover](../handover/AGENT_HANDOVER.md) is the
agent-independent status entry point. The
[human acceptance plan](../handover/HUMAN_ACCEPTANCE_PLAN.md) provides a
disposable-profile start procedure and 18 resumable owner scenarios. These
documents distinguish prior technical evidence from owner acceptance.

The handover records the integrated Main SHA, product/framework versions,
integrated product areas, old E12 matrix (16 PASS / 6 NOT TESTED), resource
contract, historical native smoke, packaging inventory, decisions and
ordered next actions. The open decision list is based on
`docs/questions/OPEN_QUESTIONS.md`: Q-001 legal/distribution review; Q-004,
Q-007, Q-008, Q-010, Q-011, Q-012, Q-014–Q-019, Q-023 and Q-025. Previously
decided product requirements are recorded as decisions, not reopened.

**NOT TESTED:** an owner-led visual or human acceptance, app setup with
Stockfish and the separate NNUE, productive installation of the puzzle pack,
or a fresh desktop launch. No Chess & Chains desktop window was available in
this execution. CLI version/headless checks and automated GUI tests are not
substitutes for those checks. All 18 owner scenarios remain `NOT TESTED`.

The macOS builder is a development app wrapper using the active Python
framework, not evidence of a self-contained Python/Tcl/Tk runtime or a
finished installer. Windows/Linux builders, native build environments,
signing/notarization, offline packaged first start and installer acceptance
remain open. The raw Lichess snapshot is a build/reproduction input; only the
finished 20k pack belongs in an end-user installer.

## R02-E/G – Decisions and release gates

The owner-decided free offline package, Stockfish 19 with required NNUE,
exactly 20,000 puzzles, original assets, optional LM Studio, versioned
GitHub release assets, and complete OneDrive project copy remain recorded.
These product decisions do not satisfy the separate legal or technical
release gates.

Open gates include expert review of the NNUE rights and combined app/engine
distribution (Q-001), concrete corresponding-source/notices review, owner
product and asset acceptance, final target/platform and publisher decisions,
native Windows/Linux evidence, a runtime network trace, packaging/runtime
closure, signing and installer acceptance. **No release approval is implied.**
No public installer, resource upload, new version or tag was created.

## Verification record

Environment: macOS 27.2.1, Python 3.14.5. Commands ran from this worktree.
Where tests use application data, `CHESS_AND_CHAINS_DATA_DIR` pointed to a
fresh `tempfile.TemporaryDirectory`; no personal profile was used.

| Command/check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests -p 'test_offline_resource_verifier.py' -v` | **PASS**, exit 0; 19 tests |
| Full suite subprocess: `python3 -m unittest discover -s tests -v`, with `PYTHONPATH=src`, `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1`, and isolated temporary `CHESS_AND_CHAINS_DATA_DIR` | **PASS**, exit 0; 647 tests in 187.851 s |
| `cd src && python3 -m glide_shell.selftest` | **PASS**, exit 0; 16/16 |
| `cd src && python3 -O -m glide_shell.selftest` | **PASS**, exit 0; 16/16 |
| `cd src && python3 -B -m glide_bento.selftest` | **PASS**, exit 0; 16/16 |
| `python3 scripts/verify_starter.py` | **PASS**, exit 0 |
| `python3 scripts/check_policy.py` | **PASS**, exit 0; policy/privacy checks clear |
| `python3 -B scripts/verify_glide_integration.py` | **PASS**, exit 0; pinned Shell/Bento manifests and 103 host modules |
| `python3 -m compileall -q src app scripts tests` | **PASS**, exit 0 |
| `python3 -B scripts/build_brand_assets.py --check` | **PASS**, exit 0; 41 outputs match the three owner masters |
| `python3 -m json.tool packaging/offline-resources.json` | **PASS**, exit 0 |
| `python3 -m json.tool packaging/offline-sbom.spdx.json` | **PASS**, exit 0; structure only, not legal approval |
| CLI `python3 -m chess_and_chains --version` with isolated data | **PASS**, exit 0 |
| CLI `python3 -m chess_and_chains --headless-check` with isolated data | **PASS**, exit 0; prototype availability message only |
| `python3 scripts/verify_document_links.py` | **PASS**, exit 0 after creating this report. |
| `git diff --check` | **PASS**, exit 0 after creating this report; staged and untracked content will also be checked before commit. |

The six-resource and SPDX JSON checks establish parseability/integration
structure only. They do not prove current local resource availability,
corresponding-source sufficiency, legal rights, or release readiness.

## PR and next actions

**BLOCKED:** the two local commits are not published, the branch has no
GitHub PR, and R02 remote CI has not run. The next publication step requires
GitHub write access for the intended branch or an owner-authorized push from
an account with that access. Once published, create one direct PR against
`main` containing only reviewed source and documentation; do not include
Stockfish binaries, NNUE, puzzle data, local source archives, installers,
private screenshots or profiles. Record the PR URL, head SHA and full
remote-CI result before handoff; do not merge.

1. In the authorized resource checkout, inspect actual file existence,
   readability and hydration; run the new verifier directly against the
   canonical folder and record its result separately from cloud-sync status.
2. Verify whether the historical source archive is present and retain it.
   Create a current source-only archive only in the authorized backup
   location, tied to the reviewed commit and with hash/size/member evidence.
3. Use a disposable profile to register the local engine and puzzle catalog,
   then begin the owner acceptance checklist. Record owner observations
   without inferring approval.
4. Close legal, native platform, product, installer and release gates only
   with their respective evidence and owner decisions.
