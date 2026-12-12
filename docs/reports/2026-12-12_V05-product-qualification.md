# V.0.5.0 · Produktqualifikation und privater Offline-Kandidat

**12.12.2026 · Entwicklungsversion V.0.4.1 · Windows 11 Pro x64, Build 26300.** Die technische Qualifikation und die persönliche Abnahme werden getrennt geführt. Die [22 Szenarien zur persönlichen Abnahme](../handover/HUMAN_ACCEPTANCE_PLAN.md) sind vorbereitet.

## Quellstände und GitHub

| Bezug | Verifizierter Stand |
| --- | --- |
| Ausgangs-Main | `e5a3b72289e2e70afe9ab632288ee32a4120323e`, [PR #92](https://github.com/n05a-design/chess-and-chains/pull/92), PR-Head `fa41e2c130025c740c3f214b0abb3a70aab21f31`. Zu Beginn war `main` der einzige Remote-Branch. Es gab keinen offenen PR. |
| Bestehende CI | [PR-Matrix 48980178383](https://github.com/n05a-design/chess-and-chains/actions/runs/48980178383), [Native CI 48980178397](https://github.com/n05a-design/chess-and-chains/actions/runs/48980178397), [Post-Merge 48981186923, 34/34](https://github.com/n05a-design/chess-and-chains/actions/runs/48981186923). |
| Korrigierter Buildquellstand | `40d44c28af08f4dbf2c4a22385b9cce92804dc34`, sauberer Checkout, `core.autocrlf=false`, Windows x64, Python 3.14.7 / Tcl/Tk 9.0.4, PyInstaller 6.22.3, Inno Setup 6.7.4. |
| Framework | Shell 0.17.0, Bento 0.8.0, Glide-System V1.131.0, Checkpoint `240d2b605216bc2def0dbe99bda8c7cc10f07cea28ac9f41aaddfb1a8726f3b9`. |
| CI der Qualifikationsänderung | Exakter Remote-Head und Schlussstatus in den Checks des [Qualifikationsbranches](https://github.com/n05a-design/chess-and-chains/commits/quality/v05-product-qualification/) und in der privaten Übergabe. |

Der Worktree und seine Git-Datenbank liegen außerhalb von OneDrive. Der bestehende lokale Hauptarbeitsbaum enthielt 1.024 bereits vorgemerkte Löschungen. Weitere lokale Branches sowie unversionierte Design-Dateien in der OneDrive-Kopie wurden inventarisiert und bleiben in ihren jeweiligen Ablagen. `python3 scripts/dev_environment.py check` fand zunächst den Standardalias Python 3.15 und die fehlende virtuelle Umgebung. `py -3.14 scripts/dev_environment.py setup` meldete 0 Fehler und 0 Warnungen. Der Git-Blob des Figurenmanifests stimmte bytegenau mit der ausgecheckten Datei überein.

## Produktbefund und technische Proben

| Bereich | Beobachtung |
| --- | --- |
| **P1–PQ01 · wiederhergestellte Katalogauswahl** | Der Backup-Import in ein frisches Profil bringt die Einstellung `lichess-core-20k` mit. Nach erfolgreicher Bereitstellung blieb Puzzle Lab bis zum nächsten Start beim Demo-Katalog. Die Korrektur lädt den bereitgestellten, zuvor gewählten Katalog sofort und wahrt währenddessen geänderte Nutzerauswahlen. Der neue GUI-Test scheitert auf Main und besteht mit der Korrektur. Alle vier Fälle der Offline-GUI-Gruppe bestanden lokal. |
| **P2–PQ02 · Figuren der Tagesrätsel-Vorschau** | Nach Puzzle Lab und Analysis Studio waren die Figuren bei Rückkehr zu Home verschwunden. Das Canvas referenzierte Tk-Bilder, deren Python-Objekte der Renderer-Cache verdrängt hatte. Sichtbare Vorschauen halten ihre Bilder je Zeichnung und geben sie beim Neuzeichnen oder Schließen frei. Der GUI-Test provoziert die Verdrängung und prüft die tatsächlich vorhandenen Tk-Bilder. |
| **P2–PQ03 · Arbeitsbereichsabstände** | Im Dashboard und den weiteren globalen Ansichten lag die Linkliste direkt an der oberen Innenkante. Die Spalte hält jetzt oben und am Einstellungsfuß das 12-px-Arbeitsbereichsraster ein. Auf Training stand eine einzelne Karte in einem Band mit zwei leeren Spalten. Die bestehende Bento-Planung verteilt den Inhalt über vollständig belegte Bänder. Native Geometrieproben für erweiterte und kompakte Navigation sowie 3/2/1 Spalten. |
| Lokales Spiel und Daten | Die vorhandenen Fach- und nativen Tk-Tests prüfen Regeln, Spezialzüge, Undo/Redo, Uhren, PGN/FEN, Bibliothek, Stellungseditor und Session-Wiederaufnahme. Die bestehende Grenze für die Erkennung allgemeiner toter Stellungen bleibt dokumentiert. Die native Probe hat eine lokale Partie gespielt und archiviert. |
| Offline-Engine und Analyse | Gepinnter Stockfish 19 mit separatem EvalFile und sechs Presets. Native Quellprobe mit echtem Bundle prüfte Preset-Auswahl, eine legale Botantwort, gespeicherte Mehrvariantenanalyse und Abbruch einer laufenden Partieanalyse. Der installierte Ausgangsbuild antwortete auf `1. e4` mit `1. … c5`. Der Fehlerpfad einer fehlenden Paket-Engine wurde im GUI-Test geprüft. |
| Puzzle Lab / Connected Learning | `lichess-core-20k` automatisch provisioniert, echtes Rätsel `Jn9x1` gelöst und gespeichert, Hinweis zum folgenden Rätsel und persönliche Übung ausgeführt. Die Testgruppen decken Filter, Tagesrätsel, Empty States, Fehler und Trainingsketten mit Neustart ab. |
| Studios und Oberfläche | Native Tk-Tests für Analysis Studio, Study, Opening, Endgame und Position einschließlich Repertoire-CRUD, Ende durch Spielregeln und persistenter Lernkette. ADR-010, SettingsView, transaktionale Vorschau und Materialleisten sind durch vorhandene Tests abgedeckt. Der lokale Coach blieb aus. |
| E2–E4 | E2-Sichtung mit 421 und 9.323 Knoten einschließlich erster Tk-Reaktion und Warmöffnung, zusätzlich bestehende Wechsel-/Abbruchtests. Die zeitgleich laufende Einzelprobe ergab bei 9.323 Knoten 4,05 ms bis Tk idle, jedoch 207,90 ms kaltes Eventloop-p95. Diese Probe entscheidet keinen Performancevergleich. E3-D110-Probe am Ausgangs-Main bestand 3/3 mit echtem Bundle, freigegebenen Workern und SQLite `integrity_check=ok`. E4 prüfte echte Tk-8.6.13-GUI (10 Tests), Tk 9 und die Paketbytes aller 63 PNG-Bänder. Die frühere RGBA-Baseline bleibt im [E4-Bericht](2026-12-12_V05-E4-rendering-performance.md). |

## Windows-Lieferung und Profile

`packaging/build_native.py AUSGABE --offline-bundle BUNDLE --require-offline --require-installer`
wurde aus dem jeweiligen sauberen Quellstand gestartet. Die sechs gepinnten
Eingaben inklusive NNUE bestanden Byte- und SHA-256-Prüfung. Das Prüfskript
validierte exakt 20.000 Rätsel. Die eingefrorene App prüft bei
`--offline-check` Paketdateien, Stockfish-Bereitschaft und den vollständigen
Katalog ohne Profilschreibzugriff.

Der private Übergabeordner enthält den **korrigierten** Installer
`ChessAndChains-0.4.1-windows-x64-offline.exe`, den zugehörigen Build-Receipt,
die verbindliche SHA-256-Liste, Inventar, Originalprotokolle der Installation
und Startproben sowie Profilvergleiche. Die früheren Installer auf `e5a3b72`, `ef55cd3` und `d3736bd` dienen der
Diagnose von PQ01 und PQ02. Die Belege sind nach Quellstand gekennzeichnet.

Das Entwicklungsstand-Upgrade verwendet ein ausschließlich für diese Prüfung
befülltes V.0.4.1-Profil aus `e3363548865ff721cbbf8609ab48aa57d80d81f7` mit
Partie, Einstellungen, Puzzle-Fortschritt, Studie, Repertoire und
Trainingsdaten. SQLite-Schema 15 gilt in beiden Ständen. Der Vergleich
prüft die Inhalte von neun Tabellen und persistierte Einstellungen sowie
`integrity_check` und `foreign_key_check`. Der Ablauf und die Protokolle
halten Start, Backup/Restore sowie den Test der Deinstallation und
Neuinstallation am Kandidaten getrennt fest.

## Lizenzprüfung und offene Abnahmen

- **Stockfish / NNUE.** Das Paket enthält Stockfish 19, separates
  `nn-1a298aa575a0.nnue`, `AUTHORS`, GPL-Text, README und das Source-Archiv
  zum `sf_19`-Commit `edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Q-001 bleibt
  für die vollständige Zuordnung des Corresponding Source, den öffentlichen
  Quellzugang und die Rechte am Netz und seinen Trainingsdaten offen.
  [Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19)
  · [Upstream-Lizenzhinweise](https://stockfishchess.org/about/).
- **Puzzles, Code und Assets.** Enthalten sind der kuratierte Katalog mit CC0,
  MPL-2.0-Appcode, Shell/Bento, 36 Figuren-SVGs, 63 PNG-Größenbänder, das
  Figurenmanifest und Markenassets. Manufacturing Consent erscheint als
  abgeleitete Grafik. Separate Fontdateien wurden im installierten Baum
  nicht gefunden. Markenrechte, Ableitungen und Lizenzbelege für die
  konkrete Paketform bleiben offen. [Lichess-Datenexport](https://database.lichess.org/#puzzles)
  · [Assetregister](../design/ASSET_REGISTER.csv) · [Lizenzstrategie](../legal/LICENSE_STRATEGY.md).
- **Laufzeit.** Die tatsächlich installierten Dateien und Hashes stehen im
  Artefaktinventar. Es erfasst insbesondere CPython, Tcl/Tk, PyInstaller,
  SQLite, OpenSSL, libffi, LibTomMath, zlib, MSVC/UCRT und Inno-Komponenten.
  Die Zuordnung der Runtime-Notices, Microsoft-Redistribution und
  Inno-Hinweise braucht vor Veröffentlichung eine Prüfung am konkreten
  Lieferbestand. [Python-Lizenz](https://docs.python.org/3.14/license.html)
  · [PyInstaller-Lizenz](https://pyinstaller.org/en/stable/license.html)
  · [Inno Setup](https://jrsoftware.org/inno-setup).
- **Offen.** Aktueller privater macOS-arm64-Offline-DMG samt Aqua-/Installations-
  und Profilprüfung (historischer Offline-Build `8589ead`). Eigenständiger
  physisch netzloser Lauf. Persönliche Sichtprüfung, reale Tastatur und
  Ziffernblock, Mausrad/Trackpad, High-DPI 125/150/200 % und Screenreader.
  Signierung, Notarisierung, Vertrieb und Versionsfreigabe sind Owner-Gates.

## Ablage und nächste Ausführung

`.integration-handover/V0.5.0-Product-Qualification-2026-12-12/` ist die
kanonische private Übergabe. Lokales Lesen und SHA-256, Client-Status und
Cloudabruf sind getrennt protokolliert. Die vorhandenen E2-, E3- und
E4-Archive bleiben als Mess- und Quellenreferenzen verknüpft.

Nächster Schritt: den korrigierten Stand auf Apple Silicon privat bauen und
mit dem 22-Szenarien-Plan auf beiden Plattformen abnehmen. Anschließend die
Quellen- und Lizenzentscheidung zum konkreten Lieferbestand treffen.
Die technische Arbeit und ihre Prüfnachweise wurden mit Codex erstellt.

