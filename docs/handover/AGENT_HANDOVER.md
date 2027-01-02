# Chess & Chains – Agentenübergabe

## 01.01.2027 · Main nach PR #122

INTEGRATED in `main` `dbf17a6a` (Tree `e0c65321`), [Main-Lauf 53182374241](https://github.com/n05a-design/chess-and-chains/actions/runs/53182374241)
mit 34 von 34 Jobs grün. Enthalten sind PR #116 (Studien-PGN, Prüfstufen Q1 bis Q5), PR #117 (W05) und die Inhalte von
PR #115 (E07B) und PR #118 (F03), beide in PR #119 gebündelt. PR #122 ergänzte
Ergebnistexte, die Nachweise der offenen W05-Stellungen und die Dokumentation. `work/product` ist gelöscht, neue Arbeit zweigt von `main` ab.

- **Framework-Pin:** Checkpoint `9d4ee02be0caa9b8` (Glide `7bd5e4d2`, System V1.141.56), Shell `0.27.3`, Bento `0.16.2`,
  Consumer-QA `1.2.0`. Der Inhaber gab Übernahme und Merge am 01.01.2027 technisch frei.
  [Nachweis und Rückweg](../reports/2026-12-31_E07B-checkpoint-0c663925.md)
- **Regeln:** [W05, tote Stellungen](../reports/2026-12-31_W05-tote-stellungen-allgemein.md) und
  [F03, Ergebnis nach Zeitablauf](../reports/2027-01-01_F03-mattmoeglichkeit-zeitablauf.md).
- **Kopfzeile (PR #124 bis #126, 02.01.2027):** Navigationsknopf der Shell ganz rechts in allen Bereichen, ohne Design- und
  Einstellungsknopf. Verhalten am Brett: [ADR-010, Regeln 3 bis 5](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md).
- **Offen:** persönliche Abnahme, neue Installationspakete. Dock, zweiter Monitor,
  DPI-Stufen und Screenreader sind nicht geprüft. Die Projektversion bleibt V.0.4.1.

## 29.12.2026 · Nach PR #112

[CC41–47](../reports/CC41-47.md) auf Main e54893cd. Nächste Schritte sind die Windows-Prüfung von CC41, die native Stabilitätsprüfung und das getrennte Review vor einem Push. Designentscheidungen bleiben offen.

## V.0.4.1 · Korrekturphase für V.0.5.0 (28.12.2026)

PR #111 führte zum Dokumentationsstand `b8ba5cb1`. Beide internen Pakete stammen
aus `16dc0375`. Die persönliche Abnahme ist nach den visuellen Befunden unterbrochen.
[CC31–CC40](../reports/2026-12-28_CC31-40.md) bündelt Außenfluchten, Fachkarten, Engine-Bestätigung und
Regressionstests. Nächste Schritte sind die native Gegenprüfung auf beiden Plattformen
und die gesonderte Integrationsentscheidung. Erst danach die gemeinsame neue Baubasis festlegen.
Frühere Bauaufträge und CI-Zwischenstände gelten für den jeweils datierten Stand.

## V.0.5.0 – Konsolidierter Main `16dc0375` & macOS-Paketqualifikation (27.12.2026)

- **Paketbasis (`16dc0375`):** `16dc03750d82465a297503ef8081986f79dbceb4` (Tree `b1b7caacfa5b3f2a2e810f3ae05b85e8eb5b570a`). Integriert **PR #109** (`e33fe393`, CC09–CC12: `52158390442` 34/34 SUCCESS, `52158390443` 2/2 SUCCESS) und **PR #110** (`5f278e33`, E07B Etappe B: `52136877582` 34/34 SUCCESS). Die qualifizierte Vorgängerbasis `e33fe393` (Shell `0.23.2` / Bento `0.11.0`) bleibt als Vergleichsstand erhalten.
- **Aktiver Glide-Pin (`GLIDE_INTEGRATION_MANIFEST.json`):** Glide `1.4.4` (`e0ab6d03654093aa9934b214d33f8500b9125f95`), Shell `0.24.1`, Bento `0.12.0`, System `V1.141.43`, Checkpoint `93c5cccf56c69cf0a5bd62692c0d57c1dd23e16766f86de4f9da68c1bfa50503`. Projektversion bleibt `V.0.4.1`.
- **macOS-arm64-Qualifikation auf exakt `16dc0375`:** `1.125/1.125` Tests (`744` Headless, `11` Pytest, `129` Shell, `118` Workflows, `123` Integration), `3/3` Shutdown-Probe mit Stockfish 19 + NNUE + 20k, Etappe-B-UI-/PQ09-/Canvas-Proben + 4 Retina-PNGs sowie offizielles internes macOS-arm64-Offline-DMG (`ChessAndChains-0.4.1-macos-arm64-offline.dmg`, SHA-256 `e86352ae866d64003b246185e3eab0a5e88d76a76e06dc043eecb7c31ff272c5`) inkl. Mount/Install/Erststart/Neustart/Deinstallationscheck bestanden. Details im [konsolidierten Qualifikationsbericht](../reports/2026-12-27_V050-consolidated-main-16dc0375-qualification.md).
- **Damals vorgesehene Schritte (durch CC31–CC40 überholt):**
  1. Auf nativem Windows-x64-Host exakt auf `16dc03750d82465a297503ef8081986f79dbceb4` das Gegenstück `ChessAndChains-0.4.1-windows-x64-offline.exe` bauen und nach `OneDrive/.integration-handover/V0.5.0-Consolidated-16dc0375/windows-x64/` sichern (Folgeauftrag dort hinterlegt).
  2. Post-Merge-Main-CI [`52173431526`](https://github.com/n05a-design/chess-and-chains/actions/runs/52173431526) nach macOS-Runner-Freigabe abschließen.
  3. Persönliche 22-Szenarien-Abnahme auf Windows und macOS, netzgetrennten OS-Lauf, Rechts-/Lizenzprüfung (ADR-001/ADR-006), Signierung/Notarisierung sowie D2B-Reconciliation und V.0.5.0 Technical Freeze getrennt entscheiden.

## V.0.5.0-Packaging-Hardening & macOS-Qualifikation (27.12.2026)

- **Historischer Ausgangsstand:** `8b4a0a12abad98a18edeb70948429ead082602c2` (PR #108 gemergt). Aktiver Glide-Pin unverändert: Shell `0.23.2`, Bento `0.11.0`, System `V1.141.21`, Checkpoint `c4f322ae26da1d21`. Projektversion bleibt `V.0.4.1`.
- **Packaging-Branch (PR offen, kein Merge):** `fix/packaging-runtime-license-discovery` (Commits `d8d1b65` und `aae931b`, plus Dokumentations-Commit). Behebt Python-Lizenzermittlung (`sysconfig` stdlib / Homebrew / Linux) **und** die Tcl/Tk-Verwechslung auf macOS, ergänzt `license_notices_provenance` im Receipt und stellt `scripts/probe_native_shutdown.py` auf isolierte Kindprozesse um (`3/3` Exit `0` auf Aqua Tk `9.0.3`). Details im [Abschlussbericht](../reports/2026-12-27_V050-macos-packaging-hardening-and-qualification.md).
- **Erhaltene Qualifikationsnachweise (`a9c1b026`):** macOS arm64 `1.114/1.114` Tests (`0` Skips), `11/11` Produktproben (PQ09.1–PQ09.3, PR #108, Canvas `860×700`), `176/176` WCAG-`view_title`-Kontraste, `8/8` Retina-PNGs, **`verify_integration_gate.py` Schema 8 PASS** (aus echtem OneDrive-Archiv `IV-B` + `IV-A/stockfish-19/test-profile/learning/`). Windows-`.exe` (`a9c1b026`) und lokaler Mac-Diagnose-DMG (`aae931b`) sind **historische/diagnostische** Artefakte.
- **Offene Main-CI `52115789076` (Versuch 2):** `31/33` Jobs grün; `workflows` wegen Runner-Kapazität fehlgeschlagen, `integration` queued. Kein Codefehler.
- **Separater Arbeitspunkt – D2B-Reconciliation:** Im lokalen Mac-Checkout `~/Developer/chess-and-chains/` (`feat/v05-d2b-storage-app-typing`, `cef0dca4`) liegen 12 geänderte Dateien und der nicht in `main` enthaltene Bericht `docs/reports/2026-12-07_D2B-storage-application-typisierung.md`. Unverändert erhalten und nach ADR-009 gesichert unter `OneDrive/Github/Sicherungen/Chess-and-Chains/D2B-Reconciliation-2026-12-27/` (`5/5` SHA-256 OK, Bundle verifiziert).
- **Nächste ausführbare Schritte:**
  1. PR `fix/packaging-runtime-license-discovery` prüfen und nach gesonderter Owner-Freigabe mergen.
  2. Neuen gemeinsamen sauberen Bau-Commit festlegen und **beide** offiziellen V.0.5.0-Kandidaten (Windows x64 `.exe`, macOS arm64 `.dmg`) daraus neu bauen und risikobasiert qualifizieren.
  3. Persönliche 22-Szenarien-Abnahme je Plattform (`NOT TESTED`), Live-Install/Uninstall, netzgetrennten OS-Lauf, VoiceOver-/Display-Skalierung, Rechts-/Lizenzprüfung (ADR-001/ADR-006) sowie unabhängige OneDrive-Cloud-Prüfung durchführen.
  4. D2B-Reconciliation separat bewerten; historisches OneDrive-`.git` nicht eigenmächtig stilllegen.

## V.0.5.0-Produktfinalisierung & technische Qualifikation (27.12.2026)

- **Kanonischer Ausgangsstand (`main`):** `3198af7da935d50bc924d322be2b9b3a77b2e00a` (PR #104 UI01/UI02, PR #105 D104, PR #106 E07B Etappe A, PR #107 Fokuswiederherstellung integriert).
- **Main-CI:** Lauf [`52023598046`](https://github.com/n05a-design/chess-and-chains/actions/runs/52023598046) auf `3198af7da935d50bc924d322be2b9b3a77b2e00a` **bestanden (34/34 Jobs)**; PR #106 Main-CI [`51804370112`](https://github.com/n05a-design/chess-and-chains/actions/runs/51804370112) (34/34) und PR #107 Branch-CI [`52013311670`](https://github.com/n05a-design/chess-and-chains/actions/runs/52013311670) (34/34) ebenfalls grün.
- **Damals aktiver Framework-Pin:** Glide 1.4.1 (`effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643`), Shell 0.23.2, Bento 0.11.0, System V1.141.21, Checkpoint `c4f322ae26da1d21b410c47d52525995ed097c2180b85c2d8c5e2cf5adadb4dd`.
- **Bearbeitungsbranch:** `feat/v050-product-finalization-qualification` im separaten Windows-Klon außerhalb OneDrive.
- **Umgesetzte Produkt- und SSOT-Korrekturen:** Einstellungsfokus-Härtung für deaktivierte Aktionsknöpfe (`ui/settings_window.py` + Regressionstests), Behebung des PQ08-P2-Spaltenbeschnitts in der Eröffnungswerkstatt (`ui/opening_dialog.py`, `ui/studio_views.py`, `ui/endgame_dialog.py` + Regressionstest), vollständige UI01/UI02-, Stockfish-19-/20k-, D110-Shutdown-, Q-025- und E07B-Etappe-B-Prüfung sowie SSOT-Konsolidierung im [Abschlussbericht](<../reports/2026-12-27_V050-product-finalization-qualification.md>).
- **Nächste ausführbare Schritte:**
  1. Autorisierten Push / PR / Merge für `feat/v050-product-finalization-qualification` nach Owner-Freigabe ausführen.
  2. Auf macOS arm64 aus demselben finalen Commit-SHA das interne macOS-DMG bauen und die drei offenen Mac-Fachproben (PQ08/PQ09) durchführen.
  3. Persönliche Owner-Abnahme (22 Szenarien in [HUMAN_ACCEPTANCE_PLAN.md](HUMAN_ACCEPTANCE_PLAN.md)), systemseitig netzlosen Offlinelauf, 150/200-%-Skalierung und Screenreader-Stichprobe durchführen.
  4. Rechts- und Lizenzprüfung (Stockfish 19 GPLv3 Corresponding Source, NNUE-Provenienz, OFL-1.1/Asset-Lieferinventar), Signierung/Notarisierung sowie Q-025-Restmigration (macOS-Bestand + Stilllegung gemeinsames `.git` nach [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md)) abschließen.

## Historischer Stand · E07B Einstellungen am 26.12.2026

Etappe A ist mit #106 in Main c550a864 integriert. Der Host stellt beim Neuaufbau der Einstellungen den Fokus der Aktionsknöpfe wieder her. [Nachweis und Rückweg](../reports/2026-12-26_E07B-fokus.md). Die persönliche Abnahme und der Pin-Wechsel für Etappe B bleiben offen.

## Historischer Stand der Etappe A vom 25.12.2026

OWNER APPROVED am 25.12.2026, IMPLEMENTED auf `claude/project-thread-gslksn`, nicht INTEGRATED. Aktiver Pin im Branch: `c4f322ae26da1d21` (Shell 0.23.2, Bento 0.11.0, System V1.141.21). `place_dialog` und die Komponentengalerie halten die Aktionszeile oberhalb der Taskleiste. [Prüfnachweis und Rückweg](../reports/2026-12-25_E07B-etappe-a-checkpoint-c4f322ae.md). Offen: Merge-Freigabe, native Sicht- und Bedienabnahme unter Windows und macOS, DPI, Screenreader. Ältere Pin-Angaben darunter bleiben Historie.

## UI02 – Gemeinsame lokale Windows-Qualifikation (14.12.2026)

Brettfokus und UCI-Testfixture lokal konsolidiert; [gemeinsamer Prüfnachweis](../reports/2026-12-14_UI02-combined-qualification.md), Coverage 82%. Ältere Nachweise darunter bleiben getrennt. Owner-Sichtabnahme und lokale Git-Sicherung, anschließend autorisierter Push und CI für den neuen Commit offen. Kein Framework-Wechsel.

## UI02 – Spielorientierte Brettansicht (14.12.2026)

Separater Host-Kandidat auf `31f2bb2`: redundante Brettdesignleiste entfernt; die bestehenden Schachbrett-Einstellungen sind der zentrale Bearbeitungsort. [Native Größenmessung und gezielte Prüfungen](../reports/2026-12-14_UI02-board-focus.md). Sichtabnahme, Gesamtmatrix und Übernahme in PR #104 offen. UCI-Nachtrag getrennt erhalten; kein neuer Framework-Pin.

## UI02 – UCI-Testfixture und Windows-Vollqualifikation (14.12.2026)

Separater lokaler Nachtrag auf `31f2bb2`: Windows-Venv-Redirector nur in der stdlib-Testfixture umgangen. Windows-Vollqualifikation: 1101 Produkt-Tests bestanden, ein Aqua-Skip, 82 % Coverage (Mindestgrenze 78 %), 32/32 Framework-Selbsttests. [Prüfbericht](../reports/2026-12-14_UI02-uci-windows-qualification.md). Brettfokus-Kandidat bleibt getrennt; nach dessen Prüfung Änderungen kontrolliert zusammenführen und Gesamtstand neu qualifizieren. Kein neuer Framework-Pin, keine macOS-, Merge-, Release- oder OneDrive-Cloud-Freigabe.

## UI01 – Dashboard-Springer (14.12.2026)

Lokaler Host-Nachtrag auf `04798e80`: dynamische Kontur (`view_title`), Hell-/Dunkelfüllung, Schatten, 208/312 px und Anker unten rechts. Der [Prüfbericht](../reports/2026-12-14_UI01-mascot-theme.md) dokumentiert den bereitgestellten Windows-Nachweis (124/124 GUI-Tests, sechs weitere Prüfbereiche). Keine Änderung des E07B-Pins, keine Freigabe zur Migration. Owner-Sichtabnahme und vollständige Produktmatrix separat; GitHub- und OneDrive-Persistenz erst nach Nachweis. Die bisherige UI01/UI02-Übergabe darunter bleibt historisch erhalten. Als Nächstes den lokalen Nachtrag prüfen und nach gesonderter Freigabe auf PR #104 übertragen; Glide-FW09 unabhängig qualifizieren.

UI01-CI-Nachlauf: Springer-Groessenasserts lokal korrigiert, alle drei GUI-Gruppen und Headless bestanden (1090/1 Skip); SHA-256-geschuetzte Quelldateien gegen Checkout-Konvertierung gesichert. Neuer Remote-Lauf und Freigabe offen. Details im [Springer-Pruefbericht](../reports/2026-12-14_UI01-mascot-theme.md).

## Transferable UI01/UI02 source branch (14.12.2026)

`feature/ui01-ui02-dashboard` contains the actual UI01/UI02 source, tests, documentation and all seven previously withheld source/runtime assets. The owner explicitly authorized public source-branch publication of these assets when running the transfer script; product redistribution and release approval remain separate and open. The original source SHA-256 inventory remains in the recovery branch.

The runtime framework remains the E07B pin: Shell 0.18.0 / Bento 0.9.1. No FW01–FW07 source is vendored here. The separate host adapter is available in recovery commit `1ecc0cb2721ba4bf78efcf403809be6132f22378` at `development-recovery/2026-12-14/Chess-host-adapter-and-polish.patch`. Apply only after a qualified upstream checkpoint has been authorized and adopted.

Historical local evidence: 16 checks passed (1,101 product tests passed, one skipped, 32 framework selfchecks). The current commit adds source-branch publication metadata; actual commit checkout checks are recorded locally. Main CI requalification, native visual approval, installer and full post-migration tests remain open. No merge or release authorization. No OneDrive cloud verification.

Next: finish Glide gallery diagnosis on `feature/fw01-fw07-unified-surfaces`, version/register/manifests and full upstream CI; then adopt an approved checkpoint, integrate the Chess adapter and perform product QA. AI-assisted implementation and transfer; human review required.

**Stand 14.12.2026 · Interner Entwicklungsstand V.0.4.1.** V.0.5.0 ist der
Zielmeilenstein. Für die Einrichtung gilt die [Entwicklungsanleitung](../development/DEVELOPMENT_SETUP.md).
Jede Sitzung beginnt mit `python3 scripts/dev_environment.py check`.

## Lokaler UI01/UI02-Kandidat (14.12.2026)

Auf Basis des gemergten E07B-Main `47b67a45e761959cd3b8ab4ce0cba905462060f6`
liegt ein separater lokaler UI01/UI02-Entwicklungsstand vor. PR #103 bestand
34/34 Pflichtjobs; die Main-Nachqualifikation war zuletzt nicht erfolgreich
abgeschlossen. Sie bleibt Integrationsgate. Der lokale Designkandidat ist
nicht mit Main gleichzusetzen. Der [UI01/UI02-Prüfbericht](../reports/2026-12-14_UI01-UI02-local-design-candidate.md)
führt Änderungen, Nachweise und Grenzen. Nächster eigener Quellauftrag:
gemeinsame Glide-Button- und Sidebar-Oberflächen nach M3-Gate und Freigabe.
Kein direkter Patch an den gepinnten Lieferkopien; keine neue Pin-Freigabe.

## Integrierter Stand

- `main` enthält PQ13 über [PR #102](https://github.com/n05a-design/chess-and-chains/pull/102)
  auf `a3d820e` mit [34/34 Main-CI-Jobs](https://github.com/n05a-design/chess-and-chains/actions/runs/49156837298).
- [E07B-Recovery](../reports/2026-12-13_E07B-glide-m2-integration.md):
  Owner-Freigabe vom 14.12.2026 für `6fbd4ecdba38d265` (Shell 0.18.0,
  Bento 0.9.1, System V1.133.2). Auf dem Integrationsbranch zu
  [PR #103](https://github.com/n05a-design/chess-and-chains/pull/103)
  implementiert; lokale Windows-Produktmatrix: 1095 bestanden,
  ein plattformbedingter Aqua-Skip. GitHub-CI und Merge-Status siehe PR.
  Historische Pakete behalten ihre ursprünglichen Bauquellen.
  Nachfolger ist [E07B Etappe A](../reports/2026-12-25_E07B-etappe-a-checkpoint-c4f322ae.md) mit `c4f322ae26da1d21`.
- Navigation und Einstellungen folgen [ADR-010](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md).
  Den aktiven Shell-/Bento-Pin führt das [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json).
- Aufgaben und Abhängigkeiten stehen in den [Work Packages](../roadmap/WORK_PACKAGES.md).
  [Berichtsindex](../reports/README.md) und [Änderungsverlauf](../../CHANGELOG.md)
  führen technische Nachweise und abgeschlossene Implementierungen.

## Historische Nächste Schritte (Stand 14.12.2026)

1. Die vollständige E07B-Pflichtmatrix auf dem damaligen Branch-HEAD qualifizieren (zwischenzeitlich mit PR #106/#107 und Main-CI `52023598046` abgeschlossen; siehe aktuellen Abschnitt oben).
2. Den [persönlichen Abnahmeplan](HUMAN_ACCEPTANCE_PLAN.md) je Plattform
   durchführen. Physisch getrennten Offlinelauf, DPI und Screenreader belegen.
3. Konkrete Lieferinventare, Corresponding Source, Lizenzfreigabe,
   Signierung, Notarisierung und öffentliche Erstfreigabe nach der
   [Lizenzstrategie](../legal/LICENSE_STRATEGY.md) und dem
   [Distributionsvertrag](../decisions/ADR-006_DISTRIBUTION.md) klären.
4. Die Ablagemigration nach [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md)
   mit nachgewiesenen Sicherungen fortsetzen. Die private Projektkopie führt
   die Artefakte unter `.integration-handover/INDEX.md`. Lokale Integrität,
   optionalen unabhängigen Cloudabruf und GitHub-Persistenz gemäß [Statusmodell](../governance/STATUS_MODEL.md) belegen.

## Logo V.03 · Übergabe (09.12.2026)

Die drei neuen Chess-&-Chains-Master sind in der [Logo-Referenz](../../design/01_Logo/README.md)
dokumentiert. **Offener Folgeauftrag:** Chess-&-Chains-Kataloglogo und PNG-Fallback
in **Glide und STEPS** aus V.03-03 übernehmen. Der Logo-Vertrag nennt den
Austauschpfad und die Framework-Grenze.

## Historische Übergaben

Die [Übergabechronik bis einschließlich PR #95](https://github.com/n05a-design/chess-and-chains/blob/424f5553a65c739729d65fb507d8df4898e27639/docs/handover/AGENT_HANDOVER.md)
liegt unverändert in Git. Sie enthält frühere Branchstände, CI-Läufe,
Ressourcenprüfsummen und die ursprünglichen Übergaben zu D110, E2–E4 und
P1.4-B/C. Für die Fortsetzung gelten die Schritte oben.

## D104 host-only development slice (2026-12-15)

Host-owned bot-level dropdown and DE/EN action copy; existing main Shell 0.18.0 / Bento 0.9.1 retained. Shared D104 Shell 0.19.1 / Bento 0.10.1 and standards migration remain pending qualified upstream checkpoint and owner merge. No native UI, release or cloud-sync acceptance is claimed. AI-assisted; human review required.
