# Work Packages – aktive Abhängigkeitsmatrix

## 29.12.2026 · Nach PR #112

[CC41–47](../reports/CC41-47.md) auf Main e54893cd. Nächste Schritte sind die Windows-Prüfung von CC41, die native Stabilitätsprüfung und das getrennte Review vor einem Push. Designentscheidungen bleiben offen.

## V.0.4.1 · Korrekturphase für V.0.5.0 (28.12.2026)

PR #111 führte zum Dokumentationsstand `b8ba5cb1`. Beide internen Pakete stammen
aus `16dc0375`. Die persönliche Abnahme ist nach den visuellen Befunden unterbrochen.
[CC31–CC40](../reports/2026-12-28_CC31-40.md) bündelt Außenfluchten, Fachkarten, Engine-Bestätigung und
Regressionstests. Nächste Schritte sind die native Gegenprüfung auf beiden Plattformen
und die gesonderte Integrationsentscheidung. Erst danach die gemeinsame neue Baubasis festlegen.
Frühere Bauaufträge und CI-Zwischenstände gelten für den jeweils datierten Stand.

**Entwicklungsstand V.0.4.1 · Zielmeilenstein V0.5.0.** Den verifizierten Main-Stand führt die [Agentenübergabe](../handover/AGENT_HANDOVER.md). Diese Matrix führt die Arbeitspakete und ihre offenen Abnahmen.

**Historischer E07B-Recovery-Stand (13./14.12.2026):** Der [PQ13-Nachweis](../reports/2026-12-13_V05-m2-readiness-host-compliance.md) und der [E07B-Bericht](../reports/2026-12-13_E07B-glide-m2-integration.md) dokumentieren die frühere M2-Übernahme (Bento 0.9.1) und den F03/W05-Folgeauftrag. Diese Zwischenstufe ist durch PR #104 (UI01/UI02), PR #105 (D104), PR #106 (E07B Etappe A) und PR #107 (Einstellungsfokus) überholt.

**Historischer Integrationsstand (27.12.2026):** `main` (`16dc03750d82465a297503ef8081986f79dbceb4`) integriert PR #109 (`e33fe393`, CC09–CC12, Checks `52158390442` 34/34 + Native Builds `52158390443` 2/2) und PR #110 (`5f278e33`, E07B Etappe B, Checks `52136877582` 34/34) auf Glide `1.4.4` (Shell `0.24.1`, Bento `0.12.0`, System `V1.141.43`, Checkpoint `93c5cccf56c69cf0a5bd62692c0d57c1dd23e16766f86de4f9da68c1bfa50503`). Auf macOS arm64 sind `1.125/1.125` Tests, das offizielle interne macOS-arm64-Offline-DMG aus exakt `16dc0375`, das historische III/IV-B-Integrations-Gate (Schema 8 **PASS**) und der Q-025-Bestandsabgleich nachgewiesen. Für Windows x64 steht der korrespondierende native Offline-Installer-Build auf `16dc0375` noch aus. [Konsolidierter Bericht](../reports/2026-12-27_V050-consolidated-main-16dc0375-qualification.md) · [Packaging-Hardening-Bericht](../reports/2026-12-27_V050-macos-packaging-hardening-and-qualification.md)

**Historische Baseline (F0, 2026-11-19):** alle W00–W12 NOT_STARTED (in `project-manifest.json` als `foundation_baseline` erhalten).

**Historischer Konsolidierungsstand V.0.4.1 vom 04.12.2026, fortgeschrieben am 06.12.2026;
integriert in `main`** `d21f885ac70efef1784a836b8037d818761b8ff5` nach PR #49.
Die Arbeitsmatrix
führt W00–W12 weiter nach den belegten Teilumfängen und offenen Gates; kein
Paket wird durch den Versionswechsel oder grüne CI automatisch als vollständig
abgenommen markiert. `main` integriert E12 (PR #40), den
Ressourcenabschluss (PRs #42–#45), die Konsolidierung (PR #46), interne
native Builds (PR #51), den Offline-Erststart (PR #49) sowie PRs #48 und #52–#54. Der Main-CI-Lauf nach PR #54
bestand 20/20 Jobs. W02/W12
bleiben wegen konkreter Lizenz-, Ressourcen-/OneDrive- und Installerabnahmen
offen. Maßgeblich sind [Maschinenmanifest](../../project-manifest.json),
[Statusmodell](../governance/STATUS_MODEL.md),
[R02-Abschlussbericht](../reports/2026-12-04_R02-resource-handover-closure.md)
und [Konsolidierungsaudit vom 04.12.2026](../reports/2026-12-04_W00-W12-consolidation-audit.md).

| ID | Status | Umfang des Nachweises / offene Gate-Punkte |
| --- | --- | --- |
| W00 | TESTED | Struktur-, Status- und Linkprüfung; Dokumentations- und Ablageaudit vom 21.11.2026. Owner-Abnahme offen. [Audit](../reports/2026-11-21_W11-dokumentations-und-ablageaudit.md) |
| W01 | IN_PROGRESS | MVP-Vertrag und Fragenregister ausgearbeitet. ADR-000 und weitere Scope-Entscheidungen offen. |
| W02 | IN_PROGRESS | Rechte- und Engine-Vergleich dokumentiert. Lokales Stockfish-19-Inventar in IV-A geprüft. Offline-Bündelung beschlossen. Integrität der sechs Build-Eingaben belegt. Der Verifier-Vertrag unterscheidet gepinnte Build-Ressourcen von streng begrenzten, lokal-only Prüfsummeneinträgen. Konkrete Vertriebs-Lizenzprüfung und Installerinventar offen. [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) · [R02-Abschlussbericht](../reports/2026-12-04_R02-resource-handover-closure.md) |
| W03 | TESTED | Pin in `main`: Shell `0.27.3` und Bento `0.16.2` (Checkpoint `9d4ee02be0caa9b8`, System `V1.141.56`), integriert über PR #119. [Bericht](../reports/2026-12-31_E07B-checkpoint-0c663925.md). Vorher Checkpoint `93c5cccf56c69cf0a` über PR #110. Fokuswiederherstellung und Window-Geometry-Härtung (PR #107, PR #109). Owner-Abnahme und native Sicht-/Bedienabnahme bleiben offen. [Integration Gate](../../integrations/glide_shell/INTEGRATION_GATE.md) · [Konsolidierter Bericht](../reports/2026-12-27_V050-consolidated-main-16dc0375-qualification.md) · [Fokusbericht](../reports/2026-12-26_E07B-fokus.md) |
| W04 | IN_PROGRESS | Quellenrecherche, Connected System und Assetregister vorhanden. Freigabe der Markenexporte und Detailentscheidungen nach ADR-005 offen. |
| W05 | TESTED | Regelkern mit Remisansprüchen, Perft, FEN und PGN-Hauptvariante geprüft. Tote Stellungen werden in blockierten Bauernstrukturen und in begrenzten, auch verzweigten Zugfolgen erkannt; nach Zeitablauf entscheidet der Regelkern über die Mattmöglichkeit. Bekannte Lücken stehen in den Berichten, die Gesamtregelabnahme steht aus. [Allgemeine Erkennung](../reports/2026-12-31_W05-tote-stellungen-allgemein.md) · [Zeitablauf](../reports/2027-01-01_F03-mattmoeglichkeit-zeitablauf.md) · [Zwangsfolgen](../reports/2026-11-21_W05-mehrzuegige-tote-stellungen.md) · [Bauernsperren](../reports/2026-11-21_W05-bauernsperren.md) |
| W06 | TESTED | Tk-Brett mit **drei Figurensets (Original V.06 / Draufsicht V.04.2 / Klassisch V.05.1)**, PNG-Fallback-Atlas pro Set, Figurenset-Registry, Laufzeitwechsel im Einstellungsdialog und Menü. Tk-9-Brettvorschau und Perspektivwechsel bleiben erhalten. Finale Inhaber-Bretter, native Sichtprüfung, High-DPI und Barrierefreiheit stehen aus. [Figuren V.02→V.03](../reports/2026-11-21_W06-figurenschatten-v02.md) · [Brettvorschau](../reports/2026-11-21_W06-svg-brettcache.md) · [Lokaler 3D-Marmorprototyp](../reports/2026-11-21_W06_marmorbrett-3d.md) · [Handoff 2026-11-25](../reports/2026-11-25_W06-piece-set-registry.md) |
| W07 | TESTED (Stockfish 19, macOS arm64) | Lokale Registry, Offline-Partien, Analyse und sechs Presets im begrenzten Benchmark geprüft. Stockfish 19 mit separatem NNUE auf macOS arm64 geprüft. Plattformabnahme, statistische Kalibrierung und konkrete Vertriebs-Lizenzprüfung offen. [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) [IV-A](../reports/2026-11-28_IV-A-stockfish-integration-compliance.md) |
| W08 | TESTED (Realdaten auf macOS und Windows) | Offline-Builder mit Qualitätsgrenzen und Seed. Das nach Q-022 freigegebene 20k-Paket wurde auf Windows mit identischem JSONL- und Index-Hash reproduziert, lokal installiert und im nativen Puzzle-Lab einschließlich Backup/Restore geprüft. Alle 20.000 Rätsel der gepinnten OneDrive-ZIP erneut validiert. [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) · [IV-B auf macOS](../reports/2026-11-28_W08-IV-B-lichess-produktdaten.md) · [Windows-Folgeprüfung](../reports/2026-11-30_W00-W12-masterprogramm-ii.md#iv-b-folgeprüfung-unter-windows) · [Training](../reports/2026-11-21_W08-W09-raetselneustart-partiewiedergabe.md) |
| W09 | TESTED | PGN/FEN-Austausch, Bibliothekssuche, Partiewiedergabe und SQLite-Rücksicherung geprüft. Lokale Rätselpakete behalten getrennten Fortschritt und die letzte Auswahl über Neustarts. Manuelle Systemdialogabnahme, Q-012 und ADR-004 offen. [FEN](../reports/2026-11-21_W05-W09-fen-austausch.md) · [Suche](../reports/2026-11-21_W09-partiebibliothek-suche.md) · [Wiedergabe](../reports/2026-11-21_W08-W09-raetselneustart-partiewiedergabe.md) · [Rücksicherung](../reports/2026-11-21_W09-sichere-wiederherstellung.md) |
| W10 | TESTED | Feldfokus und DE/EN-Rätselthemen in `main` geprüft. PGN-Import, Export und Abbruch per Tastatur mit Fokusrückkehr in PR #12 geprüft. Brett als Text mit Tastaturzügen in PR #15. Native Systemskalierung, physischer Ziffernblock und Screenreader stehen aus. [Dialogtastatur](../reports/2026-11-21_W10-dialogtastatur.md) · [Brett als Text](../reports/2026-11-21_W10-brett-als-text.md) |
| W11 | TESTED | PRs #12 bis #17 mit je 14/14 Jobs nach dem Merge in `main`, einschließlich nativer GUI-Tests auf Windows und macOS für Python 3.11 und 3.14. R02 PR #44/#45 und die zugehörigen Main-Commits bestanden jeweils 20/20 Jobs; PR #75 (`baf2cbd`) bestand 26/26 Jobs inkl. `Checks gate` (`48005261019`) und aktivierte das `Main Branch Protection` Ruleset (`ID 28999036`). Native Installations-, Offline- und Artefaktabnahme stehen aus. [Ablageaudit](../reports/2026-11-21_W11-dokumentations-und-ablageaudit.md) · [R02-Bericht](../reports/2026-12-04_R02-resource-handover-closure.md) · [Reconciliation-Bericht](../reports/2026-12-08_V05-local-first-reconciliation.md) |
| W12 | BLOCKED | Historische lokale Integrität der Build-Ressourcen ist belegt; eine neue direkte Prüfung im kanonischen OneDrive-Bestand wurde in diesem Workspace nicht ausgeführt. [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md) Öffentliche Distribution wartet auf konkrete Lizenz- und Assetprüfung, Plattformabnahme und separate Erstfreigabe. [Vertriebsstrategie](../release/RELEASE_STRATEGY.md) · [aktueller Scope-Nachweis](../reports/2026-12-04_W00-W12-consolidation-audit.md) |

## V0.5.0 Appearance-Integration

Stand 12.12.2026: **INTEGRATED** in PR #89 (`f5aa4701`), [Post-Merge-CI erfolgreich](https://github.com/n05a-design/chess-and-chains/actions/runs/48959299591). Gemeinsame SettingsView mit transaktionaler Live-Vorschau, Persistenz und Paritätsmatrix. Die persönliche Abnahme bleibt offen. [Bericht](../reports/2026-12-12_V050-unified-appearance-integration.md)

## Performance E2 · Asynchrones Laden großer Studien

- **Basis:** V0.4.1, `main` `f5aa4701`. PR #88 einschließlich CI-F01 ist seit `8d9a4bc3` integriert.
- **Umsetzung:** Glide TaskQueue mit revisionsgebundener Leseverbindung, kooperativem Abbruch und schrittweisem Variantenbaum. Navigation und Knotenauswahl folgen ADR-010.
- **Gate:** Vergleichbare native Messungen, Lifecycle und vollständige Pflichtmatrix am E2-Head. [E2-Bericht](../reports/2026-12-12_V05-E2-asynchronous-study-loading.md)
- **Integration:** PR #90 ist seit `7e85bd0` in Main, mit [34/34 Jobs im Post-Merge-Lauf](https://github.com/n05a-design/chess-and-chains/actions/runs/48965180686). Persönliche Plattformabnahme und V0.5.0-Freigabe bleiben getrennt.

## Performance E3 · Start und Offline-Ressourcen

- **Basis** Main `7e85bd0` nach PR #90 und erfolgreiche 34-Job-Post-Merge-Matrix.
- **Umsetzung** Gezielte Erzeugung von Zugkandidaten bei der vollständigen Validierung, kurze Scheduler-Pausen im abbrechbaren Rätselkatalogimport und gezielte Statusaktualisierung in Home.
- **Gate** Vergleich auf derselben nativen Hardware mit dem echten Bundle, D110-Probe mit Wiederanlauf und `Checks gate` am exakten Remote-Head. [E3-Bericht](../reports/2026-12-12_V05-E3-startup-resource-performance.md) · Owner-Entscheidung im PR.

## Performance E4 · Rendering und Figurenatlanten

- **Basis** E2, Unified Appearance und E3 integriert auf `main` `e336354` nach PR #91.
- **Umfang** SVG-Master und Bandwahl erhalten. Tk 8.6 dekodiert nur benötigte PNG-Bänder. Tk 9 nutzt bevorzugt SVG. Der Interpreter-Cache teilt Bänder und bereits vorhandene Kacheln.
- **Gate** RGBA-Vergleich für 756 Kacheln, drei vergleichbare Läufe je nativer Runtime, Paket- und Lifecycle-Prüfung sowie alle Pflichtjobs am E4-PR-Head. [E4-Bericht](../reports/2026-12-12_V05-E4-rendering-performance.md).
- **Integration** [PR #92](https://github.com/n05a-design/chess-and-chains/pull/92) in `main` `e5a3b72`. [Post-Merge-CI 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/48981186923).

## V.0.5.0 · Produktqualifikation

- **Integriert** PQ01–PQ03 in `30a0c2f` (PR #93), Windows-x64-Offline-Installer mit eigenem Build-Receipt. [Qualifikationsbericht](../reports/2026-12-12_V05-product-qualification.md).
- **Fortsetzung** PQ04 Studioaktionen, Tabellenspalten, Lesbarkeit und Position-Studio-Abstand. PQ05 privater macOS-arm64-Kandidat. [Technische Nachweise](../reports/2026-12-12_V05-global-ux-native-continuation.md).
- **PQ06/PQ07** Live-Lokalisierung und gemeinsame Bauquelle, Windows-Installations- und Offline-Nachweis. [PQ06/PQ07](../reports/2026-12-13_V05-localization-cross-platform-acceptance.md).
- **PQ08** Korrigierter Windows-Offline-Installer aus `daaf84d` installiert und geprüft. Produktbasis entspricht dem lokal hashverifizierten macOS-DMG aus `b7c008e`. [Technische Plattformmatrix](../reports/2026-12-13_V05-final-technical-acceptance.md).
- **PQ09** Die drei installierten Mac-Fachproben bestanden. Der schmale Brett-Canvas wurde reproduziert und korrigiert. [PQ09-Nachtrag](../reports/2026-12-13_V05-macos-technical-closeout.md).
- **PQ11** Owner-Befunde haben Vorrang. [Layout und Bundle-Engine](../reports/2026-12-13_V05-layout-engine-reliability.md)
  führen die technischen Nachweise und die offenen Grenzen. Windows-Paketparität
  folgt mit der nativen Windows-Toolchain auf dem PQ11-Produktstand.
- **Offen** Windows-Offline-Kandidat zum Canvas-Fix, systemseitig getrennter Offlinelauf, persönliche Abnahme und Distribution. Backlog P2: beschnittene DE-Spalte „Gespielt“ in der Eröffnungswerkstatt.

## W03-Nachlauf · D110

D110-Lifecycle-Korrekturen und die Navigation nach
[ADR-010](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md) sind in
`main` integriert. Der [Integrationsbericht](../reports/2026-12-12_V05-final-integration-gate.md)
führt PR #87/#88 sowie den technischen Nachweis. Das
[Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json) bindet Commit und
Checkpoint. Die persönliche Plattformabnahme bleibt offen.

## E11-I – Integration Checkpoint

**Status:** COMPLETE as of 02.12.2026. PR #39 is merged; its CI passed 20/20
jobs and Main-CI succeeded at that checkpoint. The local E11 regression passed
621 tests on macOS 27.2.1 / Python 3.14.5. The earlier checkpoint below records the
pre-integration state and is retained as historical evidence.

- PRs #36–#39 are merged; no E11 reimplementation or integration work remains.
- The E12 branch is based directly on the verified integrated main.
- [E11-I checkpoint and handoff](../reports/2026-12-02_E11I-integration-checkpoint.md)

## E12 – Opening, Study, Endgame & Position Studios

**Status:** IMPLEMENTED in `main` / AUTOMATED ACCEPTANCE PARTIAL. E12-A's
searchable local study library and E12-B's embedded editor, synchronized
BoardCanvas, interactive variation tree, analysis handoff and validated
Connected Learning handoff are preserved. The final integration makes the
Opening, Endgame and Position workspaces actionable through local-source
selection, repertoire prioritization/training, endgame themes/evidence and the
existing position editor. Existing domain repositories, CAS, PGN, evidence,
analysis validation and learning contracts remain authoritative; no parallel
chess/storage implementation or schema migration was added.

- E12-A: implemented and preserved in its own local commit; original report
  remains unchanged.
- E12-B: study editing and context-preserving Analysis/Connected Learning
  handoffs implemented and locally committed.
- E12-C/D: local Opening Explorer sources and repertoire edges are selectable,
  sortable and trainable; Endgame topics and evidence are explicit; saved
  positions retain the existing editor and its validation/launch contracts.
- E12-E: repertoire training creates/resumes the existing personal
  `TrainingChain` and checkpoint; study-source and position handoffs retain
  their existing entity identities and offline behavior.
- E12-F: automated evidence and all 22 scenarios are recorded individually in
  the [final integration report](../reports/2026-12-02_E12-final-studio-integration.md).
- Native visual/accessibility acceptance at 860×700 and 1280×800,
  Windows/Linux validation, runtime network trace and each scenario marked
  PARTIAL or NOT TESTED remain open. See [E12-A](../reports/2026-12-02_E12-study-workspace.md),
  [E12-B](../reports/2026-12-02_E12B-integrated-study-editor.md) and the
  [E12-F report](../reports/2026-12-02_E12-final-studio-integration.md).

## E11 – Local Chess Coach

**Status:** IMPLEMENTED in `main` / TESTED locally; feature PR and main CI are
integrated. The real LM Studio model and native platform acceptance remain
open.

- E11-A: strict schema, move, engine, mate and best-move validation plus
  deterministic fallback and bounded session cache.
- E11-B: opt-in local provider setup, loopback endpoint validation, explicit
  connection/model probes and persistent settings.
- E11-C: position-bound coach inspector inside Analysis Studio using the
  canonical TaskQueue and stale-result/disposal lifecycle.
- E11-D/E: DE/EN beginner/intermediate/advanced explanations and completed
  puzzle solution explanations use verified lines and offline knowledge facts.
- E11-F/G/H: existing knowledge topics, deterministic summaries and in-memory
  cache are reused; no private model answers or raw failures are persisted.

## E10 – Analysis Studio

**Status:** IMPLEMENTED in `main` / TESTED locally; current main CI is green.
Native platform acceptance remains open.

- E10-A: dedicated `WorkspaceHost` view for saved games, saved reports and the
  current game.
- E10-B: synchronized board, SAN move list, first/end/previous/next navigation
  and variant preview.
- E10-C: Tk/Bento line graph with real CP, mate and missing-value semantics.
- E10-D: existing `critical_moments` categories and thresholds feed the inspector.
- E10-E: existing MultiPV/Cache/Registry/AnalysisService contracts remain the only
  engine and variation source.
- E10-F: critical-position candidate saving reuses `_save_training_position`.
- E10-G: existing optional local coach remains unchanged and is not opened automatically.
- E10-H: saved `analysis_reports` and cache entries are the archive source;
  no migration was required.

## E09 – Product Workspace & Connected Learning

**Status:** IMPLEMENTED in `main` / TESTED locally; current main CI is green.
Native platform and release acceptance remain open.

- E09-0: Explanation UI migrated to the canonical Glide `TaskQueue`; 10 isolated
  runs and the targeted GUI tests passed.
- E09-A: Existing `WorkspaceHost`, `NavigationState` and command IDs now include
  Home, Play and Training entry points without replacing an active game.
- E09-B: Connected Learning workspace is connected to real due reviews,
  personal exercises, active checkpoints, Puzzle Lab, Endgame Lab and openings.
- E09-C: Existing saved-game → analysis → candidate → personal exercise →
  resume/train UI journey remains implemented and covered by local integration tests.
- E09-D: Coach behavior remains optional/offline; no new provider or network dependency.
- E09-E: Workspace progress uses existing learning aggregates and explicit
  small-sample/empty states; no invented Elo, streak or gamification metrics.

| ID | Workstream | Prompt | Prerequisite | Verbindliches Gate | Zielphase |
| --- | --- | --- | --- | --- | --- |
| W00 | Repo-/Starter-Inventar & Dokumentations-SSOT | [`prompts/00_MASTER_BOOTSTRAP.md`](../../prompts/00_MASTER_BOOTSTRAP.md) | keine | Clone/HEAD, F0-Struktur, README/MANIFEST/AGENTS, Link- und Manifestprüfung protokolliert | F0 |
| W01 | Produktvertrag & offene Owner-Fragen | [`prompts/01_PRODUCT_SCOPE.md`](../../prompts/01_PRODUCT_SCOPE.md) | W00 | Blick auf Nutzergruppen, MVP/Nicht-Ziele, Q-Register und ADR-000; Blocker markiert | F0 |
| W02 | Legal, Engines und Rechte | [`prompts/02_LICENSE_ENGINE_GATE.md`](../../prompts/02_LICENSE_ENGINE_GATE.md) | W00 | Belegte Rechte-/Engine-Matrix und konkrete Lizenzprüfung der nach ADR-001 beschlossenen Bündelung | F0 |
| W03 | Glide-Shell-Audit und Modulreuse | [`prompts/03_GLIDE_SHELL_AUDIT.md`](../../prompts/03_GLIDE_SHELL_AUDIT.md) | W00 | Aktuellster Referenz-Commit, isolierbare Komponenten, Lizenz-/Testplan, Rollback; keine Komplettkopie | F0 |
| W04 | Wettbewerb, UX, Design & Assetinventar | [`prompts/04_COMPETITOR_DESIGN_RESEARCH.md`](../../prompts/04_COMPETITOR_DESIGN_RESEARCH.md) | W00 | Quellenbasierte Konkurrenzmatrix, Designsystem-Vorschlag, Asset-Herkunft und Wireframe-Fragen | F0 |
| W05 | Headless Chess Domain | [`prompts/05_CHESS_CORE.md`](../../prompts/05_CHESS_CORE.md) | W01/W02 | Regelkonformer FEN/PGN-Zugablauf mit vollständigen Prüfungen, ohne GUI/Engine-Verflechtung | F1 |
| W06 | Board, SVG, Interaktion | [`prompts/06_BOARD_UI.md`](../../prompts/06_BOARD_UI.md) | W03/W05 | Original-SVG-Rendering, Boardinteraktion, DPI/Keyboard, native UI-Gates | F1 |
| W07 | Offline-UCI-Engines & Bots | [`prompts/07_UCI_BOTS.md`](../../prompts/07_UCI_BOTS.md) | W02/W05 | UCI-Lifecycle, Fehlerbehandlung, dokumentierte Skills, physischer Offline-Test | F2 |
| W08 | Puzzle Packs, Training | [`prompts/08_PUZZLE_PIPELINE.md`](../../prompts/08_PUZZLE_PIPELINE.md) | W05 | Rechtssicherer Import, erste UCI-Aktion, Ratingminimum, Datenqualitätsberichte | F3 |
| W09 | Storage, Profile, Save/Load | [`prompts/09_STORAGE_PROFILES.md`](../../prompts/09_STORAGE_PROFILES.md) | W05/W08 | Getrennte Nutzerdaten, Migrations- und Restore-Proben, PGN/FEN-Roundtrip | F4 |
| W10 | DE/EN, Accessibility und UX-Polish | [`prompts/10_I18N_ACCESSIBILITY.md`](../../prompts/10_I18N_ACCESSIBILITY.md) | W06/W09 | DE/EN-Katalogparität, Keyboard-/Kontrast-/Scaling-Abnahmen | F4 |
| W11 | QA, Sicherheit und Nachweiskette | [`prompts/11_QA_CI_AUDIT.md`](../../prompts/11_QA_CI_AUDIT.md) | W05–W10 | Echte CI/OS/Offline-/Lieferartefakt-Belege, offene Fehler, keine erfundenen Gates | F5 |
| W12 | Releases, WinGet, Homebrew, Webseite | [`prompts/12_RELEASE_HANDOFF.md`](../../prompts/12_RELEASE_HANDOFF.md) | W02/W11 | Signierte/validierte Installer nach Owner-Freigabe; Paketmanager nur nach realer Distribution | F5 |

## Nächster Schritt je Paket

| ID | Nächster Schritt | Wartet auf |
| --- | --- | --- |
| W00 | Owner-Abnahme der Struktur | Inhaber |
| W01 | ADR-000 bestätigen, Q-010/Q-011 beantworten | Inhaber |
| W02 | Konkrete Stockfish-/NNUE-Vertriebsform und Quellenangebot prüfen | Fachkundige Rechtsprüfung |
| W03 | Owner-Abnahme des [integrierten Framework-Pins](../../GLIDE_INTEGRATION_MANIFEST.json) | Inhaber |
| W04 | Markenexporte nach ADR-005 freigeben | Inhaber |
| W05 | Weitere verblockte Stellungen und längere Zwangsfolgen | – |
| W06 | Finale Bretter prüfen, native Sichtprüfung | Bretter (Q-004), Gerät |
| W07 | Reale Engine auf weiteren Plattformen abnehmen und Kalibrierumfang festlegen | Plattformartefakte, ADR-007, Q-023 |
| W08 | 20k-Paket beim Offline-Erststart eines vollständigen Installers prüfen | Native Installationspakete |
| W09 | Native Dialoge macOS/Linux, Profilmodell | Q-012, ADR-004 |
| W10 | Skalierung, Screenreader, Ziffernblock und visuelle Abnahme der integrierten UI01/UI02-Oberflächen ([ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)) nativ prüfen | Gerät / Inhaber |
| W11 | Installations- und Offline-Abnahme; Q-025-Migration nach [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) | W12-Artefakte; Zugriff auf die Rechner des Inhabers |
| W12 | Vollständige Installer bauen, Lizenzbestand und Offline-Erststart prüfen | Plattformauswahl, Lizenz- und Assetprüfung |

## Masterprogramm II

Das [maschinenlesbare Arbeitsregister](MASTER_PROGRAM_II.json) enthält die
50 Paketkennungen des zweiten Nachtauftrags. Verifizierte Ergebnisse,
relative Nachweise und die Reihenfolge der Wiederaufnahme stehen im
[Abnahmebericht](../reports/2026-11-30_W00-W12-masterprogramm-ii.md).
Die obenstehenden W-Pakete bleiben fÃ¼r die Produktabnahme maÃŸgeblich.

## Auftragsregeln

Keine implizite Freigabe eines Arbeitspakets durch die Existenz der jeweiligen Promptdatei. Jede Umsetzung erzeugt einen Bericht in `docs/reports/` mit SHA, diffs, Umgebung, ausgeführten Befehlen und Exitcodes. Erst nach geprüfter Abnahme `status` in `project-manifest.json` und dieser Matrix aktualisieren. Nicht blockierende Aufgaben dürfen parallel bearbeitet werden; gemeinsame Dateien nur über koordinierten Branch/PR-Prozess.
