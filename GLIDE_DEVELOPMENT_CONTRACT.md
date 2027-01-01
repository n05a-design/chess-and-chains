# Glide-Entwicklungsvertrag für Chess & Chains

## Produktentwicklung und Prüfstufen

Verbindlich ab 31.12.2026 für die Arbeitsplanung. Frühere pauschale Vollprüfungen pro Änderung oder Wartepflichten zwischen Produkten entfallen. Bestehende Pflichtprüfungen, Merge-, Sicherheits-, Fach- und Release-Gates sowie Inhaberfreigaben bleiben uneingeschränkt wirksam.

Priorität haben nutzbare Funktionen, Fehlerbehebung, Bedienbarkeit und Design, Leistung und Stabilität sowie regelmäßige Releases. Jedes Produkt folgt eigener Roadmap, Version und Abnahme auf seinem festgelegten Shell-/Bento-Stand. Glide First regelt die Wiederverwendung. Keine allgemeine Foundation-Arbeit ohne Produktbedarf. Pro gemeinsamem Schnitt genau ein Integrationsstand, Plattformen liefern Befunde und Gegenproben. Upgrades nur gebündelt bei konkretem Bedarf, Fehler, Kompatibilitätsänderung oder Meilenstein über bestehende Checkpoints und Verträge. Keine automatische Migration.

Risiko und Auswirkungen entscheiden. Sicherheit, Datenintegrität oder grundlegende Stabilität können auch bei einer Zeile eine höhere Stufe verlangen.

| Stufe | Umfang |
|---|---|
| Q1 isolierte Korrektur | Fachtest, betroffene Geometrie, notwendige Statik und direkte Regression |
| Q2 Produktfunktion | Betroffene Units und Integration, Positiv- und Negativfälle, Datenintegrität und benachbarte Abläufe |
| Q3 Komponente | Selbsttests, öffentliche API, Kompatibilität, betroffenes Layout und Design, relevante Consumer und Lieferabgleich |
| Q4 Meilenstein | Gebündelte vollständige Produktprüfung, relevante Plattformen, Performance, Integrität, Stabilität, Dokumentation und Lieferung |
| Q5 Release | Vollständige Releasematrix, native Pakete, Installation, Update, Wiederherstellung, persönliche Abnahmen, Release Notes, Prüfsummen und Freigaben |

Vor Ausführung deckungsgleiche Prüfungen, Kopien und Builds zusammenfassen. Nachweise nur bei erlaubter Wiederverwendung, gleichen relevanten Eingaben und Verträgen, unveränderten Abhängigkeiten sowie vergleichbarer Laufzeit nutzen. Produkt, Tests, Dokumentation, Build-Metadaten und Commitbindung getrennt bewerten. Commitgebundene Belege bleiben beim geprüften Commit. Native GUI-Ressourcen exklusiv nutzen, unabhängige Arbeiten parallel planen.

Eingefrorene Kandidaten unverändert lassen. Während CI auf getrennten Arbeitsständen weiterarbeiten. Keine Polling-Schleifen oder doppelten Läufe. Nur abhängige Schritte warten. Pro Regel eine führende Quelle und knappe Verweise, Spiegel synchron halten. Ergebnisse als Produktnutzen, Fehlerbehebung, Meilenstein, nächste Arbeit und konkrete Blocker berichten. Je Meilenstein Veröffentlichung, qualifizierte Vorabversion, gezielte Korrektur oder konkret begründete Bündelung entscheiden.

Der Inhaberauftrag E07-B setzt **GLIDE FIRST**. Bei allgemeinen Aufgaben prüft die Entwicklung
zuerst die öffentlichen Shell-Bausteine, anschließend Bento, den Designvertrag und die übrigen
allgemeinen Glide-Funktionen. Danach folgen ein dünner Host-Adapter und gegebenenfalls ein
kanonischer Erweiterungsantrag. Schachregeln, Spielzustände, Brett, Studien, Rätsel, Zugverlauf,
Uhren, UCI, Analyse und Persistenz bleiben im Chess-&-Chains-Fachcode.

Die normale Startseite nutzt Bento mit einem priorisierten Bot-Spiel-Einstieg, einer
nicht-interaktiven Vorschau des aktuellen `GameController`-Zustands sowie vorhandenen Lern-,
Analyse-, Bibliotheks- und Eröffnungsfunktionen. Produktive Kennzahlen kommen aus der Tk-freien
`DashboardView`; das Dashboard startet weder Engines noch Analysen. Die Navigation verwendet Shell
Workspaces als Arbeitsbereich und bewahrt die fachliche Brettseite. Die vorhandenen JSON-Schlüssel
und SQLite-Schemata gelten auch für Einstellungen und Auswertungen, die Shell und Bento darstellen.
Allgemeine Doppelungen werden nach ihren Regressionen entfernt. Der portable Shell- und Bento-Vertrag
gilt einschließlich P1–P6, B11, B15 und D115. Für Produktlogo, Brett und Figuren gilt ergänzend der
Chess-Designvertrag.

| Verbindlicher Bezug | Führende Quelle |
| --- | --- |
| Framework-Pin und Nachweise | [Integrationsmanifest](GLIDE_INTEGRATION_MANIFEST.json), [Übernahmematrix](docs/architecture/GLIDE_ADOPTION_MATRIX.md) |
| Betrieb und Rückkehr | [Shell-Übernahmevertrag](src/glide_shell/AKTUALISIERUNG.md) |
| Produkt-Design | [Glide-Designrichtlinien](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/DESIGN_RICHTLINIEN.md), [portabler Shell-Vertrag](src/glide_shell/DESIGN_RICHTLINIEN.md), [Bento-Designvertrag](src/glide_bento/BENTO_DESIGN_CONTRACT.md) |
| Architektur und KI-Handbuch | [Shell-Konzept](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/GLIDE_SHELL_FRAMEWORK_KONZEPT.md), [KI-Handbuch](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/GLIDE_SHELL_KI_HANDBUCH.md), [Bento-Konzept](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/GLIDE_BENTO_SYSTEM_KONZEPT.md) |
| Entwicklungssteuerung | [Arbeitsrichtung](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/ARBEITSRICHTUNG.md), [Dokumentenpflege](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/DOKUMENTENPFLEGE.md), [Glide AGENTS](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/AGENTS.md), [Glide CLAUDE](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/CLAUDE.md) |
| QA, Pflege und Release | [Glide-QA-Plan](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/05_QA_TESTPLAN.md), [Glide-QA-Bericht](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/07_QA_BERICHT.md), [SHAYE-Release-Vorlage](https://github.com/n05a-design/glide-to-do/releases/tag/v1.2.1), [Chess-QA-Plan](docs/qa/TEST_PLAN.md) |

D51 bündelt Entwicklung und Vollprüfung. D104 trennt App-, Format-, Skill-, Register- und
Framework-Versionen. D105/D106 binden Shell First und Showcase an die Komponentenentwicklung.
D109 regelt verwaltete Framework-Kopien. D110 verlangt die Rückmeldung gemeinsamer Lücken an Glide.
Der Host zeichnet Implementierung, Prüfung und Freigabe als getrennte Zustände auf.

## Abschlussregel

Die vollständige [22-Punkte-Prüfung](src/glide_shell/KI_ANLEITUNG_NEUE_PROJEKTE.md#10-prüflisten)
gilt für jeden Entwicklungsauftrag. Prüfe Anforderungen (1), Implementierung (2), Architektur (3),
Designsystem (4), Tests (5), Regressionen (6), Datenintegrität (7), Versionierung (8), Systemregister
(9), Dokumentation (10), Benutzerhandbücher (11), Skills (12), Manifeste (13), Ressourcen (14),
Projektablage (15), Entwicklungsplanung (16), Entscheidungsregister (17), CHANGELOG (18),
Qualitätssicherung (19), Übergabe (20), Sicherung (21) sowie Git- und Lieferstatus (22).
Ein Punkt ohne Änderung braucht eine nachvollziehbare Begründung im Bericht.

## Prüfen und zurückkehren

1. Prüfe den gepinnten Checkpoint und beide Teilmanifeste. Führe die aktualisierte Übernahme erst
   nach rekursiver Prüfung der produktiven Host-Dateien, Prüfung auf Verknüpfungen und einer
   externen Sicherung in einer isolierten Kopie aus.
2. Verwende ausschließlich das Werkzeug des Checkpoints. Bei einer teilweise geschriebenen
   Erstübernahme bleibt die fehlerhafte Bento-Kopie für die Diagnose außerhalb des Ziels erhalten.
   Danach stellt das Werkzeug aus der geprüften externen Sicherung die Shell wieder her.
   Nach der produktiven Host-Migration gehört der passende alte Host-Commit zum Rückkehrstand.
   Erprobe diesen Stand in einem separaten Arbeitsbaum mit künstlichem Profil und derselben Paketsicherung.
3. Führe die Prüfung aus dem sauberen Git-Arbeitsbaum, beide Framework-Selbsttests, Fach- und
   GUI-Regressionen, Paketprüfung sowie Wiederherstellung mit künstlichen Profilen aus.
4. Übermittle fehlende allgemeine Funktionen mit Snapshot, Einsatzfall, Daten- und
   Bedienvertrag, Plattformanforderungen, Abnahmekriterien und Risiko. Die
   [Portierungsanforderungen](docs/architecture/GLIDE_ADOPTION_MATRIX.md#kanonische-portierungsanforderungen)
   sind für die Abstimmung mit Glide vorbereitet.

## Über Chess & Chains und gemeinsamer Produktkatalog

Inhabervorgabe aus der Glide-Phase-III-Abnahme vom 03.12.2026. Chess & Chains übernimmt die gemeinsame Über-Gestaltung mit E07-B. Das freigegebene farbige About-Emblem aus dem Chess-Designvertrag bildet den Produktanker. Zwei unterscheidbare Herz-Credits zeigen Code mit KI-Unterstützung und Design ohne KI. GitHub-Profil, Webseite und Instagram sind als Icon mit zugänglicher Textaktion erreichbar. Das ermittelte GitHub-Profil des Repository-Inhabers ist [n05a-design](https://github.com/n05a-design). Die interimistische Webseite für alle Produkte ist [shaye.de](https://shaye.de/). Instagram führt zu [off.shaye](https://www.instagram.com/off.shaye/).

Im gemeinsamen Katalog quadratische Produktkarten, sichtbar geladene lokale Logos mit geprüftem PNG-Fallback sowie „GitHub“ und „Webseite“ verwenden. Die GitHub-Aktion auf einer Produktkarte führt ins jeweilige Repository. Chess-&-Chains-Version, Lizenz und technische Angaben bleiben erreichbar. Externe Links öffnen nach Nutzeraktion. Das [kanonische Glide-Shell-Handbuch](https://github.com/n05a-design/glide-to-do/blob/main/01_Repository/Glide/docs/GLIDE_SHELL_KI_HANDBUCH.md) ist der Einstieg zur Übernahme. Gemeinsame About-/Bento-Komponenten aus einem geprüften Checkpoint beziehen. Checkpoint, macOS-/Windows-Ressourcen, Hell/Dunkel, DE/EN, Tastaturfokus und Links im Chess-QA-Nachweis erfassen. Vorgabe dokumentiert, Umsetzung und Abnahme offen. Am 07.12.2026 hat der Inhaber die kompakte Katalogkarte am Ende des Dashboards bestätigt (E5, [ADR-008](docs/decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md)): offline darstellbar, externe Seiten nur nach bewusster Nutzeraktion, keine automatischen Netzwerkabfragen.

## Hostprüfung der Arbeitsbereiche

Für die globale Header-/Content-Flucht und vollständige fachliche Kartenkomposition
gilt der [Designvertrag](docs/design/GLIDE_DESIGN_CONTRACT.md#workspace-flächen-und-außenfluchten-inhaberentscheid-vom-28122026).
Bei Änderungen am Host den bisherigen Fehler mit einer Gegenprobe nachweisen und
Widgetinventar, native Sichtprüfung und persönliche Abnahme getrennt führen.

## Gebündelte Integration

Zusammengehörige freigegebene Branches auf aktueller Main-Basis in einem Kandidaten bündeln. Gemeinsamen Merge-Tree nach Q1–Q5 risikogerecht prüfen. Nachweise nur bei identischen relevanten Eingaben und zulässiger Wiederverwendung übernehmen. Pflichtgates und direkte Main-Prüfungen erhalten. Einzelmerges für dringende unabhängige Fixes, getrennte Releases, Sicherheits- oder Datenintegritätsrisiken, fachlich notwendige Trennung oder verbindliche Repository-Vorgaben.
