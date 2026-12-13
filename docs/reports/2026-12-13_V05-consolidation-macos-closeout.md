# V.0.5.0 · Konsolidierungsnachtrag und macOS-Offline-Kandidat

**13.12.2026 · Entwicklungsversion V.0.4.1 · macOS 27.2.1 arm64, CPython 3.14.5, Tk 9.0.3.** KI-unterstützt mit Codex.

## Projektkonsolidierung

GitHub-Main steht nach PR #95 bei `424f5553a65c739729d65fb507d8df4898e27639`
mit 34/34 Post-Merge-Jobs. [CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49049103510)
Der [Konsolidierungs-PR #96](https://github.com/n05a-design/chess-and-chains/pull/96)
übernimmt die beiden lokalen Commits `aad4e49` und `ed03622` und aktualisiert
den D110-Nachweis in der Roadmap. Die konsolidierte Zwischenrevision
`44d7ad6` bestand [34/34 Pflichtjobs](https://github.com/n05a-design/chess-and-chains/actions/runs/49074937670). Die lokale CI-Testaufteilung auf demselben
Produktstand umfasst 1.090 bestandene Tests. Der
[Ablageaudit](2026-11-21_W11-dokumentations-und-ablageaudit.md#nachprüfung-und-bereinigung-am-13122026)
führt die unabhängigen Wiederherstellungsproben. Die vorhandenen Bundle- und
Patch-Dateien sowie die vier Design-Dateien bestanden die erneute SHA-256-Prüfung.

Fünf historische Branchspitzen mit sieben Commits außerhalb von Main bleiben
gesichert. Fachkern- und CI-Typisierung sind funktional integriert. Der alte
Glide-Ecosystem-Checkpoint wurde abgelöst. Die damaligen E08-Berichte und der
Merge-Zwischenstand bleiben historische Nachweise. Für die damalige Änderung
am Dashboard-Textumbruch und abweichende Ignore-Regeln ist bei Bedarf eine
gezielte Owner-Entscheidung über noch benötigte Einzeldeltas erforderlich.
Die privaten Bundles bleiben an ihrer bestehenden Ablage.

Der Dokumentlink-Prüfer findet null defekte relative Dateiziele im aktiven
Repository-Bestand. Ein aktiver Verweis wurde auf den integrierten Nachweis
umgestellt. Die neue OneDrive-Stichprüfung erfasste 363 fehlgeschlagene
relative Pfadauflösungen. 41 Ziele sind im Projekt- oder Archivkontext
konkret auffindbar. Für 322 Ziele liegt ein eindeutiger Dateinamens-Treffer
im heutigen Git-Baum vor, dessen ursprünglicher Archivkontext nicht durchgehend
rekonstruiert ist. In dieser Prüfung blieb kein Ziel ganz ohne Treffer.
Die historische Übergabe selbst ist über den dokumentierten Git-Commit
wiederherstellbar. Der private Nachtrag führt die Liste mit Fundstellen.
Historische Links und vorhandene SHA-256-Manifeste wurden beibehalten.

## Technische Plattformmatrix

Beide privaten Offline-Kandidaten stammen laut Build-Receipts vom exakten
Commit `94fce37a4ea0cd1670edc6ca75bc1191f2c4da53`, Git-Tree
`d265241ecb4291a4ab4e46a16035e69334f20df3`, jeweils aus sauberen Arbeitsbäumen.
Produktcode, Laufzeitressourcen und Paketdefinitionen sind quellenidentisch.
Plattformabhängig sind die gepackten Laufzeiten und Engine-Binärdateien.

| Prüfschritt | Windows x64 | macOS Apple Silicon |
| --- | --- | --- |
| Privates Paket und SHA-256 | `ChessAndChains-0.4.1-windows-x64-offline.exe`, `90d42cf75f4038c6fe2677365a2218c6d13f5e9b70bdacd682b754b3ded3773a` | `ChessAndChains-0.4.1-macos-arm64-offline.dmg`, `de4d9560a2527c57eaffec18a54aaff6a2e026e4c6dc48cdd2415fa3b813c3e7` |
| Build-Receipt und Paketprüfung | Lokal Hash und Quellreceipt verifiziert. Installierte Proben siehe [PQ06/PQ07](2026-12-13_V05-localization-cross-platform-acceptance.md). | `packaging/build_native.py --offline-bundle … --require-offline`, DMG-Prüfung, Kopie aus dem schreibgeschützten Abbild, lokale Ad-hoc-Signaturprüfung. 36 Figuren-SVGs, 63 Größenband-PNGs und bytegleiches Figurenmanifest. |
| Installierte CLI, Engine und Katalog | Vorhandener PQ06/PQ07-Nachweis | `--version`, `--headless-check`, `--offline-check` mit Exitcode 0. Stockfish 19 bereit, gepinntes NNUE im Paket, exakt 20.000 Rätsel. CLI schrieb kein Profil. |
| Installierter Erststart und fachliche Abläufe | Vorhandene Prüfliste im privaten PQ06/PQ07-Nachtrag | Erststart und sichtbare Ressourcenbereitschaft. Lokale Partie mit `e2e4` und Stockfish-Botpartie mit `e2e4 e7e5` gespeichert. Bibliothek zeigte die Partie. Mehrvariantenanalyse am Brett abgeschlossen. Studien-, Opening-, Endgame- und Positionsansichten geöffnet. Tagesrätsel `9VN0L` und persönliche Mattübung gelöst. Fortschritt in SQLite belegt. |
| Restore, Neustart, Datenintegrität, Shutdown | Vorhandener PQ06/PQ07-Nachweis | Isoliertes Profil erneut gestartet. Separat wiederhergestelltes Profil in der installierten App geladen. Reguläres Beenden über App-Menü mit Exitcode 0. Exklusive Sperre während des Starts verweigert und nach Exit wieder verfügbar. SQLite-Integrität und Fremdschlüssel bestanden. |
| Vollständige installierte Fachabnahme | Privater Ablaufnachweis bleibt führend. Persönliche Abnahme offen. | **PARTIAL.** Sprache während einer geöffneten Eröffnungsansicht gewechselt, Vorschau verworfen und gespeichert. Im Puzzle Lab blieb das gelöste Rätsel `9VN0L` nach DE → EN erhalten. Am Korrekturkandidaten wurde die wiederhergestellte Studie geöffnet und ein weiterer Variantenzug gespeichert (SQLite-Knoten 1 → 2). Speichern des installierten Analyseberichts, nicht standardmäßige Puzzle-Filter und Theme-Rollback bleiben gesonderte Prüfpunkte. |
| Persönliche Abnahme, Offline-Netztrennung, Distribution | OPEN | OPEN |

Die ergänzende native **Quellprobe** mit demselben Offline-Bundle und demselben
Commit bestand für Stockfish-Botantwort, Analysebericht, reales Lichess-Rätsel,
persönliche Trainingsaufgabe, Studie, Repertoire, Persistenz und Restore. Die
Quelle und die installierte App wurden getrennt geprüft. Das vorherige
Entwicklungs-DMG auf Main enthielt kein Offline-Bundle.

### Installierter Befund und Korrekturkandidat

Der ursprüngliche gemeinsame Produktstand wirft beim Brettzug in der
Eröffnungswerkstatt einen Typfehler. `BoardCanvas` liefert ein Tupel mit
legalen Zugkandidaten. Der Empfänger übergab dieses Tupel als einzelnen Zug
an `PositionPath`. Derselbe Fehler wurde mit dem produktiven Brett-Einstieg
im Lokalisierungs-Regressionstest reproduziert. Der isolierte Fix
`b7c008ecfbf6ffa32758953bb20659817afed89a` löst die Kandidaten am Eingang der
Eröffnungswerkstatt auf. Acht native E12-Tests bestanden. Der einzige
Unterschied des produktiven Quellbaums gegenüber `94fce37a` ist
`src/chess_and_chains/ui/opening_dialog.py`.

Der private macOS-Korrekturkandidat liegt unter `paket/Opening-Fix/`.
SHA-256 `4aeb8851f877f0e40f4a4e05d6358e4721c4da1a4105ffb38210153a94f793e6`.
Die aus dem Abbild kopierte App bestand die Offline-CLI mit dem gepinnten
Bundle. Der Brettzug `e2e4` wurde über die installierte Oberfläche ausgeführt,
der Zugpfad zeigte `1. e4` bei ausgewähltem Repertoire. Der Windows-Kandidat
bleibt auf `94fce37a`. Die gemeinsame Paketfreigabe nach dem Fix erfordert
einen Windows-Kandidaten vom korrigierten Produktstand.

Privater Nachtrag im kanonischen OneDrive-Projektordner unter
`.integration-handover/V0.5.0-Product-Qualification-2026-12-12/Final-Consolidation-and-MacOS-Acceptance/`.
Die reguläre Übergabeprüfung verwendet das lokale SHA-256-Manifest. Der
unabhängige Cloudabruf ist offen. Die [22 Szenarien des Owner-Plans](../handover/HUMAN_ACCEPTANCE_PLAN.md)
sowie Corresponding Source, NNUE-Rechte, Notices, Marke, Signierung,
Notarisierung und öffentliche Erstfreigabe bleiben getrennte Gates.

**Meilensteinempfehlung:** V.0.4.1 als Entwicklungsstand weiterführen.
V.0.5.0 erst nach den fehlenden installierten Abläufen und der persönlichen
und rechtlichen Freigabe abschließen.
