# Chess & Chains – V.0.5.0 Packaging Hardening & macOS-arm64-Qualifikation (CC09/CC10)

**Datum:** 2026-12-27 · **Autor:** KI-unterstützt (macOS-Packaging, QA & Konsolidierung) · **Ausgangs-Main:** `8b4a0a12abad98a18edeb70948429ead082602c2` (PR #108 gemergt) · **Projektversion:** `V.0.4.1` (kein Versionssprung, kein Technical Freeze, kein öffentliches Release)  
**Aktiver Glide-Pin (unverändert, keine Migration):** Glide `1.4.1`, Shell `0.23.2`, Bento `0.11.0`, Systemregister `V1.141.21`, Checkpoint `c4f322ae26da1d21b410c47d52525995ed097c2180b85c2d8c5e2cf5adadb4dd`

---

## 1. Gesamtergebnis & Entscheidungen

Nach der Owner-Entscheidung für **Option A** wurde die Laufzeit-Lizenzermittlung (`packaging/license_notices.py`) nachhaltig gehärtet, die dabei gefundene **Tcl/Tk-Verwechslung** auf macOS behoben, Herkunft/SHA-256 im Build-Receipt ergänzt (`packaging/build_native.py`) und der native D110-Shutdown-Harness (`scripts/probe_native_shutdown.py`) in einem getrennten Commit auf isolierte Betriebssystemprozesse umgestellt.

| Bereich | Status | Kernnachweis |
| --- | --- | --- |
| CC09 · Python-Lizenzermittlung | **PASS** | `sysconfig.get_path("stdlib")`, versionsunabhängiges `lib/pythonX.Y/LICENSE(.txt)`, `base_prefix`, Framework-HTML-Doku, Homebrew-Formel, Linux-Doku, Fail-Closed-Inhaltsprüfung + Provenienz im Receipt (`d8d1b65`) |
| CC09 · Tcl/Tk-Lizenzzuordnung | **PASS** | **Neuer konkreter Fehler behoben:** `base.rglob("license.terms")` hatte auf macOS `Tcl.framework` alphabetisch vor `Tk.framework` gewählt; `Tk-license.terms` erhält jetzt wieder die echte Tk-Lizenz (inkl. Apple-Inc.-Copyright & DFARs `252.227-7013`) |
| CC09 · Regressionstests | **PASS** | `tests/test_native_packaging.py`: **25/25** (alle 8 geforderten Positiv-/Negativfälle + Tcl/Tk-Unterscheidung + Receipt-Provenienz) |
| CC09 · Nativer Mac-Diagnosebuild v2 (`aae931b`) | **PASS** | `189.759.512` Bytes, SHA-256 `28049c1240002efbd9e7f301baf55db2025787f09c73ddb39c6f865417015d07`, `173` Dateien, `hdiutil verify: VALID`, `tcl_tk_distinct: true`, Erststart `14,215 s`, Neustart `4,196 s`, Schema 15 `ok`/`fk: []`, `SIGTERM` Exit `0`, 0 Stockfish-Restprozesse |
| CC10 · `scripts/probe_native_shutdown.py` | **PASS** | Separater Commit `aae931b`: Cancel- & Restart-Phase in isolierten Kindprozessen; **3/3 Exit `0`** unter macOS Aqua Tk `9.0.3` (`cancel` `61,97–70,27 ms`, `restart` `101,65–122,55 ms`, `remaining []`, `integrity ok`) |
| CC10 · Performance (`perf-ui.json`) | **PASS** (dokumentiert) | Einzelner `loop_stalls_over_100ms: 1` (`441,9–470,3 ms`) auf Aqua Tk `9.0.3` bei `p50=1,5 ms` / `p95=5,4 ms` kalt; keine spekulative Optimierung |
| CC10 · Lokalisierung (`bishopEndgame`) | **PARTIAL** (Backlog) | `Translator.puzzle_theme_label` (`i18n/catalog.py:2247`) übersetzt 10 Kernthemen und fällt sonst auf `puzzle.theme_custom` (`Kennung: {theme}` / `Tag: {theme}`) zurück |
| Vorherige Mac-Nachweise (`a9c1b026`) | **PASS** (erhalten) | `1.114/1.114` Tests (`0` Skips), `12/12` Statik/Selbsttests, `11/11` Produktproben (PQ09.1–PQ09.3, PR #108, Canvas `860×700`), `176/176` WCAG `view_title`, `8/8` Retina-PNGs, **`verify_integration_gate.py` Schema 8 PASS**, `19/19` Mac-Übergabe-SHA-256 OK |
| Q-025 & D2B-Altbestand (`~/Developer/chess-and-chains/`) | **PASS** (gesichert) | ADR-009-Backup `OneDrive/Github/Sicherungen/Chess-and-Chains/D2B-Reconciliation-2026-12-27/` (**5/5 SHA-256 OK**, Bundle verifiziert); Arbeitsbaum (`cef0dca4`, 12 Änderungen + ungetrackter D2B-Bericht) **unverändert erhalten** |
| Gemeinsames Windows-/macOS-Produktpaar | **BLOCKED** (bis PR-Merge) | Bisheriges Windows-`.exe` (`a9c1b026`) & lokaler Mac-Diagnose-DMG (`aae931b`) sind historische/diagnostische Nachweise; nach Merge beide offiziell aus neuem gemeinsamen Commit neu bauen |
| Persönliche Abnahme, Rechtsprüfung, Release | **OPEN** | Getrennte 22-Szenarien-Checklisten (`NOT TESTED`), GPLv3/NNUE-Prüfung, Signierung/Notarisierung, ADR-006 |

---

## 2. Geprüfter Packaging-Diff & Fehlerursachen (CC09)

- **Ausgangs-SHA (`main`):** `8b4a0a12abad98a18edeb70948429ead082602c2`
- **Verworfener lokaler Diagnose-Vorlauf:** `d86e58bd132e720bc26cedffd3b44283469dc089` (`fix/macos-python-license-notice`, unverändert lokal als Diagnose-Historie belassen, **nicht** direkt übernommen)
- **Qualifizierter PR-Branch:** `fix/packaging-runtime-license-discovery` (separater sauberer Worktree `~/Developer/cc-packaging-hardening/`)
  - **Commit 1 (`d8d1b65b1e268b7153dbe578db48161d1697d771`):** `fix(packaging): robust runtime license discovery across supported Python installations`
  - **Commit 2 (`aae931b10d4208c7d7254c9668d1ddad7009c7ce`):** `fix(qa): run native shutdown probe phases in isolated OS processes for Aqua Tk 9`

### Zwei konkret behobene Fehler
1. **Python-Lizenzpfad (macOS Python.org & Homebrew):** `packaging/license_notices.py` prüfte nur `base / "LICENSE.txt"`, `Resources/English.lproj/Documentation/license.html` und `/usr/share/doc/pythonX.Y/copyright`. Seit der Python-`3.14.5`-Neuinstallation auf dem Mac (`24.12.2026`) ist `Resources/English.lproj/` leer, während die echte PSF-Lizenz unter `lib/python3.14/LICENSE.txt` (`b0e25a78...`) liegt. Außerdem fehlten `sysconfig.get_path("stdlib")` und der Homebrew-Formelpfad (`<formula>/<ver>/LICENSE`).
2. **Tcl-überschreibt-Tk-Fehler (`license.terms`):** `_framework_license(framework)` begann bisher mit `*sorted(base.rglob("license.terms"))`. Auf macOS sortiert `Tcl.framework/.../license.terms` (`c0a69a2b...`) alphabetisch **vor** `Tk.framework/.../license.terms` (`2cde822b...`, enthält Apple Inc. Copyright und DFARs `252.227-7013`). Dadurch bekamen bisher beide Dateien (`Tcl-license.terms` und `Tk-license.terms`) fälschlich den Tcl-Text.

### Unterstützte, gezielte Suchreihenfolge (ohne breite Dateisystemscans)
- **Python:** `base_prefix/LICENSE(.txt)` → `sysconfig.get_path("stdlib")/LICENSE(.txt)` → `base_prefix/lib/pythonX.Y/LICENSE(.txt)` & `base_prefix/Lib/LICENSE.txt` → macOS Framework HTML-Doku → Homebrew-Cellar-Formelwurzel (nur bei `Frameworks/Python.framework/Versions/<ver>`) → Linux `/usr/share/doc/(lib)pythonX.Y/copyright`, `base_prefix/share/doc/...`, `base_prefix/share/licenses/python/LICENSE`.
- **Tcl / Tk:** Framework-Bundles (`Tcl.framework` / `Tk.framework`) → komponentenbezogenes Laufzeit-`library`-Verzeichnis → `base_prefix/{tcl,Lib,lib}/{tcl,tk}*` → Linux `/usr/share/tcltk`, `/usr/lib`, `/usr/share/doc` → gemeinsamer Tcl/Tk-Root-Fallback (`base_prefix/tcl/license.terms`, Homebrew `tcl-tk/license.terms`) erst zuletzt.
- **Fail-Closed-Validierung:** Dateien unter 100 Bytes, leere Dateien oder fremde Texte ohne Komponenten- und Lizenzschlüsselwörter werden abgelehnt; fehlt ein gültiger Lizenztext, bricht der Build mit `FileNotFoundError` und Angabe der geprüften logischen Herkunftskategorien (ohne Benutzerpfade zu leaken) ab.
- **Receipt-Erweiterung:** `build_receipt()` ergänzt `license_notices_provenance` (Schema `1`, abwärtskompatibel) mit `origin`, `source_filename` und `sha256` für jeden kopierten Eintrag.

---

## 3. Verifiziertes Lizenzmanifest (Diagnosebuild v2, `aae931b`)

| Datei im Paket (`Contents/Resources/licenses/`) | Herkunft (`origin`) | SHA-256 |
| --- | --- | --- |
| `Python-LICENSE.txt` | `python:sysconfig-stdlib` | `b0e25a78cffb43f4d92de8b61ccfa1f1f98ecbc22330b54b5251e7b6ba010231` |
| `Tcl-license.terms` | `tcl:framework` | `c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16` |
| `Tk-license.terms` | `tk:framework` | `2cde822b93ca16ae535c954b7dfe658b4ad10df2a193628d1b358f1765e8b198` |
| `PyInstaller-COPYING.txt` | `pyinstaller:dist-info` | `0598064c7d2718e38d7914a7d08343b2fa008e3bea9ebba2aa7a6ffa5900dd64` |
| `ChessAndChains-LICENSE` | `project:root` | `fab3dd6bdab226f1c08630b1dd917e11fcb4ec5e1e020e2c16f83a0a13863e85` |
| `ChessAndChains-THIRD_PARTY_NOTICES.md` | `project:root` | `9d3ee641cb3106c9061a9e2e8977b4c51bbd793a3fe2f68489cce936e65915c7` |

Zusätzlich im gebündelten Offline-Bereich (`Contents/Resources/offline/`): Stockfish `19` (`GPL-3.0-or-later`, `AUTHORS`, `Copying.txt`, `README.md`, `licenses/source/stockfish-sf_19-source.tar.gz`) und `lichess-core-20k` (`CC0-1.0.txt`). Die rechtliche Gesamtfreigabe der Distribution bleibt ein separates Owner-Gate (Q-001 / ADR-001 / ADR-006).

---

## 4. Weitere technische Befunde (CC10) & Klärungen

- **D110-Shutdown-Prüfharness:** Das Originalskript `scripts/probe_native_shutdown.py` brach unter macOS Aqua Tk `9.0.3` beim zweiten `tk.Tk()` **im selben Prozess** mit `SIGTRAP` (Exit `133`) ab (Lauf 1 Cancel war erfolgreich: `59,72–59,82 ms`, `remaining []`, `integrity ok`). Das reale Betriebssystemmodell mit separaten Prozessen bestand sofort 3/3. Der getrennte Commit `aae931b` führt `cancel` und `restart` in isolierten Kindprozessen aus (inkl. zusätzlicher `ps`-Prüfung auf verbleibende Bundle-Stockfish-Prozesse) und bestand **3/3 mit Exit `0`**. Das frühere Scheitern des in-process Originalskripts bleibt als historischer Befund dokumentiert.
- **Performance (`perf-ui.json`, Apple M2, Tk `9.0.3`):** `ui_first_start` Median `window_visible_s` `1,12 s` (Windows E3: `1,897 s`), `resources_ready_s` `9,97 s` (Windows: `15,094 s`), `loop_lateness_p50_ms` `1,5 ms`, `p95` `5,4 ms` kalt / `28,7 ms` warm. Ein einzelner Spike pro Lauf (`423,2–525,3 ms` kalt, `468,9–482,6 ms` warm) überschreitet 100 ms (`loop_stalls_over_100ms: 1`), liegt aber im einmaligen Aqua-Tk-Startup-/Mapping-Fenster (im E3-Vertrag war `<=100 ms` auch auf Windows kalt mit `151,5 ms` max offen). Keine pauschale Optimierungsrunde erforderlich.
- **Lokalisierung (`Kennung: bishopEndgame`):** `Translator.puzzle_theme_label` in `src/chess_and_chains/i18n/catalog.py:2247` deckt 10 `puzzle.theme.*`-Schlüssel ab (`mate`, `mateIn1`, `mateIn2`, `backRankMate`, `smotheredMate`, `oneMove`, `short`, `opening`, `middlegame`, `sacrifice`). Alle übrigen Lichess-Themen (inkl. `bishopEndgame` in `chess/knowledge.py:447`) fallen deterministisch auf `puzzle.theme_custom` (`"Kennung: {theme}"` / `"Tag: {theme}"`) zurück. Priorität: **Niedrig / Mittel** (kosmetischer Backlog-Punkt, keine Funktionsstörung).
- **Klärung „9 Skill-Dateipaare“ vs. „7 Skills“:** Es gibt exakt **7 kanonische `SKILL.md`** (`.agents/skills/` und `.claude/skills/`, je 7 = 14 Dateien) plus **2 Begleitdateien** unter `design-richtlinien/` (`LICENSE` und `referenzen/bewegung-material-typografie.md`) = **9 paarweise SHA-256-identische Dateipaare (18 Dateien)**.

---

## 5. Erhaltene Vor-Nachweise, Q-025 & D2B-Reconciliation

- **Preserved `a9c1b026`-Mac-Nachweise:** `1.114/1.114` Tests (`0` Skips, `0` Fehler), `12/12` Statik/Selbsttests, `11/11` Produktproben (PQ09.1–PQ09.3, PR #108, Canvas `860×700`), `176/176` WCAG-`view_title`-Kontraste, `8/8` native Retina-Screenshots, `19/19` SHA-256 unter `.integration-handover/V0.5.0-Qualification-2026-12-27-macOS/`.
- **Historisches III/IV-B-Integrations-Gate:** `scripts/verify_integration_gate.py` lief unverändert auf dem wiedergefundenen OneDrive-Archivbestand (`IV-B` + `IV-A/stockfish-19/test-profile/learning/`) und bestand vollständig (**PASS**, `schema: 8`, `existing_progress: [2, 3, 1]`, `source_database_sha256: 96ac32c3...`, 12/12 `desktop_checks: true`).
- **D2B-Reconciliation (`~/Developer/chess-and-chains/`, `feat/v05-d2b-storage-app-typing`, `cef0dca4`):** 12 geänderte Dateien + ungetrackter Bericht `docs/reports/2026-12-07_D2B-storage-application-typisierung.md` (nicht in `origin/main`). Unverändert belassen und nach ADR-009 gesichert unter `OneDrive/Github/Sicherungen/Chess-and-Chains/D2B-Reconciliation-2026-12-27/` (**5/5 SHA-256 OK**, vollständiges Git-Bundle verifiziert). Separate Reconciliation-Aufgabe in `AGENT_HANDOVER.md` eingetragen.
- **OneDrive-Persistenz:** Client läuft lokal; alle genannten OneDrive-Übergaben/Sicherungen sind `ONEDRIVE_LOCAL_COPY_VERIFIED`. Ein unabhängiger Cloud-Upload-/Zweitgeräte-Nachweis steht weiterhin aus.

---

## 6. Main-CI `52115789076` (Versuch 2, nur lesend geprüft)

Zum Prüfzeitpunkt (ohne erneuten Rerun): **31/33 Jobs `success`** (inkl. `Tk GUI tests native (macos-latest, py3.11, shell)` in `2m9s` sowie aller `macos-latest` `py3.14` nativen GUI-Jobs). `Tk GUI tests native (macos-latest, py3.11, workflows)` (`161166248683`) scheiterte erneut ausschließlich wegen GitHub-hosted Runner-Kapazität (*„The job was not acquired by Runner of type hosted even after multiple attempts“*); `integration` (`161166248812`) war noch `queued`. Kein Code- oder Testfehler.

---

## 7. Konsequenz für das gemeinsame Windows-/macOS-Paketpaar

Nach Review, grüner PR-CI und **gesondert autorisiertem Merge** dieses PRs ist ein **neuer gemeinsamer sauberer Bau-Commit** festzulegen. Aus exakt diesem Commit werden dann beide offiziellen internen Kandidaten (Version bleibt `V.0.4.1`) neu gebaut und risikobasiert qualifiziert:
- **Windows x64:** Offline-Installer (`--require-offline --require-installer`), Prüfung des neuen `license_notices_provenance`-Felds, Smoke, Live-Install/Uninstall auf sauberem Testgerät, netzgetrennter Lauf.
- **macOS arm64:** Offline-DMG (`--require-offline`), Prüfung von `Python-LICENSE.txt`, getrennten `Tcl-/Tk-license.terms` und Receipt-Provenienz, Smoke, Erststart/Neustart/Shutdown, VoiceOver-/Skalierungs- und persönliche 22-Szenarien-Abnahme.

---

## 8. 22-Punkte-Abschlussprüfung (Glide-Entwicklungsvertrag)

| # | Prüfbereich | Status | Nachweis |
| --- | --- | --- | --- |
| 1 | Anforderungen | **PARTIAL** | CC09/CC10 umgesetzt; neues gemeinsames Paketpaar & Owner-Gates offen |
| 2 | Implementierung | **PASS** | `packaging/license_notices.py`, `packaging/build_native.py`, `scripts/probe_native_shutdown.py` |
| 3 | Architektur | **PASS** | `verify_glide_integration.py` (113 Module), keine Framework-Änderung |
| 4 | Designsystem | **PASS** (technisch) | `176/176` WCAG-Kontraste, `8/8` Retina-PNGs auf `a9c1b026` |
| 5 | Tests | **PASS** | `tests/test_native_packaging.py` 25/25 + erhaltene 1.114/1.114 auf `a9c1b026` |
| 6 | Regressionen | **PASS** | Tcl/Tk-Unterscheidung, fehlende/leere/fremde Lizenzen, 3/3 isolierter D110-Shutdown |
| 7 | Datenintegrität | **PASS** | SQLite Schema 15 `ok`/`fk: []`, Schema-8-Integrations-Gate **PASS**, 20k-Hashes |
| 8 | Versionierung | **PASS** | `V.0.4.1` unverändert |
| 9 | Systemregister | **PASS** | Pin `V1.141.21` (Shell `0.23.2` / Bento `0.11.0` / `c4f322ae`) unverändert |
| 10 | Dokumentation | **PASS** | Bericht, `ROADMAP.md`, `WORK_PACKAGES.md`, `AGENT_HANDOVER.md`, `OPEN_QUESTIONS.md`, `README.md`, `CHANGELOG.md` |
| 11 | Benutzerhandbücher | **N/A** | Keine Endnutzer-Handbuchänderung |
| 12 | Agenten-Skills | **PASS** | 7 `SKILL.md` + 2 Begleitdateien = 9 SHA-256-identische Paare |
| 13 | Manifeste | **PASS** | `verify_starter.py`, `SHELL_MANIFEST.json`, `BENTO_MANIFEST.json`, `CHECKPOINT.json` |
| 14 | Ressourcen | **PASS** | Offline-Bundle, Brand-Assets `42/42`, III/IV-B-Gate **PASS** |
| 15 | Projektablage | **PARTIAL** | D2B-Backup **5/5** OK; Alt-`.git` erhalten; Cloud-Upload-Nachweis offen |
| 16 | Entwicklungsplanung | **PASS** | Folgeauftrag für gemeinsames Paketpaar & D2B-Reconciliation eingetragen |
| 17 | Entscheidungsregister | **PASS** | Q-025 aktualisiert; Q-001/Q-004/Q-010/Q-011/Q-016 offen belassen |
| 18 | CHANGELOG | **PASS** | CC09/CC10 unter `Unveröffentlicht – V.0.4.1` ergänzt |
| 19 | Qualitätssicherung | **PARTIAL** | Lokal vollständig bestanden; Remote-PR-CI & `52115789076` Attempt 2 separat verfolgen |
| 20 | Übergabe | **PARTIAL** | Neue OneDrive-Übergabe `V0.5.0-Packaging-Hardening-2026-12-27` lokal hashverifiziert |
| 21 | Sicherung | **PASS** | D2B-Backup `5/5`, Q-025-Bestand `4/4` + `18/18` + `2/2` + `39/39` Bundles |
| 22 | Git- und Lieferstatus | **PARTIAL** | PR vorbereitet (kein Merge, kein Versionssprung, kein Release) |
