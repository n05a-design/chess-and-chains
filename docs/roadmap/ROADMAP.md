# Chess & Chains – Roadmap

**Aktueller Abgleich 12.12.2026 (Unified Appearance):** PR #88 ist gemergt (Main `8d9a4bc3`, Post-Merge-CI `48952967920` grün). Ein eigener PR (Branch `feat/v05-unified-appearance-settings`, Owner-Freigabe offen) überführt den `AppearanceDialog` mit transaktionaler Live-Vorschau in die gemeinsame SettingsView ([Bericht](../reports/2026-12-12_V050-unified-appearance-integration.md)). Danach folgt als unabhängiges Paket E2 (Studien im Hintergrund laden). Nachfolgende Absätze sind historisch.

**Stand 12.12.2026 (vor PR #88-Merge; historisch):** PR #87 ist gemergt (Main `90b8a464`, Main-CI `48920254250`, 34/34). Drei Korrekturen (CI-F01, Testisolation/SettingsView, Doku) kommen über PR #88 nach. Danach: AppearanceDialog-Parität in der SettingsView, dann E2 (Studien im Hintergrund laden). Nachfolgende Absätze sind historisch.

**Aktueller Abgleich 08.12.2026 (V0.4.1; Ziel V0.5.0):** GitHub-main `baf2cbd55878a2ce614bfa9d6c33e37e8312fb13` enthält PR #68–70 und #72–75 (PR #71 ersetzt); PR #75 bestand `48005261019` (26/26 inkl. `Checks gate`). `main` ist durch das aktive Repository Ruleset `Main Branch Protection` (`ID 28999036`, Required Check `Checks gate`) geschützt. Shell 0.13.3 / Bento 0.5.6 / System V1.122 bleiben gepinnt. F04, F07, F11, F12 sind technisch implementiert und in PR #72 integriert ([E12-Nachweis](../reports/2026-12-07_E12-ende-zu-ende-nutzerablaeufe.md)); persönliche und neue native Abnahme bleiben offen. Nächster technischer Upstream-Auftrag ist D110 (`n05a-design/glide-to-do`). Aktuelle CI- und Meilenstein-Gates siehe [Bestandsabgleich](../reports/2026-12-08_V05-local-first-reconciliation.md).

**Versionsstand: V.0.4.1 · 05.12.2026.** Der historische Pre-Glide Integrity Gate VII+ ist im [Nachweis vom 29.11.2026](../reports/2026-11-29_VII-plus-product-integrity.md) dokumentiert. Die aktuelle Roadmap priorisiert die noch offenen Owner-, Lizenz-, Plattform-, Ressourcen- und Installer-Gates; sie erklärt weder die frühere Integrationsbasis noch CI-Erfolg zu einer Produktfreigabe.
[Funktionsinventar F01–F26](FUNCTIONAL_CORE.md) ·
[IV-A](../reports/2026-11-28_IV-A-stockfish-integration-compliance.md) ·
[V-Integrationsgate](../reports/2026-11-29_V-final-integration-gate.md) ·
[VII+ Product Integrity](../reports/2026-11-29_VII-plus-product-integrity.md)

## Wo das Projekt steht

| Bereich | Erreicht | Fehlt bis zur Abnahme |
| --- | --- | --- |
| Regeln (W05) | Legale Züge, FEN/SAN/PGN, Remisregeln, Perft, tote Stellungen bei kurzen Zwangsfolgen und geschlossenen Bauernsperren | Allgemeine Erkennung toter Stellungen, Owner-Abnahme |
| Brett und Figuren (W06) | Tk-Brett auf Glide Shell `0.13.3` und Bento `0.5.6` (`AppHost`, `AfterScope`, `modal_session`, Light/Dark/System-Themes), Original V.06, Draufsicht V.04.2 und Klassisch V.05.1, PNG-Fallback, SVG-Brettvorschau mit Cache | Finale Inhaber-Bretter, native Sicht- und High-DPI-Prüfung |
| Bot (W07) | Lokale Offline-Partie mit Stockfish 19 auf Apple Silicon, sechs Presets technisch geprüft | Weitere Plattformen, statistische Kalibrierung und Distribution |
| Rätsel (W08) | Lokal verarbeitetes `lichess-core-20k` mit Seed, Ratingbändern bis 3000+ und SQLite-Index | Offline-Bündelung beschlossen. Vollständigen Katalog im nativen Installer abnehmen. [IV-B](../reports/2026-11-28_W08-IV-B-lichess-produktdaten.md) |
| Daten (W09) | SQLite v8 in Main, archivierte Uhrdaten, automatische Restore-Recovery und eigenständige Trainingskandidaten | Profile (Q-012), ADR-004, native Dialoge macOS/Linux |
| Bedienung (W10) | DE/EN, Tastaturwege, Brett als Text, Fokusrückgabe | Native Skalierung 150/200 %, Screenreader, Ziffernblock |
| Studios (E12) | Suchbare Studienbibliothek und integrierter Varianteneditor; WorkspaceHost-Einstiege für Opening Explorer/Repertoire, Endgame Lab und gespeicherte Positionen. Bestehende Daten-, Analyse- und Lernverträge bleiben maßgeblich. | Native Sicht-/Barrierefreiheitsprüfung, Plattformabnahme und verbleibende PARTIAL/NOT TESTED-Szenarien (F04/F07/F11/F12 technisch integriert) |
| Qualität (W11) | 26-Job-CI-Matrix inkl. `Checks gate` (PR #75 `48005261019`: 26/26), aktives `Main Branch Protection` Ruleset (`ID 28999036`), Policy-, Link-, Typ- (`mypy`), Lint- (`ruff`) und Manifestprüfung; reproduzierbare Entwicklungsumgebung mit `scripts/dev_environment.py` | Installations-, Offline- und Artefaktabnahme |
| Vertrieb (W12) | Offline-Komplettpaket beschlossen; interne native Builds für macOS arm64 und Windows x64 (PR #51) | Öffentliche Distribution wartet auf Lizenz-/Assetprüfung, native Abnahme und separate Erstfreigabe |

## Entscheidungen mit dem größten Hebel

Diese Owner-Entscheidungen geben die meiste blockierte Arbeit frei. Antwortformat und Vorschläge: [Offene Fragen](../questions/OPEN_QUESTIONS.md).

| Rang | Entscheidung | Gibt frei | Referenz |
| --- | --- | --- | --- |
| 1 | Lizenzprüfung der konkreten Stockfish-19-Auslieferung | Vertriebsmodell, jeder Installer | [ADR-001](../decisions/ADR-001_ENGINE_LICENSE.md), Q-001 |
| 2 | Lokal geprüfte Datenbasis für Connected Learning verwenden | Der Download und die lokale Realdatenverarbeitung sind für IV-B freigegeben | Q-022, [ADR-003](../decisions/ADR-003_PUZZLE_POLICY.md) |
| 3 | Ratingbereich und Paketgröße | Zuschnitt des mitgelieferten Rätselpakets | Q-008, Q-009 |
| 4 | Profilmodell (ein oder mehrere Profile) | Abschluss von W09, ADR-004 | Q-012, [ADR-004](../decisions/ADR-004_STORAGE.md) |
| 5 | Mock-Bot in Vorschau-Builds sichtbar oder ausgeblendet | Verhalten des Bot-Modus ohne echte Engine | Q-021 |
| 6 | Finale SVG-Bretter liefern | Abschluss der Brettgestaltung in W06 | Q-004, [Lieferformate](../../assets/boards/source/README.md) |
| 7 | Plattformpriorität und Apple Developer ID | Reihenfolge und Signatur der Installer | Q-007, Q-016, [ADR-006](../decisions/ADR-006_DISTRIBUTION.md) |
| 8 | Ablage des Arbeitsrepositorys außerhalb von OneDrive und Aufräumen der alten Checkouts | **Entschieden 07.12.2026** ([ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md)). Offen ist die praktische Migration: Inventar, Git-Sicherung, Klone je Rechner, Bestandsnachweis, Stilllegung des gemeinsamen `.git` | Q-025 |

## Nächste Aufgaben

E07-B ist in `main` integriert; weitere Shell-/Bento-Migrationen sind nicht
offen. Der [E07-B-Bericht](../reports/2026-11-30_E07B-glide-integration.md)
und das [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json)
dokumentieren die aktiven Pins. Offen bleiben die expliziten fachlichen,
visuellen, nativen und Owner-Abnahmen in der folgenden Liste.

Nur offene Arbeit. Erledigte Punkte stehen unten unter „Abgeschlossen“.

| Priorität | Arbeit | Nächster Nachweis |
| --- | --- | --- |
| 0 | D110 · Native Produktabnahme | Glide-Upstream integriert; Chess-&-Chains-Übernahme-PR mit separatem Merge-Gate. Reale Offline-Probe auf Windows steht aus. [D110-Nachweis](../reports/2026-12-08_V05-local-first-reconciliation.md#d110-übernahme-und-produktprüfung) |
| 0 | Dashboard-Finalisierung (E1–E5, [ADR-008](../decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)) | Auf `main` nach PR #65: Manufacturing-Consent-Headline, fehlende E2/E3-Regressionstests, Paritätsmatrix vor Entfernung des `DashboardDialog`, Katalogkarte gegen PR-#53-Vertrag prüfen. Sichtnachweise Light/Dark, DE/EN, 560/1280 px. |
| 0 | Q-025-Migration ([ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md)) | Schritte 1–10 je Rechner mit Bericht; braucht Zugriff auf den Mac des Inhabers, Windows-PC derzeit nicht erreichbar. |
| 1 | W10/W11 · Native Bedienabnahme | Manuelle Prüfung auf Windows und macOS bei 100/150/200 %, Screenreader-Stichprobe und physischer Ziffernblock. Regression und Protokollvorlage stehen im [Bediennachweis](../reports/2026-11-22_W10-W11-bedienabnahme.md). |
| 2 | W06 · Finale Brettgestaltung | Nach Lieferung der Inhaber-SVGs: Partie, Rätsel und beide Figurenansichten mit den Brettern prüfen, Assetregister mit Hashes ergänzen. |
| 3 | W05 · Tote Stellungen allgemein | Weitere verblockte Materialkombinationen und längere oder verzweigte Zwangsfolgen. Golden-Fixtures mit Quelle. [Bauernsperren](../reports/2026-11-21_W05-bauernsperren.md) |
| 4 | W09 · Native Dialoge | FEN-, PGN- und Ordnerdialoge auf macOS und Linux nativ prüfen. Profile nach Q-012. [FEN-Austausch](../reports/2026-11-21_W05-W09-fen-austausch.md) |
| Nach lokaler IV-A-Abnahme | W02/W07 · Plattformen und Kalibrierung | Native Engine-Abnahme auf weiteren Zielplattformen. Kalibrierumfang nach ADR-007 und Q-023 festlegen. |
| Offene Prüfung in Auftrag V/VII+ | Native Sonderfälle | Separate Bedienproben für einzelne Zugarten, Zeitzonenwechsel und zurückgestellte Systemuhr sowie Remote-CI-Matrix (Windows/Linux/Python 3.11). [Integrationsgate](../reports/2026-11-29_V-final-integration-gate.md) |
| W03 · Glide-Integration | Owner-Prüfung der aktiven Shell-/Bento-Pins und der Bedienabnahme; keine neue Framework-Migration | Inhaber |
| Separat | Komfort und Darstellung | Freiwillige Ketten-Teilersetzung separat planen. |
| Danach | W12 · Distribution | Interne Build-Pipeline steht seit Paket 4.1 ([Bericht](../reports/2026-12-05_P41-native-builds.md)). Offen: Installer-Abnahme, Lizenz- und Quellenbelege, Signaturen, Upgrade- und Offline-Tests, Inhaberfreigabe. Danach GitHub Releases und Software-Katalog. [Vertriebsstrategie](../release/RELEASE_STRATEGY.md) |

## Meilensteine bis 1.0 (PROPOSED)

Vorschlag zur Fortschreibung der historischen Zielmarken. Die Nummern gelten erst nach Owner-Bestätigung; der aktuelle Entwicklungsstand ist V.0.4.1 nach der [Versionspflege](../governance/GOVERNANCE.md#projektversion).

| Meilenstein | Inhalt | Ausgangskriterium | Blockiert durch |
| --- | --- | --- | --- |
| 0.3.0 · Interner Prototyp | Regeln, Brett, Bibliothek, Demo-Rätsel, DE/EN | W05, W06, W09, W10 ohne offene native Prüfpunkte; Owner-Abnahme der Bedienung | Native Abnahme, finale Bretter (optional als 0.1.x nachziehen) |
| Offline-Bot · Zielmeilenstein | Echte lokale Engine, kalibrierte Stufen | Vollständige Offline-Partie mit identifiziertem Binary; Kalibrierbericht | ADR-001, ADR-007, Q-021, Q-023 |
| Puzzle-MVP · Zielmeilenstein | Mitgeliefertes Rätselpaket, Profile, Fortschritt | Realdatenimport mit Bericht; P-05/P-06 erfüllt | Q-008, Q-009, Q-012, Q-022, ADR-003, ADR-004 |
| 0.9.0 · Release Candidate | Installer Windows/macOS, Lizenzhinweise, SBOM | Installations-, Update-, Deinstallations- und Offline-Nachweise je Plattform | ADR-005, ADR-006, Q-007, Q-016 |
| 1.0.0 · Release | GitHub Release und Software-Katalog | Ausdrückliches Owner-Release-Gate | Alle vorherigen |

## Abgeschlossen seit Einführung von V.0.0.1

Die Marmoransicht ist im Tk-Spielfenster umschaltbar. Normalbrett und
Marmoransicht verwenden dieselbe Partie. [Tk-Marmoransicht](../reports/2026-11-21_W06-marmoransicht-tk.md)

Der lokale Marmorprototyp unterstützt PGN- und FEN-Dateiaustausch sowie
eine per Tastatur bedienbare Zugwiedergabe. [Prüfnachweis](../reports/2026-11-21_W09-W10-marmorbrett-dateien-wiedergabe.md)

Das Puzzle Lab unterstützt Lernstandfilter, Versuchsverlauf, Neustart und
gestufte Hinweise. Aktive und gespeicherte Partien lassen sich separat
nachspielen. [Wiederholtraining](../reports/2026-11-21_W08-W09-wiederholtraining.md)
· [Rätselneustart und Partiewiedergabe](../reports/2026-11-21_W08-W09-raetselneustart-partiewiedergabe.md)

| PR | Inhalt | Merge-Lauf |
| --- | --- | --- |
| [#21](https://github.com/n05a-design/chess-and-chains/pull/21) | W06/W09/W10 · Desktop-Marmoransicht, PGN/FEN und Wiedergabe im WebGL-Prototyp | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44972693793) |
| [#17](https://github.com/n05a-design/chess-and-chains/pull/17) | W05 · Tote Stellungen bei geschlossener Bauernsperre | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44932980772) |
| [#16](https://github.com/n05a-design/chess-and-chains/pull/16) | W09 · Gespeicherte Partien in der Bibliothek suchen | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44932023205) |
| [#15](https://github.com/n05a-design/chess-and-chains/pull/15) | W10 · Brett als Text, Züge per Tastatur | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44931230803) |
| [#14](https://github.com/n05a-design/chess-and-chains/pull/14) | W05/W09 · FEN-Stellungen austauschen und spielen | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44916460337) |
| [#13](https://github.com/n05a-design/chess-and-chains/pull/13) | W06/W08/W09 · SVG-Brettcache und lokale Rätselpakete | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44909381782) |
| [#12](https://github.com/n05a-design/chess-and-chains/pull/12) | W10 · Auswahldialoge per Enter, Fokusrückgabe | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44905214890) |
| [#11](https://github.com/n05a-design/chess-and-chains/pull/11) | W05/W08/W10 · Folgecommits und Ablageabgleich | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44904083668) |
| [#10](https://github.com/n05a-design/chess-and-chains/pull/10) | W11 · Projektquellen und OneDrive-Stände zusammengeführt | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44901076786) |
| [#9](https://github.com/n05a-design/chess-and-chains/pull/9) | W10 · Brettfokus und Tastaturbedienung | [14/14](https://github.com/n05a-design/chess-and-chains/actions/runs/44869510471) |
| [#8](https://github.com/n05a-design/chess-and-chains/pull/8) | V.0.0.1 eingeführt, Roadmap abgeglichen | – |

Den Stand je Paket führt der [Paketabgleich](../reports/2026-11-21_W00-W12-paketabgleich.md), die lokale Ablage das [Dokumentations- und Ablageaudit](../reports/2026-11-21_W11-dokumentations-und-ablageaudit.md).

## Kritischer Pfad und Risiken

Lizenz-Gate → echte Engine → Kalibrierung → Installer → native Plattformabnahme → Release. Design, Rätselkatalog und Bedienabnahme laufen parallel. Keine Veröffentlichung vor Legal-, Quellen- und QA-Freigabe.

| Risiko | Wirkung | Gegenmaßnahme |
| --- | --- | --- |
| Konkrete Vertriebs-Lizenzprüfung offen | Öffentliche Weitergabe der Engine und des Installers gesperrt | Passende Quellen und konkrete Lizenzpflichten am Artefakt prüfen |
| Git-Repository in OneDrive | Konfliktkopien, Moduswechsel, CRLF-Drift, veraltete lokale Branches (am 05.12. 74 Commits Rückstand) | Klon je Rechner außerhalb von Sync-Ordnern nach der [Entwicklungsumgebung](../development/DEVELOPMENT_SETUP.md); Stilllegung nach [ADR-009](../decisions/ADR-009_GIT_ONEDRIVE_STORAGE.md) |
| Native Abnahme nur manuell möglich | TESTED ohne Plattformbeleg | Prüfprotokolle je Gerät unter `docs/reports/` |
| Kein Apple Developer ID | Unsigniertes macOS-Paket | Q-016 vor 0.9.0 klären |

## Historische Phasenplanung F0 vom 19.11.2026

Die Aufwandswerte stammen aus der ursprünglichen Planung. Die Tabelle bildet Abhängigkeiten und Ziele ab. Für anstehende Arbeit gilt die Priorisierung oben.

| Phase | Ziel | Geschätzte Intensivwochen* | Gate |
| --- | --- | --- | --- |
| F0 – Foundation | GitHub, SSOT, Scope, Rechte, Shell-Freeze, Marktposition | 1–2 | W00–W04 |
| F1 – Playable Core | Reines Schachmodell, Regeln, Board/Assets | 2–3 | W05–W06 |
| F2 – Bot Play | UCI und lokale, getestete Schwierigkeitsstufen | 1–2 | W07 + ADR-001 |
| F3 – Puzzle Lab | Lichess-Import, SQLite, Rating >= 1000, Lösungen | 2–3 | W08 |
| F4 – Product Experience | Save/Load, DE/EN, Design, Profile, Accessibility | 2–3 | W09–W10 |
| F5 – Distribution | Native QA, Lizenzen, Installer, Website/Packagemanager | 2–4 | W11–W12 |
| V1.1+ | Analysetools, Chain Training, weitere Engines, Öffnungs-Bibliothek | TBD | Neu entscheiden |

*Aufwand bei fokussierter Arbeit mit KI-Unterstützung, **nicht** verbindliche Kalenderwochen; Arbeit parallel zu Steps/Glide dauert länger.*

## Historische Zielmarken und Versionspflege

- **F0**: historisches Planungsstarterpaket.
- **v0.3.0**: kontrollierter interner Board-/Regeln-Prototyp.
- **v0.3.0**: Offline-Bot-Prototyp nach Lizenzentscheidung.
- **v0.3.0**: Puzzle-MVP + Profile/Save.
- **v0.9.0**: Release Candidate mit Plattformabnahmen.
- **v1.0.0**: Erst nach explizitem Owner-Release-Gate.

Die Zielmarken sind frühere Planungswerte. Die aktuelle Entwicklungsnummer wird gemäß [Versionspflege](../governance/GOVERNANCE.md#projektversion) fortgeführt. Der Umfang richtet sich nach den [Work Packages](WORK_PACKAGES.md).

Den Stand der Folgephase dokumentiert der [Bericht F13–F26](../reports/2026-11-27_F13-F26-functional-completion.md).

Den Stand von Auftrag III dokumentiert der [Bericht zur Engine- und Analyseintegration](../reports/2026-11-28_phase-a-completion-phase-b-engine-analysis.md).
