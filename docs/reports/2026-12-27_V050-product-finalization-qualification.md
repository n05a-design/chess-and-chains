# Chess & Chains – V.0.5.0 Produktfinalisierung & technische Qualifikation

**Datum:** 2026-12-27 · **Autor:** KI-unterstützt (Engineering Lead / QA) · **Ausgangs-Main:** `3198af7da935d50bc924d322be2b9b3a77b2e00a` · **Arbeitsbranch:** `feat/v050-product-finalization-qualification` · **Projektversion:** `V.0.4.1` (kein Versionssprung ohne Owner-Gate)

---

## 1. Gesamtergebnis CC-01 bis CC-08

| Paket | Thema | Prüfstatus | Projekt-/Lieferstatus | Kernnachweis |
| --- | --- | --- | --- | --- |
| CC-01 | Main-Qualifikation & Einstellungsfokus | **PASS** | `IMPLEMENTED` / `TESTED` / `COMMITTED` | Main-CI [`52023598046`](https://github.com/n05a-design/chess-and-chains/actions/runs/52023598046) 34/34; `_is_focusable_widget()` + Fallback in `ui/settings_window.py` + Tests für `save_button`, `discard_button` & deaktivierte Aktionen |
| CC-02 | Gezielte SSOT-Konsolidierung | **PASS** | `IMPLEMENTED` / `TESTED` / `COMMITTED` | `ROADMAP.md`, `WORK_PACKAGES.md`, `AGENT_HANDOVER.md`, `ADR-008`, `ADR-009`, `OPEN_QUESTIONS.md`, `HUMAN_ACCEPTANCE_PLAN.md`, `project-manifest.json`, `CHANGELOG.md`, `docs/reports/README.md`, `chess-design-system/SKILL.md` |
| CC-03 | UI01/UI02-Finalisierung & Sichtprüfung | **PASS** (technisch) / **OPEN** (Owner-Sichtabnahme) | `INTEGRATED` (PR #104) / lokal nativ geprüft | 80/80 Theme+Akzent-Kontraste >= 4.5:1; Windows-Tk-9.0.4-Probe (`480×560`, `860×700`, `1280×800`, `1400×850`, Light/Dark, DE/EN) + 6 PNG-Sichtprüfungen |
| CC-04 | D110, Opening-P2, Offline-Engine/20k & Performance | **PASS** (mit Grenzen) | `IMPLEMENTED` / `TESTED` / `COMMITTED` | PQ08-P2 „Gespielt“/Spalten-Fix; Stockfish 19 + NNUE + 20.000 Rätsel (`--offline-check` & Live-UCI/Analyse/Cleanup); `probe_native_shutdown.py` 3/3; `verify_integration_gate.py` `UNVERIFIED` |
| CC-05 | Q-025-Ablagemigration | **PARTIAL** (Windows verifiziert, macOS/`.git`-Stilllegung offen) | `LOCAL_EXISTS` / `ONEDRIVE_LOCAL_COPY_VERIFIED` | Separater Windows-Klon außerhalb OneDrive; OneDrive-Altklon `f2148ac` unverändert; `Vor-GitHub-Abgleich-2026-12-25` 4/4 SHA-256 OK; 1+16 Bundles `git bundle verify` OK |
| CC-06 | E07B Etappe B Bewertung | **PASS** (Gate-Prüfung, Pin unverändert) | `BLOCKED` für produktiven Wechsel | Glide `main` `5ff854e6` (1.4.2, Shell 0.24.1, Bento 0.12.0, System V1.141.39); Glide-CI `52022826595` noch `in_progress` (5 skipped); aktiver Chess-Pin `c4f322ae` unverändert |
| CC-07 | Native V.0.5.0-Produktqualifikation | **PARTIAL** (Windows-Kandidat gebaut; Install-Test & macOS arm64 offen) | `LOCAL` (kein öffentlicher Release) | Windows-x64-Installer + gefrorene GUI-Erststart-/Neustart-Probe verifiziert; Live-Install/Uninstall wegen bestehender Installation geschützt; macOS arm64 `BLOCKED`; 22-Szenarien-Abnahme & Lizenzprüfung offen |
| CC-08 | Technical Freeze & V.0.5.0-Vorlage | **PASS** (Entscheidungsvorlage erstellt) | `PROTOTYPE_LOCAL_PLAY_NOT_RELEASED` | 9-Stufen-Trennung in Abschnitt 8; V.0.6.0 F03/W05 erhalten |

---

## 2. Konsolidierte technische Nachweise zu PR #107

PR #107 (`3198af7da935d50bc924d322be2b9b3a77b2e00a`) integrierte die Fokuswiederherstellung für `defaults_button` und `close_button` in `src/chess_and_chains/ui/settings_window.py` (`_retheme`) mit Regressionstest in `tests/test_settings_window.py` und Bericht `docs/reports/2026-12-26_E07B-fokus.md`.

- **GitHub-CI:** Branch-CI [`52013311670`](https://github.com/n05a-design/chess-and-chains/actions/runs/52013311670) bestand 34/34 Jobs; Main-CI [`52023598046`](https://github.com/n05a-design/chess-and-chains/actions/runs/52023598046) bestand **34/34 Jobs** auf `3198af7da935d50bc924d322be2b9b3a77b2e00a`.
- **Geschlossene Lücke (CC-01):** `_retheme()` prüft nun über `_is_focusable_widget()`, ob ein zuvor fokussierter Aktionsknopf (`save_button`, `discard_button`, `defaults_button`, `close_button`) nach dem Neuaufbau weiterhin existiert, gemappt, aktiviert (`enabled`) und fokussierbar (`takefocus != 0`) ist. Ist er deaktiviert (z. B. `defaults_button` auf der Fußzeilen-Seite „Über diese App“ oder deaktivierte `save_button`/`discard_button`), fällt der Fokus deterministisch auf `close_button`, den aktiven Navigationspunkt oder `search_entry` zurück.
- **Ergänzte Regressionen:** `test_settings_keeps_action_focus_across_rebuild` (inkl. `save_button` und `discard_button` bei Design- und Sprachwechsel) sowie `test_settings_disabled_action_falls_back_to_focusable_widget_on_rebuild`.

---

## 3. UI01/UI02-Prüfung & behobene Produktlücken (CC-03 / CC-04)

- **UI01/UI02-Vertrag (ADR-008 E1–E5):**
  - 80/80 Theme- und Akzentkombinationen erreichen für `ThemePalette.view_title` auf `paper` und `window` >= 4.5:1 WCAG-2.2-AA-Kontrast.
  - Native Windows-Tk-9.0.4-Probe (`480×560`, `860×700`, `1280×800`, `1400×850`, Light/Dark, DE/EN, Standard/Large) und Sichtprüfung von 6 PNG-Aufnahmen bestätigen: Rubik Bold 700 („Dein nächster Zug.“ / „Your next move.“) linksbündig als erstes Element in der Hero-Kachel, originaler Springer unten rechts (weicht bei schmalem Fenster), keine Hero-Brettvorschau, funktionale Brettvorschau im Tagesrätsel ohne Katalogwertung, kompakte Ökosystem-Karte am Ende, UI02-Brettansicht (`830×503` bei `1280×800`) ohne redundante Designleiste.
- **Opening-Studio P2-Fix („Gespielt“ & Spaltenbreiten):**
  - Ursache: `OpeningWorkspace.set_theme()` aktualisierte die Spaltenbreiten bei Schriftgrößenwechsel (`font_scale_choice`) nicht neu, und `minwidth` war nicht gesetzt.
  - Korrektur: `OpeningLabDialog._size_columns()` und `EndgameLabDialog.fit_columns()` setzen `width` und `minwidth` auf `max(minimum, font.measure(text) + 2 * WORKSPACE_MARGIN + 12)`; `OpeningWorkspace.set_theme()` ruft `self.lab._size_columns()` auf.
  - Regressionstest: `test_opening_headings_fit_after_live_locale_and_font_scale_switches` in `tests/test_spacing_design_compliance.py`.

---

## 4. Offline-Ressourcen, D110-Lifecycle & Performance-Befunde (CC-04)

- **Verifizierte Offline-Ressourcen (`<geprüfter Offline-Ressourcenbestand>`):**
  - `verify_offline_resources.py`: Exit 0, alle 6 gepinnten Build-Eingaben + 2 `local-only`-Einträge Hash-konform, `lichess-core-20k`: 20.000 validierte Rätsel.
  - Gestagtes Windows-x86-64-Bundle (`<staging-bundle>`): `stockfish-windows-x86-64-universal.exe` (`45bc8e4969147db9c2eb533810637994619bff0eacc81ccfd9854394901bcbd0`), `nn-1a298aa575a0.nnue`, `lichess-core-20k` (20.000 Rätsel, 700 mit Rating >= 3000).
  - Live-Probe: `--offline-check` (`ok: true`), `UCIEngine` meldet `Stockfish 19`, `readyok`, legaler Bot-Zug `e7e5`, `AnalysisService` inkl. Abbruch und Neustart `completed`, `lingering_stockfish: false`.
  - `verify_integration_gate.py`: **UNVERIFIED / BLOCKED** — erfordert einen historischen III/IV-B-Datenordner (`lichess_db_puzzle.csv.zst`, `lichess-core-20k/`, `reproduction.log` mit `reproduced JSONL SHA-256 2ebc99d8...` sowie `test-profile/chess_and_chains.sqlite3` im Schema 8 mit `puzzle_progress == (2, 3, 1)`), der auf diesem System nicht vorhanden ist.
- **D110-Shutdown-Probe (`scripts/probe_native_shutdown.py --runs 3`):**
  - Alle 3 Läufe (`cancelled` und `restart`): `remaining []`, `integrity ok`, `close_ms` 302.86–665.96 ms.
- **Bekannte E07B-A-Befunde aus `2026-12-25_E07B-etappe-a-checkpoint-c4f322ae.md`:**
  1. `test_home_board_action_keeps_focus_during_reflow_and_is_in_native_menu` unter Linux Xvfb `1920×1080` ohne Fenstermanager: Auf Windows 11 / Tk 9.0.4 in **6/6 Läufen bestanden** (je ~5.2 s). Ursache ist fehlendes Fenstermanager-Fokus-Handling in Xvfb bei `1920×1080` (bereits auf Standard-`xvfb-run` 6/6 bestanden). Produktrelevanz: **keine**; Testassertion unverändert.
  2. ~100 ms Linux-Startzeitdelta nach E07B-A: Native Windows-11-Messung (`scripts/perf_phases.py --bundle auto --groups ui --runs 3`, Python 3.14.7, Tk 9.0.4): `ui_first_start` Median `import_ui_ms` 352.89 ms, `window_visible_s` 1.86 s, `dashboard_operable_s` 1.86 s, `resources_ready_s` 14.98 s, `loop_stalls_over_100ms` 0; `ui_restart` Median `window_visible_s` 1.75 s, `dashboard_operable_s` 1.80 s, `resources_ready_s` 1.86 s, `loop_stalls_over_100ms` 0. Produktrelevanz: **gering** (reiner Modulimport-Zuwachs von Shell 0.23.2 / Bento 0.11.0 ohne UI-Stalls).
- **V.0.6.0-Regelfolgeauftrag F03/W05:** Unbeweglicher Springer hinter geschlossener Bauernsperre bleibt unverändert V.0.6.0 zugeordnet.

---

## 5. Q-025-Ablagemigration & E07B Etappe B (CC-05 / CC-06)

- **CC-05 (nur lesend geprüft, keine Schreib-/Löschaktion in OneDrive):**
  - Separater Windows-Klon außerhalb Cloud-Sync (`dev_environment.py check`: 0 Fehler, 0 Warnungen).
  - Alt-Checkout in OneDrive (`<kanonischer OneDrive-Altcheckout>`): `f2148ac` (4 Commits hinter `origin/main`), ungetrackte Ordner `.copilot-worktrees/`, `Projektmaterial/`, `prompts/PY-Dateien/`; unverändert belassen.
  - Verifizierte Sicherungen: `<OneDrive-Sicherungen>/Chess-and-Chains/Vor-GitHub-Abgleich-2026-12-25/SHA256SUMS.txt` (**4/4 OK**); `.integration-handover/V0.5.0-Q025-Git-Ablage-2026-12-07/chess-and-chains-alle-refs.bundle` (**1/1 `git bundle verify` OK**); `.integration-handover/V0.5.0-Local-first-2026-12-08/*.bundle` (**16/16 `git bundle verify` OK**).
  - OneDrive-Client läuft lokal (`ONEDRIVE_LOCAL_COPY_VERIFIED`); Cloud-Sync-Verifikation, macOS-Bestandsinventar und Stilllegung des gemeinsamen `.git` bleiben offen.
- **CC-06 (E07B Etappe B):**
  - Glide `main` steht auf `5ff854e6dc72b87eccc541e2d1612a6e7126bc0a` (Glide 1.4.2, Shell 0.24.1, Bento 0.12.0, System V1.141.39); Lauf [`52022826595`](https://github.com/n05a-design/glide-to-do/actions/runs/52022826595) war zum Prüfzeitpunkt noch `in_progress` (5 Jobs `skipped`), letzter Release bleibt `v1.4.1`.
  - Aktiver Chess-Pin (`c4f322ae`, Shell 0.23.2 / Bento 0.11.0) bleibt bis zu einem eingefrorenen, voll qualifizierten Glide-Checkpoint und ausdrücklicher Owner-Freigabe unverändert.

---

## 6. Vollständige QA-, CI- und Build-Nachweise (CC-07)

**Umgebung:** Windows 11 (`Windows-11-10.0.26300-SP0`), `AMD64`, CPython `3.14.7`, Tcl/Tk `9.0.4`, separater lokaler Klon außerhalb OneDrive, Branch `feat/v050-product-finalization-qualification`.

| Prüfung / Befehl | Exit | Konkretes Ergebnis / Einschränkung |
| --- | ---: | --- |
| `gh run view 52023598046 --repo n05a-design/chess-and-chains` | 0 | Main-CI am `3198af7da9`: **34/34 Jobs PASS** |
| `python scripts/dev_environment.py check` | 0 | 0 Fehler, 0 Warnungen |
| `python -B scripts/verify_starter.py` | 0 | `Foundation/status check PASS` |
| `python -B scripts/verify_document_links.py` | 0 | `Markdown relative link targets: PASS` |
| `python -B scripts/check_policy.py` | 0 | `Policy check PASS` |
| `python -B scripts/verify_glide_integration.py` | 0 | `E07-B conform: both package manifests, catalog, skills and 113 host modules` |
| `python -B scripts/build_brand_assets.py --check` | 0 | `OK: 42 brand outputs match the three logo masters.` |
| `python -B scripts/build_piece_fallback.py --check` | – | **N/A** für diesen PR-Umfang (keine Figuren-Assets geändert; `ASSET_REGISTER.csv` via `verify_starter.py` geprüft; optionales `cairocffi` nicht installiert) |
| `python -B scripts/verify_python_offline.py` | 0 | `workload_socket_events: 0`, `pgn_archive_roundtrip: true`, `demo_puzzles: 5` |
| `python -B -m compileall -q src app scripts tests` | 0 | Keine Kompilierfehler |
| `python -B -m ruff check .` | 0 | `All checks passed!` |
| `python -B -m mypy` | 0 | `Success: no issues found in 38 source files` |
| `python -B -m glide_shell.selftest` (normal & `-O`) | 0 | Beide Läufe: `Glide Shell 0.23.2: 16/16 checks passed` |
| `python -B -m glide_bento.selftest` | 0 | `Bento-Selbsttest: 16/16 Prüfungen bestanden.` |
| `python -B scripts/ci_tests.py inventory` | 0 | `1114 tests collected` |
| `python -B scripts/ci_tests.py headless` | 0 | **733** ausgeführt, **733** bestanden, 0 übersprungen (182.663 s) |
| `python -B scripts/ci_tests.py pytest` | 0 | **11** ausgeführt, **11** bestanden, 0 übersprungen (0.54 s) |
| `python -B scripts/ci_tests.py gui --group shell` | 0 | **129** ausgeführt, **129** bestanden, 0 übersprungen (380.301 s) |
| `python -B scripts/ci_tests.py gui --group workflows` | 0 | **118** ausgeführt, **118** bestanden, 0 übersprungen (157.858 s) |
| `python -B scripts/ci_tests.py gui --group integration` | 0 | **123** ausgeführt, **122** bestanden, **1** erwarteter macOS-Aqua-Skip (`test_sigterm_uses_host_shutdown_after_aqua_tk_starts`) (122.424 s) · **Gesamt: 1.114 ausgeführt, 1.113 bestanden, 1 übersprungen, 0 fehlgeschlagen** |
| `coverage run -p` (`headless` + 3 GUI-Gruppen) + `coverage report --fail-under=78` | 0 | Gesamt **81.6 %** (Kern **87.7 %**, Tk-UI **76.4 %**; Einzellauf `gui` lief unter Coverage in das 600-s-Gruppenbudget bei 601.1 s, daher pro Gruppe mit `coverage combine` gemessen) |
| Isolierte CLI-Prüfungen (`--version`, `--headless-check`, `--offline-check`) | 0 | `V.0.4.1`, `Stockfish 19` (`ready`), `lichess-core-20k` (`20000`), `ok: true` |
| `python -B scripts/probe_native_shutdown.py ... --runs 3` | 0 | 3/3 Läufe `remaining []`, `integrity ok` |
| `python -B scripts/verify_offline_resources.py <ressourcen>` | 0 | 6/6 Assets + 2 `local-only` + 20.000 Rätsel verifiziert |
| `python -B scripts/verify_integration_gate.py <dir>` | – | **UNVERIFIED / BLOCKED** (historischer Schema-8-Datenordner mit `reproduction.log` fehlt) |
| **Windows x64 Offline-Installer** (`build_native.py --require-offline --require-installer`) | 0 | `ChessAndChains-0.4.1-windows-x64-offline.exe` (`172.083.498` Bytes, SHA-256 `a23e4cf3f793561ac3883448125dcf9636f3c91b2e97f31fa41e67f2848baa76`), Baucommit `a9c1b026d4a5c345f280adf9da47df027cdc890c` (`dirty: false`), CPython `3.14.7`, Tk `9.0.4`, PyInstaller `6.22.3`, Inno Setup `6.7.4`, `173` Paketdatendateien, Stockfish 19 + NNUE + `lichess-core-20k` (20.000). **Build-Hinweis:** Unter aktivem `PYTHONUTF8=1` in der äußeren Shell scheiterte `run_smoke()` beim Dekodieren des `cp1252`-Gedankenstrichs (`0x97`) der gefrorenen `--headless-check`-Ausgabe; reproduzierbarer Build-Aufruf mit `PYTHONUTF8=0`. |
| Gefrorene GUI-Erststart- & Neustart-Probe (`ChessAndChains.exe`, isoliertes Profil) | 0 | Erststart: Fenster-Handle + `chess_and_chains.sqlite3` (Schema 15, `integrity_check: ok`, `foreign_key_check: []`) + `lichess-core-20k/validated.json` + `settings.json`; sauberer `WM_CLOSE`-Exit 0; Neustart Exit 0; keine verbleibenden `stockfish`-Prozesse. **Einschränkung:** Live-Installation/-Deinstallation der `.exe` auf diesem Gerät **BLOCKED / SKIPPED**, um die bestehende registrierte Chess-&-Chains-Installation nicht zu überschreiben; netzgetrennter Offlinelauf erfordert autorisierte isolierte Testumgebung. |
| **macOS arm64** Kandidat | – | **BLOCKED** auf Windows-Host (PyInstaller unterstützt keinen Cross-Build; separater Bau auf macOS arm64 vom identischen Code-/Build-Commit erforderlich) |

---

## 7. Verbindliche 22-Punkte-Abschlussprüfung (Glide-Entwicklungsvertrag)

| # | Prüfbereich | Status | Nachweis / Begründung |
| --- | --- | --- | --- |
| 1 | Anforderungen | **PARTIAL** | CC-01–CC-08, ADR-008 E1–E5, ADR-010, D110 technisch umgesetzt/geprüft; macOS-Gegenbau, Live-Install/Uninstall, netzloser Lauf & Owner-Gates offen |
| 2 | Implementierung | **PASS** | `ui/settings_window.py`, `ui/opening_dialog.py`, `ui/studio_views.py`, `ui/endgame_dialog.py` gezielt gehärtet; keine Framework-Patches |
| 3 | Architektur | **PASS** | `verify_glide_integration.py` (113 Module) und `test_foundation.py` (Tk-freie Fachpakete `chess`, `game`, `engines`, `puzzles`) bestanden |
| 4 | Designsystem | **PARTIAL** | 80/80 WCAG-Kontraste (`view_title`) und Windows-Tk-9-Stichprobe PASS; persönliche Sichtabnahme und 150/200-%-Skalierung offen |
| 5 | Tests | **PASS** | 1.114 Tests (`headless` 733, `pytest` 11, `gui` 370 mit 1 erwartetem Aqua-Skip) + neue Regressionstests |
| 6 | Regressionen | **PASS** | Fokuswiederherstellung deaktivierter Aktionen, Opening-Spaltenbreiten DE/EN & Large-Font, 6× Reflow-Fokus |
| 7 | Datenintegrität | **PASS** | SQLite-Integrität & Profilsperre in `probe_native_shutdown.py` (3/3) und gefrorener GUI-Probe (Schema 15, `ok`), 20.000-Rätsel-Hash & `verify_offline_resources.py` |
| 8 | Versionierung | **PASS** | `V.0.4.1` konsistent in `project-manifest.json`, `__init__.py` und allen `VERSIONED_DOCS` |
| 9 | Systemregister | **PASS** | `GLIDE_INTEGRATION_MANIFEST.json` bindet System `V1.141.21` (Shell 0.23.2 / Bento 0.11.0 / Glide 1.4.1) |
| 10 | Dokumentation | **PASS** | SSOT (`ROADMAP.md`, `WORK_PACKAGES.md`, `AGENT_HANDOVER.md`, `ADR-008`, `ADR-009`, `OPEN_QUESTIONS.md`, `HUMAN_ACCEPTANCE_PLAN.md`) abgeglichen |
| 11 | Benutzerhandbücher | **N/A** | Keine Änderung an Endnutzer-Handbüchern; `README.md`, `README.de.md` und `HUMAN_ACCEPTANCE_PLAN.md` aktuell |
| 12 | Agenten-Skills | **PASS** | Alle 14 Skill-Dateien unter `.agents/skills/` und `.claude/skills/` vorhanden und paarweise SHA-256-identisch |
| 13 | Manifeste | **PASS** | `verify_starter.py`, `SHELL_MANIFEST.json`, `BENTO_MANIFEST.json`, `CHECKPOINT.json` und `project-manifest.json` konsistent |
| 14 | Ressourcen | **PARTIAL** | Offline-Bundle & 42/42 Brand-Assets geprüft; `build_piece_fallback.py --check` N/A (keine Figurenänderung / kein `cairocffi`), `verify_integration_gate.py` UNVERIFIED |
| 15 | Projektablage | **PARTIAL** | Separater Windows-Klon, 17 Bundles & 4/4 Sicherungs-SHA-256 verifiziert; macOS-Bestand, Cloud-Sync-Nachweis & OneDrive-`.git`-Stilllegung offen |
| 16 | Entwicklungsplanung | **PASS** | `ROADMAP.md` & `WORK_PACKAGES.md` aktualisiert; V.0.6.0 F03/W05 und V.0.9.0/V1.0.0 sauber getrennt |
| 17 | Entscheidungsregister | **PASS** | `ADR-008`, `ADR-009` und `OPEN_QUESTIONS.md` auf aktuellen Integrations- und Teilmigrationsstand nachgeführt |
| 18 | CHANGELOG | **PASS** | PR #104, PR #107 und V.0.4.1-Finalisierungsänderungen nachgetragen |
| 19 | Qualitätssicherung | **PARTIAL** | Alle lokalen Prüfungen + 1.114 Tests + 81,6 % Coverage bestanden; Remote-PR-CI, `verify_integration_gate.py`, macOS & netzloser Lauf offen |
| 20 | Übergabe | **PARTIAL** | Lokales Übergabepaket & Doku erstellt; `HANDOVER_READY` erfordert Push + autorisierte OneDrive-Ablage + Cloud-Sync-Nachweis |
| 21 | Sicherung | **PASS** | `Vor-GitHub-Abgleich-2026-12-25` (4/4 SHA-256), 17 `*.bundle`-Dateien & lokales Übergabepaket inkl. Quellarchiv verifiziert |
| 22 | Git- und Lieferstatus | **PARTIAL** | Lokal `COMMITTED`, autorisierter Push & PR folgen; nicht `MERGED`, `ONEDRIVE_SAVED` oder `RELEASED` |

---

## 8. Entscheidungsvorlage V.0.5.0 Technical Freeze (9-Stufen-Trennung)

| Stufe | Status am 27.12.2026 | Nachweis / offene Bedingung |
| --- | --- | --- |
| 1. Feature-Implementierung | **PASS** | Alle V.0.5.0-Umfänge (E09–E12, Appearance, E2–E4, UI01/UI02, E07B Etappe A, Fokus- & Opening-Fix) implementiert |
| 2. Automatisierte Qualifikation | **PASS** | Main-CI `52023598046` (34/34) + vollständige lokale Windows-Suite (1.114 Tests, 81,6 % Coverage) |
| 3. Integration (`main`) | **PARTIAL** | Ausgangsstand `3198af7d` in `main`; PR für `feat/v050-product-finalization-qualification` wartet auf Remote-CI & Owner-Merge |
| 4. Native technische Produktqualifikation | **PARTIAL** | Windows-x64-Kandidat & gefrorene GUI-Probe lokal; Live-Install/Uninstall auf sauberem Gerät, macOS-arm64-Kandidat & systemseitig netzloser Lauf offen |
| 5. Persönliche Produktabnahme | **OPEN** | 22 Szenarien in `HUMAN_ACCEPTANCE_PLAN.md` (Sichtprüfung Light/Dark, 100/150/200 %, Screenreader, Ziffernblock) |
| 6. Technical Freeze V.0.5.0 | **READY FOR DECISION** | Nach Merge dieses PRs und identischem macOS-arm64-Gegenbau |
| 7. Versionsfreigabe (`0.5.0`) | **OPEN** | Erfordert explizite Owner-Freigabe nach Stufe 3–6 (bleibt bis dahin `V.0.4.1`) |
| 8. Rechtliche Vertriebsfreigabe | **OPEN** | Stockfish 19 GPLv3 Corresponding Source, NNUE-Provenienz, OFL-1.1/Asset-Lieferinventar, Signierung/Notarisierung |
| 9. Öffentliche Veröffentlichung | **OPEN** | Separates Owner-Gate nach ADR-006; V.0.6.0 (F03/W05) sowie V.0.9.0 / V1.0.0 bleiben spätere Meilensteine |
