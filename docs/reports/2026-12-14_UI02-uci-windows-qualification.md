# UI02 – UCI-Testfixture und Windows-Vollqualifikation

Stand 14.12.2026. Ausgangscommit `31f2bb246f14167de2e61f2e3bee40356e210a33`. SHA-256 des qualifizierten Quellpatches: `abd1e5c714f994cd00b66d0b276af84d76008ad736661b4ef13d3e5f659c75d5`.

## Änderung und Nachweis

Nur `tests/test_engine_adapter_contract.py` geändert: Windows-Venv-Redirector beim Start der stdlib-Testfixture durch direkten Basisinterpreter ersetzt. Die vorherige Gegenprobe ergab 10/10 Fehler mit Venv-Launcher und 10/10 Erfolge mit Basisinterpreter. Produktadapter, reale Engine-Registrierung, Protokollgrenzen und Fehlerbehandlung bleiben unverändert. AI-unterstützte Änderung; menschliche Prüfung erforderlich.

Native Windows-Prüfung mit Python 3.14.7 und Tk 9.0. Übermitteltes Terminalprotokoll und lokal geprüfte RESULTS.json, Patch und Prüflogs. Kein neuer Lauf auf dem Agentensystem. 726 Headless, 124 Shell-GUI, 118 Workflow-GUI, 122 Integration-GUI und 11 pytest bestanden: 1101 von 1102 inventarisierten Produkt-Tests, ein erwarteter macOS-Aqua-Skip. Zusätzliche UCI-Gegenprobe 10/10 und Engine-Vertragstests 21/21 nicht doppelt gezählt. Shell 0.18.0 und Bento 0.9.1 jeweils 16/16. Branch-/Statement-Coverage laut Bericht gerundet 82 %, Mindestanforderung 78 %. XML- und HTML-Berichte lokal vorhanden.

| Prüfschritt | Exitcode | Sekunden |
|---|---:|---:|
| `tools` | 0 | 0.250 |
| `probe-10` | 0 | 0.540 |
| `engine-contract` | 0 | 0.462 |
| `foundation` | 0 | 0.521 |
| `document-links` | 0 | 2.613 |
| `framework` | 0 | 2.425 |
| `brand` | 0 | 5.203 |
| `inventory` | 0 | 1.837 |
| `ruff` | 0 | 0.116 |
| `mypy` | 0 | 0.872 |
| `policy` | 0 | 0.131 |
| `offline` | 0 | 0.344 |
| `pytest` | 0 | 0.808 |
| `headless` | 0 | 129.385 |
| `gui-shell` | 0 | 177.922 |
| `gui-workflows` | 0 | 83.515 |
| `gui-integration` | 0 | 77.795 |
| `shell-selftest` | 0 | 0.612 |
| `bento-selftest` | 0 | 0.933 |
| `coverage-combine` | 0 | 0.379 |
| `coverage-xml` | 0 | 1.667 |
| `coverage-html` | 0 | 3.244 |
| `coverage-floor` | 0 | 1.351 |

## Grenzen und Fortsetzung

Nur dieser Quellpatch wurde qualifiziert; die neue Brettfokus-Änderung ist separat. Kein neuer Framework-Pin, keine native macOS-Abnahme, kein Installer-/Vertriebsnachweis, keine unabhängige OneDrive-Cloud-Verifikation. Kein Push oder Merge durch dieses Sicherungsskript. Die Entwicklungs-Mock-Prozesskette bleibt ein separates Prüfthema. Nach Review und autorisierter Veröffentlichung CI für den konkreten neuen Commit nachweisen. Den Brettfokus-Kandidaten nach dessen eigener Geometrie- und Interaktionsprüfung kontrolliert integrieren und den Gesamtstand erneut prüfen.
