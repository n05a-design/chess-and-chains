# Paket 3.4 – Offline-Erststart mit gebündelten Ressourcen

**Datum:** 05.12.2026 · **Basis:** `main` `e1b5140` · **Version:** V.0.4.1 (unverändert)
**Auftrag:** Owner-Freigabe vom 05.12.2026, Entscheidung 5 (vorgezogene Bearbeitung von 3.4).
**Status:** IMPLEMENTED; TESTED unter Linux/Tk 8.6 mit künstlichen Ressourcen. Native macOS-/Windows-Prüfung mit echtem Stockfish: NOT TESTED.

## Problem

`ResourceManager` fand Engine und Rätselpaket nur über Umgebungsvariablen,
Einstellungen oder das Profil, auf macOS zusätzlich über einen
OneDrive-Zeiger (`external_onedrive_path`). Ein frisch installiertes Paket
hätte Stockfish und den 20k-Katalog erst nach manueller Registrierung und
manuellem Import genutzt.

## Lösung

| Baustein | Inhalt |
|---|---|
| `src/chess_and_chains/resources/bundled.py` | Tk-freie Bundle-Erkennung: Override `CHESS_AND_CHAINS_OFFLINE_BUNDLE_DIR` → PyInstaller `_MEIPASS/offline` → macOS `Contents/Resources/offline` → Programmverzeichnis `offline` → Quellstart `build/offline-bundle/<plattform>`. Pfade nur innerhalb des Bundles, Plattformschlüssel geprüft, ungültiger Override ohne stillen Rückfall. |
| `src/chess_and_chains/resources/provisioning.py` | Idempotente Erststart-Provisionierung: Stockfish mit `EvalFile`=NNUE registrieren, UCI-Bereitschaft prüfen, Binary- und NNUE-SHA-256 gegen das Bundle-Manifest vergleichen; Paket ins Profil installieren oder kompatible Revision veröffentlichen; Anzahl prüfen. |
| `ChessApp(offline_bundle=…)` / `launch()` | Hintergrundaufgabe beim Start, setzt `engine_profile_id` und aktiviert den Katalog nur, wenn der Nutzer nichts anderes gewählt hat. Probleme erscheinen in der Statuszeile (DE/EN). |
| `ResourceManager` | OneDrive-Zeiger entfernt; Bundle als Quelle für Engine und Paket. |
| `scripts/stage_offline_bundle.py` | Erzeugt das Plattform-Bundle aus den geprüften Build-Eingaben (Verifier, sichere Archivextraktion, Revalidierung, Manifest, atomarer Austausch). |

Abgedeckte Fälle: Quellstart, isolierte Umgebung, PyInstaller, macOS-Bundle,
Windows-Installation, schreibgeschütztes Installationsverzeichnis, getrennte
Profile, wiederholter Start, Verschieben/Upgrade der App, fehlende oder
manipulierte Ressourcen, explizit gewählte Fremd-Engine, eigenes Rätselpaket.
Im Produktpaket gibt es keine Mock-Schaltfläche und keinen Mock-Ersatz.

## Prüfungen (Linux, Python 3.12.3, Tk 8.6, Xvfb, künstliche Daten)

| Befehl | Ergebnis |
|---|---|
| `python3 -B scripts/ci_tests.py headless` | Exit 0 |
| `xvfb-run -a python3 -B scripts/ci_tests.py gui --group core` | Exit 0, 86 Tests (1 skip) |
| `xvfb-run -a python3 -B scripts/ci_tests.py gui --group integration` | Exit 0, 115 Tests |
| `python3 -B scripts/ci_tests.py pytest` | Exit 0, 11 Tests |
| `python3 -B -m glide_shell.selftest` / `glide_bento.selftest` | 16/16 / 16/16 |
| `check_policy.py`, `verify_glide_integration.py`, `verify_document_links.py`, `verify_starter.py` | je Exit 0 |
| `python3 -B -m unittest tests.test_offline_bundle` | 17 Tests OK |

Neue Tests: `tests/test_offline_bundle.py` (Erkennung, Pfadsicherheit,
Plattform, Integrität, Provisionierung, Idempotenz, Upgrade, Fremd-Engine,
schreibgeschütztes Bundle, Staging) und `OfflineBundleUiTests` in
`tests/test_app_integration.py`. Die Fake-Engine ist ein POSIX-Skript; auf
Windows-Runnern werden diese Fälle übersprungen.

## Offen

- NOT TESTED: echtes Stockfish-19-Bundle auf macOS arm64/x86-64 und Windows
  x64 (Staging aus den OneDrive-Ressourcen, Erststart, Bot-Partie, Analyse).
- NOT TESTED: Laufzeitnetzwerkspur beim Erststart; Startzeit beim ersten
  Katalogimport (20.000 Rätsel) auf Zielhardware.
- Linux: kein gepinntes Stockfish-Artefakt, daher kein Linux-Bundle
  (späteres Arbeitspaket, keine ungeprüften Ressourcen im Manifest).
- Einbettung in PyInstaller/DMG/Inno Setup folgt mit Paket 4.1.

## Folgeprüfung der Integration

Zwei Fälle wurden auf dem zusammengeführten Stand reproduziert. Das Ende
der Hintergrundaufgabe überschrieb währenddessen geänderte Auswahlwerte.
Eine nach bestätigter UCI-Bereitschaft beschädigte NNUE wurde beim nächsten
Start zunächst als bereit behandelt. Die Abschlussroutine übernimmt
Bundlevorgaben jetzt nur bei unveränderter Auswahl. Engine und NNUE werden
bei jedem Start im Hintergrund vor Verwendung neu gegen das Manifest geprüft.

Die zwei zusätzlichen Regressionstests und die übrigen gezielten Offline-
und GUI-Bundle-Tests liefen auf macOS arm64 mit Python 3.14.5 und Tk 9
(`python3 -B -m unittest -v tests.test_offline_bundle tests.test_app_integration.OfflineBundleUiTests`).
25 Tests bestanden, Exitcode 0. Die Korrektur und die Nachprüfung wurden
mit KI-Unterstützung durchgeführt.
