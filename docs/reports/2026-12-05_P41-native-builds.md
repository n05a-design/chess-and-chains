# P4.1 – Native Builds (PyInstaller, Inno Setup, DMG)

**Stand 05.12.2026 · V.0.4.1 · Branch `claude/p41-native-packaging` · Basis `main` e1b5140.** Owner-Entscheidung 3 (PyInstaller + Inno Setup + DMG) und 5 (parallel zu Paket 3.4).

## Ergebnis

| Bereich | Status |
| --- | --- |
| Build-Skript `packaging/build_native.py` (macOS, Windows, Linux-Entwicklung) | IMPLEMENTED |
| Paketdatenprüfung (104 Dateien hashgleich) und eingefrorener Smoke mit isoliertem Profil | IMPLEMENTED, Linux geprüft |
| Offline-Bundle-Einbettung und `--offline-check` im eingefrorenen Paket | Linux mit Fixture-Bundle geprüft (Kombination mit PR #49) |
| Inno-Setup-Skript, DMG-Erzeugung | IMPLEMENTED, auf Windows/macOS erst in der CI bzw. Owner-Abnahme ausgeführt |
| Workflow `native-builds.yml` (macOS arm64, Windows x64, nur Quittungen) | IMPLEMENTED, Ergebnis in der PR-CI |
| Native GUI-Abnahme, Installation/Upgrade/Deinstallation | NOT TESTED (Owner-Abnahme) |
| Signierung, Notarisierung, Universal-Build, Veröffentlichung | BLOCKED (getrennte Owner-Gates) |
| Rechtsprüfung Stockfish/NNUE | BLOCKED (menschliche Fachprüfung) |

## Ausgeführte Prüfungen (Linux x86-64, Python 3.12.3, Tk 8.6.14, künstliche Daten)

| Befehl | Ergebnis |
| --- | --- |
| `pip install -r packaging/native-build-requirements.txt` in eigener venv | PyInstaller 6.22.3, hooks-contrib 2026.10 |
| `build_native.py <out>` | Exit 0; 104 Paketdatendateien hashgleich; `--headless-check` Exit 0; `.tar.gz` und Quittung |
| eingefrorene App unter `xvfb-run`, frisches Profil, 25 s | kein Traceback, Profil angelegt |
| `build_native.py <out> --offline-bundle <fixture> --require-offline` auf `main` + PR #49 | Exit 0; `--offline-check`: Engine `ready`, Katalog vollständig, Profil unberührt |
| eingefrorene App mit Bundle, frisches Profil, `xvfb-run` | 1 Engineprofil registriert, `lichess-core-20k` installiert |
| `tests/test_native_packaging.py` | 11 OK |

Der erste Lauf zeigte, dass `--collect-data` ohne `PYTHONPATH=src` still nichts sammelt (`--headless-check` blieb trotzdem grün). Deshalb setzt das Skript den Pfad und prüft alle Paketdaten selbst, bevor verpackt wird.

## Bekannte Grenzen

- Windows-`--windowed`-Programme haben kein stdout: die Quittung enthält dort nur Exitcodes, nicht den JSON-Bericht von `--offline-check`.
- Mit Bundle setzt das Skript `--offline-check` voraus (PR #49). Bis zu dessen Merge sind nur Entwicklungsbuilds auf `main` möglich.
- macOS-Builds sind arm64 (P1). Intel (P3) braucht einen eigenen Build oder einen nachgewiesenen Universal-Build mit Universal-Python und -Tk.
- Linux hat kein gepinntes Stockfish und daher kein Produktbundle (späteres Paket).

## Nächste Schritte

1. PR-CI für macOS-DMG und Windows-Installer grün bekommen.
2. Nach Merge von PR #49: Produktkandidat auf dem Owner-Mac mit dem echten Bundle (`stage_offline_bundle.py` → `build_native.py --require-offline`) für die Owner-Abnahme.
3. Windows-Installer in der Windows-Sandbox (Vorlage `packaging/windows/offline-acceptance.wsb.example`) installieren, upgraden, deinstallieren.
