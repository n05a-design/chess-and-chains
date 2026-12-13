# V.0.5.0 · PQ11 – UI Harmonization, Layout Integrity & Bundled Engine Reliability

**13.12.2026 · interner Entwicklungsstand V.0.4.1 · KI-unterstützte Rekonstruktion durch ChatGPT auf Basis der Codex-Arbeit.**

Dieser nachträgliche Bericht ersetzt die fehlende PQ11-Dokumentation. Quellen sind der versionierte Quellcode, die Regressionstests, die Agentenübergabe und die vom Inhaber bereitgestellten Codex-Sitzungsauszüge. Sitzungsberichte sind von unabhängig überprüften GitHub-Befunden getrennt; fehlende Originalnachweise werden nicht durch erfundene Messwerte ersetzt.

**Aktualisierung:** PQ11 ist über [PR #100](https://github.com/n05a-design/chess-and-chains/pull/100)
integriert. Main `e7e47787` bestand [34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/49127774182).
Die nachfolgenden historischen Prüfstände bleiben zur Nachvollziehbarkeit
erhalten. Der [PQ12-Nachtrag](2026-12-13_V05-brand-consistency-product-candidate.md) führt den aktuellen Kandidaten und
die ausstehenden Plattformprüfungen.

## Ausgangslage

- Main-Basis: `d69e49cd9a5afa17f4aa91a49951c6869800c9bf` nach [PR #99](https://github.com/n05a-design/chess-and-chains/pull/99), [Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49118326291).
- PQ11-Branch: `fix/v05-layout-and-bundled-engine-reliability`, vor Dokumentationskorrektur [24424dd](https://github.com/n05a-design/chess-and-chains/commit/24424dd2283459f9435e565804cfc2c70f39cb3e), drei Commits vor und keinen hinter der genannten Main-Basis. [PR #100](https://github.com/n05a-design/chess-and-chains/pull/100).
- Historischer PQ10.1-Blocker laut Codex: macOS arm64, kein autorisierter nativer Windows-x64-Rechner verfügbar, kein Cross-Build. Windows-Baucommit, Installer, SHA-256, installierte Canvas-Prüfung bei beiden Fenstergrößen und Paketparität offen. Der damalige Entwurfs-PR #99 auf `9499c61` meldete [34/34 Jobs](https://github.com/n05a-design/chess-and-chains/actions/runs/49111710216); der damalige Main-Lauf auf `cf119e57` meldete zunächst 32/34 und einen [Wiederholungslauf](https://github.com/n05a-design/chess-and-chains/actions/runs/49111191203/attempts/2). Dies sind historische Angaben, nicht der aktuelle PQ11-CI-Status. Laut Codex keine neuen Windows-Artefakte oder Prüfnachweise in OneDrive für PQ10.1.

## Implementierung (im Git-Stand verifiziert)

Der Codex-Sitzungsauszug nennt als Ausgangsfehler die Wiederherstellung der Bot-Sitzung vor der Prüfung des aktuellen Offline-Bundles. Die folgenden Änderungen sind im Branch nachweisbar.

| Bereich | Implementierter Umfang |
| --- | --- |
| Start und Sitzungswiederaufnahme | `ui/app.py`: gespeicherte Bot-Sitzung wartet auf asynchrone Bundle-Prüfung; erneute Wiederherstellung nach dem Provisionierungsergebnis. Historische Engine-Referenz bleibt bei identischem umgezogenem Bundle erhalten. |
| Engine-Identität | `resources/provisioning.py`: `matches_bundled_relocation` vergleicht frühere und aktuelle Bundle-Freigaben anhand von Argumenten, Binärhash, Optionen und Ressourcenhashes. Nur der vom Provisionierer gesetzte EvalFile-Pfad darf bei der Identitätsprüfung normalisiert werden. Alte Freigaben bleiben erhalten. |
| Bundle-Integrität | `resources/bundled.py`: fehlende verifizierte NNUE-Ressource wird als Problem gemeldet. Produktpakete erlauben keinen Entwicklungs-Mock als Ersatz; eine gültige bewusst ausgewählte externe Engine bleibt möglich. |
| Engine-Dialog | `ui/app.py` und `i18n/catalog.py`: explizite Statusanzeige, Auswahl der mitgelieferten Engine, Prüfaktion, Fehlerdetails und erweiterte externe UCI-Auswahl auf Deutsch und Englisch. |
| Navigation und Studio-Geometrie | `ui/app.py`, `ui/glide_views.py`, `ui/studio_views.py`: Workspace-Abstände, responsive Studienbibliothek/Editor-Aufteilung und Leerzustand der Positionsliste. Kein neuer Navigationszustand. Die von Codex genannte fehlende Ausrichtungsmöglichkeit des gepinnten Glide-Buttons bleibt als Framework-Grenze zu prüfen; keine bestätigte Upstream-Korrektur. |
| Opening und Endgame | `ui/opening_dialog.py`, `ui/endgame_dialog.py`: responsive Brettgröße (220–520 px angeforderte Höhe), Workspace-Abstände; Opening-Spaltenbreiten anhand lokalisierter Überschriften und Font-Messung, unter anderem „Gespielt“. Native Sichtabnahme weiterhin offen. |

Vertragsgrundlage: [ADR-006](../decisions/ADR-006_DISTRIBUTION.md), [ADR-010](../decisions/ADR-010_NAVIGATION_WORKSPACE_ARCHITECTURE.md), [Agentenübergabe](../handover/AGENT_HANDOVER.md).

## Regressionstests und CI

Im Quellstand vorhanden:

- `tests/test_app_integration.py::test_saved_bot_session_waits_for_identical_relocated_bundle`: synthetisches Bundle provisionieren, Bot-Partie speichern, Installationsverzeichnis verschieben, mit demselben Profil öffnen; Provider wartet zunächst, anschließend bleibt die historische Engine-Referenz erhalten, kein Engine-Wechsel wird gespeichert und der neue Pfad wird verwendet.
- `tests/test_offline_bundle.py::test_moved_app_preserves_previous_approval_for_saved_games`: prüft neue Profil-ID bei Umzug, Identitätsübereinstimmung der Freigaben, Ablehnung manipulierter Referenz und Ungültigkeit des früheren Launch-Pfades.

[PR-CI auf 24424dd](https://github.com/n05a-design/chess-and-chains/actions/runs/49122214024), Zwischenstand bei der Rekonstruktion:

- Dokumentationsjob FAIL: `python scripts/verify_document_links.py` meldete drei Verweise auf den fehlenden PQ11-Bericht (Roadmap, Berichtsindex, Agentenübergabe).
- Weitere unabhängige Fehler in Shell-GUI-Jobs auf Linux/Tk und Windows. Die eingesehenen Linux-Logs (Tk sowie Tk 9, Python 3.11) belegen `test_position_list_starts_on_workspace_content_edge` in `tests/test_spacing_design_compliance.py`, Zeile 208: erwarteter Abstand `WORKSPACE_MARGIN` = 12, gemessener Abstand 0. Beide Jobs endeten mit Exitcode 1. Ursache im Detail und übrige Shell-Logs sind noch zu untersuchen; Test nicht abschwächen.
- Static checks and security policy sowie mehrere Headless-/GUI-Integrationsjobs meldeten success; daraus folgt keine vollständige PQ11-Qualifikation. Der Lauf war beim Abruf noch nicht vollständig abgeschlossen.

Die Berichtsergänzung korrigiert die fehlende Linkdestination, nicht die Layoutregression. Die sieben relativen Ziele dieses Berichts wurden über GitHub auf Existenz geprüft. Die vollständige CI muss auf dem neuen Commit erneut laufen. Kein lokaler Testlauf in dieser Rekonstruktionssitzung: Zugriff auf die native Entwicklungsumgebung fehlt; keine neuen Test-PASS-Aussagen oder Exitcodes werden fingiert.

## Nativer macOS-Kandidat (Codex-Sitzungsbericht, nicht unabhängig verifiziert)

Laut dem vom Inhaber bereitgestellten PQ11-Auszug wurde ein neuer privater macOS-DMG auf Apple Silicon gebaut. Die Offline-CLI erkannte Stockfish 19 und alle 20.000 Rätsel. In der aus dem DMG kopierten App antwortete Stockfish auf e2e4 und schloss eine Analyse ab. Die App startete mit demselben isolierten Profil aus dem neuen Installationspfad. Der Auszug bestätigt jedoch nicht ausdrücklich den vollständigen Abschluss der installierten Sitzungswiederaufnahmeprüfung. Der exakte Baucommit, Dateiname, SHA-256, CLI-Kommandos, Exitcodes, Geometrieprotokolle und Screenshots liegen dieser Rekonstruktion nicht vor. Die älteren [PQ09-Paketdaten](2026-12-13_V05-macos-technical-closeout.md) dürfen nicht dem neuen PQ11-DMG zugerechnet werden.

## Offene Gates und nächste Schritte

| Gate | Status / nächste Aktion |
| --- | --- |
| PQ11 Quelländerungen | IMPLEMENTED für den beschriebenen Umfang; vollständige automatisierte Qualifikation offen. |
| Dokumentation | Fehlende Datei rekonstruiert; Linkprüfung und Pflichtmatrix auf Folgecommit bestätigen. |
| Layout | Shell-GUI-Regression ursächlich beheben; gefüllte und leere Positionsliste, Navigation, Opening/Endgame und Study bei 860 × 700 und 1280 × 800, DE/EN, Standard-/großer Schrift und nativer Zielumgebung prüfen. |
| macOS | Original-DMG, Baucommit, SHA-256 und native Protokolle wiederfinden und prüfen; insbesondere gespeicherte Bot-Partie nach App-Pfadwechsel. |
| Windows x64 | BLOCKED in der berichteten macOS-Sitzung; nativen vollständigen Offline-Installer auf demselben freigegebenen Produktquellstand bauen und installieren; Bundle, Canvas, Sitzungswiederaufnahme und Paketparität verifizieren. |
| GitHub | PR #100 offen; keine Integration in Main ohne ausdrückliche Freigabe und erfolgreiche Pflichtmatrix. |
| OneDrive | PQ11-Artefakte, lokale SHA-256-Sicherung und Cloud-Synchronisation nicht unabhängig verifiziert. Originale nach ADR-009 inventarisieren; keine Löschung oder Überschreibung. HANDOVER_READY nicht gesetzt. |
| Abschluss | Technical Freeze, physisch getrennter Offlinelauf, persönliche Abnahme, DPI, Screenreader, Lizenz-/Corresponding-Source-Prüfung, Signierung, Notarisierung und öffentliche Erstfreigabe bleiben getrennt offen. |

Weiterarbeit nach [Abnahmeplan](../handover/HUMAN_ACCEPTANCE_PLAN.md), [Statusmodell](../governance/STATUS_MODEL.md) und [Ablagevertrag](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md). Keine neue Owner-Entscheidung, keine öffentliche Freigabe und kein Merge durch diese Rekonstruktion.

## PQ11 – Nachqualifikation und Fehlerkorrektur

Datum: 13.12.2026
Umgebung: macOS, Apple Silicon, Python 3.14
Ausgangscommit: 42160f3

### Behobene Befunde

- Native Tk-Layoutblockade in der deutschen Endspielwerkstatt
  bei 1280 x 800 und grosser Schrift.
- Diagnose mittels faulthandler und Configure-Ereignisprotokoll.
- Nachgewiesene Layout-Oszillation zwischen 514 und 515 Pixeln.
- Stabilisierung des responsiven Textumbruchs durch Hysterese
  in studio_actions.py.
- Positionseditor-Test an den vorgesehenen Leerzustand angepasst.
  Der verbindliche Workspace-Abstand von 12 Pixeln bleibt erhalten.
- Engine-Relocation-Test verwendet eine tatsaechlich verschobene,
  binaeridentische Engine statt eines neu erzeugten Test-Bundles.
- Keine Abschwaechung der Engine-Integritaetspruefungen.

### Native lokale Qualifikation

| Pruefung | Ergebnis | Laufzeit |
| --- | --- | --- |
| Deutscher Studio-Einzeltest | 1/1 PASS | 12.046 s |
| Layout-Testgruppe, Lauf 1 | 11/11 PASS | 49.159 s |
| Layout-Testgruppe, Lauf 2 | 11/11 PASS | 50.049 s |
| Offline-Bundle-Testgruppe | 29/29 PASS | 0.759 s |
| Foundation / Status | PASS | - |
| Dokumentationsverlinkungen | PASS | - |
| Security Policy | PASS | - |
| Git Diff Check | PASS | - |

Nachweis: vom Owner bereitgestellte native Terminalprotokolle.

Die gezielten lokalen Regressionstests sind bestanden.
Die vollständige plattformuebergreifende CI, Windows-Validierung,
erneute Paketqualifikation und OneDrive-Nachweise bleiben offen.

Technical Freeze: NOT APPROVED.
