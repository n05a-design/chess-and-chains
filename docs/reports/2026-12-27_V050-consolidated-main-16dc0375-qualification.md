# V.0.5.0 – Konsolidierter Main (`16dc0375`) & macOS-arm64-Offline-Paketqualifikation

**Datum:** 27.12.2026  
**Repository:** `https://github.com/n05a-design/chess-and-chains`  
**Qualifizierter Bau-Commit (`main`):** `16dc03750d82465a297503ef8081986f79dbceb4` (Tree `b1b7caacfa5b3f2a2e810f3ae05b85e8eb5b570a`)  
**Vorgänger-Recovery-Basis (erhalten):** `e33fe393682ad8c68fe8269daa67bdf98c6fe3aa` (PR #109)  
**Etappe-B-Merge:** `5f278e3347c19762e2104ab14ef925613998da41` (PR #110)  
**Projektversion:** `V.0.4.1` (unverändert; kein Technical Freeze, keine öffentliche Freigabe)  
**Aktiver Glide-Pin:** Glide `1.4.4` (`e0ab6d03654093aa9934b214d33f8500b9125f95`), Shell `0.24.1`, Bento `0.12.0`, System `V1.141.43`, Checkpoint `93c5cccf56c69cf0a5bd62692c0d57c1dd23e16766f86de4f9da68c1bfa50503`

> **Hinweis zur Bau- und Dokumentations-Trennung:** Alle nativen macOS-arm64-Prüfungen und das offizielle interne macOS-arm64-Offline-DMG (`ChessAndChains-0.4.1-macos-arm64-offline.dmg`) wurden exakt auf dem unveränderten Commit `16dc03750d82465a297503ef8081986f79dbceb4` erstellt und verifiziert. Dieser Bericht und die SSOT-Fortschreibung werden in einem separaten reinen Dokumentations-PR nachgeführt und verändern den Bau-Commit `16dc0375` nicht.

---

## 1. Remote-CI-Übersicht (CC13)

| Gegenstand | Lauf / Ref | Ergebnis | Details |
|---|---|---|---|
| **PR #109 Checks (`e33fe393`)** | [`52158390442`](https://github.com/n05a-design/chess-and-chains/actions/runs/52158390442) (Attempt 4) | **PASS (34/34)** | Alle Linux-Packaging-, Coverage-, Windows-, macOS-`py3.11`/`py3.14`-Jobs sowie `Checks gate` SUCCESS |
| **PR #109 Native Builds (`e33fe393`)** | [`52158390443`](https://github.com/n05a-design/chess-and-chains/actions/runs/52158390443) | **PASS (2/2)** | `Internal build (Windows x64 Inno Setup)` + `Internal build (macOS arm64 DMG)` |
| **PR #110 Checks (Etappe B)** | [`52136877582`](https://github.com/n05a-design/chess-and-chains/actions/runs/52136877582) (Attempt 4) | **PASS (34/34)** | Etappe-B-Foundation auf Shell `0.24.1` / Bento `0.12.0` |
| **Historischer `main` `5f278e33`** | [`52161970697`](https://github.com/n05a-design/chess-and-chains/actions/runs/52161970697) | **FAIL (historisch)** | Bekannter Einstellungsfokus-Test unter Python 3.11 vor Merge von PR #109 (CC11) |
| **Konsolidierter `main` (`16dc0375`)** | [`52173431526`](https://github.com/n05a-design/chess-and-chains/actions/runs/52173431526) (Attempt 1) | **PARTIAL (29/33 `success`, 0 Fehler)** | 29 Jobs `success` (inkl. `macos-latest py3.14 shell`), 3 `macos-latest py3.11`-Jobs wegen Runner-Kapazität mit `steps_count: 0` abgebrochen, 1 Job `queued` |

---

## 2. Lokale Statik-, Selftest-, Headless- und GUI-Qualifikation auf `16dc0375` (CC14)

Umgebung: Apple M2 (`arm64`), macOS `27.3.1` (`Build 26C91`), Framework Python `3.14.5`, Aqua Tcl/Tk `9.0.3`.

| Prüfung | Ergebnis | Nachweis |
|---|---|---|
| `verify_starter.py`, `verify_glide_integration.py`, `verify_document_links.py`, `build_brand_assets.py --check`, `check_policy.py`, `verify_python_offline.py` | **PASS** | E07-B konform (Shell `0.24.1`, Bento `0.12.0`, 113 Host-Module), 42 Brand-Assets OK, 0 Socket-Events |
| `ruff check .` & `mypy` | **PASS** | 0 Befunde / 38 Quelldateien OK |
| `glide_shell.selftest` (normal & `-O`), `glide_bento.selftest` | **PASS** | `16/16`, `16/16`, `16/16` (Manifest `e0ab6d036540`) |
| Skill-Paare (`.agents/skills` vs. `.claude/skills`) | **PASS** | `diff -qr` ohne Abweichung (9 Dateipaare inkl. `design-richtlinien`-Begleitdateien) |
| `ci_tests.py headless` & `ci_tests.py pytest` | **PASS** | `744/744` (`47.27s`) + `11/11` (`0.27s`) |
| `ci_tests.py gui --group shell` / `workflows` / `integration` | **PASS** | `129/129` (`328.8s`) + `118/118` (`117.9s`) + `123/123` (`61.4s`) = **1.125/1.125 Tests** |
| `scripts/probe_macos_file_dialogs.py` | **PASS** | `NSOpenPanel` + `NSSavePanel` unter Aqua Tk `9.0.3` OK |
| Gezielte CC11- & CC12-Wiederholung auf `16dc0375` | **PASS** | CC11 `10/10`, CC12 `10/10` |
| `scripts/probe_native_shutdown.py --runs 3` (echtes Stockfish-19/NNUE/20k-Bundle) | **PASS** | `3/3` Läufe Exit `0`, `integrity ok`, `remaining []`, `0` verbliebene Engine-Prozesse |
| Etappe-B-UI-/PQ09-/Canvas-Probe + 4 Retina-PNGs | **PASS** | PQ09-Filter bei Sprachwechsel erhalten (`5`), `openings`/`endgames` gemountet, `860×700` `square_size=46.0`, Settings-Preview/Close-Revert, About/License-Seiten OK |

---

## 3. Offizielles macOS-arm64-Offline-DMG aus `16dc0375` (CC15–CC17)

| Eigenschaft | Wert |
|---|---|
| **Artefakt** | `ChessAndChains-0.4.1-macos-arm64-offline.dmg` (`189.791.412` Bytes) |
| **SHA-256** | `e86352ae866d64003b246185e3eab0a5e88d76a76e06dc043eecb7c31ff272c5` |
| **Source-Commit / Tree** | `16dc03750d82465a297503ef8081986f79dbceb4` / `b1b7caacfa5b3f2a2e810f3ae05b85e8eb5b570a` (`dirty: false`) |
| **Framework-Pin im Receipt** | `glide_shell: 0.24.1`, `glide_bento: 0.12.0` |
| **Offline-Bundle** | Stockfish `19` (`8eed6112…`), NNUE (`1a298aa5…`), `lichess-core-20k` (`2ebc99d8…`, `20.000` Rätsel) |
| **Lizenz-Provenienz** | `Python-LICENSE.txt` (`python:sysconfig-stdlib`), `Tcl-license.terms` (`tcl:framework`, `c0a69a2b…`), `Tk-license.terms` (`tk:framework`, `2cde822b…`, getrennt!), `PyInstaller-COPYING.txt`, `ChessAndChains-LICENSE`, `ChessAndChains-THIRD_PARTY_NOTICES.md` |
| **DMG-Mount / Install / Deinstall** | `hdiutil verify` VALID, Mount + `ditto`-Installation in isoliertes Verzeichnis + Entfernen bei Erhalt der Profildaten (`UNINSTALL_APP_REMOVED=OK`, `PROFILE_DATA_PRESERVED=OK`) |
| **CLI & Runtime-Proben** | `--version`, `--headless-check`, `--offline-check` Exit `0`; isolierter Erststart (`12.529s`) + `SIGTERM` Exit `0`; isolierter Neustart (`4.135s`) + `SIGTERM` Exit `0`; Schema `15`, `integrity_check = ok`, `0` Stockfish-Reste |
| **Netzgetrennter OS-Lauf** | **BLOCKED / UNVERIFIED** (Host-Netzwerk darf nicht verändert werden) |

---

## 4. Windows-x64-Folgeauftrag & Offene Gates

- **Windows x64 (`ChessAndChains-0.4.1-windows-x64-offline.exe`):** Auf diesem macOS-Host nicht baubar (`N/A`); ein eigenständig ausführbarer Übergabeauftrag sowie die aktualisierten 22-Szenarien-Owner-Checklisten liegen im OneDrive-Übergabeordner `.integration-handover/V0.5.0-Consolidated-16dc0375/`.
- **Offene Gates:** Windows-x64-Build & -Qualifikation auf `16dc0375`, persönliche 22-Szenarien-Abnahme auf Windows und macOS, netzgetrennter OS-Lauf, Stockfish-/NNUE-Rechtsprüfung ([ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md)), Code-Signierung/Notarisierung ([ADR-006](../decisions/ADR-006_DISTRIBUTION.md)), D2B-Reconciliation und separate Owner-Freigabe für den V.0.5.0 Technical Freeze.
