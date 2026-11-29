# Master Order VII+ – Holistic Product Integrity, Functional Verification & Pre-Glide Acceptance Gate

**Datum:** 2026-11-29  
**Branch / Worktree:** `codex/product-integrity-pre-glide` (`/Users/shaye/.codex/worktrees/chess-and-chains-product-integrity`)  
**Ausgangsbasis (`origin/main`):** `29bea40df115a47d1e9abc012fd965eca4d723ae` (PR #32 gemergt)  
**Produktstand:** `V.0.3.0` · SQLite `V15` · Glide Shell `0.6.2` (unverändert, `7dcd8dc04366`)  
**Prüfumgebung:** macOS Apple Silicon, Python `3.14.5`, Tk/Tcl `9.0.3` (`aqua`); Python `3.11`, Windows und Linux sind lokal nicht verfügbar und über die Remote-CI-Matrix abgedeckt.

---

## 1. Historische Einstufung der rekonstruierten Kriterien

Die vollständige Einzelzeilen-Traceability steht in [PRODUCT_INTEGRITY_MATRIX.md](../qa/PRODUCT_INTEGRITY_MATRIX.md) und die produktübergreifenden Abläufe stehen in [PRODUCT_WORKFLOW_ACCEPTANCE.md](../qa/PRODUCT_WORKFLOW_ACCEPTANCE.md).

> [!NOTE]
> **Prüfgrenze:** Die externen Original-Spezifikationen der Aufträge V, VI und VII liegen im Repository nicht als eigene Markdown-Dateien vor. Die 103 Einzelkriterien (`A25.1-01`–`A26.6-04`) wurden anhand von `2026-11-29_VII-delta-audit.md`, `PRODUCT_ACCEPTANCE_MATRIX.md`, den Architektur-/Datenverträgen (`DATA_CONTRACTS.md`, `CONNECTED_LEARNING_CONTRACT.md`, `STUDY_POSITION_CONTRACT.md`, `BENTO_INTEGRATION_READINESS.md`), `FUNCTIONAL_CORE.md` (`F01`–`F26`), `MVP_CONTRACT.md` (`P-01`–`P-10`) und den Testsuiten rekonstruiert und einzeln am Produktivcode überprüft.

| Kennzahl (Order VII: 103 Einzelkriterien) | Anzahl | Details |
| :--- | ---: | :--- |
| **Insgesamt geprüfte Kriterien** | **103** | `A25.1-01` bis `A26.6-04` einzeln bewertet |
| **Vollständig erfüllt (`VERIFIED`)** | **97** | Durch Produktivcode, UI-Einstieg, Tests und reproduzierbare Nachweise belegt |
| **Teilweise erfüllt (`PARTIAL`)** | **2** | `ACORE-04` (allgemeine tote Stellungen > 4-Ply/Bauernsperre), `A26.4-05` (Windows/Linux/Python 3.11 warten auf Remote-PR-CI) |
| **Nicht implementiert (`NOT_IMPLEMENTED`)** | **0** | – |
| **Nicht erreichbare Funktionen (`UNREACHABLE`)** | **0** | Sämtliche in VII+ entdeckten Lücken (`PI-01`–`PI-07`) behoben |
| **Offene Owner-/Externe Gates (`OWNER_ACCEPTANCE_REQUIRED`)** | **4** | `A26.3-04` (Lizenz/Engine/Pack-Vertrieb), `A26.6-01`, `A26.6-03`, `A26.6-04` (Order VIII / PR #201 / GitHub-Write) |

Zusätzlich zu den 103 Order-VII-Kriterien wurden `P-01`–`P-10` und `F01`–`F26` konsolidiert abgeglichen (siehe Abschnitt 2 von [PRODUCT_INTEGRITY_MATRIX.md](../qa/PRODUCT_INTEGRITY_MATRIX.md)); dort bleiben externe Gates (`P-03`/`ADR-001`, `P-05`/`Q-022`, `P-07`/`Q-004`, `P-10`/`ADR-006`) und Plattform-/Kalibrierthemen (`P-04`/`Q-023`, `P-09` Screenreader/Ziffernblock auf Zielhardware) ausdrücklich offen.

---

## 2. Identifizierte und behobene Defekte (`PI-01`–`PI-07`)

| ID | Festgestellter Defekt (Main `29bea40`) | Konkrete Korrektur | Verifikation |
| :--- | :--- | :--- | :--- |
| `PI-01` | `ui/app.py` `_open_position_editor()` verwendete nicht existierendes `OpenIntent.EDIT` (`AttributeError`) | Umstellung auf `OpenIntent.EDIT_COPY` inkl. `entity_kind="position"`, `entity_id`, `revision`; Übergabe von `SavedPosition` | `ProductIntegrityUiTests.test_pi01_pi04_...` + Fault-Mutation-Check |
| `PI-02` | `ui/library_dialog.py` `_open_selected()` übergab bei Positionen ein leeres `ChessGame()` und bei Studien/Repertoires keine Entitäts-ID | `PositionEditorDialog(..., saved_position=pos)`, `StudyDialog(..., study_id=eid)`, `OpeningLabDialog(..., repertoire_id=eid)` | `ProductIntegrityUiTests.test_pi02_...` (je 2 Positionen, Studien, Repertoires, Partien) + `UJ07`, `UJ10` |
| `PI-03` | `ChessApp._build_command_bus()` registrierte nur 6/32 `CommandId`s und lieferte bei Abbruch/Fehler teils pauschal `OK`; falsche Attribute/Signaturen in `cmd_play_resume`, `cmd_play_undo/redo`, `cmd_play_resign`, `cmd_analysis_start`, `cmd_study_annotate`, `cmd_repertoire_add_move/train` | Alle **32/32** `CommandId`s mit `AvailabilityChecker`, `NEEDS_CONFIRMATION`, `BLOCKED` bei Abbruch/Fehlschlag und korrekten Domain-Aufrufen verdrahtet | `ProductIntegrityUiTests.test_pi03_...`, `ProductIntegrityNegativeTests` |
| `PI-04` | `NavigationState` blieb nach Schließen modaler Dialoge (`Position`, `Study`, `Opening`, `Endgame`, `Library`) auf der Dialog-Route hängen; gelöschte Studien/Repertoires invalidierten die Route nicht | `try ... finally: self.navigation.back()` in allen modalen Öffnern; `invalidate_entity` in `StudyDialog._delete` und `OpeningLabDialog._delete_repertoire` | `ProductIntegrityUiTests.test_pi01_pi04_...`, `UJ13` |
| `PI-05` | `StudyDialog._edit_marks()` bot lediglich eine Texteingabe (`simpledialog.askstring`) für `[%cal]`/`[%csl]` | Grafische Brettannotationen in `BoardCanvas` (`set_mark_handler`, `set_mark_mode`, Rechtsklick/Drag `<ButtonPress-2/3>` & Mark-Modus) + `StudyDialog` (Farbwähler `G/R/Y/B`, Entfernen per Klick/Clear, Flip-Board, Erhalt von Prosa/`[%clk]`, PGN-Roundtrip, Beibehaltung der Tastatur-/Textalternative) | `ProductIntegrityUiTests.test_pi05_...`, `UJ08` |
| `PI-06` | Order-VII-Connected-Learning-Backend (`chain_eligibility`, `abort_training_session`, `cohort_weakness_profile`, `compare_custom_periods`, `summarize_chain_outcomes`, Voraussetzungen) war nicht an `ui/app.py` angebunden; `ChainCompletionSummary.completed` im UI-Entwurf korrigiert auf `completed_passed`/`completed_not_passed`/`aborted` | Kettenstatus (`locked`/`ready`/`completed`), Voraussetzungszuweisung, expliziter Abbruch & Neustart, Kohorten- & Zeitraum-/Quellenfilter in `ui/app.py` + DE/EN-Schlüssel in `i18n/catalog.py` | `ProductIntegrityUiTests.test_pi06_...`, `PuzzleUiTests.test_period_view_displays_missing_rates_without_zero_percent`, `UJ05`, `UJ06`, `UJ12` |
| `PI-07` | `scripts/verify_application_integration.py` übersprang Stockfish/Lichess-20k still ohne Flags und fasste `VII07`/`VII15` sowie `VII13`/`VII16` zusammen | `--strict`-Modus (erzwingt Stockfish 19 + `lichess-core-20k`), individuelle Schlüsselnachweise für alle 16 IDs (`VII01`–`VII16`) und getrennte Kennzeichnung `scope: "headless_integration"` | `verify_application_integration.py --strict` (`task-577`), `ProductIntegrityNegativeTests.test_strict_e2e_verifier_rejects_missing_assets` |

---

## 3. Vollständige Regression & kontrollierte Fehlermutation

1. **Testbestand (von 543 auf 550 eindeutige Tests, einschließlich elf Figurensatztests):**
   - `python3 scripts/ci_tests.py inventory` → `550 tests collected`, `0` unzugewiesen (`task-570`, Exit `0`).
   - `PYTHONWARNINGS=error::ResourceWarning python3 scripts/ci_tests.py headless` → **361/361 passed in 81.198s** (`task-576`, Exit `0`).
   - `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 scripts/ci_tests.py gui --group core` → **84/84 passed in 33.920s** (`task-594`, Exit `0`).
   - `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 scripts/ci_tests.py gui --group integration` → **94/94 passed in 66.827s** (`task-638`, Exit `0`).
   - `python3 scripts/ci_tests.py pytest` → **11/11 passed in 0.08s** (`task-570`, Exit `0`).
   - `cd src && python3 -m glide_shell.selftest && python3 -O -m glide_shell.selftest` → je **13/13 checks passed** (`task-570`, Exit `0`).
   - `python3 scripts/build_brand_assets.py --check` → **OK: 41 brand outputs match the three logo masters** (`task-570`, Exit `0`).
   - `python3 scripts/verify_starter.py`, `verify_document_links.py`, `check_policy.py`, `compileall` → alle **PASS** (nach den Dokumentationsupdates erneut ausgeführt).
2. **Kontrollierte Fehlermutation (in isolierter `/tmp/cc_mutation_check`-Kopie, anschließend vollständig entfernt):**
   - Injiziert: `OpenIntent.EDIT` (`PI-01`) + Verlust der `saved_position` in `UnifiedLibraryDialog` (`PI-02`).
   - Ergebnis: `ProductIntegrityUiTests` schlug mit `1 FAIL, 1 ERROR` fehl (`MUTATION_TEST_EXIT=1`).

---

## 4. Reale Offline-End-to-End-Abnahme (unter `sandbox-exec deny network*`)

Verwendete lokale Artefakte (keine Downloads, keine Git-Aufnahme):
- **Stockfish 19:** `/Users/shaye/.local/share/chess-and-chains-iv-a/2026-11-28/stockfish-19/test-profile/learning/engine_registry.sqlite3`, Engine-ID `9d52cd79-33d4-4a41-9ee8-3f3eac50319f`, Binary-SHA-256 `8eed61129d1493c5d1f2fd9323f0c54c47ac49319911fbde18c6b9c87e8b13c5`.
- **Lichess-Katalog:** `lichess-core-20k` (20.000 Aufgaben, SHA-256 `2ebc99d811d159e42a39ae33acb280c2e6a410826d9c67f24386924343b338a6`).

| Prüfung | Umfang | Engine-Suchen / Cache / Offline-Lösen / Restore | Ergebnis |
| :--- | :--- | :--- | :--- |
| `scripts/verify_connected_learning.py` | Order V (`V01`–`V10`) | `uci_searches: 17`, `offline_replay_searches: 0`, `restore_ms: 262.12` | **10/10 PASS** (`task-577`) |
| `scripts/verify_study_position_tools.py` | Order VI (`VI01`–`VI12`) | `new_searches: 2`, `cache_searches: 0`, `network_denied: true` | **12/12 PASS** (`task-577`) |
| `scripts/verify_application_integration.py --strict` | Order VII (`VII01`–`VII16` einzeln) | `strict: true`, 32 `CommandId`s, 20.000 Aufgaben, `pv_head: e7e5`, V1->V15 Restore | **16/16 PASS** (`task-577`) |
| `scripts/verify_user_journeys.py` | Benutzerreisen (`UJ01`–`UJ16`) | Echte `Stockfish 19` Bot-/Analyse-Läufe + `0` Offline-Suchen beim Lösen + `UJ14` Vollrestore | **16/16 PASS** (`task-552`) |

---

## 5. Geschützte Bestandteile, offene Gates & Empfehlung für Auftrag VIII

- **Unveränderte geschützte Bestandteile:** `src/glide_shell/` (`0.6.2`), `design/` Logo-Master, `assets/` Figurensets/PNG-Atlanten, `LICENSE`, `pyproject.toml`, OneDrive-Checkout (verifiziert ohne Diff).
- **Noch offene technische / Plattform- / Owner-Gates:**
  1. Remote-CI-Matrix auf Windows/Linux/macOS (`Python 3.11` & `3.14`, `Tk 8.6` & `9`) via Branch-Push/PR nach Owner-Freigabe (`Q-019`).
  2. Native High-DPI-/Screenreader-/Ziffernblock- und Systemdialog-Sichtproben auf Zielgeräten.
  3. Allgemeine tote Stellungen jenseits von 4-Ply-Zwangsfolgen und geschlossenen Bauernsperren (`W05`).
  4. Lizenz- und Distributionsgates (`ADR-001` / `Q-001`, `Q-022`, `ADR-003`, `ADR-005` / `Q-004`, `ADR-006` / `Q-016`, `ADR-007` / `Q-023`).
  5. Upstream PR #201 in `n05a-design/glide-to-do` (Bento `0.4.0` / Shell `0.11.0`) als Ziel der Migration in Auftrag VIII.

Die damalige Einschätzung zur Migrationsbereitschaft beruhte auf der rekonstruierten Matrix. Maßgeblich ist der folgende Originalabgleich.

## 6. Fortsetzung – Abnahme am Integrationsstand

Ausgangs-HEAD `ed444488bcc998a04286f397e3584a37c96598d2`, geprüfter Funktionscommit `02cb86e650807b6d911093bd3fc493a7e3c01341`. Der isolierte `git merge-tree --write-tree origin/main HEAD` liefert den HEAD-Baum ohne Konflikte. Alle drei VII+-Ausgangscommits sind erhalten. `origin/main` war `29bea40df115a47d1e9abc012fd965eca4d723ae`.

- Die Originalprompts V, VI und VII waren in den projektbezogenen lokalen Ablagen lesbar. Der [Originalabgleich](../qa/PRODUCT_INTEGRITY_MATRIX.md#4-abgleich-mit-den-103-originalkriterien-aus-auftrag-vii) enthält alle 103 Original-IDs. Die historische Einstufung 97/2/4 bewertet rekonstruierte Prüfpunkte. Originalprompt VIII und historischer PR-Entwurf blieben in den geprüften Ablagen unauffindbar.
- PI-01/02/04/05/06 sind durch die gezielten nativen Regressionen belegt. In PI-03 sind 32 Handler registriert. Die Bibliotheksauswahl wurde auf den produktiven Handler umgestellt. Eine gelöschte Study-ID wird dort explizit abgewiesen. Explizite Studien- und Repertoire-IDs dürfen auch außerhalb der ersten Auswahlliste kein anderes Objekt öffnen. Andere UI-Einstiege verwenden weiterhin bestehende direkte Adapter. Ende-zu-Ende-Parität aller Commands, Revisionen und Einstiegspunkte bleibt offen.
- PI-07 erzwingt in Strict eine freigegebene Engine, einen geprüften Lichess-Paket-Hash und 20.000 Aufgaben. Der Strict-Lauf prüft 16 Headless-Checks mit historisch benannten IDs. [Die ursprünglichen E2E-Szenarien](../qa/PRODUCT_WORKFLOW_ACCEPTANCE.md#3-abgleich-mit-den-originalen-e2e-szenarien-vii) haben weitergehende Abläufe.
- Die begrenzte Regelsuche lässt ungeklärte Mattmöglichkeiten offen. Allgemeine tote Stellungen sind nur partiell belegt.

### Lokale Regression

macOS 27.2.1 arm64, Python 3.14.5, Tcl/Tk 9.0.3 Aqua. Profile für Tests und CLI waren isoliert. Unter Linux und Windows liefern die GitHub-Läufe den Plattformnachweis.

| Befehl | Ergebnis | Exit |
| --- | --- | ---: |
| `python3 scripts/ci_tests.py inventory` | 550 eindeutige IDs. Die Main-Basis enthält 543 davon, sieben kamen hinzu, keine entfallen. Headless/GUI Core/GUI Integration/Pytest sind disjunkt. | 0 |
| `PYTHONWARNINGS=error::ResourceWarning python3 scripts/ci_tests.py headless` | 361/361 in 80,753 s | 0 |
| `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 scripts/ci_tests.py gui --group core` | 84/84 in 32,995 s | 0 |
| `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1 python3 scripts/ci_tests.py gui --group integration` | 94/94 in 67,182 s | 0 |
| `python3 scripts/ci_tests.py pytest` | 11/11 in 0,14 s | 0 |
| `cd src && python3 -m glide_shell.selftest && python3 -O -m glide_shell.selftest` | Je 13/13 | 0 |
| `python3 -B scripts/build_brand_assets.py --check` | 41 abgeleitete Ausgaben stimmen mit den drei SVG-Mastern überein | 0 |
| `python3 scripts/verify_starter.py`, `python3 scripts/verify_document_links.py`, `python3 scripts/check_policy.py`, `python3 -m compileall -q src app scripts tests` | Erfolgreich | je 0 |
| `PYTHONPATH=src python3 -m chess_and_chains --version` und `--headless-check` | V.0.3.0 und Offline-Prototyp verfügbar | je 0 |

### Offline-Abnahme

Die vier Runner wurden unter `sandbox-exec -p '(version 1) (allow default) (deny network*)'` mit den bestehenden Stockfish-19- und Lichess-Artefakten ausgeführt. Die SHA-256-Werte stehen in Abschnitt 4. `--registry` und `--engine-id` sind für alle vier Läufe identisch. V erhielt per `--artifact-root` die lokale IV-B-Ablage, VI, Strict und UJ per `--pack-dir` den Elternordner des bestehenden Pakets. Der erneute Strict-/UJ-Lauf auf dem Funktionscommit verwendete eine isolierte Kopie des Pakets.

| Runner | Beobachtung | Exit |
| --- | --- | ---: |
| `verify_connected_learning.py` | V01–V10, 17 UCI-Suchen und 0 beim Offline-Replay, am übernommenen Funktionsstand `f9875e6` | 0 |
| `verify_study_position_tools.py` | VI01–VI12, reale Engine und realer Katalog, zwei neue Suchen und 0 bei Cache-Treffern, am übernommenen Funktionsstand `f9875e6` | 0 |
| `verify_application_integration.py --strict` | 16/16 Headless-Checks mit Stockfish 19 und Katalog-Hash, Original-E2E-Abdeckung partiell | 0 |
| `verify_user_journeys.py` | 16/16 Runner-Prüfpunkte. Sieben mit nativen Tk-Widgets oder -Callbacks, neun auf Service-/Domänenebene | 0 |

### Entscheidung und Übergabe

Die Veröffentlichung des Branches und der PR sind durch die Fortsetzung freigegeben. Die Original-E2E-Abdeckung bleibt ein Merge-Abnahmepunkt. Für VIII folgen zuerst die [offenen Originalnachweise](../qa/PRODUCT_INTEGRITY_MATRIX.md#4-abgleich-mit-den-103-originalkriterien-aus-auftrag-vii), danach die Review-/Merge-Entscheidung des Owners und die separate Framework-Freigabe. Das [Glide-Handover](../architecture/GLIDE_ECOSYSTEM_HANDOVER.md) enthält den verbindlichen Integrationsstand. Die Lizenz-, Design-, Kalibrierungs-, Zielgeräte- und Release-Entscheidungen bleiben offen. Rücknahme der Fortsetzung ist durch Revert der Funktionskorrektur möglich. Schema und Backups erfordern dafür keine Migration.

## 7. Closure der Originalanforderungen für PR #33

Funktionscommit `dca1dc8b1aba142fb6794dd4bd2bc99b17bb849e`, Basis
`29bea40df115a47d1e9abc012fd965eca4d723ae`, macOS arm64, Python 3.14.5,
Tcl/Tk 9.0.3 Aqua. Für den Funktionsnachweis wurden isolierte Profile
und lokale verifizierte Stockfish-19-/Lichess-Artefakte verwendet.

| Closure | Implementierung und Nachweis |
| --- | --- |
| A | Eindeutige typisierte Zurückweisung fehlerhafter Argumente, gebundene Spiel- und Kettenbestätigungen, begrenzte Request-Deduplizierung, Konsistenz ausgewählter Menü-/Widget-/Command-Pfade. Die [Zuordnung für 32 IDs](../qa/PRODUCT_INTEGRITY_MATRIX.md#5-produktive-application-command-zuordnung) weist offene Pfade aus. |
| B | Separater Original-Runner mit 16/16 Durchläufen, Exit 0 und einzelnen Szenarienprotokollen. Ausgeführte Schicht und Grenzen stehen in der [Workflow-Abnahme](../qa/PRODUCT_WORKFLOW_ACCEPTANCE.md#4-original-runner-am-closure-funktionsstand). |
| C | Gemeinsame Bibliothek ohne stille Typgrenzen, 10.000 Metadatensätze, stabile IDs und Snapshots bei Seitennavigation, Capability-Aktionen und stale CAS. Source Delete hält Übungs- und Versuchshistorie. |
| D | DAG-Diamant, atomare Ablehnung ungültiger Voraussetzungen, atomarer Sitzungswechsel samt Rollback, Schutz vor Wiederanlage abgebrochener Sitzungen, First-/Repeat-Kohorten ohne implizite Ratingvergabe, gemeinsame Studienpartiensuche und Nachweis mit 1.000 Partien. |
| E | Native neutrale Ansicht auf Shell 0.6.2, ausgewählte Ressourcen- und Recovery-Verträge, kontrollierte UCI-Verspätung und V14-Mischprofil mit Backup/Restore. |
| F | Alle Regelkernprüfungen erhalten. Acht Kombinationen der Schlagumwandlung mit PGN/FEN, Undo und Redo zusätzlich geprüft. Begrenzte tote-Stellungs-Beweise und physische Zielgeräte bleiben gesondert. |

### Reproduzierbare Regression und Offline-Abnahme

- `python3 scripts/ci_tests.py inventory`, 563 eindeutige IDs einschließlich aller 550 Ausgangs-IDs, Exit 0.
- Die Runner `headless`, `gui --group core`, `gui --group integration` und `pytest` sind über denselben CI-Runner getrennt und dokumentieren 369 Headless-, 84 Core-, 99 Integrations- und elf Figurensatztests. Die finalen Ausführungszeiten und Exitcodes werden am geprüften Head im PR ergänzt.
- Struktur, Links, Policy, Compileall, CLI und 41 Branding-Ausgaben geprüft, Exit 0. Shell-Selftest regulär und mit `-O` jeweils 13/13, Exit 0.
- V01–V10, VI01–VI12, Original-E2E-VII01–VII16 und UJ01–UJ16 unter `sandbox-exec -p '(version 1) (allow default) (deny network*)'`. Runner-Argumente und Artefakte aus Abschnitt 6, mit dem neuen Originalskript anstelle der historischen Strict-Checks. Keine Laufzeitdaten in Git.
- Push-/PR-CI, erneuter Prüfmerge und Windows-Schrittreserven werden headgenau in [PR #33](https://github.com/n05a-design/chess-and-chains/pull/33) dokumentiert. Der Workflow mit 20 Jobs und 270-s-Watchdog gehört zum unveränderten Main-Delta.

### Abnahmeentscheidung und Übergabe

**NICHT MERGE-BEREIT.** Die neuen Original-Szenarioläufe sind ausgeführt.
Die vollständige produktive Parität über sämtliche Einstiegspunkte bleibt
offen. Offen sind die vollständigen Payload-Feldverträge je Command,
der gemeinsame Teilimport-Vertrag für Studie und der native Recovery-
Nachweis unter produktiver Profilsperre. Die [Produktintegritätsmatrix](../qa/PRODUCT_INTEGRITY_MATRIX.md#4-abgleich-mit-den-103-originalkriterien-aus-auftrag-vii)
enthält die Einzelstatus und die verbleibenden kombinierten Bedien- und
Recovery-Nachweise. Der PR bleibt ein Draft.

Vor Auftrag VIII folgen die technische Restabnahme, die getrennte
Merge-Entscheidung und die explizite Framework-Freigabe.
