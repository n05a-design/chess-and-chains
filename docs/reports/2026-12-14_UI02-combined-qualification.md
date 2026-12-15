# UI02 – Gemeinsame lokale Windows-Qualifikation

Stand 14.12.2026. Parent `f360c0bddbcfc381507d7cdfc156cd0723407d00`, gemeinsamer Ausgangsstand `31f2bb246f14167de2e61f2e3bee40356e210a33`. AI-unterstützte Änderung; menschliche Prüfung erforderlich.

Die qualifizierte UCI-Testfixture und die separat qualifizierte Brettansicht wurden ohne Änderung ihrer geprüften Quellpatches konsolidiert. Die vorherigen Berichte bleiben erhalten: [Brettfokus](2026-12-14_UI02-board-focus.md), [UCI](2026-12-14_UI02-uci-windows-qualification.md). Der Größenvergleich stammt aus der separaten Brettqualifikation; keine erneute native Geometriemessung in diesem Lauf.

Board-Patch SHA-256: `9dbdefc585d49deb67d1575ec334503d605388177aac0e86172c35dc64276348`. UCI-Patch SHA-256: `abd1e5c714f994cd00b66d0b276af84d76008ad736661b4ef13d3e5f659c75d5`.

Python 3.14.7, Windows-11-10.0.26300-SP0. Coverage 82% (verbindliche Grenze 78 %). Tatsächliche Suite-Zusammenfassungen:

- `pytest`: ============================= 11 passed in 0.51s ==============================
- `headless`: Ran 726 tests in 110.601s; OK
- `gui-shell`: Ran 124 tests in 172.250s; OK
- `gui-workflows`: Ran 118 tests in 78.440s; OK
- `gui-integration`: Ran 123 tests in 73.798s; OK (skipped=1)
- `shell-selftest`: Glide Shell 0.18.0: 16/16 checks passed
- `bento-selftest`: Bento-Selbsttest: 16/16 Prüfungen bestanden.

| Prüfschritt | Exitcode | Dauer (s) |
|---|---:|---:|
| `tools` | 0 | 0.236 |
| `probe-10` | 0 | 0.594 |
| `foundation` | 0 | 0.377 |
| `document-links` | 0 | 2.086 |
| `framework` | 0 | 2.313 |
| `brand` | 0 | 5.192 |
| `inventory` | 0 | 1.796 |
| `ruff` | 0 | 0.098 |
| `mypy` | 0 | 0.865 |
| `policy` | 0 | 0.129 |
| `offline` | 0 | 0.293 |
| `pytest` | 0 | 0.800 |
| `headless` | 0 | 111.538 |
| `gui-shell` | 0 | 173.343 |
| `gui-workflows` | 0 | 79.513 |
| `gui-integration` | 0 | 74.846 |
| `shell-selftest` | 0 | 0.599 |
| `bento-selftest` | 0 | 0.920 |
| `coverage-combine` | 0 | 0.367 |
| `coverage-xml` | 0 | 1.674 |
| `coverage-html` | 0 | 3.148 |
| `coverage-floor` | 0 | 1.348 |

Abschließende Dokumentations- und Foundation-Prüfung zusätzlich in der lokalen RESULTS.json. Kein Nachweis einer macOS-Abnahme, Owner-Designfreigabe, Installer-/Vertriebsfreigabe, GitHub-CI oder OneDrive-Cloud-Verifikation. Framework-Pin E07B unverändert. Kein Commit oder Push durch dieses Skript.
