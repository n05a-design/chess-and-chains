# Connected Learning · Final Integration Gate

## Basis und Empfehlung

Verglichen wurden der vollständige Master-Prompt V (SHA-256
`644399f66d306bc6037a2ea81a1dd22683fd1812131d67c0e0bfd3c39bdb0c4e`),
der lokale Referenzcommit `53b61f9` und GitHub `main` bei
`d434286a5ab60eb65c2c4b21a1dcd2de5eda88ee`. Der Branch liegt im
separaten Worktree auf `codex/connected-learning`.
Die frühere lokale Abnahme bleibt als eigener Nachweis erhalten.
[Abnahme vom 28.11.](2026-11-28_V-connected-learning-abnahme.md)

**Bedingt merge-bereit.** Der lokale Funktionsstand ist geprüft.
Die Branch-CI auf der vollständigen Plattformmatrix steht nach
Owner-Schreibfreigabe aus. Die teilweise erfüllten Einzelkriterien
sind unten aufgeführt. Sie gelten nicht als abgeschlossene Abnahme.

## Delta-Matrix

„Vollständig“ bezieht sich auf den jeweils beschriebenen
Abnahmeumfang. Die Nachweisspalte beschränkt sich auf tatsächlich
vorliegende Prüftypen. „Real“ gilt ausschließlich für Stockfish 19
auf Apple Silicon. „Katalog“ bezeichnet das vorhandene produktive
`lichess-core-20k`. Native Tk-Tests verwenden Fixtures.

| Paket | Stand und Abgleich mit den Kriterien | Prüfnachweise | Offenes Detail |
| --- | --- | --- | --- |
| F19.1 | **Vollständig.** Archivierter Analysebefund erzeugt einen eigenständigen Kandidaten. Regelbeweis und begrenzter Engine-Vergleich sind unterscheidbar. Persönliche Übungen starten in der echten Stellung ohne Katalograting. Fehlende Belege führen zum Kandidatenstatus und zur Begründung. | Fixtures, real V01/V03, native Sammlung | Ausgebauter Fachnachweis für weitere persönlich definierte Übungsmotive bleibt außerhalb des begrenzten Validierungsvertrags. |
| F19.2 | **Vollständig.** Erstzüge und ihre eigenen legalen Antworten sind getrennt. Ein begrenzter Engine-Vergleich wird als solcher angezeigt. Ungeprüfte Züge lösen keine Fehlwertung aus. Aufdecken zählt als aufgedeckt. | Fixtures für Zweige und Status, real V02/V03, native Alternativlösung, Offline-Wiedergabe | Synthetische Sonderstellungen sind über den Chess-Core und die dedizierten Headless-Tests abgedeckt. Keine einzelne native Probe je Zugart. |
| F19.3 | **Vollständig.** Revisionssammlung, idempotentes Speichern, Ursprungslöschung, Favorit, Archiv, bewusstes Entfernen und erneute Validierung. Direkte Titel- und Notizbearbeitung ändert weder Revision noch Fortschritt. | Fixtures für Revision und Restore, real V07–V09, nativer Editierdialog | Entfernen ist ein logischer Ausschluss. Historische Daten werden absichtlich erhalten. |
| F20.1 | **Teilweise.** Mehrere unabhängige, pausierbare Sitzungen, fixierte Auswahl, stabile IDs, transaktionale Wertung und kontrollierter Fehler bei fehlender Quelle. Restore prüft nun auch aktive persönliche Lösungen in sonst externen Ketten. | Fixtures für Wiederaufnahme und korrumpierten Restore, real/Katalog V04/V09, nativ für Pause und fehlendes Pack | Definition einer noch unerfüllten Voraussetzung in der Sammlung und ein eigener bewusst gewählter Abbruch-/Neustart-Workflow für eine laufende Sitzung fehlen. Fortsetzung mit Teilersatz ist bewusst nicht automatisch. |
| F20.2 | **Vollständig für Auswahl und Empfehlungen.** Deterministischer Cold Start, begrenzte Auswahl, Gründe, Filter, Rangfolge und Mindestdatenbasis. Der Ratingbereich wird nur empfohlen. | Fixtures, Katalog V04/V05, Messung mit 10 und 50 Aufgaben | Schwächen nach vergleichbaren Untergruppen siehe F21.2. |
| F20.3 | **Vollständig für die Wiederholungsregeln.** Eine gemeinsame Versuchshistorie trägt persönliche und kuratierte Schlüssel. UTC, Kalendergrenzen, unveränderte alte Wertungen und wiederholbares Schreiben werden berücksichtigt. Historische Stichtage ignorieren spätere Versuche. | Fixtures für Grenzwerte und UTC-Abfragen, real/Katalog V06/V09, native Fälligkeitsfilter | Eigene native Probe für Zeitzonenwechsel und zurückgestellte Systemuhr steht aus. |
| F20.4 | **Vollständig.** Gemeinsame Auswahl, Ausführung und Wertung ohne künstliches persönliches Rating. Externes Pack bleibt unverändert. | Fixtures, real/Katalog V04, native Einzelquellenpfade mit Projektdaten und fehlender Quelle | Produktiver Katalog im neuen Gate über den Headless-Prüfer ausgeführt. |
| F21.1 | **Vollständig.** Revisionsbezogene Erst- und Wiederholungsversuche, eindeutige Nenner, einmalige Gesamtzählung, Mehrfachthemen und fehlende Messwerte. | Fixtures, Katalog V05/V09, native Anzeige fehlender Quoten | Fehlende historische Themen bleiben fehlend. |
| F21.2 | **Teilweise.** Typisierte Heuristik mit 5/10 belegten Erstaufgaben, nachvollziehbaren Aussagen und direkter adaptiver Nutzung. Bloße Themenzuordnung bei einer Wiederholung erhöht die Stichprobe jetzt nicht. | Fixtures, Katalog V05, native Themenanzeige | Getrennte Schwächenprofile nach vergleichbaren Rating-/Quellkohorten sind nicht umgesetzt. Rating-Empfehlungen verwenden ihren eigenen begrenzten Kohortenvertrag. |
| F21.3 | **Teilweise.** Tagesverlauf und vollständige benachbarte UTC-Fenster über 7, 30 oder 90 Tage. Nenner und Quoten für Erst- und Wiederholungsversuche bleiben getrennt. Leeres Fenster zeigt keine Quote. | Fixtures für Fenstergrenzen und Altversuche, real/Katalog V09, nativ für fehlende Quoten | Abschlussanzahl je Zeitraum und Filter nach Quelle/Rating für den Zeitraumvergleich fehlen. |
| F21.4 | **Vollständig für die vorhandenen Headless-Schnittstellen.** Tk nutzt dieselben Fachmodelle für Ketten, Statistik, Empfehlungen und Verlauf. Typisierte Projektionen stehen für die spätere Widgetabbildung bereit. | Importgrenze, Fixtures, native Tk-Verwendung | Frameworkmigration und Bento-Hostprüfung sind separat. |
| QA | **Lokal geprüft.** Reale Offline-Prüfung und vollständige lokale Regression. | Nachweise im folgenden Abschnitt | **Extern blockiert:** GitHub-Branchmatrix ohne Schreibfreigabe. Native Stockfish-Abnahmen auf Windows, Intel-Mac und Linux bleiben separat. |

## Korrekturen im Gate und Datenintegrität

- Titel und Notiz verwenden einen Vergleich mit dem zuvor gelesenen
  Stand. Die Änderung betrifft ausschließlich Sammlungsdaten.
- Vollständige UTC-Tage verhindern den Vergleich eines angefangenen
  Tages mit einem kompletten Zeitraum. Die Klassifikation verwendet
  die Vorgeschichte. Fehlende Quoten werden mit einem Strich angezeigt.
- Persönliche Checkpoints werden beim Restore auch bei fehlendem
  externen Pack am enthaltenen Aufgabeninhalt geprüft. Ein unzulässiger
  Zug blockiert die Rücksicherung vor dem Austausch der Live-Daten.
  Externe Aufgaben werden erneut geprüft, sobald die Quelle beim
  Fortsetzen verfügbar ist.
- Native Tests decken zusätzlich die Bearbeitung, fehlende Quoten
  und Fortsetzung nach Rückkehr eines lokal entfernten Fixture-Packs ab.
  Reale Offline-Protokolle und frühere Prüfläufe bleiben erhalten.

## Prüfergebnisse

Funktionscommit `4e821e74692c04e58dc75af027ec0cc113965187`.
Apple Silicon, macOS 27.2.1 (26B131), Python 3.14.5. Die Prüfungen
verwendeten ein isoliertes `CHESS_AND_CHAINS_DATA_DIR`,
`PYTHONPATH=src` und für Tk `CHESS_AND_CHAINS_REQUIRE_DISPLAY=1`.

| Kommandos | Ergebnis | Exitcode |
| --- | --- | ---: |
| `python3 scripts/ci_tests.py inventory` | 501 zugeordnete Tests | 0 |
| `python3 scripts/ci_tests.py headless` | 327 Tests | 0 |
| `python3 scripts/ci_tests.py gui` | 163 native Tk-Tests | 0 |
| `python3 scripts/ci_tests.py pytest` | 11 Figurensatztests | 0 |
| `python3 -m glide_shell.selftest` und mit `-O` | je 13/13 | 0 |
| `verify_starter.py`, `verify_document_links.py`, `check_policy.py`, `build_brand_assets.py --check` | Struktur, Links, Policy und 41 Markenexporte geprüft | 0 |
| `python3 -m compileall -q src app scripts tests` und CLI `--version`, `--headless-check` | erfolgreich | 0 |
| `scripts/verify_connected_learning.py` unter `sandbox-exec` mit `deny network*` | V01–V10 bestanden | 0 |

Stockfish 19 führte beim Offline-Lauf 17 UCI-Suchen für Spiel,
Analyse und Validierung aus. Gespeicherte Übungen und Restore
benötigten null weitere Suchen. Der vorhandene produktive
20.000er-Katalog wurde vor und nach der Probe geprüft. Das frühere
Kommando mit denselben Artefaktpfaden steht im verlinkten
Abnahmebericht. Neue Rohprotokolle befinden sich in
`~/.local/share/chess-and-chains-v/2026-11-29/integration/`.

## Geschützte Bestandteile und Freigaben

Glide Shell, Logo-Master, Figurensets, Projektlizenz und Workflowmatrix
haben keinen Diff. Artefakthashes und der produktive Katalog wurden
beim Offline-Lauf erneut geprüft. Ein versehentlicher Dialogdatei-Edit
im regulären OneDrive-Checkout wurde vollständig rückgängig gemacht.
Der abschließende Status zeigt dort weiterhin ausschließlich die
vorhandenen Designänderungen.

ADR-001, Q-001, Q-023 und die Freigaben für öffentliche Engine- und
Katalogdistribution bleiben offen. Der Branch ist lokal. Push, PR,
Merge, Versionierung und Release sind nicht Teil der Abnahmehandlung
ohne ausdrückliche Freigabe.

## Übergabe VI und Glide

1. **F22 Positionseditor:** Den vorhandenen FEN-Dialog, `parse_fen`,
   `ChessGame` und die Übergabe an `GameController` weiterverwenden.
   Unvollständige Editorstellungen bleiben bis zur Validierung vom
   laufenden Spiel und von der Versuchshistorie getrennt.
2. **F23 Studien:** Auf bestehendem PGN-Hauptvariantenvertrag und
   Replay aufsetzen. Testfälle für verschachtelte Varianten,
   Kommentare und Rundlauf ergänzen. Die Identität persönlicher
   Übungen bleibt an Ausgangs-FEN und Zuggeschichte gebunden.
3. **F24 Eröffnung und Endspiel:** `PuzzleCatalog.select` und
   vorhandene Themen-/Opening-Tags nutzen. Eine Studien- oder
   Aufgabenquelle erhält ihre eigene stabile Identität.
4. **Glide:** Die Zuordnung im
   [Readiness-Vertrag](../architecture/BENTO_INTEGRATION_READINESS.md)
   als Adaptergrenze verwenden. Versionswechsel und Host-Tests separat
   durchführen. Build, Release und Owner-Design bleiben eigene Gates.
