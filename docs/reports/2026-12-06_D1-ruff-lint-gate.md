# D1 – Ruff-Lint-Gate (F + E9) in der CI

**Stand:** 06.12.2026 · **Status:** IMPLEMENTED, lokal TESTED (Linux/Tk 8.6, künstliche Daten), CI und Owner-Freigabe offen · **Version:** bleibt 0.4.1

**Basis:** `main` `4711789` (Merge #60). **Zuordnung:** V0.5.0-Masterprogramm Abschnitt D1; Folgepaket Rang 2 aus dem [Code-Basis-Audit](2026-12-05_AUDIT-code-basis-optimierung.md) (Phase 1, Projektintegrität). Keine konkurrierende Roadmap.

## Ergebnis

- `ruff check .` ist Pflichtschritt im CI-Job „Static checks and security policy“ (`--output-format=github`, Befunde erscheinen als Annotationen im PR).
- Regelumfang bewusst eng: `F` (Pyflakes: undefinierte Namen, ungenutzte Importe/Variablen, Neudefinitionen) und `E9` (Syntaxfehler). Konfiguration in `pyproject.toml` (`[tool.ruff]`), Zielversion py311.
- Ruff ist nur Entwicklungswerkzeug: `dev`-Extra `ruff==0.17.6`, exakt gleich dem CI-Pin. Exakt gepinnt, damit ein neues Ruff-Release das Gate nicht ohne Codeänderung rot macht. Laufzeit bleibt ohne Drittabhängigkeiten.
- Zwei neue Vertragstests in `tests/test_dev_environment.py` sichern Pin-Gleichheit (dev-Extra ↔ CI), exakten Pin, Regelumfang, fehlende globale Ignorierlisten und den Ausschluss nur der Glide-Kopien.
- Nachweis, dass das Gate die Absturzklasse aus #54 fängt: ein eingefügter undefinierter Name in `ui/app.py` lieferte `F821`, Exitcode 1 (danach zurückgesetzt).

## Messung (ruff 0.17.6, `--select F,E9`, neu gemessen)

| Bereich | Befunde vorher | nachher |
|---|---|---|
| Projekt (`src/chess_and_chains`, `app`, `scripts`, `tests`, `packaging`, Startskript) | 98 (88 × F401, 4 × F841, 3 × F811, 3 × F821) | 0 |
| Verwaltete Glide-Kopien (`src/glide_shell`, `src/glide_bento`) | 14 | ausgeschlossen, siehe unten |

Der Audit vom 05.12. nannte 86 ungenutzte Importe; die Abweichung (88 inkl. `packaging/`) kommt aus dem seither gemergten Stand.

## Korrekturen

| Befund | Behandlung |
|---|---|
| 88 × F401 ungenutzte Importe in 32 Dateien | entfernt (sichere Ruff-Korrektur). Vorher geprüft: kein Test patcht oder importiert einen der Namen über `chess_and_chains.ui.app` oder ein anderes Modul; keine `__init__`-Re-Exporte betroffen. |
| 3 × F811 `tests/test_regression_audit.py` (Audit A05) | doppelte lokale Importe `CapturedGroup`, `Piece`, `PieceType` entfernt |
| toter Verfügbarkeitstest `PlayerMaterial` (`try/except ImportError`, Flag nie gelesen) | entfernt; `PlayerMaterial` ist fester Teil von `chess_and_chains.chess` |
| F841 `ui/appearance_dialog.py` `t = self.t` | entfernt |
| F841 `tests/test_app_integration.py` `original_open_pos` | entfernt |
| F841 `scripts/verify_application_integration.py` `rules = ChessRules()` | Zeile und Import entfernt (Objekt wurde nie benutzt) |
| F841 `scripts/verify_user_journeys.py` `rev1` | **in eine echte Prüfung umgewandelt:** geladene Checkpoint-Revision muss der gespeicherten entsprechen (`UJ-05 checkpoint revision mismatch`) |
| F821 `validated` nach `del` in `scripts/benchmark_puzzle_catalog.py`, `scripts/verify_lichess_core_pack.py` | kein Laufzeitfehler (Lambda wird vor `del` ausgeführt), aber fragil. Wert jetzt als Lambda-Default gebunden; `del` zur Speicherfreigabe bleibt wirksam. |

`ui/app.py` ändert sich nur im Importblock (19 Namen, keine Logik), um Konflikte mit den parallelen Tk-9- und Dashboard-Arbeiten klein zu halten. Kein Formatierungslauf, keine weiteren Regeln.

## Dokumentierte Ausnahmen

| Ort | Grund |
|---|---|
| `tests/test_app_integration.py` `pump_until`: `self.root.after(5, check)  # noqa: F821` | Die Tk-Rückruffunktion plant sich selbst neu; `del check` im `finally` bricht den Referenzzyklus auf dem Tk-Thread. Ruff wertet die Selbstreferenz wegen des späteren `del` als undefiniert. Verhalten gewollt, Kommentar am Code. |
| `src/glide_shell`, `src/glide_bento` (`extend-exclude`) | Verwaltete Framework-Kopien, nur über den verifizierten Checkpoint und `shell_uebernehmen.py` änderbar ([Glide-Vertrag](../../GLIDE_DEVELOPMENT_CONTRACT.md)). Befunde gehen an glide-to-do. |

Keine globalen `ignore`- oder `per-file-ignores`-Listen; Ausnahmen gehören gezielt an die Zeile.

## Upstream-Befund Glide Bento 0.5.2 (nicht geändert)

`src/glide_bento/card.py` Z. 160–163: Ein Block zum Umfärben des Aktionsknopfs steht nach `return self.icon_data` in der Property `icon` und ist toter Code (`F821` für `context`, `fg`). Wahrscheinlich gehört er an das Ende von `BentoHeader.update_theme`; dann färbt ein Theme-Wechsel den Kopfaktionsknopf nicht um. Muss in glide-to-do korrigiert und per Checkpoint übernommen werden. Übrige Glide-Befunde sind ungenutzte Importe/Variablen (Bento `card.py`, `components.py`, `demo.py`, `grid.py`, `layout.py`, `selftest.py`, `specs.py`; Shell `custom_controls.py` `sys`).

## Ausgeführte Prüfungen (lokal, Linux, Python 3.12.3, Tk 8.6, Xvfb, künstliche Daten)

| Befehl | Ergebnis |
|---|---|
| `python -m ruff check --output-format=github .` | All checks passed, Exit 0 |
| `python scripts/verify_starter.py`, `python -B scripts/verify_glide_integration.py`, `python scripts/verify_document_links.py` | Exit 0 |
| `python scripts/ci_tests.py inventory` / `pytest` | Exit 0 / 11 passed |
| `python scripts/ci_tests.py headless` | 621 Tests OK, Exit 0 |
| `xvfb-run -a python scripts/ci_tests.py gui` | 205 Tests OK (1 skipped), Exit 0 |
| `python -B -m glide_shell.selftest` / `glide_bento.selftest` | 16/16 / 16/16 |
| `python -m compileall -q src app scripts tests`, `check_policy.py`, `verify_python_offline.py`, `build_brand_assets.py --check` | Exit 0 |
| `python scripts/benchmark_puzzle_catalog.py 20000` (geändertes Skript) | Exit 0 |

Nicht ausführbar hier: `verify_user_journeys.py` und `verify_lichess_core_pack.py` brauchen echtes Stockfish 19 und das 20k-Paket (NOT TESTED). `verify_application_integration.py` bricht in diesem Container bereits auf unverändertem `main` in `verify_connected_learning.offline()` ab (`ConnectionRefusedError`, Umgebungsabhängigkeit, nicht Teil dieses Pakets).

## Rückbau

CI-Schritte „Install lint tool“ und „Ruff lint gate“ entfernen und `[tool.ruff]` löschen; die Codekorrekturen sind verhaltensneutral bis auf die zusätzliche Revisionsprüfung in `verify_user_journeys.py`.

## Nächste Schritte

1. CI auf dem PR grün bestätigen, Owner-Freigabe für Merge.
2. Bento-Befund `card.py` als Issue/Änderung in glide-to-do einbringen; mit dem nächsten Checkpoint übernehmen.
3. Gate erst nach separater Messung erweitern (Kandidaten aus dem Audit: `B`, `UP`, `RUF100`; danach mypy für den Fachkern, D2).
