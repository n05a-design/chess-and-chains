# W11 – Stabilisierung des asynchronen Erklärungstests

**Stand:** 2026-12-01
**Basis-Commit vor der Änderung:** `890a2f3`
**Umfang:** ausschließlich ein deterministischer GUI-Test; keine Produktions- oder Glide-Dateien geändert.

## Anlass und Änderung

GitHub Actions meldete auf macOS mit Python 3.14.10, Tk 9.0.5 und Tcl 9.0.4 einen Fehler in `AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation`: Nach fünf Sekunden war die asynchrone Erklärung nicht im Textwidget.

Der Test verwendet jetzt einen begrenzten Tk-Hauptloop. Ein eigener 10-ms-Wächter beendet ihn, sobald die Erklärung gerendert wurde oder eine Frist von zehn Sekunden erreicht ist. So verarbeitet Tk den produktiven `AfterScope`-Poll regulär, ohne `update()` mit wiederkehrenden Timern aufzurufen oder Ereignisse außerhalb des Hauptloops manuell zu pumpen. Die bestehenden Assertions auf genau einen Aufruf und den Erklärungstext bleiben erhalten.

## Prüfnachweis

Alle folgenden Befehle wurden am 2026-12-01 lokal auf macOS Aqua mit Python 3.14.5, Tk 9.0.3 und Tcl 9.0.3 ausgeführt. Die Testdaten lagen jeweils unter `/tmp/chess-ci-*`; Exitcodes stammen aus der tatsächlichen Ausführung.

| Befehl | Ergebnis |
| --- | --- |
| `for run in 1 2 3 4 5; do PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci314-mainloop-$run python3 -m unittest tests.test_analysis_explain_ui.AnalysisExplainUITests.test_dialog_with_explain_callback_renders_button_and_appends_explanation -q || exit; done` | PASS, 5/5 Wiederholungen, Exit 0 |
| `PYTHONPATH=src PYTHONWARNINGS=error::ResourceWarning CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 PYTHONFAULTHANDLER=1 CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci314-gui-integration python3 scripts/ci_tests.py gui --group integration` | PASS, 105 Tests, 68.433 s, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 PYTHONWARNINGS=error::ResourceWarning PYTHONFAULTHANDLER=1 CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-full-suite python3 -m unittest discover -s tests -v` | PASS, 608 Tests, 159.072 s, Exit 0 |
| `cd src && CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-shell-selftest python3 -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `cd src && CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-shell-selftest-opt python3 -O -m glide_shell.selftest` | PASS, 16/16, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-bento-selftest python3 -B -m glide_bento.selftest` | PASS, 16/16, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-glide-verify python3 -B scripts/verify_glide_integration.py` | PASS, Exit 0 |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-starter python3 scripts/verify_starter.py` | PASS, Exit 0 |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-links python3 scripts/verify_document_links.py` | PASS, Exit 0 |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-policy python3 scripts/check_policy.py` | PASS, Exit 0 |
| `CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-compile python3 -m compileall -q src app scripts tests` | PASS, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-cli python3 -m chess_and_chains --version` | PASS, Exit 0 |
| `PYTHONPATH=src CHESS_AND_CHAINS_DATA_DIR=/tmp/chess-ci-headless python3 -m chess_and_chains --headless-check` | PASS, Exit 0 |

## Status und Grenzen

- **Implementiert und lokal getestet:** der Tk-Test wartet über die reguläre Ereignisschleife und hat eine feste Zeitgrenze.
- **Produktcode:** unverändert. **Glide Shell/Bento:** unverändert und ihre Selbsttests bestanden.
- **CI-Laufzeit:** Python 3.14.10 / Tk 9.0.5 wurde in dieser lokalen Umgebung nicht reproduziert. Die vollständige Suite besteht lokal mit Python 3.14.5 / Tk 9.0.3; ein neuer GitHub-Actions-Lauf wurde nicht ausgelöst.
- **GitHub:** keine externe Aktion; kein Push, PR, Merge oder Release. Der lokale Branch `alexmendler333-lang-chess-product-experience-3c3` hat keinen vorhandenen Remote-Tracking-Branch.
