# D2 – Fachkern-Typisierung und dauerhaftes `mypy`-Gate (2026-12-07)

**Status:** `IMPLEMENTED` / `TESTED` (Entwicklungsversion V0.4.1, Zielmeilenstein V0.5.0).

## 1. Ausgangslage und Scope

Im Codebasis-Audit (`docs/reports/2026-12-05_AUDIT-code-basis-optimierung.md`, Maßnahme Rang 5 / A06) wurden im Tk-freien Fachkern (`chess/`, `game/`, `engines/`, `puzzles/`) 48 `mypy`-Befunde dokumentiert (u. a. `RulesPort`-Abweichungen in `to_san`/`parse_san`/`export_pgn`, fehlendes `None`-Narrowing in `study_pgn`, `studies`, `personal`, `importer`, `uci` sowie fehlende Container-Annotationen).

## 2. Umsetzung

- **Typisierung (`chess/`, `game/`, `engines/`, `puzzles/` – 38 Quelldateien):**
  - `chess/notation.py`: `to_san()`, `parse_san()` und `export_pgn()` akzeptieren das Protokoll `RulesPort`; explizite Annotation `kings: dict[Color, list[int]]`.
  - `chess/` (`material.py`, `rules.py`, `position_identity.py`, `positions.py`, `studies.py`, `study_pgn.py`): explizites `None`-Narrowing und Container-Typen ohne Veränderung der Laufzeitsemantik.
  - `engines/` (`analysis.py`, `mock_engine.py`, `registry.py`, `uci.py`) & `game/session.py`: präzise Tuple-/Dict-Annotationen, Entfernen von Parameter-Shadowing und sicheres Dekodieren von `ClockReading`.
  - `puzzles/` (`importer.py`, `personal.py`, `training.py`): `import_module("compression.zstd")` (Python 3.14+, ohne CI-Stubfehler unter Python 3.11) sowie sicheres Narrowing in `TrainingAttempt`/`TrainingChain`.
- **Dauerhaftes, exakt gepinntes Gate:**
  - `pyproject.toml`: `"mypy==2.4.1"` im `dev`-Extra sowie `[tool.mypy]` (`python_version = "3.11"`, `files = ["src/chess_and_chains/chess", "src/chess_and_chains/game", "src/chess_and_chains/engines", "src/chess_and_chains/puzzles"]`).
  - `.github/workflows/checks.yml`: eigener Schritt `Mypy typecheck gate` im Job `static-security`.
  - `tests/test_dev_environment.py`: automatische Prüfgleichheit von Pin und Scope (`test_dev_extra_matches_ci_typecheck_pin`, `test_typecheck_gate_scope`).

## 3. Verbleibender Scope außerhalb D2

`storage/` und `application/` bilden einen getrennten Folgeschritt (43 verbleibende `mypy`-Befunde vor dieser Änderung) und werden separat bearbeitet.
