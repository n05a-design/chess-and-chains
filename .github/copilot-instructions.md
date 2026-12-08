# Copilot instructions

Read `START_HERE.md`, `docs/handover/AGENT_HANDOVER.md`, `MANIFEST.md`, `AGENTS.md`,
`docs/questions/OPEN_QUESTIONS.md`, `docs/roadmap/WORK_PACKAGES.md`, and the relevant ADRs
before changing the project. Set up the environment with
[`docs/development/DEVELOPMENT_SETUP.md`](../docs/development/DEVELOPMENT_SETUP.md) and run
`python3 scripts/dev_environment.py check` first.

Chess & Chains is a development prototype: local two-player play,
UCI engine support with a mock fallback, Puzzle Lab, studios and a SQLite game library.
It is not released. Stockfish 19 and Lichess 20k have local verification evidence. Fetch `origin/main` before starting, because
local branches and the OneDrive folder are not synchronized automatically, and
never work in a checkout inside OneDrive or share a `.git` between machines through sync. Preserve the documented work-package order, acceptance gates, and
open owner decisions. Owner decisions of 2026-12-07 are recorded in
[ADR-008](../docs/decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md) (dashboard E1–E5) and
[ADR-009](../docs/decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) (Git/OneDrive storage, Q-025);
an approval is not implementation, test or acceptance evidence. Do not mark proposals as accepted or tests as passed
without evidence.

The owner-designated OneDrive project folder is the physical local project,
resource and handover copy; distinguish file existence, local readability,
full local availability, checksum verification and cloud synchronization.
Never infer synchronization. Keep relevant work from ephemeral agent
worktrees in a reviewed Git change or an explicitly authorized copy. Do not
inspect or modify another checkout or copy private data; if the authorized
worktree cannot access the canonical folder, report that scope as
BLOCKED/NOT TESTED rather than probing other checkouts.

Keep the app independent, Python-based, and offline-first. Follow [ADR-006](../docs/decisions/ADR-006_DISTRIBUTION.md) for Stockfish 19, NNUE and Lichess 20k resource and installer preparation. Apply the concrete license gate before public redistribution. Follow [GLIDE FIRST and the 22-point closeout](../GLIDE_DEVELOPMENT_CONTRACT.md). Change managed Shell and Bento files only with the verified checkpoint tools.
Do not add unlicensed assets, access or modify other checkouts, push, or merge without
explicit authorization.

For changes, update the canonical documentation and tests in the same work
package. Run the relevant Foundation checks and record exact commands, runtime,
exit codes, and remaining gaps in a dated report under `docs/reports/`.

Completed handover-relevant work must never remain solely in a local checkout,
worktree, or chat history: follow the binding GitHub + OneDrive persistence
Definition of Done in [ADR-009](../docs/decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md)
and record the distinct handover/sync states from
[STATUS_MODEL.md](../docs/governance/STATUS_MODEL.md).
