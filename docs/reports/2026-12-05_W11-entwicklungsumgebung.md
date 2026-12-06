# W11 – Agentenunabhängige Entwicklungsumgebung (05.12.2026)

**Status:** IMPLEMENTED; Container-Prüfung TESTED (Linux/Tk 8.6, künstliche
Daten). macOS- und Windows-Einrichtung auf echten Rechnern: NOT TESTED.

## Umfang

- Kanonische Anleitung [Entwicklungsumgebung](../development/DEVELOPMENT_SETUP.md)
  für macOS (Priorität 1) und Windows.
- `scripts/dev_environment.py check|setup`: Diagnose und `.venv` mit
  `pip install -e .[dev]`; verweigert Klone in OneDrive, iCloud Drive,
  Dropbox und Google Drive (Ausnahme nur mit `--allow-cloud-path`).
- `pyproject.toml`: Extra `dev = ["pytest>=8.4,<10"]`, identisch mit dem
  CI-Pin; `tests/test_dev_environment.py` hält beide synchron und prüft die
  Sync-Ordner-Erkennung.
- Einstieg, AGENTS, Copilot-Anweisungen, CONTRIBUTING, READMEs, Handover,
  Abnahmeplan, Roadmap und Work Packages auf `main` `d82ef33` (nach PR #54)
  gebracht. Der persönliche Windows-Pfad in CONTRIBUTING wurde entfernt.

## Prüfung

Basis `d82ef33` plus Arbeitsdiff, Ubuntu 24.04-Container, Python 3.12.3,
Tk 8.6, Xvfb. Umgebung mit `python3.12 scripts/dev_environment.py setup`
angelegt (pytest 9.2.0), alle Läufe mit `.venv/bin/python`,
`PYTHONPATH=src`, `PYTHONWARNINGS=error::ResourceWarning`.

| Befehl | Exit | Ergebnis |
| --- | --- | --- |
| `scripts/dev_environment.py setup` | 0 | 0 Fehler, 0 Warnungen |
| `setup` in einem Worktree unter `/tmp/OneDrive-Persönlich/…` | 2 | Abbruch wie vorgesehen |
| `scripts/verify_starter.py` | 0 | PASS |
| `scripts/verify_glide_integration.py` | 0 | E07-B konform |
| `scripts/verify_document_links.py` | 0 | PASS |
| `scripts/ci_tests.py inventory` | 0 | alle Module zugeordnet |
| `scripts/ci_tests.py pytest` | 0 | 11 passed |
| `scripts/ci_tests.py headless` | 0 | 468 Tests OK |
| `xvfb-run -a … gui --group core` | 0 | 86 Tests OK, 1 zugelassener Skip (SVG in Tk 8.6) |
| `xvfb-run -a … gui --group integration` | 0 | 115 Tests OK |
| `glide_shell.selftest`, `glide_bento.selftest` | 0 | je 16/16 |
| `scripts/build_brand_assets.py --check` | 0 | 41 Ausgaben stimmen |
| `scripts/check_policy.py`, `scripts/verify_python_offline.py` | 0 | PASS |

## Offen

1. Einrichtung nach Anleitung auf dem Mac des Inhabers
   (`~/Developer/chess-and-chains-abnahme`) und auf Windows ausführen und
   Ergebnis von `check` festhalten.
2. Q-025 (Ablage und Aufräumen alter OneDrive-Checkouts) bleibt Owner-Entscheidung.
3. Produktbuild und native Installer-Abnahme mit dem integrierten Offline-Erststart bleiben eigene Prüfungen.


## Folgeprüfung am 06.12.2026

Auf macOS arm64 mit Python 3.14.5 und Tk 9.0 bestanden `check`, `setup`
in einer separaten virtuellen Umgebung und ein erneutes `check` mit Exitcode 0.
Der Import zeigte auf den Prüfcheckout. Die neun Tests aus
`tests.test_dev_environment` bestanden mit Exitcode 0. Die Windows-Matrix
führt `setup` mit Python 3.14 in einem Runner-Temp-Verzeichnis aus. Die
gleichzeitigen Einträge zum integrierten Offline-Erststart wurden in
Changelog, Agentenübergabe und Berichtsindex erhalten. Q-025 bleibt offen.
