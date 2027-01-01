---
name: chess-quality
description: Verification and quality assurance checklist for Chess & Chains and Glide Shell 0.27.3 and Glide Bento 0.16.2. Use before committing or opening a PR to run selftest, unit/GUI tests, manifest checks, policy checks, and agent bootstrap validation.
---

# Chess & Chains Quality Assurance

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](../../../GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

Every code or documentation change must be verified with actual command execution using isolated test data directories (`CHESS_AND_CHAINS_DATA_DIR`).

## Required Checks

Select relevant checks during development under Q1–Q3. Run the full applicable list at Q4/Q5 and at every mandatory gate.

- For figure assets, check all 63 PNG band files with `build_piece_fallback.py --check`, run `PieceAtlasUiTests` and compare at least three process runs with both genuine Tk 8.6 and Tk 9. Qualify the package data manifest and distinguish forced PNG on Tk 9 from an actual Tk 8.6 run. See the [rendering contract](../../../docs/development/PIECE_RENDERING.md).

1. Glide Shell Self-Test (expected: `16/16 checks passed`):
   - `cd src && python3 -m glide_shell.selftest`
   - `cd src && python3 -O -m glide_shell.selftest`
   - python -B -m glide_bento.selftest and python -B scripts/verify_glide_integration.py
2. Full Test Suite (unit + GUI integration + Glide Shell integration):
   - `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 -m unittest discover -s tests -v`
3. Repository Structure, Links & Policy Checks:
   - `python3 scripts/verify_starter.py`
   - `python3 scripts/verify_document_links.py`
   - `python3 scripts/check_policy.py`
   - `python3 -m compileall -q src app scripts tests`
   - `python3 -m ruff check .` (dev extra; gate F + E9, zero findings; exceptions only as commented line `noqa`)
   - `python3 -m mypy` (dev extra; Tk-free core packages configured in `pyproject.toml`)
   - `python3 scripts/ci_tests.py inventory`
   - Performance E2: `tests/test_async_studies.py` in GUI group `workflows` covers the real study queue and profile barrier. Use `scripts/perf_phases.py --groups study_ui --runs 3` for like-for-like cold/warm Tk comparisons with 421 and 9,323 nodes.
   - Performance E3: run `scripts/perf_phases.py --bundle auto --runs 3` on both revisions with the same genuine bundle and isolated cold/warm profiles. Run `scripts/probe_native_shutdown.py <new-output-dir> --runs 3`, check the profile and catalogue integrity, and record process cleanup separately. See the [E3 report](../../../docs/reports/2026-12-12_V05-E3-startup-resource-performance.md).
   - Appearance transactions (V0.5.0): `AppearanceTransactionTest` in `tests/test_settings_window.py` (preview vs. file hash, save/discard/close, save errors, leaks, marble/3D, piece set, running game, foreign wheel bindings); GUI group `shell`.
   - Navigation/settings contract (ADR-010): `tests/test_navigation_architecture.py`, `tests/test_settings_window.py`; window sizes 480×560, 860×700, 1280×800, maximised, Light/Dark, DE/EN. Label container results "Linux/Tk 8.6, künstliche Daten"; native Windows/macOS checks only with real screenshots.
4. CLI & Packaging Checks (using isolated `CHESS_AND_CHAINS_DATA_DIR`):
   - `PYTHONPATH=src python3 -m chess_and_chains --version`
   - `PYTHONPATH=src python3 -m chess_and_chains --headless-check`
   - Studio geometry (PQ04): check all wrapped actions and focused visibility at 860×700 and 1280×800 in DE/EN with standard and large fonts. Check the tables retain usable height and scroll when the available width is smaller than the columns. [PQ04/PQ05 report](../../../docs/reports/2026-12-12_V05-global-ux-native-continuation.md).
5. Offline product candidate:
   - Use a byte-faithful, clean checkout and `packaging/build_native.py` with the pinned verified offline bundle. Under Windows use `--require-installer`. Match the receipt to the package and verify the installed payload, first run and profile preservation.
   - Follow the 22 scenarios in the [human acceptance plan](../../../docs/handover/HUMAN_ACCEPTANCE_PLAN.md). Record E2 large studies/switching, E3 first provision/restart, and E4 per-platform rendering as technical observations. A process using local resources is distinct from a network-disconnected run. Preserve prior measurements and rerun full comparisons only for a concrete regression.
   - Verify the canonical local OneDrive handover with SHA-256. Record any available client status and independent cloud access separately. Follow the [product qualification evidence](../../../docs/reports/2026-12-12_V05-product-qualification.md).
6. Shared Development State & Handover:
   - Never leave handover-relevant work solely in a local checkout/worktree/chat: follow [ADR-009](../../../docs/decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) and [STATUS_MODEL.md](../../../docs/governance/STATUS_MODEL.md) (GitHub + OneDrive persistence before `HANDOVER_READY`).

## References

- Agent Rules: [AGENTS.md](../../../AGENTS.md)
- Test Plan: [TEST_PLAN.md](../../../docs/qa/TEST_PLAN.md)
- Foundation Verifier: [verify_starter.py](../../../scripts/verify_starter.py)

The [Glide development contract](../../../GLIDE_DEVELOPMENT_CONTRACT.md) governs shared components and the 22-point closeout.

## Gebündelte Integration

Zusammengehörige freigegebene Branches auf aktueller Main-Basis in einem Kandidaten bündeln. Gemeinsamen Merge-Tree nach Q1–Q5 risikogerecht prüfen. Nachweise nur bei identischen relevanten Eingaben und zulässiger Wiederverwendung übernehmen. Pflichtgates und direkte Main-Prüfungen erhalten. Einzelmerges für dringende unabhängige Fixes, getrennte Releases, Sicherheits- oder Datenintegritätsrisiken, fachlich notwendige Trennung oder verbindliche Repository-Vorgaben.
