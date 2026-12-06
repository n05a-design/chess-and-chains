# Product

<!-- impeccable:product-schema 1 -->

This file is a concise design-tool context projection. The project's canonical
requirements, decisions, and open questions remain in `docs/product/`,
`docs/decisions/`, and `docs/questions/`.

Development snapshot **V.0.4.1** (2026-12-04); not released. See the [project manifest](MANIFEST.md).

## Platform

adaptive

Standalone Python desktop application; native UI behavior may vary by target OS.
Windows/macOS are project targets, not release-tested platforms.

## Users

The first board prototype targeted two people playing a local game on one
desktop. N02 added a bot mode wired to a project-owned mock engine to prove
the asynchronous engine path; it is not a real opponent. Other user groups in
`docs/product/PRODUCT_BRIEF.md` remain product hypotheses.

## Product Purpose

Build an independent chess desktop app designed to function fully offline.
Success for this slice is a locally playable two-person game where every move
is validated by the headless rules domain.

## Positioning

Offline-first local chess without a required account, server, or telemetry.
The desktop prototype includes local games, a UCI adapter, the demo Puzzle
Lab, studies and connected training. Stockfish 19 and Lichess core 20k have
separate local macOS evidence in the [functional inventory](docs/roadmap/FUNCTIONAL_CORE.md).
The owner-approved product is a free, self-contained offline installation for each approved platform. It includes Stockfish 19 with NNUE, the complete 20,000-puzzle Lichess catalogue, and original game and brand assets. LM Studio remains optional. Licensing review, native package acceptance and first public release approval remain open. [Distribution ADR](docs/decisions/ADR-006_DISTRIBUTION.md)

## Operating Context

One desktop window. Two local players, or one player against a locally
configured UCI engine. The development mock exercises the engine interface.
The distributed product ships the default engine locally under [ADR-001](docs/decisions/ADR-001_ENGINE_LICENSE.md).

## Capabilities and Constraints

- The independent MPL-2.0 rules domain is implemented and locally tested;
  including current-position and declared-move draw claims. The local game library reopens
  games for two-player play or review, preserving the recorded result. Evidence and limits
  are in `docs/reports/2026-11-20_N02-follow-up.md`.
- The Tk board runs on the pinned Glide Shell 0.13.0 and Glide Bento 0.5.2
  ([integration manifest](GLIDE_INTEGRATION_MANIFEST.json)); ADR-002 records
  the earlier Shell reuse decision.
- Product installation and normal play require no network access or separate engine setup.
- Connected System is the owner-selected brand direction. The board uses
  owner SVG pieces in front view V.02 and a selectable top view. The
  prototype can preview the owner's local SVG boards with Tk 9.
- Keyboard operation, focus visibility, scaling, and reduced-motion behavior
  are required W06 checks; screen-reader conformance remains unverified.

## Brand Commitments

`Chess & Chains` is the working name. Manufacturing Consent is the chosen
display face and appears as vector outlines in the app wordmark. The supplied
piece designs are cleared for the app under MPL-2.0. Final owner board designs
and individual release approvals are tracked in Q-004, Q-014 and ADR-005.

## Evidence on Hand

The rules, mock UCI, puzzle fixtures, storage and GUI have automated test
evidence. PR #7 passed the GitHub Actions matrix on Windows, macOS and Linux.
Manual accessibility, native installer and real-engine acceptance remain open.

## E09 Local Product Workspace

- Home remains the initial workspace; Play, Training and existing board views
  share one WorkspaceHost and preserve their active state.
- Training uses verified local attempts and SQLite checkpoints for due reviews,
  personal exercises, chain continuation, weaknesses and activity. It does not
  invent Elo, streak, badge or strength values.
- Saved games can feed validated personal exercises through the existing
  analysis and learning contracts. Personal exercises can resume from storage
  and count once in learning statistics.

## E10 Analysis Studio

- Saved games and existing analysis reports open in a dedicated workspace.
- The board, move list and evaluation graph share the selected half-move.
- Engine MultiPV lines are displayed in the inspector and can be previewed
  without mutating the original saved game.
- Critical moments use the existing domain thresholds and remain distinct from
  unmatched or unavailable evaluations.
- Personal training conversion continues to use the existing candidate,
  validation and SQLite contracts.

## E11 Local Chess Coach

- The coach is optional and disabled by default. It can use only an explicitly
  configured loopback LM Studio endpoint.
- Analysis explanations are bound to the selected position and analysis
  context, delivered through the canonical task queue, and discarded when the
  position changes or the view closes.
- Model output is schema-, move-, mate-, score-, and best-move-validated.
  Rejected output never becomes a chess fact.
- Deterministic summaries remain available without LM Studio or a loaded model.
- Completed puzzle solutions expose only the verified solution line and existing
  offline knowledge facts. Hint levels remain deterministic.
- Real model acceptance and remote CI acceptance remain separate gates.

## E12 Opening, Study, Endgame & Position Studios

- The Study Workspace contains the existing integrated study editor and
  selected-position handoffs to Analysis Studio and Connected Learning.
- Opening, Endgame and saved Position tools are available as WorkspaceHost
  views, reusing local game/study/repertoire data and the existing domain,
  storage, editor, evidence and training contracts.
- Opening sources can be selected and opened in their local game or study;
  repertoire priorities are visible/editable and training uses the existing
  personal chain/checkpoint flow. Endgame filters and evidence labels avoid
  implying an unavailable tablebase result.
- Local automated results and each scenario status are tracked in the
  [E12 final report](docs/reports/2026-12-02_E12-final-studio-integration.md).
  Native visual/accessibility review, Windows/Linux validation, a runtime
  network trace and release approval remain separate gates.

## Product Principles

- Offline behavior is a product requirement, not a marketing claim before
  implementation and testing.
- Validate chess rules in the domain, never in UI callbacks.
- Preserve license, asset, and framework approval gates.
- Report implemented, tested, and released states separately.
