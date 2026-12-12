# CI: GUI-Testarchitektur, Watchdog und Xvfb

Stand 2026-12-11 (V.0.4.1, Meilenstein V.0.5.0). Führend für `scripts/ci_tests.py`,
`scripts/ci_setup_xvfb.sh` und die GUI-Jobs in `.github/workflows/checks.yml`.

## Gruppen

Alle GUI-Module laufen seriell in einem Prozess je Gruppe. Jedes Modul gehört genau
einer Gruppe (`GUI_GROUPS`); `python scripts/ci_tests.py inventory` und
`tests/test_ci_tests.py` prüfen die Partition und dass alle Workflow-Matrizen dieselben
Gruppen nennen.

| Gruppe | Module | Windows lokal (Py 3.14, Tk 9.0.4) |
| --- | --- | --- |
| `shell` | `test_glide_shell_integration`, `test_navigation_architecture`, `test_settings_window`, `test_spacing_design_compliance`, `test_scroll_and_controls`, `test_tk_compat_ui` | 46,6 s (ohne Navigations-/Einstellungstests) |
| `workflows` | `test_home_experience`, `test_board_ui`, `test_regression_audit`, `test_final_audit`, `test_e12_workflows`, `test_analysis_explain_ui`, `test_master_iv_ui_acceptance` | 45,2 s |
| `integration` | `test_app_integration` | 75,3 s |

Linux/Tk 8.6 (Xvfb, Py 3.12, mit Glide-Checkpoint 240d2b60): `shell` 57 s (77 Tests), `workflows` 66 s (97), `integration` 85 s (121). `test_navigation_architecture` und `test_settings_window` gehören zu `shell` (Shell-/Bento-Framework); Zuordnung nach nativen Läufen neu prüfen.

Vorher: `core` 86,6 s und `integration` 85,6 s lokal. Auf GitHub-Windows-Runnern lief `core`
einmal in 138 s; zweimal reichte das Limit von 270 s für den ganzen Prozess nicht.
Die Shell- und Bento-Selbsttests sowie die macOS-Dateidialogprobe hängen an `shell`
(`GUI_SELFTEST_GROUP`). Pflichtjobs: 34 statt 26 (Headless 6, GUI-Linux 6, Tk 9 6,
GUI-nativ 12, Foundation, Static, Coverage, Gate). Maßgeblich ist der tatsächliche
Pflichtbestand in `scripts/ci_checks_gate.py`, nicht die Zahl.
`test_app_integration` ist ein Modul; wächst es über etwa 100 s lokal, ist eine
Aufteilung nach Klassen der nächste Schritt.

## Watchdog-Vertrag (Windows und macOS)

| Zustand | Erkennung | Folge |
| --- | --- | --- |
| Fortschreitende Suite | Testgrenzen (Start/Stop inklusive Cleanup) | Zähler wird bei jeder Grenze neu gestartet |
| Langsamer Einzeltest | ab 15 s Meldung `slow test` | nur Diagnose |
| Blockierter Test, Setup, Cleanup oder Klassenfixture | 120 s ohne Testgrenze (`GUI_STALL_SECONDS`, `CHESS_CI_GUI_STALL_SECONDS`) | `faulthandler` schreibt alle Thread-Stacks und beendet den Prozess |
| Überschrittenes Gruppenbudget | 600 s Gesamtzeit (`GUI_GROUP_BUDGET_SECONDS`), geprüft vor und nach jedem Test sowie am Laufende (letzter Test und letztes Cleanup) | Lauf stoppt sauber, Statistik wird vollständig ausgegeben, `evaluate_test_result` liefert Exit 1 (CI-F01: ein unvollständiger Lauf gilt nie als Erfolg, auch wenn alle ausgeführten Tests bestanden) |

Der Stillstands-Watchdog wird in `startTestRun` scharf geschaltet, also vor `setUpModule`/`setUpClass` der ersten Fixture, und in `stopTestRun` sowie per `finally` in `main()` zuverlässig abgebrochen. Regressionstests mit echter Exitcode-Prüfung (Kindprozess, `main()`): `tests/test_ci_tests.py::GuiRunnerBehaviourTests`.
| Externer Schritt-Timeout | 12 min im Workflow | letzte Instanz, darf nie vor den internen Grenzen greifen |

Der Linux-Lauf bleibt ohne Watchdog (Schritt-Timeout 20 min, Coverage 35 min), damit
die Coverage-Verlangsamung kein Limit auslöst. Fortschrittszeilen `[gui:<gruppe>] ...`
(Runtime mit Python/Tk/Tcl, Modulbeginn und -ende, kumulative Zeit, `slow test`) gehen
sofort geflusht nach stderr. Die Skip-Allowlist ist unverändert.

## Xvfb unter Linux

`gui-linux`, `gui-linux-tk9` und `coverage` laufen auf `ubuntu-24.04` (vorher
`ubuntu-latest`, im Lauf 48800118844 Ubuntu 26.04). `scripts/ci_setup_xvfb.sh` nutzt vorhandenes
`Xvfb`, `xvfb-run` und `xauth` ohne apt. Fehlt etwas, wird nur die unbeteiligte Quelle
`packages.microsoft.com` auf dem Wegwerf-Runner beiseitegelegt (protokolliert), danach
`apt-get update` und Installation aus dem signierten Ubuntu-Archiv. Keine
Signaturabschaltung, kein `|| true`.

## Soll-/Ist-Testumfang (PR #88)

`scripts/ci_tests.py` ermittelt den Soll-Umfang vor dem Lauf (`countTestCases()` der
geladenen Module bzw. Gruppe) und vergleicht ihn mit `result.testsRun`. Wurden weniger
Tests gestartet, endet der Lauf mit Exitcode 1 und der Meldung „Incomplete run“, auch ohne
Assertion-Fehler. Tests, die sich selbst überspringen (`skipTest`, `@skip`), zählen als
gelaufen; ihre Zulässigkeit regelt unverändert die Skip-Allowlist. Klassen- und
Modul-Fixture-Skips erhöhen `testsRun` nicht, werden aber über die Allowlist als
unerwartete Skips gemeldet.
