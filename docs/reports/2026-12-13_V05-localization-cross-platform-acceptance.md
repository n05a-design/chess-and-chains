# V.0.5.0 · PQ06/PQ07 – Sprachwechsel und gemeinsame Produktbasis

**13.12.2026 · Entwicklungsversion V.0.4.1.** Technische Produktqualifikation auf Windows 11 Pro x64 mit CPython 3.14.7 und Tcl/Tk 9.0.4. Der [persönliche Abnahmeplan](../handover/HUMAN_ACCEPTANCE_PLAN.md) führt weiterhin 22 Szenarien je Plattform.

## Übernahme

- Ausgangs-Main `c78c57c625e0b9a85037e05ec75de8c9eb1b3ceb`. [PR #93](https://github.com/n05a-design/chess-and-chains/pull/93) und [PR #94](https://github.com/n05a-design/chess-and-chains/pull/94) sind gemergt. PR #94, Head `dedd715722098b5394d565dfa3c5f5f2b19e1a23`, bestand [34/34 Pflichtjobs](https://github.com/n05a-design/chess-and-chains/actions/runs/49009177491), [2/2 Native Build-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49009206433) und [34/34 Post-Merge](https://github.com/n05a-design/chess-and-chains/actions/runs/49045717749). Beim Start remote nur Main und keine offenen PRs.
- Windows-Kandidat aus PQ03 `40d44c28af08f4dbf2c4a22385b9cce92804dc34`, SHA `a2715ed7a720d863835c4d66129ee318c4c6808a93b1a0eb4992ba52821a611e`. Er enthält PQ04 und den Sprachfix noch nicht. Der ältere macOS-DMG auf `81ff2d68520466620da5847115f892299a2e7309` hat SHA `4a0e68f45c846fde4155d035cd7ef85ec7535766c09bf2d5b8e7e08e8d78ca75`. Beide lokalen Hashes stimmen. Zum Ausgangs-Main unterscheidet sich die macOS-Bauquelle ausschließlich im historischen Bericht. PQ05 belegt Installation, Ressourcen, Restore und die Gleichheit von 20 SQLite-Tabellen. Vollständige fachliche Bedienung der aus dem DMG kopierten App ist weiter offen. [PQ04/PQ05](2026-12-12_V05-global-ux-native-continuation.md)
- Der saubere Arbeitsbaum und seine Git-Datenbank liegen außerhalb von OneDrive. Der ursprüngliche Windows-Stammarbeitsbaum enthielt weiterhin 1.024 vorgemerkte Löschungen. Im Windows-Abbild der OneDrive-Kopie waren vier unversionierte Design-Dateien und zwei Stashes sichtbar. Die 77 ungestagten Einträge gehören zum historischen Mac-Nachweis. Lokale Altbestände bleiben in ihrer Ablage. Das Check-Skript meldete beim Systemalias 3.15 zwei Warnungen. In der Projektumgebung mit Python 3.14 meldete es 0 Fehler und 0 Warnungen.
- Shell 0.17.0, Bento 0.8.0, Glide-System V1.131.0, Checkpoint `240d2b605216bc2def0dbe99bda8c7cc10f07cea28ac9f41aaddfb1a8726f3b9`. Das Figurenmanifest stimmt bytegenau mit dem Git-Blob überein. PQ01–PQ05 wurden als vorhandene Ergebnisse übernommen.

## PQ04.5 – Befund und Korrektur

Auf Main blieb die Öffnungsspalte nach DE → EN auf „Gespielt“. Montierte Studios hielten den alten Translator und mehrere bereits konfigurierte Texte. Puzzle Lab beließ Filterlabels und Rückmeldungen in der alten Sprache.

`ChessApp.apply_appearance()` stößt die Aktualisierung über den vorhandenen Host an. Opening, Endgame und Position schreiben Überschriften, Aktionen und sichtbare Zeilen auf die bestehenden Widgets. Die Studienansicht lokalisiert den montierten Editor und die Rückmeldung des laufenden Ladeauftrags. Analysis erhält Zugindex, Bericht und Variantenkontext. Die drei Puzzle-Comboboxen behalten ihren Index in stabiler ID-Reihenfolge, ohne Filterereignis, neue Rätselauswahl oder Fortschrittsschreibzugriff. Alle 73 Themen des gepinnten Katalogs haben je Sprache eindeutige sichtbare Labels. Der Zugatlas und Schachhinweise aktualisieren ihre Textanzeige. Home und Connected Learning nutzen ihre vorhandenen Aktualisierungspfade.

Die gezielten Windows/Tk-Tests prüfen vorhandene Widget-Identität, Studien-Worker, Knoten/Revision/Route, Analyse-Zugauswahl, Repertoire/Zugpfad, Filter/aktive Aufgabe/Hinweis und Zustandsübergänge in der SettingsView. Die SettingsView speichert erst auf „Speichern“. Fehler behalten den sichtbaren Entwurf. Verwerfen, Escape und Fensterschließen stellen die gespeicherte Sprache wieder her. Mehrfaches Speichern und Neustart sind abgedeckt. Bei später geöffneten modalen Dialogen gelten die neu gewählten Texte.

## Technische Plattformprüfung

- Gemeinsame Produktquelle `94fce37a4ea0cd1670edc6ca75bc1191f2c4da53`. Neuere Dokumentationscommits sind gesondert sichtbar. Der Windows-x64-Offline-Installer `ChessAndChains-0.4.1-windows-x64-offline.exe` gehört zu dieser Quelle. SHA-256 `90d42cf75f4038c6fe2677365a2218c6d13f5e9b70bdacd682b754b3ded3773a`. Das Receipt und die genaue Prüfliste der **installierten** App stehen im privaten Nachtrag. Quelltests und installierte Bedienproben werden dort je Schritt getrennt gekennzeichnet.
- Die sechs gepinnten Offline-Eingaben und exakt 20.000 Rätsel wurden lokal geprüft. Das Lieferinventar erfasst Stockfish 19, freigegebenes NNUE, 36 Figuren-SVGs, 63 Größenband-PNGs, Manifest und Runtime-Notices. Quellen- und Lizenznachweise aus PQ05 bleiben referenziert. Eine juristische Freigabe steht aus.
- Auf dieser Windows-Sitzung steht keine native Apple-Silicon-Umgebung zur Verfügung. Dieselbe Produktquelle für den privaten arm64-DMG im folgenden Abschnitt verwenden. Development-CI belegt den vorhandenen Buildpfad. Der aktuelle Mac-Offline-DMG und seine installierten Fachabläufe sind offen.

### Folgeauftrag für Apple Silicon

1. Einen sauberen Checkout von `94fce37a4ea0cd1670edc6ca75bc1191f2c4da53` und die vorhandene native Python/Tk-Toolchain verwenden.
2. Die bestehende Ressourcenkopie mit `scripts/verify_offline_resources.py` prüfen, anschließend `scripts/stage_offline_bundle.py` ausführen. `packaging/build_native.py AUSGABE --offline-bundle build/offline-bundle/macos-universal --require-offline` mit der gepinnten Build-Umgebung starten.
3. DMG, Receipt, Datei-/Lizenzinventar und SHA-256 erfassen. Aus dem DMG in eine private Testablage kopieren. Isoliert CLI, Erststart und gemeinsam mit der Windows-Prüfliste den installierten Ablauf prüfen. Die Studien-/Repertoireauswahl, Puzzle-Filter und gespeicherte Sprache nach Neustart verifizieren. Profilintegrität, Profil- und Prozessfreigabe dokumentieren.
4. Den bestehenden privaten Nachtrag um die Mac-Dateien und Hashes ergänzen. Anschließend den 22-Punkte-Plan je Plattform persönlich ausführen.

## Meilenstein und Ablage

| Gate | Status | Nachweis | Verantwortlicher | Restaufwand |
| --- | --- | --- | --- | --- |
| PQ01–PQ05 | INTEGRATED | PR #93 und #94 | Entwicklung | Aktuellen gemeinsamen Paketstand je Plattform prüfen |
| PQ04.5 | INTEGRATED | [PR #95](https://github.com/n05a-design/chess-and-chains/pull/95), [Post-Merge-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/49049103510) | Entwicklung | Installierten Ablauf plattformweise verifizieren |
| PQ06/PQ07 Windows | siehe Paket- und Ablaufprotokoll | Privater Installer, Receipt und Laufnachweis | Entwicklung | Persönliche Abnahme |
| PQ06/PQ07 macOS | BLOCKED in dieser Sitzung | Historischer PQ05-DMG und Folgeauftrag | Entwicklung auf Apple Silicon | Aktueller privater Build und installierter Fachablauf |
| Offline, Accessibility und persönliche Abnahme | OPEN | 22-Szenarien-Plan | Owner | Systemseitig getrennte Umgebung, physische Eingabe, DPI und Screenreader |
| Distribution und Release V.0.5.0 | OPEN | Konkretes Lieferinventar und bisherige Lizenzprüfung | Owner | Corresponding Source, NNUE, Runtime-Notices, Marke, Signierung, Notarisierung und Erstfreigabe |

Privater OneDrive-Nachtrag unter `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ06-PQ07-Localization-and-Cross-Platform-Acceptance/`. Der Nachtrag enthält SHA-256- und CI-Nachweise zur tatsächlich qualifizierten Revision. Lokale Integrität, Client-Status und Cloudabruf haben getrennte Protokolle. KI-unterstützte Umsetzung und Prüfung mit Codex.

