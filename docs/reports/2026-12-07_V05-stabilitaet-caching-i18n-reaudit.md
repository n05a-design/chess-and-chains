# V0.5.0 – Shutdown-Stabilität, Caching, i18n-Korrektur & Design-Reaudit (2026-12-07)

**Status:** `IMPLEMENTED` / `TESTED` (Entwicklungsversion V0.4.1, Zielmeilenstein V0.5.0).

## 1. Ausgangslage

Nach Integration von PR #72 (`E12`), PR #73 (`D2`) und PR #74 (`Glide Shell 0.13.3` / `Glide Bento 0.5.6` / `ProductAboutView`, Checkpoint `3e7a65d85da90cc4`) blieben vier gezielte Produktkorrekturen sowie das vollständige App-Design-Reaudit vor der Abnahmevorbereitung offen:

1. **Erststart-Shutdown / `PyEval_RestoreThread`:** Beim Beenden während der Erststart-Provisionierung des 20.000-Rätsel-Pakets lief der `TaskQueue`-Daemon-Worker (`glide-shell-task-0`) weiter in `PackLibrary.install_catalog()` / `_parse_pack()`, während CPython bereits die GIL-/Laufzeit-Finalisierung startete (`_release_resources()` rief `close()` ohne `wait=True` und ohne kooperative Abbruchprüfung auf).
2. **`_settle_header_card()`:** Nach Übernahme von Glide Shell `0.13.3` (`HeaderCard._body_window` mit `height=0`, Upstream-Behebung der D110-Rückmeldung) war das synchrone `self.root.update_idletasks()` in `_settle_header_card()` redundant.
3. **`brand_raster.py`-Caching:** `brand_raster.parse_svg()` und `brand_raster.coverage()` berechneten bei jedem Theme-/Farbwechsel SVG-Parsing und 8×8-Subsampling-Scanline-Coverage neu.
4. **DE/EN-Vertauschung in `i18n/catalog.py`:** `learning.workspace.title` und `learning.puzzle_lab` waren zwischen `en` und `de` vertauscht.

## 2. Änderungen

- **Kooperativer Abbruch & sauberer Shutdown (`puzzles/pack.py`, `puzzles/__init__.py`, `puzzles/catalog.py`, `resources/provisioning.py`, `ui/app.py`):**
  - `PackCancelled(PackError)` und kooperative `cancel_event: Event | None`-Prüfung im Parser-Loop (`_parse_pack`, Weitergabe über `ContextVar` auch für 1-Argument-Installations-Hooks), beim SQLite-Katalog-Hashing und im `_build()`-Indexierungs-Loop vor jedem atomaren Ziel-Write.
  - `provision()` / `provision_puzzle_pack()` brechen bei gesetztem `cancel_event` sauber ohne Teildateien ab.
  - `ChessApp._release_resources()` setzt `_pack_cancel_event` sowie `_provisioning_cancel_event` und wartet geordnet per `close(wait=True)` vor `root.destroy()`.
  - `launch(..., mainloop=True)` registriert im Hauptthread saubere `SIGTERM`/`SIGINT`-Handler mit geordnetem Schließen und sauberer Handler-Wiederherstellung.
- **HeaderCard-Relayout (`ui/app.py`):** `_settle_header_card()` ruft unter Shell `0.13.3` nur noch `self.header_card.schedule_layout()` auf.
- **Begrenztes Raster-Caching (`ui/brand_raster.py`):** `@lru_cache(maxsize=16)` auf `parse_svg(content: bytes)` sowie `@lru_cache(maxsize=64)` auf `_cached_coverage()` unter Wahrung frischer Rückgabe-Dictionaries (`{row: list(values)}`). Gemessener Signet-Render bei Themenwechsel (36 px): von `5.0–5.5 ms` auf `1.6–2.0 ms`.
- **Übersetzungen (`i18n/catalog.py`):** `learning.workspace.title` (`Training` / `Lerntraining`) und `learning.puzzle_lab` (`Puzzle Lab` / `Rätsel-Labor`) sprachrichtig korrigiert.
- **Dauerhafte Regressionstests:** `tests/test_i18n.py`, `tests/test_brand_assets.py`, `tests/test_offline_bundle.py`, `tests/test_e12_workflows.py`.

## 3. Verifikation & Design-Reaudit (Shell 0.13.3 / Bento 0.5.6)

- `.venv/bin/ruff check .`: `All checks passed!`
- `PYTHONPATH=src /tmp/cc-typecheck-venv/bin/mypy`: `Success: no issues found in 38 source files`
- `python3 -B scripts/verify_glide_integration.py`: `E07-B conform: both package manifests, catalog, skills and 109 host modules`
- `PYTHONPATH=src python3 -B scripts/ci_tests.py headless`: **688/688 OK** (Inventar: 933 Tests gesamt)
- GUI-Suiten (`test_e12_workflows`, `test_spacing_design_compliance`, `test_master_iv_ui_acceptance`, `test_home_experience`, `test_app_integration`, `test_glide_shell_integration`, `test_puzzles`, `test_i18n`, `test_brand_assets`, `test_offline_bundle`): **alle bestanden** (91 + 186 Läufe OK).
- App-weites Geometrie-Reaudit unter Tk 9.0 (`measure_geometry_audit.py`): `HeaderCard` 18×15 px, D112 `compact_delta = 0 / 0`, `radius_consistency_subtle` (`6/6`, Match `True`), `ProductAboutView`-Dialog (`980×780`, 2 Spalten, 2 Geschwisterkarten, Radius `18`).
- Live-`SIGTERM`-Prüfung während aktiver 20.000-Rätsel-Erststart-Provisionierung: geordneter Abbruch in `~59 ms`, `stderr=''` (kein `PyEval_RestoreThread`).
