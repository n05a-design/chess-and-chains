# V.0.5.0 – CI-Stabilisierung, Xvfb und GUI-Gruppen (2026-12-11)

## Ausgangslage (aus dem Owner-Auftrag übernommen, nicht neu ausgeführt)

Main `6ac980ddacdbd6a31194386e8bb72ca502cae6c2`, Lauf `48800118844`, Versuch 2: 23 SUCCESS / 3 FAILURE, `Checks gate` rot.
Git-Tree von PR #85 und Main identisch (`75c526dff4c36d0d15f8f1ec09e96374ff1a1c37`).

| Fehler | Befund |
| --- | --- |
| Linux-Xvfb | `apt-get update` Exit 100: `packages.microsoft.com/ubuntu/26.04` 403; Tests nicht gestartet |
| Windows-GUI Versuch 1 | Abbruch nach 270 s in `test_spacing_design_compliance` (`root.update()`) |
| Windows-GUI Versuch 2 | Abbruch nach 270 s in `test_d112_radius_tokens…` (`apply_appearance`) |
| Vergleich PR #85 | 141 Tests in 138,2 s grün, gleicher Quellbestand |

Einordnung: kumulative Laufzeitüberschreitung der Gruppe `core` bei schwankenden Runnern (Abbruchstellen verschieden, Quellbestand identisch). Ein Deadlock ist nicht ausgeschlossen, wird aber nun durch den Stillstands-Watchdog mit Stacks sichtbar.

## Korrektur

Siehe [CI_GUI_TEST_ARCHITECTURE.md](../development/CI_GUI_TEST_ARCHITECTURE.md): Xvfb-Skript und `ubuntu-24.04`, Gruppen `shell`/`workflows`/`integration`, Fortschritts-Watchdog, Diagnose, 18 Regressionstests in `tests/test_ci_tests.py`.

## Lokale Messung (Windows 11, Python 3.14.7, Tk 9.0.4, 2026-12-11)

| Gruppe | vorher | nachher |
| --- | --- | --- |
| core / integration | 86,6 s (141 Tests) / 85,6 s (134 Tests) | – |
| shell / workflows / integration | – | 46,6 s (57) / 45,2 s (97) / 75,3 s (121) |

Ein schneller lokaler Rechner ersetzt keinen Nachweis für GitHub-Runner; maßgeblich ist die neue GitHub-CI.

## Befunde und offene Punkte

- Lokal rot, nicht CI-relevant: `test_home_cards_keep_titles_daily_puzzle_and_device_status` und `test_home_hero_uses_live_position_and_safe_bot_setup` schlagen auf diesem PC vor und nach der Änderung fehl (Engine-Status „Prüfung …“ statt „Fehlt“, Folgefehler WinError 32 an `.profile-lock.sqlite3`). Ursache vermutlich Maschinenzustand (vorhandene Engine-Bereitstellung); Test-Isolation gesondert prüfen.
- Python 3.11 ist auf diesem PC nicht installiert; die Gegenprobe lief unter 3.14/Tk 9.0.4. Tk 8.6/3.11 bleibt der GitHub-CI überlassen.
- Linux-Xvfb-Korrektur ist lokal nicht ausführbar (Windows); Nachweis erst durch die GitHub-CI.
