# V.0.5.0 · PQ04 globaler UX-Audit und PQ05 macOS-Qualifikation

**12.12.2026 · Entwicklungsversion V.0.4.1 · Apple M2, macOS 27.2.1 (26B131), Python 3.14.5, Aqua Tcl/Tk 9.0.3.** Die technische Probe und die persönliche Abnahme des Owners werden getrennt geführt.

## Ausgangslage und Übernahme

| Referenz | Befund |
| --- | --- |
| GitHub | `30a0c2f7cf63aba7bd90e7a9755e35ed0b05f2e9` nach [PR #93](https://github.com/n05a-design/chess-and-chains/pull/93). PR-Head `b6b3aca6f4d2c31f932fe30bce322eb7cc8d33e3`, Runs [48992839833](https://github.com/n05a-design/chess-and-chains/actions/runs/48992839833) und [48992833498](https://github.com/n05a-design/chess-and-chains/actions/runs/48992833498) erfolgreich. [Post-Merge 49000746649](https://github.com/n05a-design/chess-and-chains/actions/runs/49000746649) 34/34. Beim Start gab es keinen offenen PR, remote nur Main. |
| Lokaler Bestand | Der PQ-Vorgängercheckout verweist auf einen unter Windows registrierten Worktree. Die dort dokumentierten 1.024 vorgemerkten Löschungen konnten auf dem Mac nicht geprüft werden. Der lesend inventarisierte OneDrive-Arbeitsbaum hat 77 ungestagte Einträge, vier unversionierte Design-Dateien, zwei Stashes und keine gestagten Änderungen. Der saubere frühere macOS-Worktree `ec7672b` ist in Main enthalten. Die Bestände wurden nicht übernommen oder bereinigt. |
| Entwicklungsbasis | Neuer Worktree außerhalb OneDrive aus dem lokalen macOS-Klon auf dem verifizierten Main. Nach dem vorgeschriebenen Setup meldete `python3 scripts/dev_environment.py check` 0 Fehler und 0 Warnungen. PQ01–PQ03 bleiben integriert. |
| Framework-Pin | Glide Shell 0.17.0, Bento 0.8.0, System V1.131.0, Checkpoint `240d2b605216bc2def0dbe99bda8c7cc10f07cea28ac9f41aaddfb1a8726f3b9`. Der Provenienzprüfer und beide Framework-Selbsttests (je 16/16) bestanden. |

## PQ04 · Native Befundmatrix

Die Stichprobe nutzt tatsächliche Aqua-Fenster. Fenstermaße gelten für den
Clientbereich. Geometrie, Theme, Sprachwechsel, Scrollflächen, Fokus und
Aktionen wurden nach Oberfläche stichprobenartig kombiniert. 480 × 440 und
560 × 800 wurden auf Home verwendet. Bei den übrigen Hauptansichten
erzwingt der reguläre Fenstermodus mindestens 860 × 700. Weitere Proben
nutzen 1280 × 800, 1600 × 1000 und natives Zoom bei 1710 × 1042.
Die Screenshot-Matrix liegt privat mit Umgebung und Skripten vor. Für
Bibliothek und SettingsView waren die Geometriedaten verfügbar. Die separate
Fensteraufnahme dieser Dialoge scheiterte auf diesem System.

| Arbeitsbereich | Native Beobachtung und Prüfgrenze |
| --- | --- |
| Home / Dashboard | Kopf- und Rasterkanten, zweisprachiger Titel, 20k-Daily-Preview, Kartenumbruch und ausgeklappte, kompakte und ausgeblendete Navigation geprüft. Unterkanten und weiter unten liegende Karten über die vorhandene Scrollfläche. |
| Lokales Spiel | Fachliches Brett-Seitenfeld, Header/Overflow und Brett bei 860 × 700. Legale Partie und Archivierung in der Quellprobe. |
| Bot-Spiel | Gleicher Brett-Host. In der Quellprobe echte Stockfish-Antwort nach Presetwechsel. |
| Partiebibliothek | Integrierten Bibliotheksdialog mit leerem Profil geöffnet und gemessen. Layout der Dialogliste mit umfangreichen Beständen bleibt offen. |
| Puzzle Lab / Atlas of Moves | Puzzle- und Atlas-Panels im Brett-Host bei 860 × 700 geöffnet. Reales Rätsel gelöst, gespeichert und nächster Hinweis in der Quellprobe. Eine gesonderte Bedienabnahme des Atlas bleibt offen. |
| Connected Learning / Training | Gemeinsamer Arbeitsbereich mit vorhandener Scrollfläche. Kartenbänder bei 860 und 1280 geprüft. Pers. Trainingsversuch in der Quellprobe gespeichert. |
| Analysis Studio | Header, Aktionen und Kartenraster bei 860 und 1280 beobachtet. Echte Mehrvariantenanalyse und Abbruch in der Quellprobe. |
| Study Workspace | Bibliotheksansicht bei 860, geteilte Ansicht bei 1280. Bestehende Regression prüft Hin- und Rückweg aus dem schmalen Editor. |
| Opening Studio | PQ04.1 und PQ04.3. |
| Endgame Studio | PQ04.2 und PQ04.3. |
| Position Studio | PQ04.4. Liste, Leermeldung und Aktionsgruppe geprüft. |
| SettingsView | Gemeinsames Fenster und Appearance-Kategorie nativ geöffnet. Regressionen prüfen neben Live-Vorschau auch Speichern, Verwerfen, Scrollrouting und Fokusrückgabe. |
| Weitere Dialoge | Die Fenster für Engine-Konfiguration, FEN und Daten-Einstellungen wurden geöffnet und vermessen. Der native Dateiauswahldialog für PGN/FEN sowie Fehler- und Bestätigungsdialoge wurden in dieser Sichtprobe nicht vollständig durchlaufen. „Partie speichern“ archiviert direkt und hat keinen eigenen Dialog. |

| ID | Arbeitsbereich, Ist und Ursache | Soll und Korrektur im Chess-Host | Nachweis | Status |
| --- | --- | --- | --- | --- |
| PQ04.1 | Opening, Aqua 860 × 700, DE. „Repertoire trainieren“ erhielt 112 statt 181 px. Beide Prioritätsaktionen blieben außerhalb der einzeiligen Pack-Leiste. | Vollständig bedienbare Aktionen nach B15. Aktionszeilen nutzen die benötigten Breiten, die vorhandene 8-px-Bento-Lücke und den bestehenden ScrollRouter. | Native Geometrie vor/nach Änderung. Prüfung aller zwölf Aktionen mit Fensterwechsel und Fokusrouting. | FIXED |
| PQ04.2 | Endgame, Aqua 860 × 700, DE. „Zur Studie hinzufügen“ erhielt 142 statt 191 px. „Trainingsaufgabe erzeugen“ fehlte. Die Aktionsleiste lag in der rechten Spalte. | Aktionen auf volle Studiobreite legen und umbrechen. Der Fokus holt Aktionen unterhalb der sichtbaren Fläche nach oben. | Native Geometrie vor/nach Änderung. Fünf Aktionen mit sichtbarer Zielgeometrie nach synthetischem Fokuswechsel. | FIXED |
| PQ04.3 | Opening / Endgame, Aqua 860 × 700. Feste Umbruchbreite schnitt Beschreibungstexte ab. Die Studie zur ersten Korrektur zeigte zusätzlich, dass die Öffnungs-Zugtabelle durch feste Teile verdrängt werden konnte. | Beschreibungen an die Paneelbreite binden. Tabellen behalten Platz und erlauben horizontalen Zugriff auf Spalten. Die gemeinsame vertikale Scrollfläche erhält die Höhe für Tabelle, Brett und Aktionen. | Geometrie prüft Tabellenhöhe, Aktionsgrößen und Sichtbarkeit im Scrollfenster. Native Aufnahmen der Arbeitsbereiche. | FIXED |
| PQ04.4 | Position, Aqua 860 und 1280. Positionsliste und Aktionen lagen 24 px hinter der Inhaltskante des Arbeitsbereichs. | Die vorhandene äußere Arbeitsbereichskante liegt bei 12 px. Position Studio übernimmt den gemeinsamen Token. | Direkter Vergleich der relativen linken Kante vor/nach Korrektur. | FIXED |
| PQ04.5 | Opening und Endgame, Aqua 860, im laufenden Prozess von DE auf EN gewechselt. Die Shell aktualisiert ihre Überschrift, während montierte Studioinhalte die ursprüngliche Sprache behalten. | Lokalisierte Arbeitsbereiche müssen beim Wechsel aktualisieren und offene Arbeit wie Repertoirewahl und Zugpfad bewahren. Für die geometrische DE/EN-Probe wird das Studio je Sprache frisch montiert. | Native Geometrieprotokolle des Sprachwechsels und gesonderte Sprachprüfung der Geometrie. | OPEN |
| PQ04.6 | Home, Aqua 1180 × 820, EN Dark, mit gespeichertem Trainingsfortschritt. Die Füllung des Bento-Fortschrittsbalkens berührte die Beschriftung. Die Standardhöhe berücksichtigt die Host-Schriftmetriken nicht. | Chess & Chains setzt beim Erstellen und beim Schriftwechsel die vom Bento-Widget angebotene Höhe nach seiner Beschriftungsschrift. Framework-Befund für andere Hosts mit abweichenden Fontmetriken. | Canvas-Geometrietest mit Standard- und größerer Schrift. | FIXED |

## PQ05 · Privater Paket- und Profilnachweis

| Ziel | Paket und Quellstand | SHA-256 |
| --- | --- | --- |
| macOS arm64 | `ChessAndChains-0.4.1-macos-arm64-offline.dmg`, 189.697.713 Bytes, sauberer Buildquellstand `81ff2d68520466620da5847115f892299a2e7309`, Python 3.14.5 / Tk 9.0.3 / PyInstaller 6.22.3, `hdiutil`, ad-hoc. | `4a0e68f45c846fde4155d035cd7ef85ec7535766c09bf2d5b8e7e08e8d78ca75` |
| Windows x64 | `ChessAndChains-0.4.1-windows-x64-offline.exe`, 172.607.987 Bytes. Receipt und lokal erneut gelesener Hash stimmen für `40d44c28af08f4dbf2c4a22385b9cce92804dc34` überein. Vorheriger Kandidat für PQ01–PQ03. Das historische Installationsinventar und die Protokolle blieben in der privaten Ablage. | `a2715ed7a720d863835c4d66129ee318c4c6808a93b1a0eb4992ba52821a611e` |

- Build auf einem sauberen Quellstand per `packaging/build_native.py AUSGABE --offline-bundle BUNDLE --require-offline`. Sechs gepinnte, lokal kopierte Eingaben bestanden die Manifestprüfung. Der Builder prüfte 167 Paketdateien, einschließlich Figuren-SVGs, 63 PNG-Größenbändern und Figurenmanifest. DMG-Integrität und Signatur der aus dem DMG kopierten App wurden separat geprüft.
- Der tatsächliche Lieferbestand enthält Stockfish 19, separates NNUE, Stockfish AUTHORS/GPL/Quellarchiv, CC0-Katalog mit exakt 20.000 validierten Rätseln, Python-, Tcl/Tk-, PyInstaller- und App-Lizenzhinweise. Native Python-, Tcl/Tk-, SQLite-, OpenSSL- und Kompressionsbibliotheken stehen im privaten Inventar. Rechtliche Prüfung des konkreten Angebots und der Notices bleibt offen.
- `--version`, `--headless-check` und `--offline-check` wurden aus der installierten App ausgeführt. Versionsausgabe V.0.4.1. Der Offline-Check bestätigte einen aus dem App-Bundle geladenen Katalog und Stockfish-Bereitschaft.
- Installierter Erststart, Start mit restauriertem Profil und Wiederanlauf bestanden. Die App provisionierte den Katalog und registrierte die Engine. Während der Laufzeit verweigerte das Profil einen exklusiven Restore-Zugriff. Nach kooperativem SIGTERM (dreimal Exit 0) war die Sperre frei. SQLite `integrity_check` und `foreign_key_check` bestanden. Alle 20 SQLite-Tabellen stimmten nach Restore und zwei installierten Starts mit dem Sicherungsprofil überein. Das Erststart- und Restore-Fenster sind belegt. Die Rückkehr zur Benutzeroberfläche nach Wiederanlauf und die physische Bedienbarkeit sind getrennte Nachweise.
- Die reproduzierte native Quellprobe mit echtem Bundle speicherte Partie, Analysebericht, Rätsel `Jn9x1`, Studie, Repertoire, persönlichen Trainingsversuch und Einstellungen. Sie prüfte eine legale Botantwort, Mehrvariantenanalyse, Analyseabbruch und eine Wiederherstellung in ein unabhängiges Profil. SQLite-Integrität und Fremdschlüssel bestanden. Der installierte Kandidat und die Quellprobe sind in den Nachweisen separat gekennzeichnet.
- Die automatisierte Quellregression für PQ01 prüft die tatsächliche Katalogauswahl nach der Provisionierung. Die Regression für PQ02 erzwingt Cache-Verdrängung. Nach Home → Training → Study → Analysis → Home blieben in einer zusätzlichen Quellprobe alle 12 sichtbaren Tk-Figurenbilder referenziert. Physische Bedienung, persönliche Abnahme und netzgetrennter Test bleiben offen.

## Prüfung und Fortsetzung

Lokale Befehle und Rohdaten liegen im kanonischen OneDrive-Projektordner
unter `.integration-handover/V0.5.0-Product-Qualification-2026-12-12/PQ04-PQ05-UX-and-Native-Continuation/`.
Der Nachtrag führt gezielte Tests, Installations- und Profilproben,
Build-Receipt, Paketdateien, Screenshots, SHA-256 und den CI-Status des PR-Heads.
Lokale SHA-256-Prüfung und Cloudstatus werden getrennt geführt.

Als Nächstes auf Windows x64 aus dem PQ04-Produktstand privat bauen und
die Studio-Geometrie am Installer prüfen. PQ04.5 mit einem gezielten
Sprachwechseltest weiterverfolgen. Für beide Plattformen den
[22-Szenarien-Abnahmeplan](../handover/HUMAN_ACCEPTANCE_PLAN.md) ausführen.
Persönliche Bedienabnahme, physischer Offline-Nachweis, Signierung,
Notarisierung, Distribution und V.0.5.0-Freigabe bleiben offene Owner-Gates.
Diese Arbeit und die technischen Prüfnachweise wurden mit Codex erstellt.
